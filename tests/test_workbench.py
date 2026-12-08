from datetime import datetime, timedelta
from unittest.mock import patch
import json
from pathlib import Path
import pytest
import requests
from app.common import TZ
from app.database import add_note, connect, history, orders
from app.order_import import import_rows
from app.shipping_rules import judge
from app.config import load_settings
from app.orders import worklist
from app.demo import demo_rows
from app.sop_documents import applicable, documents
from app.rag import ask, context, remote_search
from app.handoff import handoff_payload, local_handoff, send_handoff

AT = datetime(2026, 12, 8, 17, tzinfo=TZ)


@pytest.fixture
def db(tmp_path):
    conn = connect(tmp_path / "test.db")
    yield conn
    conn.close()


def test_preview_duplicate_old_and_notes(db):
    rows = demo_rows(at=AT)
    preview, _ = import_rows(db, rows)
    assert preview["新增"] == 13 and not orders(db)
    assert import_rows(db, rows, True)[0]["新增"] == 13
    add_note(db, orders(db)[1]["id"], "處理中", "聯絡物流")
    assert import_rows(db, rows, True)[0]["略過"] == 13
    counts, _ = import_rows(db, demo_rows("afternoon", AT), True)
    assert counts == {"新增": 1, "更新": 1, "略過": 3, "錯誤": 0}
    updated = [r for r in orders(db) if r["order_id"] == "DEMO-002" and r["package_id"] == "P1"][0]
    assert updated["source_status"] == "已交寄"
    assert history(db, updated["id"])[0]["note"] == "聯絡物流"
    assert len([r for r in orders(db) if r["order_id"] == "DEMO-002"]) == 2


def test_in_file_duplicate(db):
    row = demo_rows(at=AT)[0]
    assert import_rows(db, [row, row])[0] == {"新增": 1, "更新": 0, "略過": 1, "錯誤": 0}
    assert orders(db) == []


def test_missing_fields_and_bad_time(db):
    row = demo_rows(at=AT)[0]
    counts, details = import_rows(db, [dict(row, package_id=""), dict(row, deadline="bad")], True)
    assert counts["錯誤"] == 2 and "待確認" in details[0]["原因"]
    import_rows(db, [dict(row, logistics="", source_updated_at="")], True)
    assert judge(orders(db)[0], load_settings(), AT)["category"] == "交接資料不足"


def test_rule_evidence_pickup_store_and_cancel():
    settings = load_settings()
    row = demo_rows(at=AT)[0]
    assert judge(row, settings, AT)["category"] == "待確認物流收件"
    today = dict(row, pickup_date="2026-12-08")
    assert judge(today, settings, AT.replace(hour=15))["category"] == "等待收件"
    assert judge(dict(today, pickup_date=""), settings, AT)["category"] == "時段待確認"
    store = dict(row, logistics="7-11", deadline=(AT+timedelta(hours=1)).isoformat())
    result = judge(store, settings, AT)
    assert result["category"] == "待門市交寄" and result["urgency"] == "即將逾期"
    assert judge(dict(store, deadline=""), settings, AT)["urgency"] == "期限待確認"
    assert judge(dict(store, source_status="已交寄"), settings, AT)["category"] == "交接資料不足"
    assert judge(dict(store, dropped_at=AT.isoformat()), settings, AT)["category"] == "已完成交接"
    assert judge(dict(store, arranged_at=AT.isoformat(), label_printed_at=AT.isoformat()), settings, AT)["pending"]
    assert not judge(dict(store, source_status="已取消"), settings, AT)["pending"]
    assert judge(dict(store, collected_at=AT.isoformat()), settings, AT)["category"] == "交接資料不足"


def test_future_and_ordering_evidence():
    row = demo_rows(at=AT)[1]
    assert "在未來" in judge(dict(row, dropped_at=(AT+timedelta(hours=1)).isoformat()), load_settings(), AT)["reason"]
    assert "早於備貨" in judge(dict(row, dropped_at="2026-12-08T07:00:00+08:00"), load_settings(), AT)["reason"]


def test_shop_logistics_override():
    row = demo_rows(at=AT)[1]
    settings = load_settings()
    settings["overrides"] = [{"shop": row["shop"], "logistics": row["logistics"], "urgent_hours": 0}]
    assert judge(row, settings, AT)["urgency"] == "一般"
    settings["overrides"][0]["deadline_time"] = "16:00"
    result = judge(row, settings, AT)
    assert result["urgency"] == "已逾期" and result["deadline"] == row["deadline"]
    assert "16:00" in result["effective_deadline"]
    assert judge(dict(row, deadline=""), settings, AT)["urgency"] == "期限待確認"


