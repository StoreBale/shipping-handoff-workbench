from unittest.mock import patch
from app.health import check_services
from app.api import collection


def test_health_distinguishes_configuration_and_connection():
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "EMBEDDING_MODEL": "bge-m3", "ANSWER_MODEL": "qwen3:1.7b", "QDRANT_URL": "http://localhost:6333"}):
        responses = [{"result": {"collections": [{"name": collection()}]}}, {"models": [{"name": "bge-m3:latest"}, {"name": "qwen3:1.7b"}]}]
        with patch("app.health.request", side_effect=responses), patch("app.health.send_report", return_value={"order_count": 0, "package_count": 0}):
            result = check_services()
    assert all(c["ok"] for c in result["checks"].values())


def test_health_reports_actual_failures():
    with patch.dict("os.environ", {"RAG_PROVIDER": "ollama", "QDRANT_URL": "http://localhost:6333"}), patch("app.health.request", side_effect=RuntimeError("服務中斷")), patch("app.health.send_report", side_effect=RuntimeError("憑證拒絕")):
        result = check_services()
    assert not any(c["ok"] for c in result["checks"].values())
    assert result["checks"]["n8n"]["message"] == "憑證拒絕"
