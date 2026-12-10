"""測試不讀取開發機的真實連線設定；每例重置環境，CI 不需金鑰。"""
import pytest


@pytest.fixture(autouse=True)
def isolated_service_settings(monkeypatch):
    defaults = {"RAG_PROVIDER": "openai", "OLLAMA_URL": "http://127.0.0.1:11434", "OPENAI_API_KEY": "",
                "EMBEDDING_MODEL": "text-embedding-3-small", "ANSWER_MODEL": "gpt-4.1-mini",
                "QDRANT_URL": "", "QDRANT_API_KEY": "", "N8N_REPORT_WEBHOOK_URL": "", "N8N_HEADER_TOKEN": "",
                "APP_MODE": "public_demo", "DATABASE_PATH": "",
                "RAG_MIN_SCORE": "0.55", "RAG_ANSWER_MIN_SCORE": "0.75", "RAG_CACHE_ENABLED": "0",
                "RAG_OPERATOR_STRATEGY": "baseline", "RAG_OPERATOR_ANSWER_MIN_SCORE": "0.75", "RAG_TOP_K": "5", "ANSWER_THINKING": "0"}
    for key, value in defaults.items():
        monkeypatch.setenv(key, value)
