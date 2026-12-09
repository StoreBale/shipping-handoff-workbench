"""公開展示限制：長問題不呼叫服務，忙碌與失敗不占住模型名額。"""
from unittest.mock import patch
import pytest
from app.api import model_response, _model_slot
from app.chat import ask_employee
from app.config import load_settings
from app.database import connect
from app.rag import ask


def test_long_question_is_rejected_before_sql_or_services():
    db = connect(":memory:")
    try:
        with patch("app.chat.orders") as sql, patch("app.chat.ask") as rag:
            answer, _ = ask_employee(db, "問" * 501, load_settings(), online=True)
        assert answer["kind"] == "clarification" and "500" in answer["text"]
        assert not sql.called and not rag.called
        with patch("app.rag.remote_search") as retrieval, pytest.raises(ValueError, match="500"):
            ask(db, "問" * 501, load_settings(), online=True, general=True)
        assert not retrieval.called
    finally:
        db.close()


def test_busy_model_does_not_send_another_http_request():
    with _model_slot, patch("app.api._model_response") as remote:
        with pytest.raises(RuntimeError, match="忙碌"):
            model_response("question", {}, "rules")
    assert not remote.called


def test_failed_model_releases_slot_for_the_next_query():
    with patch("app.api._model_response", side_effect=[RuntimeError("service failed"), "ok"]):
        with pytest.raises(RuntimeError, match="service failed"):
            model_response("question", {}, "rules")
        assert model_response("question", {}, "rules") == "ok"
