"""聊天驗收：條件補問、換單安全與事實／SOP 分流。"""
from unittest.mock import patch
import pytest
from app.chat import ask_employee
from app.config import load_settings
from app.database import connect, orders, add_note
from tests.shipping_samples import demo_rows
from app.order_import import import_rows
from app.sop_documents import documents


@pytest.fixture
def db():
    conn = connect(':memory:')
    import_rows(conn, demo_rows(), True)
    yield conn
    conn.close()


def turn(db, text, state=None):
    return ask_employee(db, text, load_settings(), state, online=False)


def test_unknown_new_id_never_uses_previous_order(db):
    answer, state = turn(db, 'DEMO-001 交寄了嗎？')
    assert answer['kind'] == 'facts'
    answer, state = turn(db, 'ABC-999 交寄了嗎？', state)
    assert answer['kind'] == 'not_found' and not state['context']


def test_conditions_with_question_mark_keep_original_question(db):
    answer, state = turn(db, '包裹備好了，物流沒來收怎麼辦？')
    assert answer['kind'] == 'clarification'
    answer, state = turn(db, '蝦皮一店新竹物流？', state)
    assert state['question'] == '包裹備好了，物流沒來收怎麼辦？'
    assert answer['result']['context']['logistics'] == '新竹物流'


def test_multiple_packages_clarify_then_read_evidence(db):
    answer, state = turn(db, 'DEMO-002 交寄了嗎？')
    assert answer['choices'] == ['P1', 'P2']
    answer, state = turn(db, 'P2', state)
    assert answer['kind'] == 'facts'
    assert answer['facts']['category'] == '已完成交接'
    assert answer['context']['package_id'] == 'P2'


def test_status_in_natural_language_uses_python_without_model(db):
    with patch('app.chat.ask') as rag:
        answer, _ = turn(db, 'DEMO-001 現在是什麼狀態？')
    assert answer['kind'] == 'facts' and not rag.called


def test_carrier_conflict_and_new_order_clear_previous_identity(db):
    answer, state = turn(db, 'DEMO-001 全家怎麼交寄？')
    assert answer['kind'] == 'conflict'
    answer, state = turn(db, 'DEMO-003 交寄了嗎？', state)
    assert answer['context']['logistics'] == '全家'
    assert answer['context']['order_id'] == 'DEMO-003'


def test_multiple_orders_are_not_silently_selected(db):
    answer, _ = turn(db, 'DEMO-001 和 DEMO-003 交寄了嗎？')
    assert answer['kind'] == 'clarification' and len(answer['choices']) == 2


def test_cancelled_and_completed_orders_do_not_get_shipping_steps(db):
    with patch('app.chat.ask') as rag:
        answer, _ = turn(db, 'DEMO-010 物流沒來收怎麼處理？')
        assert answer['kind'] == 'facts' and '取消' in answer['text']
        answer, _ = turn(db, 'DEMO-009 怎麼交寄？')
        assert answer['kind'] == 'facts' and '完成交接' in answer['text']
    assert not rag.called


def test_new_general_topic_has_no_stale_order_or_carrier(db):
    _, state = turn(db, 'DEMO-001 交寄了嗎？')
    answer, state = turn(db, '交班要留下哪些紀錄？', state)
    assert not state['context']
    assert answer['result']['context']['mode'] == '*'
    assert all(h['mode'] == '*' for h in answer['result']['hits'])


def test_internal_close_is_not_collection_evidence(db):
    row = next(r for r in orders(db) if r['order_id'] == 'DEMO-001')
    add_note(db, row['id'], '已結案', '模擬核對')
    answer, _ = turn(db, 'DEMO-001 結案了嗎？')
    assert '已結案' in answer['text'] and '尚未取得實際交接紀錄' in answer['text']


def test_reimport_refreshes_facts_and_old_reply_is_snapshot(db):
    first, state = turn(db, 'DEMO-002 P1 交寄了嗎？')
    import_rows(db, demo_rows('afternoon'), True)
    second, _ = turn(db, '這單交寄了嗎？', state)
    assert first['facts']['category'] == '待門市交寄'
    assert second['facts']['category'] == '已完成交接'


def test_answer_only_shows_selected_evidence(db):
    chunks = [h for h in documents() if h['document_id'] == 'hsinchu']
    result = {'decision':'answered','selected_evidence':[chunks[1]['id']], 'hits':chunks, 'order_judgement':None}
    with patch('app.chat.ask', return_value=result):
        answer, _ = turn(db, '蝦皮一店新竹物流，沒來收怎麼辦？')
    assert len(answer['result']['display_evidence']) == 1
    assert chunks[0]['text'] not in answer['text']


