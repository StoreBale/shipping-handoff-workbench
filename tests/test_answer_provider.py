"""比較G時必須保持R的Embedding與collection不變，不混淆兩層。"""
from unittest.mock import patch
import pytest
from app.api import answer_provider, answer_signature, collection, embed, model_response


def test_cloud_answer_can_keep_local_embedding_and_same_collection(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "ollama")
    monkeypatch.setenv("EMBEDDING_MODEL", "bge-m3")
    original = collection()
    monkeypatch.setenv("ANSWER_PROVIDER", "openai")
    monkeypatch.setenv("ANSWER_MODEL", "cloud-test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-test-key")
    with patch("app.api.request", return_value={"model": "bge-m3", "embeddings": [[.1, .2]]}) as http:
        assert embed(["問題"]) == [[.1, .2]]
        assert http.call_args.args[1].endswith("/api/embed")
    data = {"status": "completed", "output": [{"content": [{"type": "output_text", "text": "{}"}]}]}
    with patch("app.api.request", return_value=data) as http:
        assert model_response("frozen context", {}, "same rules") == "{}"
        assert http.call_args.args[1] == "https://api.openai.com/v1/responses"
        assert http.call_args.kwargs["json"]["temperature"] == 0
    assert collection() == original and answer_provider() == "openai"


def test_answer_signature_uses_cloud_provider_without_reading_local_tags(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "ollama")
    monkeypatch.setenv("ANSWER_PROVIDER", "openai")
    with patch("app.api.request") as http:
        signature = answer_signature()
    assert signature["provider"] == "openai" and not http.called


def test_default_answer_provider_follows_existing_embedding_provider(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "ollama")
    assert answer_provider() == "ollama"


def test_unknown_answer_provider_is_a_controlled_error(monkeypatch):
    monkeypatch.setenv("ANSWER_PROVIDER", "not-supported")
    with pytest.raises(RuntimeError, match="ANSWER_PROVIDER"):
        answer_provider()


def test_basic_cloud_model_uses_no_reasoning_and_keeps_local_vectors(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "ollama")
    monkeypatch.setenv("EMBEDDING_MODEL", "bge-m3")
    original = collection()
    monkeypatch.setenv("ANSWER_PROVIDER", "openai")
    monkeypatch.delenv("ANSWER_MODEL")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-test-key")
    data = {"status": "completed", "output": [{"content": [{"type": "output_text", "text": "{}"}]}]}
    with patch("app.api.request", return_value=data) as http:
        assert model_response("context", {}, "rules") == "{}"
        body = http.call_args.kwargs["json"]
        assert body["model"] == "gpt-6-luna" and body["reasoning"] == {"effort": "none"}
        assert "temperature" not in body and body["store"] is False
        assert body["max_output_tokens"] == 256
        assert body["text"]["format"]["strict"] is True
        signature = answer_signature()
    assert signature["options"]["reasoning"] == {"effort": "none"}
    assert collection() == original


def test_missing_cloud_key_fails_before_http_without_local_model_fallback(monkeypatch):
    monkeypatch.setenv("RAG_PROVIDER", "ollama")
    monkeypatch.setenv("ANSWER_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with patch("app.api.request") as http, pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        model_response("context", {}, "rules")
    assert not http.called


def test_cloud_failure_preserves_retrieved_originals(monkeypatch):
    from app.config import load_settings
    from app.database import connect
    from app.rag import ask
    from app.sop_documents import documents
    monkeypatch.setenv("ANSWER_PROVIDER", "openai")
    chunks = [dict(c, score=.9, cosine_distance=.1, band="answer_candidate")
              for c in documents() if c["document_id"] == "operator_confirmation_errors"]
    db = connect(":memory:")
    try:
        with patch("app.rag.remote_search", return_value=chunks), patch("app.rag.model_response", side_effect=RuntimeError("HTTP 401")):
            result = ask(db, "確認失敗可以重按嗎", load_settings(), general=True, knowledge_scope="operator", online=True)
        assert result["decision"] == "reference_only" and result["model_status"] == "unavailable"
        assert len(result["hits"]) == 4 and not result["selected_evidence"]
    finally:
        db.close()
