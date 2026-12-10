"""沒有模型或向量服務時，操作手冊仍可讀且不能改訂單。"""
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from app.chat import evidence_answer
from app.database import connect


def test_full_original_answer_does_not_lose_a_condition_in_staff_summary():
    chunk = {"text": "1. 先核對包裹；已取消不可下載，下載不會再次安排。", "staff_text": "先核對包裹。"}
    assert "已取消不可下載" in evidence_answer([chunk])
    assert "下載不會再次安排" in evidence_answer([chunk])


def test_full_original_preserves_csv_field_names_and_status_values():
    answer = evidence_answer([{"text": "1. CSV欄位workflow_state填READY_TO_SHIP，quantity須為正整數。"}])
    assert "workflow_state" in answer and "READY_TO_SHIP" in answer and "quantity" in answer


def test_manual_opens_without_model_or_vector_http_and_is_read_only():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "main.py"), default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label == "操作問答").click().run()
    with patch("app.api.request", side_effect=AssertionError("Manual must not call a service")):
        next(b for b in app.button if b.label == "操作手冊").click().run()
    assert not app.exception
    assert any("未使用AI" in c.value for c in app.caption)
    assert any("新增範例資料" in m.value for m in app.markdown)
    db = connect(app.session_state["database"])
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM demo_jobs").fetchone()[0] == 0
    db.close()
