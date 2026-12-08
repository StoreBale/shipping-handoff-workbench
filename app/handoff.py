"""交班清單、分組預覽及 n8n 回傳核對；不重算出貨狀態。"""
from app.common import now
from app.api import handoff_webhook

def handoff_payload(rows):
    # 不把原始來源或個資送到工作流。
    fields = ["platform", "shop", "order_id", "package_id", "logistics", "category", "reason", "next_step", "deadline", "effective_deadline", "internal_status", "note"]
    return {"simulated": True, "generated_at": now().isoformat(), "orders": [
        {k: r.get(k, "") for k in fields} for r in rows if r["pending"] and not r["cancelled"] and r["internal_status"] != "已結案"]}


def local_handoff(payload):
    groups = {}
    for row in payload["orders"]:
        key = (row["shop"], row["category"])
        groups.setdefault(key, []).append(row)
    return {"count": len(payload["orders"]), "generated_at": now().isoformat(), "groups": [
        {"shop": shop, "category": category, "count": len(items), "orders": items}
        for (shop, category), items in groups.items()]}


def send_handoff(payload):
    result = handoff_webhook(payload)
    if not isinstance(result, dict) or not isinstance(result.get("groups"), list) or result.get("count") != len(payload["orders"]) or not result.get("generated_at"):
        raise RuntimeError("n8n 回傳格式／件數不符，請確認 workflow")
    expected = {(r["platform"], r["shop"], r["order_id"], r["package_id"]) for r in payload["orders"]}
    returned = []
    for group in result["groups"]:
        items = group.get("orders", [])
        if group.get("count") != len(items):
            raise RuntimeError("n8n 群組件數不符")
        for row in items:
            if row.get("shop") != group.get("shop") or row.get("category") != group.get("category"):
                raise RuntimeError("n8n 群組欄位不符")
            returned.append((row.get("platform"), row.get("shop"), row.get("order_id"), row.get("package_id")))
    if len(returned) != len(expected) or set(returned) != expected:
        raise RuntimeError("n8n 回傳包裹清單不符")
    return result
