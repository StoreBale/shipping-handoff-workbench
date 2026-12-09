"""日報畫面：先展示正常作業的彙整價值，診斷細節留管理區。"""
import hashlib
import json
import streamlit as st
from app.common import now, dt
from app.demo_operations import list_demo_orders
from app.daily_report import report_payload, local_report, send_report
from app.order_import import csv_bytes
from app.ui_components import time_label


def report_page(db):
    st.title("作業日報")
    st.caption("依賣場整理目前訂單快照，以及今天實際按過的模擬同步與安排作業。")
    source_rows = list_demo_orders(db)
    if source_rows:
        latest = max(r["source_updated_at"] for r in source_rows)
        st.caption("來源更新 " + time_label(latest))
        if any(dt(r["source_updated_at"]).date() != now().date() for r in source_rows):
            st.warning("來源資料尚未更新：部分訂單不是當天快照，以下件數不視為即時資料。")
    payload = report_payload(db)
    fingerprint = hashlib.sha256(json.dumps({k: payload[k] for k in ["report_date", "orders", "activity"]}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    mode = st.session_state.get("report_service", "本機預覽")
    a, b = st.columns([1, 3])
    if a.button("產生作業日報", type="primary", width="stretch"):
        st.session_state.pop("report_snapshot", None)
        try:
            with st.spinner("彙整訂單與作業紀錄…"):
                result = send_report(payload) if mode == "n8n 工作流" else local_report(payload)
            st.session_state.report_snapshot = {"result": result, "mode": mode, "fingerprint": fingerprint}
        except (RuntimeError, ValueError) as exc:
            st.error(str(exc))
    b.caption("展示用途：工作流只做驗證與分組，不會安排出貨或傳送外部通知。")
    saved = st.session_state.get("report_snapshot")
    if not saved:
        st.info("按一下產生日報，即可查看各賣場件數與下載 CSV。")
        return
    if saved["fingerprint"] != fingerprint:
        st.warning("訂單或作業已變動，以下是舊快照，請重新產生。")
    result = saved["result"]
    st.caption("產生於 " + time_label(result["generated_at"]) + " · " + saved["mode"])
    for col, (label, value) in zip(st.columns(4), [("目前訂單", result["order_count"]), ("目前包裹", result["package_count"]),
                        ("當日模擬同步", result["activity"]["sync_runs"]), ("當日模擬安排包裹", result["activity"]["arranged_packages"])]):
        col.metric(label, value)
    rows = [{"賣場": group["shop"], "訂單數": group["order_count"], "包裹數": group["package_count"],
             "待安排": group["states"]["READY_TO_SHIP"], "已安排": group["states"]["PROCESSED"],
             "運送中": group["states"]["SHIPPED"], "已完成": group["states"]["COMPLETED"],
             "未付款": group["states"]["UNPAID"], "已取消": group["states"]["CANCELLED"],
             "可下載文件": group["label_count"]} for group in result["groups"]]
    headers = ["賣場", "訂單數", "包裹數", "待安排", "已安排", "運送中", "已完成", "未付款", "已取消", "可下載文件"]
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch", column_config={
            k: st.column_config.TextColumn(width=110) if k == "賣場" else st.column_config.NumberColumn(width=82) for k in headers})
    else:
        st.info("目前沒有訂單。可以先到訂單作業新增範例資料。")
    st.download_button("下載日報 CSV", csv_bytes(rows, headers), "demo-daily-report.csv", "text/csv", type="primary")
    with st.expander("查看日報內容"):
        st.write("目前訂單快照依來源與本機操作狀態彙整；當日安排只計算本展示按鈕產生的作業。")
        for row in rows:
            st.write(f"{row['賣場']}：{row['訂單數']} 張訂單／{row['包裹數']} 個包裹，待安排 {row['待安排']} 包。")
