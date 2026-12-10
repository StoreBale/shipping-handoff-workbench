"""RAG 加速不能改變守門：只快取選取、每輪重驗來源與SQLite事實。"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from threading import Barrier
from unittest.mock import patch
import pytest
from app.api import answer_signature
from app.chat import ask_employee
from app.config import load_settings
from app.database import connect
from app.demo_operations import arrange_demo, key_of, list_demo_orders, seed_demo
from app.rag import ask, summarize
from app.rag_cache import SelectionCache, selection_cache, selection_key
from app.rag_rules import EvidenceError, load_policy
from app.rag_runtime import mark_cache, query_runtime, record_model_metrics, record_seconds, snapshot
from app.sop_documents import applicable, documents


@pytest.fixture(autouse=True)
def isolate_selection_cache(monkeypatch, isolated_service_settings):
    monkeypatch.setenv('RAG_CACHE_ENABLED', '1')
    def deny(*args, **kwargs):
        raise AssertionError('效能規則測試不可呼叫真實服務')
    monkeypatch.setattr('app.api.requests.request', deny)
    selection_cache.clear()
    yield
    selection_cache.clear()


def steps(document='operator_selection', score=.8):
    current=applicable(documents(), {'shop':'*','logistics':'*','mode':'*','source_status':'*'})
    return [dict(c,score=score,cosine_distance=1-score,band='answer_candidate' if score>=.75 else 'reference_only')
            for c in current if c['document_id']==document]


def signature():
    return {'provider':'ollama','model':'demo-model','revision':'digest-1',
            'endpoint':'http://127.0.0.1:11434','options':{'num_ctx':2048,'temperature':0}}


def cache_key(hits=None, **changes):
    arguments={'question':'下載寄件單會重送嗎？','hits':hits or steps(),'model':signature(),
               'schema':{'evidence':['E1','E2']},'instructions':'只可選本次證據','policy':load_policy()}
    arguments.update(changes)
    return selection_key(**arguments)


def selection(alias='E1'):
    return json.dumps({'outcome':'supported','evidence':[{'chunk_id':alias}]})


def test_cache_ttl_does_not_extend_on_read():
    clock=[100.0]
    cache=SelectionCache(ttl_seconds=5,capacity=2,clock=lambda:clock[0])
    cache.put('key',{'value':1})
    clock[0]=104.9
    assert cache.get('key')=={'value':1}
    clock[0]=105.0
    assert cache.get('key') is None


def test_cache_has_capacity_and_returns_independent_values():
    cache=SelectionCache(ttl_seconds=100,capacity=2,clock=lambda:0)
    original={'evidence':[{'chunk_id':'E1'}]}
    cache.put('one',original)
    original['evidence'][0]['chunk_id']='changed-outside'
    assert cache.get('one')['evidence'][0]['chunk_id']=='E1'
    returned=cache.get('one');returned['evidence'].clear()
    assert cache.get('one')['evidence']
    cache.put('two',{'value':2})
    cache.get('one')
    cache.put('three',{'value':3})
    assert cache.get('two') is None and cache.get('one') and cache.get('three')
    cache.clear()
    assert cache.get('one') is None


def test_cache_key_keeps_evidence_order_and_excludes_only_retrieval_numbers():
    hits=steps()
    assert len(hits)>=2
    changed=deepcopy(hits)
    for hit in changed:
        hit.update(score=.750001,cosine_distance=.249999,band='reference_only',keyword_overlap=99,keyword_coverage=.9)
    assert cache_key(hits)==cache_key(changed)
    assert cache_key(hits)!=cache_key(list(reversed(hits)))
    reordered=[dict(reversed(list(hit.items()))) for hit in hits]
    assert cache_key(hits)==cache_key(reordered)


@pytest.mark.parametrize('field,value', [('text','新增禁止自行重送'),('staff_text','不同員工版'),
    ('version','2.0'),('section','不同流程'),('effective_from','2026-12-09T00:00:00+08:00'),
    ('effective_to','2026-12-11T00:00:00+08:00'),('status','draft'),('shop','限定賣場'),
    ('logistics','不同物流'),('source','sops/new-source.md')])
def test_same_id_with_changed_source_does_not_reuse_selection(field,value):
    original=steps();changed=deepcopy(original);changed[0][field]=value
    assert cache_key(original)!=cache_key(changed)


@pytest.mark.parametrize('field,value', [('provider','openai'),('model','other-model'),
    ('revision','digest-2'),('endpoint','http://other-host'),('options',{'num_ctx':4096})])
def test_model_identity_changes_invalidate_key(field,value):
    changed=signature();changed[field]=value
    assert cache_key()!=cache_key(model=changed)


def test_question_instructions_schema_and_policy_are_part_of_key():
    baseline=cache_key()
    assert baseline!=cache_key(question='這是另一個問題')
    assert baseline!=cache_key(instructions='禁止輸出作業建議')
    assert baseline!=cache_key(schema={'evidence':['E2','E1']})
    policy=load_policy();policy['answer_min_score']=.9
    assert baseline!=cache_key(policy=policy)


def test_valid_selection_cache_is_marked_and_verified_again():
    from app.rag_rules import verify_selection
    hits=steps()
    with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.model_response',return_value=selection()) as model, patch('app.rag.verify_selection',wraps=verify_selection) as verify:
        with query_runtime():
            first=summarize('如何安排',hits)
            assert snapshot()['cache_hit'] is False
        with query_runtime():
            second=summarize('如何安排',hits)
            assert snapshot()['cache_hit'] is True
    assert first==second and model.call_count==1 and verify.call_count==2


@pytest.mark.parametrize('bad',[RuntimeError('服務逾時'),'not-json',selection('E999')])
def test_model_failures_are_not_cached(bad):
    effects=[bad,selection()]
    with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.model_response',side_effect=effects) as model:
        with pytest.raises((RuntimeError,EvidenceError)):
            summarize('重送失敗測試',steps())
        outcome,selected=summarize('重送失敗測試',steps())
    assert outcome=='supported' and selected and model.call_count==2


def test_corrupted_cached_reference_cannot_bypass_verification():
    with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.model_response',return_value=selection()) as model:
        summarize('檢查引用',steps())
        key=next(iter(selection_cache.entries))
        selection_cache.put(key,{'outcome':'supported','evidence':[{'chunk_id':'E999'}]})
        with pytest.raises(EvidenceError):
            summarize('檢查引用',steps())
    assert model.call_count==1


def test_fresh_low_scores_cannot_use_an_old_supported_result():
    db=connect(':memory:')
    try:
        high=steps();low=steps(score=.65)
        with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.remote_search',side_effect=[high,low]) as retrieval, patch('app.rag.model_response',return_value=selection()) as model:
            first=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
            second=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
        assert first['decision']=='answered'
        assert second['decision']=='reference_only' and second['model_status']=='not_called'
        assert retrieval.call_count==2 and model.call_count==1
    finally:
        db.close()


def test_candidate_gains_missing_required_step_even_when_model_cache_exists():
    db=connect(':memory:')
    try:
        hits=steps()
        added=dict(hits[-1],id='new-required-step',text='新增當班必要確認',step_order=999)
        with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.documents',side_effect=[hits,hits+[added]]), patch('app.rag.remote_search',return_value=hits), patch('app.rag.model_response',return_value=selection()) as model:
            first=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
            second=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
        assert first['decision']=='answered'
        assert second['decision']=='reference_only' and not second['selected_evidence']
        assert model.call_count==1
    finally:
        db.close()


def test_model_keeps_low_score_steps_of_strong_workflow_but_excludes_weak_other_workflow():
    db=connect(':memory:')
    try:
        strong=steps();strong[1].update(score=.6,cosine_distance=.4,band='reference_only')
        weak=steps('operator_documents',score=.61)
        with patch('app.rag.remote_search',return_value=strong+weak), patch('app.rag.summarize',return_value=('supported',strong[:1])) as model:
            result=ask(db,'勾選後如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
        assert model.call_args.args[1]==strong
        assert result['decision']=='answered'
        assert result['selected_evidence']==[row['id'] for row in strong]
    finally:
        db.close()


def test_sqlite_facts_are_not_cached_between_same_question():
    db=connect(':memory:')
    try:
        seed_demo(db)
        question='DEMO-001 現在是什麼狀態？'
        with patch('app.rag.model_response') as model:
            first,_=ask_employee(db,question,load_settings(),online=True)
            row=next(row for row in list_demo_orders(db) if row['order_id']=='DEMO-001')
            arrange_demo(db,[key_of(row)])
            second,_=ask_employee(db,question,load_settings(),online=True)
        assert 'READY_TO_SHIP' in first['text'] and 'PROCESSED' in second['text']
        assert not model.called
    finally:
        db.close()


def test_runtime_context_isolated_and_resets_after_error():
    barrier=Barrier(2)
    def worker(stage,hit):
        with query_runtime():
            record_seconds(stage,.1);mark_cache(hit)
            barrier.wait(timeout=5)
            return snapshot()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(worker,'embedding',True)
        b=pool.submit(worker,'model',False)
        first,second=a.result(),b.result()
    assert first['cache_hit'] is True and second['cache_hit'] is False
    assert 'model' not in first['seconds'] and 'embedding' not in second['seconds']
    with pytest.raises(ValueError):
        with query_runtime():
            mark_cache(True)
            raise ValueError('測試例外')
    assert snapshot()=={}
    with query_runtime():
        assert snapshot()['cache_hit'] is False
        assert snapshot()['model_metrics']=={}


def test_runtime_only_keeps_numeric_model_metrics():
    with query_runtime():
        record_model_metrics({'total_duration':1000,'eval_count':20,'question':'不可留存',
                              'order_id':'DEMO-001','api_key':'不可留存','load_duration':-1})
        result=snapshot()
    assert result['model_metrics']=={'total_duration':1000,'eval_count':20}
    assert '不可留存' not in str(result) and 'DEMO-001' not in str(result)


@pytest.mark.parametrize('tags',[None,{}, {'models':None}, {'models':[None]}, {'models':[{'name':'model:latest'}]}])
def test_invalid_answer_model_revision_is_controlled_error(monkeypatch,tags):
    monkeypatch.setenv('RAG_PROVIDER','ollama');monkeypatch.setenv('ANSWER_MODEL','model')
    with patch('app.api.request',return_value=tags),pytest.raises(RuntimeError):
        answer_signature()


def test_answer_signature_uses_actual_model_digest(monkeypatch):
    monkeypatch.setenv('RAG_PROVIDER','ollama');monkeypatch.setenv('ANSWER_MODEL','model')
    with patch('app.api.request',side_effect=[{'models':[{'name':'model:latest','digest':'weights-1'}]}, {'models':[{'name':'model:latest','digest':'weights-2'}]}]) as tags:
        first=answer_signature()
        second=answer_signature()
    assert first['model']==second['model']=='model'
    assert first['revision']=='weights-1' and second['revision']=='weights-2'
    assert cache_key(model=first)!=cache_key(model=second)
    assert tags.call_count==2


def test_new_document_conflict_prevents_reusing_supported_cache():
    db=connect(':memory:')
    try:
        hits=[dict(row,decision_rules={'cache_test_policy':'never_resend'}) for row in steps()]
        conflicting=dict(hits[0],id='new-unretrieved-conflict',document_id='operator_new_policy',
                         decision_rules={'cache_test_policy':'always_resend'})
        with patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.documents',side_effect=[hits,hits+[conflicting]]), patch('app.rag.remote_search',return_value=hits) as retrieval, patch('app.rag.model_response',return_value=selection()) as model:
            first=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
            second=ask(db,'如何安排',load_settings(),general=True,knowledge_scope='operator',online=True)
        assert first['decision']=='answered'
        assert second['decision']=='conflict' and second['conflicts']
        assert model.call_count==1 and retrieval.call_count==1
    finally:
        db.close()


def test_quick_lookup_keeps_evidence_without_claiming_model_answer():
    db=connect(':memory:')
    try:
        with patch('app.rag.remote_search',return_value=steps('operator_confirmation_errors')), patch('app.rag.summarize') as model:
            result=ask(db,'確認失敗可以重按嗎',load_settings(),general=True,knowledge_scope='operator',online=True,generate=False)
        assert result['decision']=='reference_only' and result['model_status']=='deferred'
        assert not model.called and not result['selected_evidence']
        assert len(result['display_evidence'])==4
        assert [h["step_order"] for h in result["display_evidence"]]==sorted(h["step_order"] for h in result["display_evidence"])
        partial=steps('operator_confirmation_errors')[:1]
        with patch('app.rag.remote_search',return_value=partial), patch('app.rag.summarize') as model:
            result=ask(db,'確認失敗',load_settings(),general=True,online=True,generate=False)
        assert result['decision']=='reference_only' and result['display_evidence']==partial
        assert not model.called

    finally:
        db.close()


def test_quick_lookup_cannot_bypass_no_evidence_or_document_conflict():
    db=connect(':memory:')
    try:
        with patch('app.rag.remote_search',return_value=[]), patch('app.rag.summarize') as model:
            result=ask(db,'不存在的政策',load_settings(),general=True,online=True,generate=False)
        assert result['decision']=='refused' and not model.called
        hits=steps('operator_confirmation_errors')
        conflicting=[dict(hits[0],decision_rules={'retry':'yes'}),dict(hits[1],document_id='other',decision_rules={'retry':'no'})]
        with patch('app.rag.documents',return_value=conflicting), patch('app.rag.remote_search') as retrieval:
            result=ask(db,'確認失敗',load_settings(),general=True,online=True,generate=False)
        assert result['decision']=='conflict' and not retrieval.called
    finally:
        db.close()


def test_ai_review_replaces_reference_without_duplicate_user_message(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('RAG_PROVIDER','ollama')
    monkeypatch.setenv('QDRANT_URL','http://unused-vector-service')
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='操作問答').click().run()
    with patch('app.rag.remote_search',return_value=steps('operator_confirmation_errors')), patch('app.rag.answer_signature',return_value=signature()), patch('app.rag.model_response',return_value=selection()) as model:
        app.chat_input[0].set_value('確認失敗可以重按嗎').run()
        assert not app.exception and not model.called
        assert app.session_state['chat_messages'][-1]['kind']=='reference'
        next(b for b in app.button if b.label=='AI 核對').click().run()
        assert not app.exception and model.call_count==1
        assert len(app.session_state['chat_messages'])==2
        assert app.session_state['chat_messages'][-1]['kind']=='answer'
        assert '不能推論出貨失敗' in app.session_state['chat_messages'][-1]['text']


def test_sql_fact_reply_without_rag_result_can_rerender_and_reopen():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.button if b.label=='載入訂單').click().run()
    next(b for b in app.sidebar.button if b.label=='操作問答').click().run()
    app.chat_input[0].set_value('DEMO-001 現在是什麼狀態？').run()
    assert not app.exception
    assert app.session_state['chat_messages'][-1]['kind']=='facts'
    assert app.session_state['chat_messages'][-1]['result'] is None
    next(b for b in app.sidebar.button if b.label=='作業中心').click().run()
    next(b for b in app.sidebar.button if b.label=='操作問答').click().run()
    assert not app.exception and len(app.session_state['chat_messages'])==2
