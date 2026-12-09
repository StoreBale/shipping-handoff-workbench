"""CSV 與來源快照匯入：預覽、唯一鍵、來源更新順序。"""
import csv
import io
import json
from app.common import FIELDS, KEY, REQUIRED, TIMES, dt, now

def read_csv(content):
    return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))


def csv_bytes(rows, fieldnames=None):
    rows = list(rows)
    output = io.StringIO()
    fields = fieldnames or (list(rows[0]) if rows else ["shop", "order_id", "package_id", "category", "reason", "next_step"])
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8-sig")


def import_rows(db, rows, commit=False, extra_fields=()):
    """預覽在交易中實際演算，最後 rollback；因此含檔內重複的計數也一致。"""
    counts = dict(新增=0, 更新=0, 略過=0, 錯誤=0)
    details = []
    db.execute("SAVEPOINT import_preview")
    try:
        for number, raw in enumerate(rows, 2):
            row = {name: str(raw.get(name) or "").strip() for name in FIELDS}
            # 模擬作業明確指定商品／平台狀態白名單，與來源時間在同一交易更新。
            row.update({name: raw.get(name, "") for name in extra_fields})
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
