"""模擬訂單作業驗收：精確選取、整批驗證、不可重送與示範文件。"""
from datetime import datetime, timedelta
from importlib import import_module
import pytest
from app.common import KEY, TZ
from app.database import add_note, connect, history, orders

AT = datetime(2026, 12, 8, 10, tzinfo=TZ)


@pytest.fixture
def demo():
    return import_module('app.demo_operations')


@pytest.fixture
def db():
    connection = connect(':memory:')
    yield connection
    connection.close()


@pytest.fixture(autouse=True)
def no_real_api(monkeypatch):
    def deny(*args, **kwargs):
        raise AssertionError('模擬訂單操作不應呼叫外部 API')
    monkeypatch.setattr('app.api.requests.request', deny)


def key(row):
    return tuple(row[field] for field in KEY)


def ready(demo, db):
    return [row for row in demo.list_demo_orders(db) if row['workflow_state'] == 'READY_TO_SHIP']


def same_shop_batch(demo, db, size=2):
    eligible = ready(demo, db)
    for shop in sorted({row['shop'] for row in eligible}):
        matches = [row for row in eligible if row['shop'] == shop]
        if len(matches) >= size:
            return matches[:size]
    raise AssertionError('範例資料應有同賣場至少兩包可示範批次安排')


def test_one_click_seed_is_complete_and_idempotent(demo, db):
    counts = demo.seed_demo(db, AT)
    rows = demo.list_demo_orders(db)
    assert counts['新增'] == 121
    assert len(rows) == 121 and len({key(row) for row in rows}) == 121
    assert len({(row['platform'], row['shop'], row['order_id']) for row in rows}) == 120
    assert all(len({r['order_id'] for r in rows if (r['platform'], r['shop']) == source}) == 40 for source in demo.SOURCES)
    assert all(row['order_id'].startswith('DEMO-') for row in rows)
    assert all(row['item_summary'] and row['quantity'] > 0 and row['amount'] >= 0 for row in rows)
    assert all(isinstance(row['label_available'], bool) and row['workflow_label'] for row in rows)
    again = demo.seed_demo(db, AT)
    assert again['新增'] == 0 and len(demo.list_demo_orders(db)) == 121


def test_seed_keeps_existing_notes_and_arrangement(demo, db):
    demo.seed_demo(db, AT)
    selected = same_shop_batch(demo, db, 1)[0]
    add_note(db, selected['id'], '處理中', '模擬備註：下午核對')
    job = demo.arrange_demo(db, [key(selected)])
    demo.seed_demo(db, AT)
    actual = next(row for row in demo.list_demo_orders(db) if key(row) == key(selected))
    assert actual['label_available']
    assert history(db, selected['id'])[0]['note'] == '模擬備註：下午核對'
    assert any(record['job_id'] == job['job_id'] for record in demo.activity_log(db))


def test_arrange_only_exact_selected_packages(demo, db):
    demo.seed_demo(db, AT)
    selected = same_shop_batch(demo, db)
    before = {key(row): row['workflow_state'] for row in demo.list_demo_orders(db)}
    job = demo.arrange_demo(db, [key(row) for row in selected])
    assert job['job_id'] and job['count'] == 2 and job['created_at']
    assert {key(row) for row in job['orders']} == {key(row) for row in selected}
    after = {key(row): row for row in demo.list_demo_orders(db)}
    for identity, state in before.items():
        if identity in {key(row) for row in selected}:
            assert after[identity]['workflow_state'] != 'READY_TO_SHIP'
            assert after[identity]['label_available'] and after[identity]['demo_tracking']
        else:
            assert after[identity]['workflow_state'] == state
    for row in orders(db):
        if key(row) in {key(selected_row) for selected_row in selected}:
            assert not row.get('collected_at') and not row.get('dropped_at')


def test_arrangement_retry_does_not_resend_or_create_another_job(demo, db):
    demo.seed_demo(db, AT)
    selected = same_shop_batch(demo, db, 1)[0]
    demo.arrange_demo(db, [key(selected)])
    log_before = demo.activity_log(db)
    label_before = demo.demo_label(db, key(selected))
    with pytest.raises(ValueError):
        demo.arrange_demo(db, [key(selected)])
    assert demo.activity_log(db) == log_before
    assert demo.demo_label(db, key(selected)) == label_before


def test_mixed_already_arranged_and_ready_is_atomic(demo, db):
    demo.seed_demo(db, AT)
    first, second = same_shop_batch(demo, db)
    demo.arrange_demo(db, [key(first)])
    log_before = demo.activity_log(db)
    with pytest.raises(ValueError):
        demo.arrange_demo(db, [key(first), key(second)])
    remaining = next(row for row in demo.list_demo_orders(db) if key(row) == key(second))
    assert remaining['workflow_state'] == 'READY_TO_SHIP' and not remaining['label_available']
    assert demo.activity_log(db) == log_before


def test_cross_shop_batch_is_rejected_without_changes(demo, db):
    demo.seed_demo(db, AT)
    eligible = ready(demo, db)
    first = eligible[0]
    second = next(row for row in eligible if row['shop'] != first['shop'])
    before = demo.list_demo_orders(db)
    log_before = demo.activity_log(db)
    with pytest.raises(ValueError):
        demo.arrange_demo(db, [key(first), key(second)])
    assert demo.list_demo_orders(db) == before
    assert demo.activity_log(db) == log_before


