"""作業日報：SQLite 提供事實，n8n 僅驗證、分組與回傳。"""
from app.common import now, dt
from app.config import config
from app.api import request
from app.demo_operations import STATES, activity_log, key_of, list_demo_orders


def report_payload(db):
    fields = ["platform", "shop", "order_id", "package_id", "workflow_state", "label_available", "quantity", "amount"]
    jobs = [job for job in activity_log(db) if dt(job["created_at"]).date() == now().date()]
    return {"simulated": True, "generated_at": now().isoformat(), "report_date": now().date().isoformat(),
            "orders": [{k: row[k] for k in fields} for row in list_demo_orders(db)],
            "activity": {"sync_runs": sum(j["kind"] == "模擬同步" for j in jobs),
                         "arranged_packages": sum(j["summary"]["count"] for j in jobs if j["kind"] == "模擬安排")}}


def validate_payload(payload):
    if payload.get("simulated") is not True or not isinstance(payload.get("orders"), list):
        raise ValueError("僅接受模擬訂單清單")
    seen = set()
    for row in payload["orders"]:
        key = key_of(row)
        if not all(isinstance(value, str) and value for value in key) or not row["order_id"].startswith("DEMO-") or key in seen:
            raise ValueError("訂單識別缺漏或重複")
        seen.add(key)
        if row.get("workflow_state") not in STATES or type(row.get("label_available")) is not bool:
            raise ValueError("平台狀態或文件旗標無效")
    if not payload.get("report_date") or not payload.get("generated_at"):
        raise ValueError("日報日期與產生時間不可空白")
    dt(payload["generated_at"])
    activity = payload.get("activity", {})
    if set(activity) != {"sync_runs", "arranged_packages"} or any(type(v) is not int or v < 0 for v in activity.values()):
        raise ValueError("當日作業統計無效")


def local_report(payload):
    validate_payload(payload)
    groups = []
    for shop in sorted({row["shop"] for row in payload["orders"]}):
        rows = [row for row in payload["orders"] if row["shop"] == shop]
        groups.append({"shop": shop, "order_count": len({(r["platform"], r["order_id"]) for r in rows}),
                       "package_count": len(rows), "states": {state: sum(r["workflow_state"] == state for r in rows) for state in STATES},
                       "label_count": sum(r["label_available"] for r in rows)})
    return {"simulated": True, "report_date": payload["report_date"], "generated_at": now().isoformat(),
            "order_count": sum(g["order_count"] for g in groups), "package_count": len(payload["orders"]),
            "groups": groups, "activity": payload["activity"], "orders": payload["orders"]}


def report_url():
    explicit = config("N8N_REPORT_WEBHOOK_URL")
    if explicit:
        return explicit
    original = config("N8N_WEBHOOK_URL")
    return original.rsplit("/", 1)[0] + "/shipping-demo-report" if original else ""


def send_report(payload):
    from urllib.parse import urlparse
    expected = local_report(payload)
    url, token = report_url(), config("N8N_HEADER_TOKEN")
    if not url or not token:
        raise RuntimeError("尚未設定日報服務，可使用本機預覽")
    if urlparse(url).scheme != "https" and urlparse(url).hostname not in ["localhost", "127.0.0.1", "host.docker.internal"]:
        raise RuntimeError("遠端日報服務必須使用 HTTPS")
    result = request("POST", url, headers={"X-Workbench-Key": token}, json=payload)
    if not isinstance(result, dict) or not result.get("generated_at"):
        raise RuntimeError("日報服務回傳格式不符")
    try:
        dt(result["generated_at"])
        for field in ["simulated", "report_date", "order_count", "package_count", "activity"]:
            if result.get(field) != expected[field]:
                raise RuntimeError("日報件數或作業事實不符，停止展示結果")
        if sorted(result.get("groups", []), key=lambda g: g["shop"]) != expected["groups"]:
            raise RuntimeError("日報賣場統計不符")
        returned = result.get("orders", [])
        if len(returned) != len(expected["orders"]) or {key_of(r) for r in returned} != {key_of(r) for r in expected["orders"]}:
            raise RuntimeError("日報包裹清單不符")
        if {key_of(r): r for r in returned} != {key_of(r): r for r in expected["orders"]}:
            raise RuntimeError("日報包裹狀態不符")
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("日報服務回傳格式不符") from exc
    return result
