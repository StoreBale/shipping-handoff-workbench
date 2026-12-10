"""新版日常操作問答：不把教學當實際安排，不把已安排當交寄。"""
from unittest.mock import patch
import pytest
from app.chat import ask_employee
from app.config import load_settings
from app.database import connect, orders
from app.demo_operations import arrange_demo, key_of, list_demo_orders, seed_demo
from app.sop_documents import applicable, documents


@pytest.fixture
def db():
    connection = connect(":memory:")
    seed_demo(connection)
    yield connection
    connection.close()


def chat(db, question, previous=None):
    return ask_employee(db, question, load_settings(), previous, online=False)


@pytest.mark.parametrize("question,document", [
    ("勾選後怎麼安排出貨？", "operator_selection"),
    ("下載寄件單會重送嗎？", "operator_documents"),
    ("同步失敗可以重送嗎？", "operator_retry"),
    ("怎麼新增範例資料和模擬同步？", "operator_sync"),
    ("如何新增範例資料？", "operator_sync"),
    ("n8n作業日報怎麼匯出？", "operator_report"),
])
def test_general_operation_does_not_require_shop_or_carrier(db, question, document):
    answer, _ = chat(db, question)
    assert answer["kind"] == "reference"
    assert answer["result"]["context"]["mode"] == "*"
    assert any(hit["document_id"] == document for hit in answer["result"]["hits"])
    assert not answer["result"]["selected_evidence"]


def test_shop_named_operation_does_not_force_logistics_question(db):
    answer, _ = chat(db, "蝦皮一店勾選後怎麼安排出貨？")
    assert answer["kind"] == "reference"
    assert answer["result"]["context"]["logistics"] == "*"


def test_batch_limit_without_unit_is_not_an_order_number(db):
    answer, _ = chat(db, "一次最多勾選50可以嗎？")
    assert answer["kind"] in ["reference", "refused"]
    assert answer["result"]["context"]["mode"] == "*"


def test_effective_arrangement_state_is_read_from_sqlite_every_turn(db):
    answer, state = chat(db, "DEMO-001 現在是什麼狀態？")
    assert answer["kind"] == "facts" and "READY_TO_SHIP" in answer["text"]
    selected = next(r for r in list_demo_orders(db) if r["order_id"] == "DEMO-001")
    arrange_demo(db, [key_of(selected)])
    answer, _ = chat(db, "這單現在是什麼狀態？", state)
    assert answer["kind"] == "facts" and "PROCESSED" in answer["text"]
    assert "不能據此認定物流已收件" in answer["text"]
    assert "尚未取得實際交接紀錄" in answer["text"]
    assert "待備貨" not in answer["text"]


def test_label_availability_and_demo_format_are_facts_not_model_guesses(db):
    with patch("app.chat.ask") as rag:
        ready, _ = chat(db, "DEMO-001 可以下載寄件單嗎？")
        arranged, _ = chat(db, "DEMO-006 可以下載寄件單嗎？")
    assert ready["kind"] == "facts" and "目前不可下載" in ready["text"]
    assert arranged["kind"] == "facts" and "HTML" in arranged["text"] and "非官方" in arranged["text"]
    assert not rag.called


def test_arrangement_eligibility_is_read_only_and_uses_effective_state(db):
    ready, _ = chat(db, "DEMO-001 可以安排出貨嗎？")
    processed, _ = chat(db, "DEMO-006 可以安排出貨嗎？")
    assert "可勾選進入模擬安排" in ready["text"]
    assert "不能再次安排出貨" in processed["text"]
    short, _ = chat(db, "DEMO-001 現在可以安排嗎？")
    assert short["kind"] == "facts" and "可勾選進入模擬安排" in short["text"]


def test_cancelled_order_is_not_given_arrangement_instructions(db):
    with patch("app.chat.ask") as rag:
        answer, _ = chat(db, "DEMO-010 怎麼下載寄件單？")
    assert answer["kind"] == "facts" and "取消" in answer["text"]
    assert not rag.called


def test_chat_never_arranges_or_adds_jobs(db):
    before = list(db.execute("SELECT * FROM demo_jobs"))
    states = [(r["id"], r["workflow_state"]) for r in list_demo_orders(db)]
    chat(db, "請幫我安排出貨")
    assert list(db.execute("SELECT * FROM demo_jobs")) == before
    assert [(r["id"], r["workflow_state"]) for r in list_demo_orders(db)] == states


def test_operator_sops_are_current_general_and_complete():
    chunks = applicable(documents(), {"shop":"*", "logistics":"*", "mode":"*", "source_status":"*"})
    operator = [c for c in chunks if c["document_id"].startswith("operator_")]
    assert 30 <= len(operator) <= 44
    assert 12 <= len({c["document_id"] for c in operator}) <= 17
    assert all(c.get("text") and "staff_text" not in c and isinstance(c.get("aliases"), list) and len(c["aliases"]) >= 2 for c in operator)
    assert all(c["shop"] == c["logistics"] == c["mode"] == "*" for c in operator)
    chapters = {(c["document_id"], c["version"], c["section"]) for c in operator}
    assert all(1 <= sum((c["document_id"], c["version"], c["section"]) == key for c in operator) <= 2 for key in chapters)


def test_operation_question_clears_prior_order_when_no_reference_is_used(db):
    _, state = chat(db, "DEMO-001 現在是什麼狀態？")
    answer, state = chat(db, "下載寄件單會重新出貨嗎？", state)
    assert not state["context"]
    assert answer["result"]["context"]["mode"] == "*"


@pytest.mark.parametrize("question", [
    "連線中斷怎麼辦？", "出貨失敗要不要重送？", "能選不同賣場一起出貨嗎？",
    "找不到最新訂單怎麼辦？", "為何能下載非官方寄件單？",
    "DEMO-006 下載寄件單會再次安排出貨嗎？", "DEMO-006下載寄件單是不是會重複送出？",
])
def test_actual_operation_questions_use_sop_instead_of_missing_condition_prompts(db, question):
    answer, _ = chat(db, question)
    assert answer["kind"] in ["reference", "refused"]
    assert answer["result"]["context"]["mode"] == "*"


def test_only_operation_queries_request_operator_namespace(db):
    response = {"decision":"reference_only", "retrieval_backend":"local", "model_status":"not_called", "hits":[], "selected_evidence":[]}
    with patch("app.chat.ask", return_value=response) as rag:
        chat(db, "下載寄件單會重送嗎？")
        assert rag.call_args.kwargs["knowledge_scope"] == "operator"
        assert rag.call_args.kwargs["general"] is True
        chat(db, "蝦皮一店新竹物流沒來收怎麼處理？")
        assert "knowledge_scope" not in rag.call_args.kwargs


def test_unrelated_question_without_conditions_refuses_instead_of_asking_logistics(db):
    answer, _ = chat(db, "火星量子退款政策是什麼？")
    assert answer["kind"] == "refused"
    assert answer["result"]["context"]["mode"] == "*"
    assert not answer["choices"]
    _, previous = chat(db, "DEMO-001 現在是什麼狀態？")
    answer, state = chat(db, "火星量子退款政策是什麼？", previous)
    assert answer["kind"] == "refused" and not state["context"]


@pytest.mark.parametrize("question", ["包裹已備好，物流沒來收怎麼辦？", "操作台看到包裹已備好，物流沒來收怎麼辦？"])
def test_explicit_logistics_problem_still_requests_missing_conditions(db, question):
    answer, _ = chat(db, question)
    assert answer["kind"] == "clarification"
    assert answer["choices"]
    assert answer["result"] is None
