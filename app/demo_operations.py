"""模擬 auto ship 操作：沒有蝦皮金鑰、真實訂單或出貨 API。"""
import html
import json
import math
from datetime import timedelta
from app.common import FIELDS, KEY, dt, now
from app.database import orders
from app.order_import import import_rows

STATES = {"READY_TO_SHIP": "待安排", "PROCESSED": "已安排", "SHIPPED": "運送中",
          "COMPLETED": "已完成", "UNPAID": "未付款", "CANCELLED": "已取消"}
EXTRA = ["workflow_state", "item_summary", "quantity", "amount", "tracking_number"]
SOURCES = [("蝦皮", "蝦皮一店"), ("蝦皮", "蝦皮二店"), ("Momo", "Momo")]
SHOPS = [shop for platform, shop in SOURCES]
ORDERS_PER_SOURCE = 40


def key_of(row):
    return tuple(row[k] for k in KEY)


def sample_orders(at=None, updated=False, source=None):
    """三來源各40張自製訂單，共120單121包；DEMO-002保留分包情境。"""
    at = at or now()
    carriers = ["7-11", "全家", "新竹物流", "萊爾富", "蝦皮店到店", "蝦皮店到家", "隔日到貨"]
    products = ["素色上衣 M", "帆布提袋", "基本款襯衫 L", "棉質短襪 3 入", "輕量外套 M"]
    states = ["READY_TO_SHIP"] * 5 + ["PROCESSED", "SHIPPED", "COMPLETED", "UNPAID", "CANCELLED"]
    result = []
    for shop_index, (platform, shop) in enumerate(SOURCES):
        for i in range(ORDERS_PER_SOURCE):
            state = states[i % len(states)]
            number = shop_index * ORDERS_PER_SOURCE + i + 1
            carrier = carriers[(i + shop_index) % len(carriers)] if platform == "蝦皮" else ["新竹物流", "隔日到貨"][i % 2]
            row = dict.fromkeys(FIELDS, "")
            row.update(platform=platform, shop=shop, order_id=f"DEMO-{number:03}", package_id="P1", logistics=carrier,
                       workflow_state=state, item_summary=products[i % len(products)], quantity=1 + i % 3,
                       amount=(1 + i % 3) * (290 + i * 50), tracking_number="",
                       deadline=at.replace(hour=23, minute=0, second=0, microsecond=0).isoformat(),
                       source_updated_at=(at - timedelta(minutes=2)).isoformat(), pickup_date=at.date().isoformat())
            row["source_status"] = {"READY_TO_SHIP": "待安排出貨", "PROCESSED": "已安排出貨", "SHIPPED": "已交寄",
                                    "COMPLETED": "已完成", "UNPAID": "未付款", "CANCELLED": "已取消"}[state]
            if state in ["PROCESSED", "SHIPPED", "COMPLETED"]:
                row.update(prepared_at=(at - timedelta(hours=1)).isoformat(), arranged_at=(at - timedelta(minutes=30)).isoformat(),
                           tracking_number=f"DEMO-TK-{number:04}")
            if state in ["SHIPPED", "COMPLETED"]:
                company = carrier in ["新竹物流", "蝦皮店到家", "隔日到貨"]
                row["collected_at" if company else "dropped_at"] = (at - timedelta(minutes=20)).isoformat()
                if company:
                    row["source_status"] = "物流已收件" if state == "SHIPPED" else "已完成"
            result.append(row)
    result.append(dict(result[1], package_id="P2", item_summary="旅行收納袋", quantity=1, amount=199))
    if updated:
        source_index = SOURCES.index(source) if source is not None else 0
        base = source_index * ORDERS_PER_SOURCE
        changed = dict(result[base], workflow_state="PROCESSED", source_status="已安排出貨",
                       arranged_at=(at - timedelta(minutes=1)).isoformat(), tracking_number=f"DEMO-TK-{base + 1:04}",
                       source_updated_at=(at - timedelta(minutes=1)).isoformat())
        fresh = dict(result[base + 2], order_id=f"DEMO-{len(SOURCES) * ORDERS_PER_SOURCE + 1 + source_index:03}", source_updated_at=(at - timedelta(minutes=1)).isoformat())
        return [changed, fresh, result[base + 3], dict(result[base + 3])]
    return result