def test_rag_logistics_versions_and_special_sop(db):
    import_rows(db, demo_rows(at=AT), True)
    settings = load_settings()
    pickup = ask(db, "包裹備好但物流沒來收", settings, order_id="DEMO-001")
    store = ask(db, "包裹備好但物流沒來收", settings, shop="晴日館", logistics="7-11")
    assert pickup["hits"][0]["document_id"] == "hsinchu"
    assert any(h["document_id"] == "store" for h in store["hits"])
    assert not any(h["document_id"] == "pickup" for h in store["hits"])
    assert all(h["version"] == "2.0" for h in pickup["hits"] if h["document_id"] == "pickup")
    assert ask(db, "火星量子退款", settings, order_id="DEMO-001")["answer"] == "找不到適用的 SOP"
    with pytest.raises(ValueError, match="多筆"):
        context(db, "DEMO-002")
    with pytest.raises(ValueError, match="找不到"):
        context(db, "DEMO-999")
    with pytest.raises(ValueError, match="同時選擇"):
        context(db, "")


def test_version_conflict():
    chunks = documents()
    one = next(c for c in chunks if c["document_id"] == "pickup" and c["version"] == "2.0")
    with pytest.raises(ValueError, match="衝突"):
        applicable([one, dict(one, version="3.0")], {"shop": "晴日館", "logistics": "新竹物流", "mode": "pickup", "source_status": "已備貨"}, AT)
    assert len({c["id"] for c in chunks}) == len(chunks)
    assert documents() == chunks


def test_rag_offline_fallback(db):
    import_rows(db, demo_rows(at=AT), True)
    with patch("app.rag.remote_search", side_effect=RuntimeError("測試服務中斷")):
        result = ask(db, "物流沒來收", load_settings(), order_id="DEMO-001", online=True)
    assert "已改本機" in result["status"] and result["hits"]


def test_qdrant_filters_and_stale_text():
    candidate = documents()[0]
    info = {"result": {"config": {"params": {"vectors": {"distance": "Cosine", "size": 1}}}}}
    points = {"result": {"points": [{"id": candidate["id"], "score": 0.8, "payload": dict(candidate, text="舊原文")}]}}
    with patch("app.rag.embed", return_value=[[0.1]]), patch("app.rag.qdrant", side_effect=[info, points]) as call:
        assert remote_search("交班", [candidate]) == []
        assert call.call_args.args[2]["filter"]["must"][0]["match"]["any"] == [candidate["id"]]


def test_n8n_zero_and_timeout():
    empty = {"simulated": True, "orders": []}
    with patch.dict("os.environ", {"N8N_WEBHOOK_URL": "http://localhost/test", "N8N_HEADER_TOKEN": "test"}):
        with patch("app.api.requests.request") as http:
            http.return_value.json.return_value = local_handoff(empty)
            assert send_handoff(empty)["count"] == 0
            assert http.call_args.kwargs["headers"]["X-Workbench-Key"] == "test"
        with patch("app.api.requests.request", side_effect=requests.Timeout):
            with pytest.raises(RuntimeError, match="逾時"):
                send_handoff(empty)
        with patch("app.api.request", return_value={"count": 1, "groups": [], "generated_at": "today"}):
            with pytest.raises(RuntimeError, match="不符"):
                send_handoff(empty)


def test_handoff_grouping_close_and_cancel(db):
    import_rows(db, demo_rows(at=AT), True)
    rows = worklist(db, load_settings(), AT)
    pending = [r for r in rows if r["pending"] and not r["cancelled"]]
    add_note(db, pending[0]["id"], "已結案", "主管確認")
    payload = handoff_payload(worklist(db, load_settings(), AT))
    result = local_handoff(payload)
    assert result["count"] == len(pending) - 1
    assert sum(g["count"] for g in result["groups"]) == result["count"]
    assert result["generated_at"].endswith("+08:00")


def test_streamlit_pages():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(Path(__file__).parents[1] / "main.py"), default_timeout=20).run()
    assert not app.exception
    for page in ["資料匯入", "作業問答", "交班清單", "系統設定", "今日待辦"]:
        next(b for b in app.sidebar.button if b.label == page).click().run()
        assert not app.exception, page
        if page == "系統設定":
            next(b for b in app.button if b.label == "套用本次展示設定").click().run()
            assert not app.exception


def test_streamlit_import_and_handoff():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(Path(__file__).parents[1] / "main.py"), default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label == "資料匯入").click().run()
    next(b for b in app.button if b.label == "載入本次模擬快照").click().run()
    next(b for b in app.button if b.label == "確認匯入").click().run()
    assert not app.exception
    next(b for b in app.sidebar.button if b.label == "今日待辦").click().run()
    assert int(app.metric[0].value) > 0
    next(b for b in app.sidebar.button if b.label == "交班清單").click().run()
    next(b for b in app.button if b.label == "產生異常交班清單").click().run()
    assert app.success and not app.exception


