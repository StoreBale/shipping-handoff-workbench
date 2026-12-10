"""auto ship網頁模擬版：單層工作來源、唯讀檢查、補文件與歷史報表。"""
from datetime import timedelta
from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest
from app.chat import ask_employee
from app.config import load_settings
from app.common import dt
from app.order_import import import_rows
from app.demo_operations import demo_label
from app.database import connect, orders
from app.demo_operations import (SOURCES, activity_log, arrange_demo, check_demo, documents_demo,
    import_demo_rows, import_demo_file, key_of, list_demo_orders, sample_orders, seed_demo, sync_demo)


def test_source_sync_cannot_change_another_source():
    db = connect(":memory:")
    seed_demo(db)
    before = {key_of(r): r for r in orders(db)}
    counts = sync_demo(db, source=SOURCES[2])
    assert counts["新增"] == counts["更新"] == 1 and counts["略過"] == 2
    after = {key_of(r): r for r in orders(db)}
    assert all(after[k] == r for k, r in before.items() if r["shop"] != "Momo")
    assert all(r["platform"] == "Momo" for r in after.values() if r["shop"] == "Momo")
    assert sync_demo(db, source=SOURCES[2])["新增"] == 0
    db.close()


@pytest.mark.parametrize("question", ["出貨檢查會真的出貨嗎？", "LOG在哪裡看？", "補抓文件後可以交寄嗎？",
                                     "Momo是不是另外一個館？", "蝦皮一店二店怎麼切換？",
                                     "蝦皮一店和蝦皮二店怎麼切換？", "Momo和蝦皮一店切換來源，勾選會保留嗎？",
                                     "新竹物流和7-11的篩選怎麼切換？"])
def test_new_operation_questions_use_operator_sop_without_logistics_clarification(question):
    db = connect(":memory:")
    seed_demo(db)
    message, _ = ask_employee(db, question, load_settings(), online=False)
    assert message["result"]["knowledge_scope"] == "operator"
    db.close()


@pytest.mark.parametrize("state,source_status", [("READY_TO_SHIP", "已取消"), ("CANCELLED", "待安排出貨")])
def test_import_rejects_contradictory_cancelled_state_without_writing(state, source_status):
    db = connect(":memory:")
    row = dict(sample_orders()[0], workflow_state=state, source_status=source_status)
    with pytest.raises(ValueError, match="取消狀態"):
        import_demo_rows(db, [row])
    assert not orders(db) and not activity_log(db)
    db.close()


def test_preexisting_source_cancellation_blocks_arrangement_and_document():
    db = connect(":memory:")
    row = dict(sample_orders()[0], source_status="已取消")
    # 模擬舊資料繞過模擬CSV驗證，核心有效狀態仍須把取消優先處理。
    import_rows(db, [row], commit=True, extra_fields=["workflow_state", "item_summary", "quantity", "amount", "tracking_number"])
    current = list_demo_orders(db)[0]
    assert current["workflow_state"] == "CANCELLED" and not current["label_available"]
    with pytest.raises(ValueError):
        arrange_demo(db, [key_of(current)])
    with pytest.raises(ValueError):
        demo_label(db, key_of(current))
    db.close()


def test_demo_import_preview_has_counts_but_no_orders_or_operation_log():
    db = connect(":memory:")
    rows = sample_orders()
    preview = import_demo_rows(db, rows, commit=False)
    assert preview["新增"] == 121 and not orders(db) and not activity_log(db)
    committed = import_demo_file(db, rows)
    assert committed == preview and len(orders(db)) == 121
    db.close()


def test_each_source_sync_uses_its_own_demo_tracking_number():
    db = connect(":memory:")
    seed_demo(db)
    for source in SOURCES:
        sync_demo(db, source=source)
    changed = [r for r in list_demo_orders(db) if r["order_id"] in ["DEMO-001", "DEMO-041", "DEMO-081"]]
    assert len({r["tracking_number"] for r in changed}) == 3
    db.close()


def test_manual_csv_import_has_a_saved_report_and_log_even_when_repeated():
    db = connect(":memory:")
    rows = sample_orders()
    import_demo_file(db, rows)
    assert activity_log(db)[0]["kind"] == "匯入模擬CSV"
    assert len(activity_log(db)[0]["summary"]["report_rows"]) == 121
    assert import_demo_file(db, rows)["新增"] == 0
    assert len(list_demo_orders(db)) == 121 and len(activity_log(db)) == 2
    db.close()