def import_demo_rows(db, rows, commit=True):
    """沿用既有匯入唯一鍵／時間規則，再保存明確白名單的示範商品欄位。"""
    rows = [dict(row) for row in rows]
    for row in rows:
        if not str(row.get("order_id", "")).startswith("DEMO-") or row.get("workflow_state") not in STATES:
            raise ValueError("僅接受 DEMO- 訂單與已定義的模擬平台狀態")
        if (row.get("source_status") == "已取消") != (row["workflow_state"] == "CANCELLED"):
            raise ValueError("來源取消狀態與 workflow_state 不一致，請先確認 CSV")
        if not row.get("source_updated_at") or any(not row.get(k) for k in KEY):
            raise ValueError("模擬資料缺少識別欄位或來源時間")
        dt(row["source_updated_at"])
        quantity, amount = float(row.get("quantity", 0)), float(row.get("amount", -1))
        if not math.isfinite(quantity) or not quantity.is_integer() or quantity <= 0 or not math.isfinite(amount) or amount < 0:
            raise ValueError("商品件數須為正整數，金額須為非負有限數字")
        row.update(quantity=int(quantity), amount=amount)
    counts, _ = import_rows(db, rows, commit=commit, extra_fields=EXTRA)
    return counts


def activity_log(db):
    return [dict(row, job_id=row["id"], summary=json.loads(row["summary"])) for row in db.execute("SELECT * FROM demo_jobs ORDER BY id DESC")]


def import_demo_file(db, rows):
    """人工匯入也保存當次報表；內部新增／同步仍各自記錄一次。"""
    counts = import_demo_rows(db, rows)
    keys = {key_of(row) for row in rows}
    snapshot = [r for r in list_demo_orders(db) if key_of(r) in keys]
    sources = {r["shop"] for r in snapshot}
    record_job(db, "匯入模擬CSV", next(iter(sources)) if len(sources) == 1 else "全部來源", counts, operation_rows(snapshot))
    db.commit()
    return counts


def record_job(db, kind, shop, summary, report_rows=None):
    summary = dict(summary)
    if report_rows is not None:
        summary["report_rows"] = report_rows
    cursor = db.execute("INSERT INTO demo_jobs(kind,shop,created_at,summary) VALUES(?,?,?,?)",
                        (kind, shop, now().isoformat(), json.dumps(summary, ensure_ascii=False)))
    return cursor.lastrowid


def seed_demo(db, at=None):
    stored = db.execute("SELECT value FROM demo_state WHERE key='anchor'").fetchone()
    anchor = dt(stored[0]) if stored else at or now()
    if not stored:
        db.execute("INSERT INTO demo_state(key,value) VALUES('anchor',?)", (anchor.isoformat(),))
        db.commit()
    counts = import_demo_rows(db, sample_orders(anchor))
    record_job(db, "新增範例", "全部來源", counts, operation_rows(list_demo_orders(db)))
    db.commit()
    return counts


def sync_demo(db, at=None, source=None):
    stored = db.execute("SELECT value FROM demo_state WHERE key='anchor'").fetchone()
    if not stored:
        raise ValueError("請先新增範例資料")
    counts = import_demo_rows(db, sample_orders(dt(stored[0]), updated=True, source=source))
    rows = list_demo_orders(db)
    if source is not None:
        rows = [r for r in rows if (r["platform"], r["shop"]) == source]
    record_job(db, "模擬同步", source[1] if source else "全部來源", counts, operation_rows(rows))
    db.commit()
    return counts


def list_demo_orders(db, settings=None):
    arranged = {r["order_pk"]: dict(r) for r in db.execute("SELECT * FROM demo_arrangements")}
    documents = {r["order_pk"]: r["tracking_number"] for r in db.execute("SELECT * FROM demo_documents")}
    result = []
    for row in orders(db):
        if row.get("workflow_state") not in STATES:
            continue
        state = "CANCELLED" if row.get("source_status") == "已取消" else row["workflow_state"]
        action = arranged.get(row["id"])
        if state == "READY_TO_SHIP" and action:
            state = "PROCESSED"
        tracking = row.get("tracking_number") or (f"DEMO-TK-{row['id']:05}" if action else documents.get(row["id"], ""))
        result.append(dict(row, workflow_state=state, source_workflow_state=row["workflow_state"], workflow_label=STATES[state],
                           demo_tracking=tracking, label_available=state in ["PROCESSED", "SHIPPED", "COMPLETED"] and bool(tracking),
                           demo_arranged_at=action["arranged_at"] if action else row.get("arranged_at", "")))
    return sorted(result, key=lambda r: (list(STATES).index(r["workflow_state"]), r["order_id"], r["package_id"]))


