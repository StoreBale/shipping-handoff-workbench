"""每日作業畫面：待辦、匯入、交班與管理設定。"""
import json
import hashlib
import streamlit as st
from app.common import ROOT, now, dt
from app.config import config
from app.demo import demo_rows
from app.order_import import import_rows, csv_bytes, read_csv
from app.api import request
from app.handoff import handoff_payload, local_handoff, send_handoff
from app.health import check_services
from app.rag_rules import load_policy
from app.ui_components import package_table, package_detail, package_label, time_label


def today_page(db, items, settings):
    title, refresh = st.columns([5, 1])
    title.title("今日待辦")
    # 按鈕觸發 Streamlit 重跑，依目前時間更新判斷；不重新抓來源資料。
    refresh.button("重新整理", help="依目前時間更新待辦判斷，不會重新匯入來源訂單。")
    notice = st.empty()  # 固定提示位置，避免儲存時改變元件順序而收合明細。
    saved_note = st.session_state.pop("note_saved", None)
    if saved_note:
        notice.success("交班紀錄已儲存：" + saved_note)
    latest = max((r["source_updated_at"] for r in items if r["source_updated_at"]), default="")
    if not latest or not latest.startswith(now().date().isoformat()):
        st.warning("今天的資料尚未更新，請先到「資料匯入」取得當天訂單。")
    else:
        st.caption("最新來源更新 " + time_label(latest) + " · 各賣場同步狀況仍需確認")
    pending = [r for r in items if r["pending"] and not r["cancelled"] and r["internal_status"] != "已結案"]
    metrics = [("待處理包裹", len(pending)), ("已逾期", sum(r["urgency"] == "已逾期" for r in pending)),
               ("即將逾期", sum(r["urgency"] == "即將逾期" for r in pending)), ("資料待確認", sum(r["category"] == "交接資料不足" for r in pending))]
    for col, (label, value) in zip(st.columns(4), metrics):
        col.metric(label, value)
    with st.expander("查單與交班"):
        query = st.text_input("訂單編號", placeholder="輸入完整或部分編號")
        matches = [r for r in items if query and query.lower() in r["order_id"].lower()]
        if matches:
            selected = st.selectbox("選擇包裹", matches, format_func=package_label)
            package_detail(db, selected, "search")
        elif query:
            st.info("找不到訂單，請確認編號或先匯入。")
        else:
            st.caption("輸入訂單編號，即可查看證據與儲存交班紀錄。")
    a, b, c = st.columns(3)
    shops = a.multiselect("賣場", sorted({r["shop"] for r in items}), placeholder="全部賣場")
    carriers = b.multiselect("物流", sorted({r["logistics"] for r in items}), placeholder="全部物流")
    categories = c.multiselect("待辦類型", sorted({r["category"] for r in pending}), placeholder="全部待辦")
    visible = [r for r in pending if (not shops or r["shop"] in shops) and (not carriers or r["logistics"] in carriers) and (not categories or r["category"] in categories)]
    if not items:
        st.info("尚無訂單。從「資料匯入」載入上午示範資料，即可開始操作。")
        return
    if not visible:
        st.success("目前條件下沒有待處理包裹。")
    else:
        package_table(visible)
        st.caption(f"共 {len(visible)} 個包裹 · 急單門檻依賣場與物流設定；預設 2 小時為示範值")
    if visible:
        with st.expander("查看包裹原因與交班", expanded=False):
            selected = st.selectbox("選擇待辦包裹", visible, format_func=package_label)
            package_detail(db, selected, "pending")
    cancelled_conflicts = [r for r in items if r["cancelled"] and r["category"] == "交接資料不足"]
    if cancelled_conflicts:
        with st.expander(f"取消訂單仍有資料矛盾（{len(cancelled_conflicts)} 件）"):
            st.caption("已排除待出貨，仍需人工核對取消與交接證據。")
            selected = st.selectbox("選擇矛盾包裹", cancelled_conflicts, format_func=package_label)
            package_detail(db, selected, "cancelled")
    st.download_button("匯出目前待辦", csv_bytes(visible), "today.csv", "text/csv")


