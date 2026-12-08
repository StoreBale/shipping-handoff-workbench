"""真實 HTTP 介接；機密僅由後端環境或 Streamlit Secrets 注入。"""
import os
import tomllib
from urllib.parse import urlparse
import requests
from core import ROOT, now


def load_local_config():
    """網頁與 CLI 共用後端設定；明確設定的環境變數優先。"""
    path = ROOT / ".streamlit/secrets.toml"
    if path.exists():
        for key, value in tomllib.loads(path.read_text(encoding="utf-8")).items():
            if isinstance(value, (str, int, float, bool)):
                os.environ.setdefault(key, str(value))


def config(name, default=""):
    return os.environ.get(name, default)


def request(method, url, **kwargs):
    timeout = kwargs.pop("timeout", 20)
    try:
        response = requests.request(method, url, timeout=timeout, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.Timeout as exc:
        raise RuntimeError(f"服務逾時（{timeout} 秒），本次未取得結果；可重新產生") from exc
    except (requests.RequestException, ValueError) as exc:
        code = getattr(getattr(exc, "response", None), "status_code", None)
        raise RuntimeError(f"服務無法使用（HTTP {code or '未連線／非 JSON 回應'}），請檢查後端設定") from exc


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
    url, token = config("N8N_WEBHOOK_URL"), config("N8N_HEADER_TOKEN")
    if not url or not token:
        raise RuntimeError("n8n 未設定 Webhook URL 或 Header Auth；可使用本機交班預覽")
    if urlparse(url).scheme != "https" and urlparse(url).hostname not in ["localhost", "127.0.0.1"]:
        raise RuntimeError("遠端 Webhook 必須使用 HTTPS")
    result = request("POST", url, headers={"X-Workbench-Key": token}, json=payload)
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