def arrange_demo(db, keys):
    keys = [tuple(key) for key in keys]
    if not 1 <= len(keys) <= 50 or len(set(keys)) != len(keys) or any(len(key) != 4 for key in keys):
        raise ValueError("每批請選擇 1–50 個不重複包裹")
    db.execute("BEGIN IMMEDIATE")
    try:
        rows = {key_of(row): row for row in list_demo_orders(db)}
        selected = [rows.get(key) for key in keys]
        if any(row is None or row["workflow_state"] != "READY_TO_SHIP" for row in selected):
            raise ValueError("所選包裹已不是待安排、已取消或不存在；請重新整理")
        if len({(r["platform"], r["shop"]) for r in selected}) != 1:
            raise ValueError("一批只能安排同一平台與賣場的包裹")
        created_at = now().isoformat()
        job_id = record_job(db, "模擬安排", selected[0]["shop"], {"count": len(selected), "keys": keys},
                            operation_rows([dict(r, workflow_label=STATES["PROCESSED"]) for r in selected], "模擬安排成功，尚無實際交接證據"))
        for row in selected:
            db.execute("INSERT INTO demo_arrangements(order_pk,job_id,arranged_at) VALUES(?,?,?)", (row["id"], job_id, created_at))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"job_id": job_id, "count": len(selected), "created_at": created_at, "orders": selected}


def operation_rows(rows, result="來源快照"):
    """保存當次報表，不以之後的最新狀態改寫歷史。"""
    return [{"來源": r["shop"], "平台": r["platform"], "訂單": r["order_id"], "包裹": r["package_id"],
             "狀態": r["workflow_label"], "物流": r["logistics"], "結果": result} for r in rows]


def check_demo(db, source):
    """出貨前檢查只讀訂單，留下報表，不建立安排或物流交接。"""
    rows = [r for r in list_demo_orders(db) if (r["platform"], r["shop"]) == source]
    report = []
    for row in rows:
        result = "可模擬出貨" if row["workflow_state"] == "READY_TO_SHIP" else "略過：" + row["workflow_label"]
        report.extend(operation_rows([row], result))
    job = record_job(db, "出貨檢查", source[1], {"count": len(report)}, report)
    db.commit()
    return job


def documents_demo(db, source):
    """模擬補抓已安排的文件；不修改來源狀態，也不重新出貨。"""
    rows = [r for r in list_demo_orders(db) if (r["platform"], r["shop"]) == source]
    new_documents = 0
    for row in rows:
        if row["workflow_state"] in ["PROCESSED", "SHIPPED", "COMPLETED"] and not row["label_available"]:
            inserted = db.execute("INSERT OR IGNORE INTO demo_documents(order_pk,tracking_number,created_at) VALUES(?,?,?)",
                                  (row["id"], f"DEMO-TK-{row['id']:05}", now().isoformat()))
            new_documents += inserted.rowcount
    rows = [r for r in list_demo_orders(db) if (r["platform"], r["shop"]) == source]
    report = []
    for row in rows:
        result = "示範文件可下載" if row["label_available"] else "略過：未安排或已取消，無有效文件"
        report.extend(operation_rows([row], result))
    available = sum(r["label_available"] for r in rows)
    job = record_job(db, "補抓示範寄件單", source[1], {"count": available, "new_documents": new_documents,
                     "available_documents": available}, report)
    db.commit()
    return job


def demo_label(db, key):
    row = next((r for r in list_demo_orders(db) if key_of(r) == tuple(key)), None)
    if not row or not row["label_available"]:
        raise ValueError("此包裹沒有可下載的示範寄件單；請先安排，取消包裹不得下載")
    fields = {label: row[field] for label, field in [("賣場", "shop"), ("訂單", "order_id"), ("包裹", "package_id"), ("物流", "logistics"), ("商品", "item_summary"), ("示範編號", "demo_tracking")]}
    body = "".join(f"<p><b>{label}</b>　{html.escape(str(value))}</p>" for label, value in fields.items())
    return ("<!doctype html><html lang='zh-Hant'><meta charset='utf-8'><title>DEMO SAMPLE 示範寄件單</title>"
            "<style>body{font:18px sans-serif;max-width:650px;margin:50px auto;border:3px dashed #078779;padding:30px}h1{color:#078779}</style>"
            "<h1>DEMO · 示範寄件單</h1><p>僅供作品展示，非官方文件，不可實際交寄。</p>" + body +
            "<hr><p>本文件不含收件人個資，也不代表物流已收件。下載不會再次安排出貨。</p></html>").encode("utf-8")
