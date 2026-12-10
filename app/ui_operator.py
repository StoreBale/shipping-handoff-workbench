"""訂單作業畫面：模擬同步、跨頁勾選、確認安排與示範文件。"""
import hashlib
import math
import streamlit as st
from app.common import KEY, now, dt
from app.demo_operations import (STATES, SOURCES, key_of, seed_demo, sync_demo, list_demo_orders,
                                 arrange_demo, demo_label, activity_log, sample_orders, import_demo_file, import_demo_rows)
from app.demo_operations import check_demo, documents_demo
from app.order_import import csv_bytes, read_csv
from app.database import connect
from app.ui_components import time_label

PAGE_SIZE = 5


def operator_page(db, settings):
    title, add, sync = st.columns([3, 1.4, 1.2])
    title.title("訂單作業")
    if add.button("新增範例資料", type="primary" if not list_demo_orders(db) else "secondary", width="stretch"):
        result = seed_demo(db)
        st.session_state.operation_notice = "範例已就緒：" + " · ".join(f"{k} {v}" for k, v in result.items())
        st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
        st.session_state.pop("report_snapshot", None)
        st.rerun()
    rows = list_demo_orders(db)
    st.caption("新增範例 → 勾選包裹 → 核對後模擬安排")
    notice = st.empty()
    if st.session_state.get("operation_notice"):
        message = st.session_state.pop("operation_notice")
        (notice.success if message.startswith("已模擬安排") else notice.caption)(message)
    if not rows:
        sync.button("模擬同步", disabled=True, width="stretch")
        with st.container(border=True):
            st.subheader("從一組訂單開始")
            st.write("按右上方「新增範例資料」，載入蝦皮一店、蝦皮二店與 Momo，各 40 張訂單，共 120 張訂單、121 個包裹。")
            st.caption("你可以篩選、勾選並模擬安排，再下載示範寄件單、詢問操作方式及產生日報。")
            st.download_button("下載模擬資料 CSV", csv_bytes(sample_orders()), "demo-orders.csv", "text/csv")
        return
    metrics = [("訂單總數", len({(r['platform'], r['shop'], r['order_id']) for r in rows})),
               ("待安排包裹", sum(r["workflow_state"] == "READY_TO_SHIP" for r in rows)),
               ("已安排包裹", sum(r["workflow_state"] == "PROCESSED" for r in rows)),
               ("文件可下載", sum(r["label_available"] for r in rows))]
    st.caption("全部來源概覽")
    for col, (label, value) in zip(st.columns(4), metrics):
        col.metric(label, value)
    a, b, c, d = st.columns([1.1, 1.5, 1.1, 1])
    sources = {(r["platform"], r["shop"]) for r in rows}
    choices = [source for source in SOURCES if source in sources]
    choices += sorted(sources - set(choices))
    platform, shop = a.selectbox("工作來源", choices, key="operator_shop",
        format_func=lambda source: source[1] if sum(s[1] == source[1] for s in choices) == 1 else " · ".join(source))
    source_rows = [r for r in rows if (r["platform"], r["shop"]) == (platform, shop)]
    if sync.button("模擬同步", disabled=(platform, shop) not in SOURCES, width="stretch"):
        result = sync_demo(db, source=(platform, shop))
        st.session_state.operation_notice = f"{shop}同步完成：" + " · ".join(f"{k} {v}" for k, v in result.items())
        st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
        st.session_state.pop("confirm_batch", None)
        st.session_state.pop("report_snapshot", None)
        st.rerun()
    search = b.text_input("搜尋訂單或商品", placeholder="例如 DEMO-002 或襯衫")
    carrier = c.selectbox("物流", ["全部物流"] + sorted({r["logistics"] for r in source_rows}))
    view = d.selectbox("檢視", ["待安排", "全部", "可下載", "已安排", "運送中", "已完成", "未付款", "已取消"])
    if st.session_state.get("selection_shop") != (platform, shop):
        st.session_state.selected_packages = set()
        st.session_state.pop("confirm_batch", None)
        st.session_state.selection_shop = (platform, shop)
    selected = st.session_state.setdefault("selected_packages", set())
    before_edit = set(selected)
    # 每次重繪都重新檢查最新狀態；同步或來源取消後不保留過時勾選。
    eligible = {key_of(r) for r in source_rows if r["workflow_state"] == "READY_TO_SHIP"}
    selected.intersection_update(eligible)
    matching = [r for r in source_rows if
                (carrier == "全部物流" or r["logistics"] == carrier) and
                (not search or search.casefold() in (r["order_id"] + r["item_summary"]).casefold()) and
                (view == "全部" or view == "可下載" and r["label_available"] or r["workflow_label"] == view)]
    scope = (platform, shop, search, carrier, view)
    if st.session_state.get("grid_scope") != scope:
        st.session_state.grid_scope, st.session_state.order_page = scope, 1
    pages = max(1, math.ceil(len(matching) / PAGE_SIZE))
    page = min(st.session_state.get("order_page", 1), pages)
    visible = matching[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]
    revision = st.session_state.get("grid_revision", 0)
    identity = hashlib.sha256(repr((scope, page, revision)).encode()).hexdigest()[:12]
    display = [{"勾選": key_of(r) in selected, "訂單／包裹": r["order_id"] + " · " + r["package_id"],
                "物流": r["logistics"], "商品": r["item_summary"], "件數": r["quantity"],
                "狀態": r["workflow_label"], "示範文件": "可下載" if r["label_available"] else "—"} for r in visible]
    if visible:
        edited = st.data_editor(display, hide_index=True, width="stretch", key="order_grid_" + identity,
            disabled=[k for k in display[0] if k != "勾選"], height=36 * (len(visible) + 1) + 3,
            column_config={"勾選": st.column_config.CheckboxColumn(width=55), "訂單／包裹": st.column_config.TextColumn(width=155),
                           "物流": st.column_config.TextColumn(width=130), "商品": st.column_config.TextColumn(width=210),
                           "件數": st.column_config.NumberColumn(width=60), "狀態": st.column_config.TextColumn(width=85),
                           "示範文件": st.column_config.TextColumn(width=95)})
        selected.difference_update(key_of(r) for r in visible)
        selected.update(key_of(visible[i]) for i, item in enumerate(edited) if item["勾選"])
    else:
        st.info("目前條件沒有訂單，請調整搜尋或檢視。")
    if before_edit != selected:
        st.session_state.pop("confirm_batch", None)
    invalid = selected - eligible
    left, previous, following, action = st.columns([2.8, 0.7, 0.7, 2])
    left.caption(f"{len(matching)} 個包裹 · 第 {page}/{pages} 頁 · 已選 {len(selected)} 包")
    if previous.button("上一頁", disabled=page <= 1, width="stretch"):
        st.session_state.order_page = page - 1
        st.rerun()
    if following.button("下一頁", disabled=page >= pages, width="stretch"):
        st.session_state.order_page = page + 1
        st.rerun()
    if action.button("核對並模擬安排", type="primary", disabled=not selected or len(selected) > 50 or bool(invalid), width="stretch"):
        st.session_state.confirm_batch = sorted(selected)
        st.rerun()
    if invalid:
        st.warning("只有待安排包裹可以操作；已安排、未付款或已取消的包裹請取消勾選。")
    if len(selected) > 50:
        st.warning("每批最多 50 個包裹，請減少勾選。")
    if selected and st.button("清除勾選"):
        st.session_state.selected_packages = set()
        st.session_state.grid_revision = revision + 1
        st.session_state.pop("confirm_batch", None)
        st.rerun()
    with st.expander("出貨檢查、寄件單與報表"):
        check, documents, export = st.columns(3)
        if check.button("出貨檢查", width="stretch"):
            check_demo(db, (platform, shop))
            st.success("檢查完成，未執行出貨；請到作業中心查看報表與 LOG。")
        if documents.button("補抓示範寄件單", width="stretch"):
            documents_demo(db, (platform, shop))
            st.session_state.grid_revision = revision + 1
            st.session_state.operation_notice = "示範文件已核對，可到作業中心查看報表；未重新出貨。"
            st.rerun()
        export.download_button("匯出待出貨報表", csv_bytes([r for r in source_rows if r["workflow_state"] == "READY_TO_SHIP"]),
                               "pending-orders.csv", "text/csv", width="stretch")
    confirmed = st.session_state.get("confirm_batch")
    if confirmed:
        @st.dialog("核對本次模擬安排", width="large", dismissible=False)
        def confirmation():
            st.write(f"{shop} · {len(confirmed)} 個包裹")
            st.write("、".join(f"{key[2]} / {key[3]}" for key in confirmed))
            st.caption("只改變模擬作業狀態，不連線蝦皮、不代表物流已收件。")
            yes, no = st.columns(2)
            if yes.button("確認模擬安排", type="primary", width="stretch"):
                try:
                    # 對話框是獨立重跑；在本次執行建立連線，不跨執行緒沿用已關閉的連線。
                    operation_db = connect(st.session_state.database)
                    try:
                        result = arrange_demo(operation_db, confirmed)
                    finally:
                        operation_db.close()
                    st.session_state.operation_notice = f"已模擬安排 {result['count']} 包，可在文件區下載示範寄件單。"
                    st.session_state.selected_packages = set()
                    st.session_state.last_arranged = confirmed[0]
                    st.session_state.grid_revision = revision + 1
                    st.session_state.pop("confirm_batch", None)
                    st.session_state.pop("report_snapshot", None)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
            if no.button("返回修改", width="stretch"):
                st.session_state.pop("confirm_batch", None)
                st.rerun()
        confirmation()
    detail, log, data = st.tabs(["訂單與文件", "作業紀錄", "範例資料"])
    with detail:
        candidates = source_rows
        target = st.session_state.get("last_arranged")
        default = next((i for i, item in enumerate(candidates) if key_of(item) == target), 0)
        row = st.selectbox("查看訂單包裹", candidates, index=default, key=f"document_picker_{platform}_{shop}_{revision}",
                           format_func=lambda r: f"{r['order_id']} / {r['package_id']} · {r['workflow_label']}")
        a, b = st.columns(2)
        a.write(f"**{row['item_summary']}** · {row['quantity']} 件 · NT$ {row['amount']:,.0f}")
        a.caption(f"來源：{row['source_workflow_state']} · 更新 {time_label(row['source_updated_at'])}")
        b.caption("已安排與實際交寄分開記錄；下載文件不會重送。")
        if row["label_available"]:
            b.download_button("下載示範寄件單", demo_label(db, key_of(row)), f"DEMO-{row['order_id']}-{row['package_id']}.html", "text/html")
        else:
            b.caption("此包裹目前沒有可下載的示範文件。")
        with st.expander("來源時間與交接證據"):
            for field, label in [("demo_arranged_at", "安排時間"), ("collected_at", "物流收件"), ("dropped_at", "門市交寄")]:
                st.caption(label + "：" + time_label(row.get(field)))
    with log:
        logs = activity_log(db)
        log_rows = []
        for job in logs:
            summary = job["summary"]
            if job["kind"] == "補抓示範寄件單":
                result = f"新增 {summary.get('new_documents', 0)} 份 · 可下載 {summary['count']} 份"
            elif "count" in summary:
                result = f"{summary['count']} 包"
            else:
                result = " · ".join(f"{k} {v}" for k, v in summary.items() if k != "report_rows")
            log_rows.append({"作業": job["kind"], "來源": job["shop"], "時間": time_label(job["created_at"]), "結果": result})
        st.dataframe(log_rows, hide_index=True, width="stretch")
    with data:
        st.caption("重複新增不會建立重複訂單；模擬同步會新增一單、更新一單並帶回重複資料。")
        st.download_button("下載模擬資料 CSV", csv_bytes(sample_orders()), "demo-orders.csv", "text/csv")
        st.download_button("匯出目前來源 CSV", csv_bytes(source_rows), "demo-export.csv", "text/csv")
        upload = st.file_uploader("匯入本專案模擬 CSV", type="csv")
        if upload:
            try:
                imported = read_csv(upload.getvalue())
                preview = import_demo_rows(db, imported, commit=False)
                st.caption("匯入預覽，尚未寫入：" + " · ".join(f"{k} {v}" for k, v in preview.items()))
                preview_fields = KEY + ["logistics", "workflow_state", "item_summary", "quantity", "amount", "source_updated_at"]
                st.dataframe([{k: row.get(k, "") for k in preview_fields} for row in imported[:20]], hide_index=True, width="stretch")
                if st.button("匯入模擬 CSV"):
                    counts = import_demo_file(db, imported)
                    st.session_state.operation_notice = "匯入完成：" + " · ".join(f"{k} {v}" for k, v in counts.items())
                    st.session_state.grid_revision = revision + 1
                    st.session_state.pop("report_snapshot", None)
                    st.rerun()
            except (ValueError, UnicodeError, TypeError) as exc:
                st.error(str(exc))
