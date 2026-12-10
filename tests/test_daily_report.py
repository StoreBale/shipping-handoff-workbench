"""作業日報契約：訂單/包裹分開、精確回傳、零筆與服務故障。"""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
from unittest.mock import patch
import pytest
import requests
from app.common import now
from app.database import connect
from app.demo_operations import arrange_demo, key_of, list_demo_orders, seed_demo
from app.daily_report import local_report, report_payload, send_report


@pytest.fixture
def db():
    connection = connect(':memory:')
    seed_demo(connection)
    yield connection
    connection.close()


@pytest.fixture(autouse=True)
def isolated_report_service(monkeypatch):
    monkeypatch.setenv('N8N_REPORT_WEBHOOK_URL', 'http://127.0.0.1:5678/webhook/test-demo-report')
    monkeypatch.setenv('N8N_HEADER_TOKEN', 'demo-test-header-token')
    def deny(*args, **kwargs):
        raise AssertionError('日報契約測試不可呼叫實際服務')
    monkeypatch.setattr('app.api.requests.request', deny)


def test_daily_snapshot_counts_orders_and_packages_separately(db):
    payload = report_payload(db)
    report = local_report(payload)
    assert report['order_count'] == 120 and report['package_count'] == 121
    assert len(report['groups']) == 3
    assert sum(group['package_count'] for group in report['groups']) == 121
    assert sum(group['order_count'] for group in report['groups']) == 120
    assert report['activity'] == {'sync_runs': 0, 'arranged_packages': 0}
    assert sum(group['states']['PROCESSED'] for group in report['groups']) > 0
    assert payload['report_date'] == now().date().isoformat()


def test_report_operation_count_is_not_existing_platform_state(db):
    row = next(row for row in list_demo_orders(db) if row['workflow_state'] == 'READY_TO_SHIP')
    arrange_demo(db, [key_of(row)])
    report = local_report(report_payload(db))
    assert report['activity']['arranged_packages'] == 1
    assert sum(group['states']['PROCESSED'] for group in report['groups']) > 1


def test_zero_report_is_valid():
    connection = connect(':memory:')
    try:
        payload = report_payload(connection)
        result = local_report(payload)
        assert result['order_count'] == result['package_count'] == 0
        assert result['orders'] == result['groups'] == []
        with patch('app.daily_report.request', return_value=result):
            assert send_report(payload)['package_count'] == 0
    finally:
        connection.close()


def test_report_http_uses_header_auth_and_only_mock_payload(db):
    payload = report_payload(db)
    response = local_report(payload)
    with patch('app.api.requests.request') as http:
        http.return_value.json.return_value = response
        result = send_report(payload)
    assert result['package_count'] == 121
    assert http.call_args.args == ('POST', 'http://127.0.0.1:5678/webhook/test-demo-report')
    assert http.call_args.kwargs['headers']['X-Workbench-Key'] == 'demo-test-header-token'
    assert http.call_args.kwargs['json']['simulated'] is True


def test_report_timeout_is_clear_runtime_error(db):
    with patch('app.api.requests.request', side_effect=requests.Timeout):
        with pytest.raises(RuntimeError, match='逾時'):
            send_report(report_payload(db))


@pytest.mark.parametrize('change', ['other_order', 'state', 'count', 'group', 'activity', 'date'])
def test_same_count_wrong_facts_are_not_accepted(db, change):
    payload = report_payload(db)
    result = deepcopy(local_report(payload))
    if change == 'other_order':
        result['orders'][0]['order_id'] = 'DEMO-UNKNOWN'
    elif change == 'state':
        result['orders'][0]['workflow_state'] = 'CANCELLED'
    elif change == 'count':
        result['package_count'] += 1
    elif change == 'group':
        result['groups'][0]['label_count'] += 1
    elif change == 'activity':
        result['activity']['arranged_packages'] += 1
    else:
        result['report_date'] = '2000-01-01'
    with patch('app.daily_report.request', return_value=result):
        with pytest.raises(RuntimeError):
            send_report(payload)


@pytest.mark.parametrize('change', ['null', 'groups_null', 'groups_string', 'group_null', 'orders_null', 'order_missing_key'])
def test_malformed_service_response_is_runtime_error_not_crash(db, change):
    payload = report_payload(db)
    result = deepcopy(local_report(payload))
    if change == 'null':
        result = None
    elif change == 'groups_null':
        result['groups'] = None
    elif change == 'groups_string':
        result['groups'] = 'invalid'
    elif change == 'group_null':
        result['groups'] = [None]
    elif change == 'orders_null':
        result['orders'] = None
    else:
        del result['orders'][0]['package_id']
    with patch('app.daily_report.request', return_value=result):
        with pytest.raises(RuntimeError):
            send_report(payload)


def run_daily_code(payload):
    if not shutil.which('node'):
        pytest.skip('Node 未安裝，需在有 Node 的環境驗證實際 n8n Code')
    workflow = json.loads(Path('n8n/daily-report-workflow.json').read_text(encoding='utf-8'))
    code = next(node for node in workflow['nodes'] if node['type'] == 'n8n-nodes-base.code')['parameters']['jsCode']
    assert code == Path('n8n/daily_report.js').read_text(encoding='utf-8')
    script = 'const $json = {body:' + json.dumps(payload, ensure_ascii=False) + '}; const run=()=>{' + code + '};process.stdout.write(JSON.stringify(run()[0].json));'
    completed = subprocess.run(['node', '-e', script], capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(completed.stdout)


def test_actual_n8n_code_matches_python_report(db):
    payload = report_payload(db)
    actual = run_daily_code(payload)
    expected = local_report(payload)
    assert actual['status'] == 200
    assert actual['order_count'] == 120 and actual['package_count'] == 121
    assert sorted(actual['groups'], key=lambda group: group['shop']) == expected['groups']
    assert actual['activity'] == expected['activity']
    assert actual['orders'] == payload['orders']
    assert actual['generated_at']


def test_actual_n8n_code_zero_and_invalid_inputs(db):
    payload = report_payload(db)
    empty = dict(payload, orders=[], activity={'sync_runs': 0, 'arranged_packages': 0})
    zero = run_daily_code(empty)
    assert zero['status'] == 200 and zero['package_count'] == 0 and zero['groups'] == []
    for bad in [dict(payload, simulated=False), dict(payload, orders=payload['orders'] + [payload['orders'][0]]),
                dict(payload, activity={'sync_runs': -1, 'arranged_packages': 0}), {'orders': []}]:
        assert run_daily_code(bad)['status'] == 400


def test_daily_log_preserves_verified_counts_and_does_not_mutate_snapshot(db):
    from app.daily_report import report_log
    report=local_report(report_payload(db))
    before=deepcopy(report)
    log=report_log(report,'n8n 工作流')
    assert 'n8n 工作流' in log and '訂單數 120' in log and '包裹數 121' in log
    assert all('['+shop+']' in log for shop in ['蝦皮一店','蝦皮二店','Momo'])
    assert '今日同步 0 次' in log and '今日安排 0 包' in log
    assert report==before and '不代表物流已收件' in log