def test_settings_validation():
    from app.validation import validate_settings
    settings = load_settings()
    validate_settings(settings)
    with pytest.raises(ValueError):
        validate_settings(dict(settings, urgent_hours=-1))
    settings["logistics"]["新竹物流"]["pickup_end"] = "12:00"
    with pytest.raises(ValueError, match="早於"):
        validate_settings(settings)


def test_equal_timestamp_conflict(db):
    row = demo_rows(at=AT)[0]
    import_rows(db, [row], True)
    counts, details = import_rows(db, [dict(row, source_status="不同來源")], True)
    assert counts["略過"] == 1 and "內容不同" in details[0]["原因"]
    assert orders(db)[0]["source_status"] == row["source_status"]


def test_mock_api_http():
    from http.server import HTTPServer
    from threading import Thread
    from mock_api import Handler
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        response = requests.get(f"http://127.0.0.1:{server.server_port}/orders?batch=afternoon", timeout=5)
        assert response.status_code == 200
        assert response.json()["simulated"] and len(response.json()["orders"]) == 5
        first = requests.get(f"http://127.0.0.1:{server.server_port}/orders?batch=morning", timeout=5).json()
        second = requests.get(f"http://127.0.0.1:{server.server_port}/orders?batch=morning", timeout=5).json()
        assert first == second
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.mark.parametrize("hour", [0, 6, 12, 23])
def test_demo_works_before_morning_and_at_night(db, hour):
    at = AT.replace(hour=hour, minute=1)
    first = demo_rows(at=at)
    import_rows(db, first, True)
    judged = judge(first[0], load_settings(), at)
    assert judged["category"] == "待確認物流收件"
    assert "在未來" not in judged["reason"]
    assert import_rows(db, demo_rows("afternoon", at), True)[0] == {"新增": 1, "更新": 1, "略過": 3, "錯誤": 0}


def test_service_mode_survives_navigation():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(Path(__file__).parents[1] / 'main.py'), default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='系統設定').click().run()
    app.selectbox(key='rag_mode_widget').set_value('本機文件查詢').run()
    next(b for b in app.sidebar.button if b.label=='今日待辦').click().run()
    next(b for b in app.sidebar.button if b.label=='作業問答').click().run()
    assert app.session_state['rag_mode']=='本機文件查詢'
    next(b for b in app.sidebar.button if b.label=='系統設定').click().run()
    assert app.selectbox(key='rag_mode_widget').value=='本機文件查詢'
    assert not app.exception


def test_search_and_pending_same_package_have_independent_forms():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='資料匯入').click().run()
    next(b for b in app.button if b.label=='載入本次模擬快照').click().run()
    next(b for b in app.button if b.label=='確認匯入').click().run()
    next(b for b in app.sidebar.button if b.label=='今日待辦').click().run()
    app.text_input[0].set_value('DEMO-003').run()
    assert not app.exception
    app.text_area[0].set_value('測試交班備註')
    next(b for b in app.button if b.label=='儲存交班紀錄').click().run()
    assert not app.exception
    assert any('交班紀錄已儲存' in value.value for value in app.success)


def test_browser_morning_and_afternoon_are_one_snapshot_series():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='資料匯入').click().run()
    next(b for b in app.button if b.label=='載入本次模擬快照').click().run()
    next(b for b in app.button if b.label=='確認匯入').click().run()
    anchor=app.session_state['demo_at']
    app.radio[0].set_value('下午補抓模擬資料').run()
    next(b for b in app.button if b.label=='載入本次模擬快照').click().run()
    assert app.session_state['demo_at']==anchor
    assert [m.value for m in app.metric]==['1','1','3','0']
    assert not app.exception


def test_close_pending_package_confirms_even_when_row_disappears():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='資料匯入').click().run()
    next(b for b in app.button if b.label=='載入本次模擬快照').click().run()
    next(b for b in app.button if b.label=='確認匯入').click().run()
    next(b for b in app.sidebar.button if b.label=='今日待辦').click().run()
    next(s for s in app.radio if s.label=='處理狀態').set_value('已結案')
    next(b for b in app.button if b.label=='儲存交班紀錄').click().run()
    assert int(app.metric[0].value)==9
    assert any('DEMO-003' in message.value and '已結案' in message.value for message in app.success)
    assert not app.exception


def test_detail_preserves_original_deadline_when_rule_overrides_it():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.sidebar.button if b.label=='資料匯入').click().run()
    next(b for b in app.button if b.label=='載入本次模擬快照').click().run()
    next(b for b in app.button if b.label=='確認匯入').click().run()
    settings=load_settings()
    settings['overrides']=[{'shop':'晴日館','logistics':'新竹物流','deadline_time':'17:00'}]
    app.session_state['settings']=settings
    next(b for b in app.sidebar.button if b.label=='今日待辦').click().run()
    app.text_input[0].set_value('DEMO-001').run()
    assert any('來源截止' in c.value and '18:00' in c.value for c in app.caption)
    assert not app.exception
