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
