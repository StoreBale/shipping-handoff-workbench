"""介面可調數字也出現在知識庫時，改程式必須同步SOP。"""
from app.sop_documents import documents
from app.ui_operator import TABLE_HEIGHT
from app.demo_operations import sample_orders


def test_scrolling_sop_matches_current_ui_and_package_unit():
    chunks = [c for c in documents() if c["document_id"] == "operator_pagination"]
    assert chunks and all(c["version"] == "1.3" for c in chunks)
    first = min(chunks, key=lambda c: c["step_order"])
    assert "向下捲動" in first["text"] and "沒有上一頁或下一頁按鈕" in first["text"]
    assert TABLE_HEIGHT == 360
    assert "不是一張訂單" in first["text"] and "逐包勾選" in first["text"]


def test_sample_size_in_knowledge_matches_actual_demo_data():
    rows = sample_orders()
    order_count = len({(r["platform"], r["shop"], r["order_id"]) for r in rows})
    assert 100 <= order_count <= 150 and 100 <= len(rows) <= 150
    scope = "\n".join(c["text"] for c in documents() if c["document_id"] == "operator_demo_scope")
    assert f"{order_count}張訂單" in scope and f"{len(rows)}個包裹" in scope
