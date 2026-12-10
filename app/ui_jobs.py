"""auto ship 作業中心的網頁模擬版：歷史報表與可查閱的 LOG。"""
import json
import streamlit as st
from app.demo_operations import activity_log
from app.order_import import csv_bytes
from app.ui_components import time_label

KIND_LABELS = {"新增範例": "載入訂單", "模擬同步": "同步訂單", "模擬安排": "安排出貨",
               "補抓示範寄件單": "補抓寄件單", "匯入模擬CSV": "匯入訂單"}


def jobs_page(db):
    st.title("作業中心")
    st.caption("查看各次作業保存的報表；安排完成不代表物流已收件。")
    jobs = activity_log(db)
    if not jobs:
        st.info("尚無作業紀錄，請先載入訂單或執行訂單作業。")
        return
    source_column, job_column = st.columns([1, 3])
    source = source_column.selectbox("工作來源", ["全部來源"] + sorted({j["shop"] for j in jobs if j["shop"] != "全部來源"}))
    jobs = [j for j in jobs if source == "全部來源" or j["shop"] == source]
    job = job_column.selectbox("查看作業", jobs, format_func=lambda j:
        f"#{j['id']} · {j['shop']} · {KIND_LABELS.get(j['kind'], j['kind'])} · {time_label(j['created_at'])}")
    report = job["summary"].get("report_rows", [])
    if report:
        st.dataframe(report, hide_index=True, width="stretch")
    else:
        st.info("這筆紀錄沒有保存逐包報表。")
    st.download_button("下載本次作業報表", csv_bytes(report, ["來源", "平台", "訂單", "包裹", "狀態", "物流", "結果"]),
                       f"operation-{job['id']}.csv", "text/csv")
    with st.expander("查看 LOG"):
        st.json({k: v for k, v in job.items() if k != "summary"} | {"summary": {k: v for k, v in job["summary"].items() if k != "report_rows"}})
        st.download_button("下載作業 LOG", json.dumps(job, ensure_ascii=False, indent=2), f"operation-{job['id']}.json", "application/json")
