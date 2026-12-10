"""現行知識庫只收操作文件，分類與完整流程可直接查閱。"""
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import pytest
from app.sop_documents import documents
from app.rag_rules import complete_workflows


def test_current_knowledge_is_rich_categorized_and_has_no_retired_business_sop():
    chunks = documents()
    assert len(chunks) >= 100
    assert len({c["document_id"] for c in chunks}) >= 30
    assert all(c["document_id"].startswith("operator_") for c in chunks)
    assert {c["category"] for c in chunks} == {"快速開始", "同步與匯入", "篩選與出貨", "寄件單與文件", "報表與LOG", "問答與服務"}
    assert all(c["text"].strip() and len(c["aliases"]) >= 2 for c in chunks)
    keys = {(c["document_id"], c["section"]) for c in chunks}
    assert all(sum((c["document_id"], c["section"]) == key for c in chunks) in [2, 4] for key in keys)


@pytest.mark.parametrize("document_id,restriction", [("operator_document_recovery", "不可實際交寄"),
                                                     ("operator_confirmation_errors", "沒看到結果")])
def test_critical_restrictions_are_required_parts_of_the_same_workflow(document_id, restriction):
    chunks = [c for c in documents() if c["document_id"] == document_id]
    assert len(chunks) == 4 and len({c["section"] for c in chunks}) == 1
    assert any(restriction in c["text"] for c in chunks)
    assert complete_workflows(chunks[:2], chunks[:2], chunks) is None
    assert complete_workflows(chunks[:2], chunks, chunks) == chunks


def test_manual_category_limits_documents_without_model_access():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "main.py"), default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label == "操作問答").click().run()
    with patch("app.api.request", side_effect=AssertionError("Manual must be local")):
        next(b for b in app.button if b.label == "操作手冊").click().run()
        app.selectbox(key="manual_category").set_value("報表與LOG").run()
    assert not app.exception
    assert any("LOG" in option for option in app.selectbox(key="manual_document").options)
    assert all("補抓文件與已取消" not in option for option in app.selectbox(key="manual_document").options)
    with patch("app.api.request", side_effect=AssertionError("Manual must be local")):
        app.selectbox(key="manual_category").set_value("全部主題").run()
    assert not app.exception
    assert any("捲動清單與保留勾選" in option for option in app.selectbox(key="manual_document").options)
