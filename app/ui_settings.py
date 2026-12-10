"""目前網站的問答、日報與服務狀態設定。"""
import streamlit as st
from app.health import check_services
from app.rag_rules import load_policy
from app.ui_components import time_label


def settings_page(settings):
    st.title("系統設定")
    st.caption("展示資料與作業都存於本機 SQLite；此版本沒有真實蝦皮 API 憑證或出貨連線。")
    a, b = st.columns(2)
    rag_modes = ["自動連線", "本機文件查詢"]
    st.session_state.rag_mode = a.selectbox("操作問答模式", rag_modes,
        index=rag_modes.index(st.session_state.get("rag_mode", "自動連線")), key="rag_mode_widget")
    report_modes = ["本機預覽", "n8n 工作流"]
    st.session_state.report_service = b.selectbox("日報產生方式", report_modes,
        index=report_modes.index(st.session_state.get("report_service", "本機預覽")), key="report_mode_widget")
    st.caption("連線模式使用後端設定；查詢不會安排出貨，日報不會寄送通知。")
    if st.button("檢查服務連線"):
        with st.spinner("檢查向量、模型與日報工作流…"):
            st.session_state.service_health = check_services()
    check = st.session_state.get("service_health")
    if check:
        st.caption("上次檢查 " + time_label(check["checked_at"]))
        for name, status in check["checks"].items():
            (st.success if status["ok"] else st.warning)(name + "：" + status["message"])
    with st.expander("問答證據與分數規則"):
        st.json(load_policy())
        st.write("向量相似度不是正確率。版本、適用條件、原文與完整流程都須通過核對；資料不足只提供原文或拒答。")
        st.caption("本機模型仍可能漏答混合問題的部分子題；引用存在不代表整題正確。請一次詢問一個流程，必要時直接查閱操作手冊。")
    with st.expander("本次聊天檢索紀錄"):
        for message in st.session_state.get("chat_messages", []):
            result = message.get("result")
            if result:
                st.caption(time_label(message["created_at"]) + " · " + result["decision"])
                st.json(result)
            elif message.get("error"):
                st.warning(message["error"])