def import_page(db, public):
    st.title("資料匯入")
    st.caption("先預覽新增與更新結果，再確認匯入。既有交班紀錄會保留。")
    source = st.radio("資料來源", ["上午模擬資料", "下午補抓模擬資料", "CSV", "模擬 API"], horizontal=True)
    rows = None
    if source in ["上午模擬資料", "下午補抓模擬資料"]:
        batch = "afternoon" if source.startswith("下午") else "morning"
        # 上午與下午必須來自同一天同一組快照，清晨展示也不重生重複列的更新時間。
        if "demo_at" not in st.session_state or dt(st.session_state.demo_at).date() != now().date():
            st.session_state.demo_at = now().isoformat()
        snapshot_rows = demo_rows(batch, dt(st.session_state.demo_at))
        a, b = st.columns([1, 3])
        if a.button("載入本次模擬快照", type="primary", width="stretch"):
            st.session_state.snapshot = {"source": source, "rows": snapshot_rows}
            st.session_state.pop("import_result", None)
        b.download_button("下載範例 CSV", csv_bytes(snapshot_rows), f"{batch}.csv", "text/csv")
        snapshot = st.session_state.get("snapshot", {})
        if snapshot.get("source") == source:
            rows = snapshot["rows"]
    elif source == "CSV":
        upload = st.file_uploader("上傳 UTF-8 CSV（請勿包含客戶個資）", type="csv")
        if upload:
            try:
                rows = read_csv(upload.getvalue())
            except (UnicodeError, ValueError) as exc:
                st.error(f"CSV 無法讀取：{exc}")
    else:
        st.caption("讀取已啟動的模擬訂單服務。啟動方式請見 README。")
        batch = st.selectbox("批次", ["morning", "afternoon"])
        if st.button("讀取模擬 API"):
            try:
                result = request("GET", config("MOCK_API_URL", "http://127.0.0.1:8765/orders"), params={"batch": batch})
                if result.get("simulated") is not True or not isinstance(result.get("orders"), list):
                    raise RuntimeError("API 必須回傳模擬訂單清單")
                st.session_state.api_snapshot = {"batch": batch, "rows": result["orders"]}
            except RuntimeError as exc:
                st.error(str(exc))
        snapshot = st.session_state.get("api_snapshot", {})
        if snapshot.get("batch") == batch:
            rows = snapshot["rows"]
    if rows is not None:
        if public and any(not str(r.get("order_id", "")).startswith("DEMO-") for r in rows):
            st.error("公開展示只接受 DEMO- 模擬訂單，請勿上傳真實客戶資料。")
        else:
            counts, details = import_rows(db, rows)
            for col, (label, count) in zip(st.columns(4), counts.items()):
                col.metric(label, count)
            st.dataframe([{"賣場": r.get("shop"), "訂單": r.get("order_id"), "包裹": r.get("package_id"), "物流": r.get("logistics"), "來源狀態": r.get("source_status"), "截止": time_label(r.get("deadline"))} for r in rows], hide_index=True, width="stretch")
            with st.expander("查看逐筆匯入結果"):
                st.dataframe(details, hide_index=True, width="stretch")
            if st.button("確認匯入", type="primary"):
                result, _ = import_rows(db, rows, commit=True)
                st.session_state.import_result = {"fingerprint": hashlib.sha256(csv_bytes(rows)).hexdigest(), "counts": result}
                st.session_state.pop("handoff", None)
                st.rerun()
            saved = st.session_state.get("import_result")
            if saved and saved["fingerprint"] == hashlib.sha256(csv_bytes(rows)).hexdigest():
                st.success("匯入完成：" + " · ".join(f"{key} {value}" for key, value in saved["counts"].items()))
    with st.expander("CSV 欄位說明"):
        st.markdown((ROOT / "samples/FIELDS.md").read_text(encoding="utf-8"))


