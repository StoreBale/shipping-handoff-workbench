"""將資料庫訂單、出貨規則與交班狀態組成今日待辦。"""
from app.database import orders, history
from app.shipping_rules import judge

def worklist(db, settings, at=None):
    result = []
    for row in orders(db):
        item = judge(row, settings, at)
        notes = history(db, row["id"])
        item["internal_status"] = notes[0]["status"] if notes else "待確認"
        item["note"] = notes[0]["note"] if notes else ""
        result.append(item)
    return sorted(result, key=lambda r: ({"已逾期": 0, "即將逾期": 1, "期限待確認": 2}.get(r["urgency"], 3), r.get("effective_deadline") or "9999"))
