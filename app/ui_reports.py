"""日報畫面：先展示正常作業的彙整價值，診斷細節留管理區。"""
import hashlib
import json
import streamlit as st
from app.common import now, dt
from app.demo_operations import list_demo_orders
from app.daily_report import report_payload, local_report, send_report, report_log
from app.order_import import csv_bytes
from app.ui_components import time_label


def report_page(db):
    st.title("作業日報")
    st.caption("彙整各來源訂單與今日作業量。")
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
    b.caption(f"產生方式：{mode}")
    saved = st.session_state.get("report_snapshot")
    if not saved:
        st.info("產生日報後，作業摘要會顯示在 LOG。")
        return
    if saved["fingerprint"] != fingerprint:
        st.warning("訂單或作業已變動，以下是舊快照，請重新產生。")
    result = saved["result"]
    log = report_log(result, saved["mode"])
    st.code(log, language=None, wrap_lines=True)
    rows = [{"來源": group["shop"], "訂單數": group["order_count"], "包裹數": group["package_count"],
             "待安排": group["states"]["READY_TO_SHIP"], "已安排": group["states"]["PROCESSED"],
             "運送中": group["states"]["SHIPPED"], "已完成": group["states"]["COMPLETED"],
             "未付款": group["states"]["UNPAID"], "已取消": group["states"]["CANCELLED"],
             "可下載文件": group["label_count"]} for group in result["groups"]]
    headers = ["來源", "訂單數", "包裹數", "待安排", "已安排", "運送中", "已完成", "未付款", "已取消", "可下載文件"]
    with st.expander("下載日報"):
        st.download_button("下載日報 CSV", csv_bytes(rows, headers), "daily-report.csv", "text/csv")
        st.download_button("下載日報 LOG", log, "daily-report.log", "text/plain")
