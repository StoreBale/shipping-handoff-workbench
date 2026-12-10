"""按需檢查實際服務；不把『有填設定』當作『連線成功』。"""
from app.common import now
from app.api import collection, embedding_model, request, answer_provider, answer_model
from app.config import config
from app.daily_report import send_report


def check_services():
    checks = {}
    checked_at = now().isoformat()
    try:
        if not config("QDRANT_URL"):
            raise RuntimeError("未設定 Qdrant")
        data = request("GET", config("QDRANT_URL").rstrip("/") + "/collections", headers={"api-key": config("QDRANT_API_KEY")}, timeout=5)
        indexed = collection() in [c["name"] for c in data["result"]["collections"]]
        checks["qdrant"] = {"ok": True, "message": "服務已連線；目前模型索引已存在" if indexed else "服務已連線；尚未建立目前模型的 SOP 索引"}
    except (RuntimeError, KeyError, TypeError) as exc:
        checks["qdrant"] = {"ok": False, "message": str(exc) if isinstance(exc, RuntimeError) else "回應格式不符"}
    try:
        send_report({"simulated": True, "generated_at": checked_at, "report_date": now().date().isoformat(),
                     "orders": [], "activity": {"sync_runs": 0, "arranged_packages": 0}})
        checks["n8n"] = {"ok": True, "message": "Webhook／Header Auth／零筆日報實際驗證成功"}
    except RuntimeError as exc:
        checks["n8n"] = {"ok": False, "message": str(exc)}
    try:
        generation_provider = answer_provider()
    except RuntimeError as exc:
        checks["models"] = {"ok": False, "message": str(exc)}
        return {"checked_at": checked_at, "checks": checks}
    local_models = []
    if config("RAG_PROVIDER", "openai") == "ollama":
        local_models.append(embedding_model())
    if generation_provider == "ollama":
        local_models.append(answer_model())
    if local_models:
        try:
            data = request("GET", config("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/") + "/api/tags", timeout=5)
            names = {m["name"] for m in data["models"]}
            missing = [name for name in local_models if name not in names and name+":latest" not in names]
            checks["models"] = {"ok": not missing, "message": "本機模型 API 已連線；模型已下載" if not missing else "API 已連線；尚缺模型：" + ", ".join(missing)}
        except (RuntimeError, KeyError, TypeError) as exc:
            checks["models"] = {"ok": False, "message": str(exc) if isinstance(exc, RuntimeError) else "回應格式不符"}
    else:
        checks["models"] = {"ok": False, "message": "OpenAI 以實際查詢驗證；此檢查不呼叫計費模型"}
    if local_models and generation_provider == "openai":
        checks["answer"] = {"ok": False, "message": f"{answer_model()}：已填key，待實際查詢驗證；本檢查不呼叫計費模型" if config("OPENAI_API_KEY") else "AI核對未設定 OPENAI_API_KEY；請在網站主機 web/.env 填入"}
    if local_models and config("RAG_PROVIDER", "openai") == "openai":
        checks["embedding"] = {"ok": False, "message": "雲端Embedding需實際查詢驗證；本檢查不呼叫計費服務"}
    return {"checked_at": checked_at, "checks": checks}
