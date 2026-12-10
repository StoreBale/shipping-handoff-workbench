"""介面可調數字也出現在知識庫時，改程式必須同步SOP。"""
from app.sop_documents import documents
from app.ui_operator import PAGE_SIZE


def test_pagination_sop_matches_actual_page_size_and_package_unit():
    chunks = [c for c in documents() if c["document_id"] == "operator_pagination"]
    assert chunks and all(c["version"] == "1.1" for c in chunks)
    first = min(chunks, key=lambda c: c["step_order"])
    assert f"每頁顯示最多{PAGE_SIZE}個包裹" in first["text"]
    assert f"每頁{PAGE_SIZE}包" in first["staff_text"]
    assert "不是一張訂單" in first["text"] and "逐包勾選" in first["text"]