def test_offline_cannot_present_actionable_model_answer(db):
    answer, _ = turn(db, 'DEMO-001 物流沒來收怎麼處理？')
    assert answer['kind'] in ['reference', 'refused']
    if answer['kind'] == 'reference':
        assert '原文' in answer['text']
    assert not answer['result']['selected_evidence']

@pytest.mark.parametrize('identifier', ['12345','123','abc-123'])
def test_unknown_bare_identifiers_never_keep_previous_order(db, identifier):
    _, state = turn(db, 'DEMO-001 收件了嗎？')
    answer, _ = turn(db, identifier + ' 交寄了嗎？', state)
    assert answer['kind'] == 'not_found'


def test_lowercase_order_and_nonstandard_package_are_not_multiple_orders(db):
    row = dict(demo_rows()[0], order_id='abc-123', package_id='PKG-001')
    import_rows(db, [row], True)
    answer, _ = turn(db, 'abc-123 PKG-001 收件了嗎？')
    assert answer['kind'] == 'facts'
    assert answer['context']['order_id'] == 'abc-123'
    assert answer['context']['package_id'] == 'PKG-001'

@pytest.mark.parametrize('identifier', ['訂單12','單號A','12'])
def test_explicit_short_id_does_not_reuse_previous_order(db,identifier):
    _,state=turn(db,'DEMO-001 收件了嗎？')
    answer,_=turn(db,identifier+'交寄了嗎？',state)
    assert answer['kind']=='not_found'


def test_known_platform_and_711_alias_are_conditions(db):
    answer,_=turn(db,'蝦皮一店711怎麼交寄？')
    assert answer['result']['context']['logistics']=='7-11'
    row=dict(demo_rows()[0],order_id='DEMO-050',platform='SHOP1')
    import_rows(db,[row],True)
    answer,_=turn(db,'DEMO-050 SHOP1收件了嗎？')
    assert answer['kind']=='facts' and answer['context']['order_id']=='DEMO-050'


def test_quantity_is_not_an_order_identifier(db):
    answer,_=turn(db,'蝦皮一店新竹物流，2小時內怎麼處理？')
    assert answer['kind']!='not_found'

@pytest.mark.parametrize('quantity', ['2 小時','20分鐘','14:30','12/09'])
def test_times_and_quantities_are_not_new_orders(db,quantity):
    _,state=turn(db,'DEMO-001 收件了嗎？')
    answer,_=turn(db,'這單 '+quantity+' 收件了嗎？',state)
    assert answer['kind']=='facts' and answer['context']['order_id']=='DEMO-001'


def test_cancelled_with_evidence_reports_conflict_before_normal_cancel_message(db):
    row=dict(demo_rows()[9],order_id='DEMO-090',collected_at=demo_rows()[0]['source_updated_at'])
    import_rows(db,[row],True)
    answer,_=turn(db,'DEMO-090 物流沒來收怎麼處理？')
    assert answer['kind']=='conflict' and '已取消但有交接證據' in answer['text']


def test_case_distinct_source_orders_are_not_silently_merged(db):
    first=dict(demo_rows()[0],order_id='abc-123')
    second=dict(first,order_id='ABC-123',source_status='已取消',prepared_at='')
    import_rows(db,[first,second],True)
    lower,_=turn(db,'abc-123 收件了嗎？')
    upper,_=turn(db,'ABC-123 收件了嗎？')
    assert lower['context']['order_id']=='abc-123' and not lower['facts']['cancelled']
    assert upper['context']['order_id']=='ABC-123' and upper['facts']['cancelled']
    ambiguous,_=turn(db,'aBc-123 收件了嗎？')
    assert ambiguous['kind']=='clarification'
    assert set(ambiguous['choices'])=={'abc-123','ABC-123'}


def test_internal_status_question_uses_notes_without_sop(db):
    row=next(r for r in orders(db) if r['order_id']=='DEMO-001')
    add_note(db,row['id'],'處理中','已聯絡')
    with patch('app.chat.ask') as rag:
        answer,_=turn(db,'DEMO-001 現在處理中嗎？')
    assert answer['kind']=='facts' and '內部處理狀態：「處理中」' in answer['text']
    assert not rag.called