@pytest.mark.parametrize('selection', ['empty', 'duplicate', 'too_many', 'unknown'])
def test_invalid_selections_never_write_partial_work(demo, db, selection):
    demo.seed_demo(db, AT)
    row = same_shop_batch(demo, db, 1)[0]
    identity = key(row)
    choices = {'empty': [], 'duplicate': [identity, identity], 'too_many': [identity] * 51,
               'unknown': [identity, (row['platform'], row['shop'], 'DEMO-NOT-FOUND', 'P1')]}
    before = demo.list_demo_orders(db)
    log_before = demo.activity_log(db)
    with pytest.raises(ValueError):
        demo.arrange_demo(db, choices[selection])
    assert demo.list_demo_orders(db) == before
    assert demo.activity_log(db) == log_before


def test_non_ready_source_orders_cannot_be_arranged(demo, db):
    demo.seed_demo(db, AT)
    rejected = [row for row in demo.list_demo_orders(db) if row['workflow_state'] != 'READY_TO_SHIP']
    assert rejected, '範例資料需包含已取消、未付款或已處理狀態，以便展示差異'
    for row in rejected:
        before = demo.activity_log(db)
        with pytest.raises(ValueError):
            demo.arrange_demo(db, [key(row)])
        assert demo.activity_log(db) == before


def test_label_requires_arrangement_and_download_is_read_only(demo, db):
    demo.seed_demo(db, AT)
    row = same_shop_batch(demo, db, 1)[0]
    with pytest.raises(ValueError):
        demo.demo_label(db, key(row))
    demo.arrange_demo(db, [key(row)])
    log_before = demo.activity_log(db)
    data_before = orders(db)
    document = demo.demo_label(db, key(row))
    assert isinstance(document, bytes)
    text = document.decode('utf-8-sig')
    assert 'DEMO' in text.upper() and 'SAMPLE' in text.upper()
    assert any(marker in text for marker in ['非官方', '非平台官方']) or 'NOT OFFICIAL' in text.upper()
    assert row['order_id'] in text and row['package_id'] in text
    assert demo.demo_label(db, key(row)) == document
    assert demo.activity_log(db) == log_before and orders(db) == data_before


def test_sync_adds_updates_and_preserves_internal_work(demo, db):
    demo.seed_demo(db, AT)
    row = same_shop_batch(demo, db, 1)[0]
    add_note(db, row['id'], '處理中', '同步後仍保留的備註')
    job = demo.arrange_demo(db, [key(row)])
    count_before = len(demo.list_demo_orders(db))
    counts = demo.sync_demo(db, AT + timedelta(hours=2))
    assert counts['新增'] >= 1 and counts['更新'] >= 1
    assert len(demo.list_demo_orders(db)) == count_before + counts['新增']
    assert history(db, row['id'])[0]['note'] == '同步後仍保留的備註'
    assert any(record['job_id'] == job['job_id'] for record in demo.activity_log(db))
    again = demo.sync_demo(db, AT + timedelta(hours=2))
    assert again['新增'] == 0

@pytest.mark.parametrize('seconds', [0, 30])
def test_duplicate_import_cannot_replace_newer_extra_fields(demo, db, seconds):
    demo.seed_demo(db, AT)
    row = same_shop_batch(demo, db, 1)[0]
    current = dict(row, source_updated_at=(AT + timedelta(minutes=1)).isoformat(),
                   source_status='待安排出貨', workflow_state='READY_TO_SHIP',
                   item_summary='新版商品', quantity=2, amount=600)
    stale = dict(current, source_updated_at=(AT + timedelta(seconds=seconds)).isoformat(),
                 source_status='已取消', workflow_state='CANCELLED', item_summary='舊版商品', amount=100)
    if seconds == 0:
        stale['source_updated_at'] = current['source_updated_at']  # 同時間內容衝突也不可覆蓋。
    counts = demo.import_demo_rows(db, [current, stale])
    assert counts['更新'] == 1 and counts['略過'] == 1
    actual = next(item for item in orders(db) if key(item) == key(row))
    assert actual['source_updated_at'] == current['source_updated_at']
    assert actual['workflow_state'] == 'READY_TO_SHIP'
    assert actual['item_summary'] == '新版商品' and actual['amount'] == 600


def test_new_cancellation_disables_existing_demo_label(demo, db):
    from app.common import now
    demo.seed_demo(db, AT)
    row = same_shop_batch(demo, db, 1)[0]
    job = demo.arrange_demo(db, [key(row)])
    cancelled = dict(row, source_status='已取消', workflow_state='CANCELLED', source_updated_at=now().isoformat())
    demo.import_demo_rows(db, [cancelled])
    current = next(item for item in demo.list_demo_orders(db) if key(item) == key(row))
    assert current['workflow_state'] == 'CANCELLED' and not current['label_available']
    with pytest.raises(ValueError):
        demo.demo_label(db, key(row))
    with pytest.raises(ValueError):
        demo.arrange_demo(db, [key(row)])
    assert any(record.get('job_id', record.get('id')) == job['job_id'] for record in demo.activity_log(db))