def test_check_and_document_retry_do_not_ship_or_rewrite_source():
    db = connect(":memory:")
    seed_demo(db)
    row = next(r for r in list_demo_orders(db) if r["order_id"] == "DEMO-006")
    import_demo_rows(db, [dict(row, tracking_number="", source_updated_at=(dt(row["source_updated_at"]) + timedelta(seconds=1)).isoformat())])
    before = orders(db)
    check_demo(db, SOURCES[0])
    assert orders(db) == before and db.execute("SELECT COUNT(*) FROM demo_arrangements").fetchone()[0] == 0
    documents_demo(db, SOURCES[0])
    assert activity_log(db)[0]["summary"]["new_documents"] == 1
    documents_demo(db, SOURCES[0])
    assert activity_log(db)[0]["summary"]["new_documents"] == 0
    assert activity_log(db)[0]["summary"]["available_documents"] == 12
    assert orders(db) == before
    assert db.execute("SELECT COUNT(*) FROM demo_documents").fetchone()[0] == 1
    rows = list_demo_orders(db)
    assert next(r for r in rows if r["order_id"] == "DEMO-006")["label_available"]
    assert not next(r for r in rows if r["order_id"] == "DEMO-010")["label_available"]
    assert db.execute("SELECT COUNT(*) FROM demo_arrangements").fetchone()[0] == 0
    db.close()


def test_saved_operation_report_is_not_rewritten_by_later_shipping():
    db = connect(":memory:")
    seed_demo(db)
    job_id = check_demo(db, SOURCES[0])
    before = next(j for j in activity_log(db) if j["id"] == job_id)
    ready = next(r for r in list_demo_orders(db) if r["shop"] == SOURCES[0][1] and r["workflow_state"] == "READY_TO_SHIP")
    arrange_demo(db, [key_of(ready)])
    assert next(j for j in activity_log(db) if j["id"] == job_id) == before
    assert activity_log(db)[0]["summary"]["report_rows"][0]["狀態"] == "已安排"
    db.close()


def test_single_source_picker_clears_selection_and_keeps_documents_in_scope():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "main.py"), default_timeout=20).run()
    next(b for b in app.button if b.label == "載入訂單").click().run()
    picker = app.selectbox(key="operator_shop")
    assert picker.options == ["蝦皮一店", "蝦皮二店", "Momo"]
    assert not any(s.label in ["賣場", "店鋪", "平台"] for s in app.selectbox)
    db = connect(app.session_state["database"])
    row = next(r for r in list_demo_orders(db) if r["order_id"] == "DEMO-001")
    app.session_state["selected_packages"] = {key_of(row)}
    app.run()
    app.selectbox(key="operator_shop").set_value(SOURCES[2]).run()
    assert not app.exception and not app.session_state["selected_packages"]
    details = next(s for s in app.selectbox if s.label == "查看訂單包裹")
    momo_ids = {r["order_id"] for r in list_demo_orders(db) if r["shop"] == "Momo"}
    assert len(details.options) == 40 and all(value.split(" / ")[0] in momo_ids for value in details.options)
    next(b for b in app.sidebar.button if b.label == "作業中心").click().run()
    assert not app.exception
    assert any(b.label == "下載本次作業報表" for b in app.get("download_button"))
    db.close()


def test_scroll_list_keeps_bottom_package_selected_through_search():
    app=AppTest.from_file(str(Path(__file__).parents[1]/'main.py'),default_timeout=20).run()
    next(b for b in app.button if b.label=='載入訂單').click().run()
    assert len(app.dataframe[0].value)==21
    db=connect(app.session_state['database'])
    bottom=next(r for r in list_demo_orders(db) if r['order_id']=='DEMO-035')
    app.session_state['selected_packages']={key_of(bottom)}
    app.run()
    next(t for t in app.text_input if t.label=='搜尋訂單或商品').set_value('DEMO-001').run()
    assert len(app.dataframe[0].value)==1
    assert app.session_state['selected_packages']=={key_of(bottom)}
    next(b for b in app.button if b.label=='安排出貨').click().run()
    assert app.session_state['confirm_batch']==[key_of(bottom)]
    assert not app.exception
    db.close()
