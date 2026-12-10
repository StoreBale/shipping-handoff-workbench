"""auto ship 作業中心的網頁模擬版：歷史報表與可查閱的 LOG。"""
import json
import streamlit as st
from app.demo_operations import activity_log
from app.order_import import csv_bytes
from app.ui_components import time_label


def jobs_page(db):
    st.title("作業中心")
    st.caption("保留已完成的本機操作與當次快照；完成不代表每個包裹都已出貨，請核對逐包結果。")
    jobs = activity_log(db)
    if not jobs:
        st.info("尚無作業紀錄，請先新增範例或執行訂單作業。")
        return
    source = st.selectbox("工作來源", ["全部來源"] + sorted({j["shop"] for j in jobs if j["shop"] != "全部來源"}))
    jobs = [j for j in jobs if source == "全部來源" or j["shop"] == source]
    st.dataframe([{"編號": j["id"], "來源": j["shop"], "作業": j["kind"], "狀態": "本機操作完成",
                   "時間": time_label(j["created_at"])} for j in jobs], hide_index=True, width="stretch")
    job = st.selectbox("查看作業", jobs, format_func=lambda j: f"#{j['id']} · {j['shop']} · {j['kind']} · {time_label(j['created_at'])}")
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
