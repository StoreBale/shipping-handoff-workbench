"""SQLite 只存作業欄位；來源快照與交班紀錄分開保存。"""
import csv
import io
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Taipei")
ROOT = Path(__file__).parent
KEY = ["platform", "shop", "order_id", "package_id"]
TIMES = ["deadline", "source_updated_at", "prepared_at", "label_printed_at",
         "arranged_at", "collected_at", "dropped_at", "pickup_date"]
FIELDS = KEY + ["logistics", "source_status"] + TIMES
REQUIRED = KEY + ["logistics", "source_status", "source_updated_at"]


def now():
    return datetime.now(TZ)


def dt(value):
    if not value:
        return None
    result = datetime.fromisoformat(value)
    return result.replace(tzinfo=TZ) if result.tzinfo is None else result.astimezone(TZ)


def connect(path="data/workbench.db"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS orders (
      id INTEGER PRIMARY KEY, platform TEXT, shop TEXT, order_id TEXT,
      package_id TEXT, payload TEXT NOT NULL,
      UNIQUE(platform, shop, order_id, package_id));
    CREATE TABLE IF NOT EXISTS notes (
      id INTEGER PRIMARY KEY, order_pk INTEGER NOT NULL,
      status TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS imports (
      id INTEGER PRIMARY KEY, created_at TEXT, summary TEXT);
    """)
    return db


def read_csv(content):
    return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))


def csv_bytes(rows):
    rows = list(rows)
    output = io.StringIO()
    fields = list(rows[0]) if rows else ["shop", "order_id", "package_id", "category", "reason", "next_step"]
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8-sig")


def import_rows(db, rows, commit=False):
    """預覽在交易中實際演算，最後 rollback；因此含檔內重複的計數也一致。"""
    counts = dict(新增=0, 更新=0, 略過=0, 錯誤=0)
    details = []
    db.execute("SAVEPOINT import_preview")
    try:
        for number, raw in enumerate(rows, 2):
            row = {name: str(raw.get(name) or "").strip() for name in FIELDS}
            try:
                for name in TIMES:
                    if row[name]:
                        row[name] = dt(row[name]).isoformat() if name != "pickup_date" else dt(row[name]).date().isoformat()
            except (ValueError, TypeError):
                counts["錯誤"] += 1
                details.append({"列": number, "結果": "錯誤", "原因": "時間格式不正確，請使用 ISO 8601"})
                continue
            missing = [name for name in REQUIRED if not row[name]]
            # 缺唯一鍵不能安全更新，留在匯入待確認清單，不猜測包裹身分。
            if any(not row[name] for name in KEY):
                counts["錯誤"] += 1
                details.append({"列": number, "結果": "錯誤", "原因": "交接資料不足／待確認：缺少 " + ", ".join(missing)})
                continue
            old = db.execute("SELECT id,payload FROM orders WHERE platform=? AND shop=? AND order_id=? AND package_id=?", tuple(row[k] for k in KEY)).fetchone()
            action = "新增"
            reason = "缺少 " + ", ".join(missing) if missing else "來源快照"
            if old:
                previous = json.loads(old["payload"])
                if not row["source_updated_at"] or (previous["source_updated_at"] and dt(row["source_updated_at"]) <= dt(previous["source_updated_at"])):
                    action, reason = "略過", "重複或較舊來源時間（相同時間不覆蓋）"
                    if row["source_updated_at"] == previous["source_updated_at"] and row != previous:
                        reason = "待確認：相同來源時間但內容不同，請來源窗口確認；未覆蓋"
                else:
                    action = "更新"
                    # 新快照未附舊證據時仍保留；不能由狀態字串推導證據。
                    for field in ["prepared_at", "label_printed_at", "arranged_at", "collected_at", "dropped_at"]:
                        row[field] = row[field] or previous.get(field, "")
            if action == "新增":
                db.execute("INSERT INTO orders(platform,shop,order_id,package_id,payload) VALUES(?,?,?,?,?)", tuple(row[k] for k in KEY) + (json.dumps(row, ensure_ascii=False),))
            elif action == "更新":
                db.execute("UPDATE orders SET payload=? WHERE id=?", (json.dumps(row, ensure_ascii=False), old["id"]))
            counts[action] += 1
            details.append({"列": number, "結果": action, "原因": reason})
        if commit:
            db.execute("INSERT INTO imports(created_at,summary) VALUES(?,?)", (now().isoformat(), json.dumps(counts, ensure_ascii=False)))
        else:
            db.execute("ROLLBACK TO import_preview")
        db.execute("RELEASE import_preview")
        db.commit()
    except Exception:
        db.execute("ROLLBACK TO import_preview")
        db.execute("RELEASE import_preview")
        raise
    return counts, details


def orders(db):
    return [dict(json.loads(r["payload"]), id=r["id"]) for r in db.execute("SELECT * FROM orders")]


def history(db, order_pk):
    return [dict(r) for r in db.execute("SELECT status,note,created_at FROM notes WHERE order_pk=? ORDER BY id DESC", (order_pk,))]


def add_note(db, order_pk, status, note):
    if status not in ["待確認", "處理中", "已結案"]:
        raise ValueError("不支援的交班狀態")
    if not db.execute("SELECT id FROM orders WHERE id=?", (order_pk,)).fetchone():
        raise ValueError("訂單找不到")
    db.execute("INSERT INTO notes(order_pk,status,note,created_at) VALUES(?,?,?,?)", (order_pk, status, note.strip(), now().isoformat()))
    db.commit()


def load_settings():
    return json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))


def policy(row, settings):
    rule = dict(settings["logistics"].get(row["logistics"], {}))
    rule["urgent_hours"] = settings["urgent_hours"]
    for override in settings["overrides"]:
        if override["shop"] == row["shop"] and override["logistics"] == row["logistics"]:
            rule.update(override)
    return rule


def judge(row, settings, at=None):
    """所有業務判斷集中在此；每個分支均回傳原因及下一步。"""
    at = at or now()
    rule = policy(row, settings)
    problems = ["必要欄位缺漏：" + k for k in REQUIRED if not row.get(k)]
    mode = rule.get("mode")
    if not mode:
        problems.append("物流未對照")
    evidence = bool(row.get("collected_at") or row.get("dropped_at"))
    cancelled = row["source_status"] == "已取消"
    if cancelled and evidence:
        problems.append("狀態矛盾：已取消但有交接證據")
    if row["source_status"] in ["已交寄", "物流已收件", "已完成"] and not evidence:
        problems.append("狀態矛盾：來源稱完成但缺少交寄／收件證據")
    if (mode == "pickup" and row.get("dropped_at")) or (mode == "store" and row.get("collected_at")):
        problems.append("交接證據與物流方式衝突")
    for name in TIMES[:-1]:
        if name != "deadline" and row.get(name) and dt(row[name]) > at:
            problems.append("時間矛盾：" + name + " 在未來")
    if row.get("prepared_at"):
        for name in ["collected_at", "dropped_at"]:
            if row.get(name) and dt(row[name]) < dt(row["prepared_at"]):
                problems.append("時間矛盾：交接早於備貨")
    deadline = dt(row.get("deadline"))
    if deadline and rule.get("deadline_time"):
        # 只覆寫既有來源截止日期的時分；缺日期時不猜測。
        deadline = dt(deadline.date().isoformat() + "T" + rule["deadline_time"])
    urgency = "期限待確認" if not deadline else ("已逾期" if deadline < at else ("即將逾期" if (deadline-at).total_seconds() <= rule["urgent_hours"]*3600 else "一般"))
    category, reason, next_step = "待備貨", "尚無備貨證據", "完成備貨並回填來源證據"
    if cancelled:
        category, reason, next_step = "已取消", "來源已取消，排除待出貨", "確認取消作業"
    elif evidence and not problems:
        category, reason, next_step = "已完成交接", "已有交寄或物流收件時間證據", "核對回執並交班"
    elif row.get("prepared_at") and mode == "store":
        category, reason, next_step = "待門市交寄", "已備貨，尚無門市交寄紀錄", "送至門市並取得交寄證據"
    elif row.get("prepared_at") and mode == "pickup":
        if not rule.get("pickup_start") or not rule.get("pickup_end") or not row.get("pickup_date"):
            category, reason, next_step = "時段待確認", "缺少收件日期或收件時段", "確認本次收件日期及時段"
        else:
            end = dt(row["pickup_date"] + "T" + rule["pickup_end"])
            if at > end:
                category, reason, next_step = "待確認物流收件", "收件時段已結束，尚無收件紀錄", "確認司機是否到場，依 SOP 聯絡物流並交班"
            else:
                category, reason, next_step = "等待收件", "尚未超過當次收件時段，無收件證據", "等待收件並追蹤回執"
    if problems:
        category, reason, next_step = "交接資料不足", "；".join(problems), "人工確認來源資料及物流對照"
    if category in ["已取消", "已完成交接"]:
        urgency = "—"
    return dict(row, category=category, reason=reason, next_step=next_step, urgency=urgency,
                effective_deadline=deadline.isoformat() if deadline else "",
                pickup_window=f"{row.get('pickup_date', '')} {rule.get('pickup_start', '')}–{rule.get('pickup_end', '')}",
                pending=category not in ["已取消", "已完成交接"], cancelled=cancelled)


def worklist(db, settings, at=None):
    result = []
    for row in orders(db):
        item = judge(row, settings, at)
        notes = history(db, row["id"])
        item["internal_status"] = notes[0]["status"] if notes else "待確認"
        item["note"] = notes[0]["note"] if notes else ""
        result.append(item)
    return sorted(result, key=lambda r: ({"已逾期": 0, "即將逾期": 1, "期限待確認": 2}.get(r["urgency"], 3), r.get("effective_deadline") or "9999"))