def handoff_page(items):
    st.title("交班清單")
    st.caption("彙整全部未結案待辦，交班前請核對內容。")
    latest = max((r["source_updated_at"] for r in items if r["source_updated_at"]), default="")
    if not latest or not latest.startswith(now().date().isoformat()):
        st.warning("今天的來源資料尚未更新，請先確認資料，再交付清單。")
    payload = handoff_payload(items)
    a, b = st.columns([3, 2])
    a.metric("本次待交班", len(payload["orders"]))
    mode = st.session_state.get("handoff_service", "工作流服務" if config("N8N_WEBHOOK_URL") and config("N8N_HEADER_TOKEN") else "本機預覽")
    b.caption("產生後可匯出清單，交付下一班。")
    if st.button("產生異常交班清單", type="primary"):
        st.session_state.pop("handoff", None)
        try:
            with st.spinner("整理交班清單…"):
                result = send_handoff(payload) if mode == "工作流服務" else local_handoff(payload)
            st.session_state.handoff = {"result": result, "mode": mode, "snapshot": json.dumps(payload["orders"], sort_keys=True, ensure_ascii=False)}
        except RuntimeError as exc:
            st.error(str(exc))
    saved = st.session_state.get("handoff")
    if not saved:
        st.info("產生後可依賣場與問題類型核對，再匯出清單及通知草稿。")
        return
    if saved["snapshot"] != json.dumps(payload["orders"], sort_keys=True, ensure_ascii=False):
        st.warning("待辦已變動，以下是上次快照，請重新產生。")
    result = saved["result"]
    st.success(f"已整理 {result['count']} 個包裹")
    st.caption("產生於 " + time_label(result["generated_at"]) + (" · 本機預覽" if saved["mode"] == "本機預覽" else ""))
    export = [r for group in result["groups"] for r in group["orders"]]
    st.download_button("匯出交班 CSV", csv_bytes(export), "handoff.csv", "text/csv", type="primary")
    for group in result["groups"]:
        with st.expander(f"{group['shop']} ／ {group['category']}　{group['count']} 件"):
            for row in group["orders"]:
                st.markdown(f"**{row['order_id']} · {row['package_id']}**　{row['logistics']} · {row['internal_status']}")
                st.write(row["next_step"])
                if row.get("note"):
                    st.caption("交班備註：" + row["note"])
    draft = "【出貨異常交班草稿，請人工確認】\n" + "\n".join(f"{g['shop']}／{g['category']}：{g['count']} 件" for g in result["groups"])
    with st.expander("通知草稿"):
        edited = st.text_area("核對通知內容", draft)
        st.caption("確認後再自行交付同事。")
        st.download_button("匯出通知草稿", edited, "notification.txt")


def settings_page(settings):
    st.title("系統設定")
    rules, services = st.tabs(["出貨規則", "服務與查核"])
    with rules:
        from app.ui_settings import rules_form
        rules_form(settings)
    with services:
        modes = ["自動連線", "本機文件查詢"]
        st.session_state.rag_mode = st.selectbox("作業問答模式", modes, index=modes.index(st.session_state.get("rag_mode", "自動連線")), key="rag_mode_widget")
        st.caption("自動連線使用後端設定的向量與模型服務；本機文件僅提供原文參考。")
        default = "工作流服務" if config("N8N_WEBHOOK_URL") and config("N8N_HEADER_TOKEN") else "本機預覽"
        st.session_state.handoff_service = st.selectbox("交班清單產生方式", ["本機預覽", "工作流服務"], index=["本機預覽", "工作流服務"].index(st.session_state.get("handoff_service", default)), key="handoff_service_widget")
        st.caption("工作流服務會呼叫後端設定的 n8n Webhook；本機預覽不連線。")
        st.caption("設定存在不代表連線成功。以下檢查會呼叫實際服務。")
        if st.button("檢查服務連線"):
            with st.spinner("檢查實際連線…"):
                st.session_state.service_health = check_services()
        check = st.session_state.get("service_health")
        if check:
            st.caption("檢查時間 " + time_label(check["checked_at"]))
            for name, state in check["checks"].items():
                (st.success if state["ok"] else st.warning)(name + "：" + state["message"])
        with st.expander("RAG 證據與相似度規則"):
            st.json(load_policy())
            st.write("Cosine distance = 1 − similarity。分數不是正確機率。未達檢索門檻不採用，未達作答門檻只供原文參考；還需通過適用條件、版本、衝突和引用驗證。本機關鍵字查詢只提供原文。")
        with st.expander("聊天檢索紀錄"):
            records = [m for m in st.session_state.get("chat_messages", []) if m.get("result")]
            if not records:
                st.caption("本次對話尚無檢索紀錄。")
            for record in records:
                result = record["result"]
                st.caption(time_label(record["created_at"]) + " · " + record["text"][:50])
                st.json({k: result[k] for k in ["context", "decision", "decision_reason", "status", "retrieval_backend", "model_status", "policy", "candidate_count", "collection", "conflicts", "hits", "retrieval", "model_selected_evidence", "selected_evidence"]})
