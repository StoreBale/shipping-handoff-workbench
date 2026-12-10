"""訂單作業畫面：跨頁勾選、確認安排與文件。"""
import hashlib
import math
import streamlit as st
from app.common import KEY
from app.demo_operations import (SOURCES, key_of, seed_demo, sync_demo, list_demo_orders,
                                 arrange_demo, demo_label, sample_orders, import_demo_file, import_demo_rows)
from app.demo_operations import check_demo, documents_demo
from app.order_import import csv_bytes, read_csv
from app.database import connect
from app.ui_components import time_label

PAGE_SIZE = 5


@st.dialog("匯入訂單", width="large")
def import_dialog():
    upload = st.file_uploader("選擇 CSV", type="csv")
    if not upload:
        st.caption("請使用下載的範例 CSV 格式。")
        return
    operation_db = connect(st.session_state.database)
    try:
        imported = read_csv(upload.getvalue())
        preview = import_demo_rows(operation_db, imported, commit=False)
        st.caption("匯入預覽，尚未寫入：" + " · ".join(f"{k} {v}" for k, v in preview.items()))
        fields = KEY + ["logistics", "workflow_state", "item_summary", "quantity", "amount", "source_updated_at"]
        st.dataframe([{k: row.get(k, "") for k in fields} for row in imported[:20]], hide_index=True, width="stretch")
        if st.button("確認匯入", type="primary"):
            counts = import_demo_file(operation_db, imported)
            st.session_state.operation_notice = "匯入完成：" + " · ".join(f"{k} {v}" for k, v in counts.items())
            st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
            st.session_state.pop("report_snapshot", None)
            st.rerun()
    except (ValueError, UnicodeError, TypeError) as exc:
        st.error(str(exc))
    finally:
        operation_db.close()


def operator_page(db, settings):
    rows = list_demo_orders(db)
    title, sync, more = st.columns([4, 1.1, 1])
    title.title("訂單作業")
    if st.session_state.get("operation_notice"):
        st.success(st.session_state.pop("operation_notice"))
    if not rows:
        with st.container(border=True):
            st.subheader("準備開始處理訂單")
            st.write("蝦皮一店、蝦皮二店、Momo，共 120 張訂單。")
            if st.button("載入訂單", type="primary"):
                seed_demo(db)
                st.rerun()
        return
    total = len({(r['platform'], r['shop'], r['order_id']) for r in rows})
    st.caption(f"共 {total} 張訂單 · {len(rows)} 個包裹")
    a, b, d = st.columns([1.1, 2, 1])
    sources = {(r["platform"], r["shop"]) for r in rows}
    choices = [source for source in SOURCES if source in sources]
    choices += sorted(sources - set(choices))
    platform, shop = a.selectbox("工作來源", choices, key="operator_shop",
        format_func=lambda source: source[1] if sum(s[1] == source[1] for s in choices) == 1 else " · ".join(source))
    source_rows = [r for r in rows if (r["platform"], r["shop"]) == (platform, shop)]
    if sync.button("同步訂單", disabled=(platform, shop) not in SOURCES, width="stretch"):
        result = sync_demo(db, source=(platform, shop))
        st.session_state.operation_notice = f"{shop}同步完成：" + " · ".join(f"{k} {v}" for k, v in result.items())
        st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
        st.session_state.pop("confirm_batch", None)
        st.session_state.pop("report_snapshot", None)
        st.rerun()
    search = b.text_input("搜尋訂單或商品", placeholder="例如 DEMO-002 或襯衫")
    view = d.selectbox("檢視", ["待安排", "全部", "可下載", "已安排", "運送中", "已完成", "未付款", "已取消"])
    with more.popover("更多", width="stretch"):
        carrier = st.selectbox("物流", ["全部物流"] + sorted({r["logistics"] for r in source_rows}), key=f"carrier_{platform}_{shop}")
        if st.button("出貨檢查", width="stretch"):
            check_demo(db, (platform, shop))
            st.success("檢查完成，報表已存至作業中心。")
        if st.button("補抓寄件單", width="stretch"):
            documents_demo(db, (platform, shop))
            st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
            st.session_state.operation_notice = "寄件單已核對，可到作業中心查看報表。"
            st.rerun()
        st.download_button("匯出待出貨報表", csv_bytes([r for r in source_rows if r["workflow_state"] == "READY_TO_SHIP"]),
                           "pending-orders.csv", "text/csv", width="stretch")
        st.download_button("匯出目前來源 CSV", csv_bytes(source_rows), "orders.csv", "text/csv", width="stretch")
        st.divider()
        if st.button("匯入訂單", width="stretch"):
            import_dialog()
        st.download_button("下載範例 CSV", csv_bytes(sample_orders()), "orders.csv", "text/csv", width="stretch")
        if st.button("載入訂單", width="stretch"):
            result = seed_demo(db)
            st.session_state.operation_notice = "資料已就緒：" + " · ".join(f"{k} {v}" for k, v in result.items())
            st.session_state.grid_revision = st.session_state.get("grid_revision", 0) + 1
            st.session_state.pop("report_snapshot", None)
            st.rerun()
    if carrier != "全部物流":
        st.caption("物流篩選：" + carrier + " · 可在更多中修改")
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
                "狀態": r["workflow_label"], "寄件單": "可下載" if r["label_available"] else "—"} for r in visible]
    if visible:
        edited = st.data_editor(display, hide_index=True, width="stretch", key="order_grid_" + identity,
            disabled=[k for k in display[0] if k != "勾選"], height=36 * (len(visible) + 1) + 3,
            column_config={"勾選": st.column_config.CheckboxColumn(width=55), "訂單／包裹": st.column_config.TextColumn(width=155),
                           "物流": st.column_config.TextColumn(width=130), "商品": st.column_config.TextColumn(width=210),
                           "件數": st.column_config.NumberColumn(width=60), "狀態": st.column_config.TextColumn(width=85),
                           "寄件單": st.column_config.TextColumn(width=95)})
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
    if action.button("安排出貨", type="primary", disabled=not selected or len(selected) > 50 or bool(invalid), width="stretch"):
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
    confirmed = st.session_state.get("confirm_batch")
    if confirmed:
        @st.dialog("核對出貨", width="large", dismissible=False)
        def confirmation():
            st.write(f"{shop} · {len(confirmed)} 個包裹")
            st.write("、".join(f"{key[2]} / {key[3]}" for key in confirmed))
            st.caption("安排後仍須交寄或等待物流收件。")
            yes, no = st.columns(2)
            if yes.button("確認安排", type="primary", width="stretch"):
                try:
                    # 對話框是獨立重跑；在本次執行建立連線，不跨執行緒沿用已關閉的連線。
                    operation_db = connect(st.session_state.database)
                    try:
                        result = arrange_demo(operation_db, confirmed)
                    finally:
                        operation_db.close()
                    st.session_state.operation_notice = f"已安排 {result['count']} 包，可展開包裹與寄件單下載文件。"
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
    with st.expander("包裹與寄件單", expanded=bool(st.session_state.get("last_arranged") and st.session_state.last_arranged[:2] == (platform, shop))):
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
            b.download_button("下載寄件單", demo_label(db, key_of(row)), f"DEMO-{row['order_id']}-{row['package_id']}.html", "text/html")
        else:
            b.caption("此包裹目前沒有可下載的寄件單。")
        with st.expander("來源時間與交接證據"):
            for field, label in [("demo_arranged_at", "安排時間"), ("collected_at", "物流收件"), ("dropped_at", "門市交寄")]:
                st.caption(label + "：" + time_label(row.get(field)))
