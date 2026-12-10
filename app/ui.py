"""網頁入口：環境與資料庫；各作業畫面分開維護。"""
import os
import tempfile
import streamlit as st
from app.common import now
from app.config import load_local_config, load_settings
from app.database import connect
from app.ui_settings import settings_page
from app.ui_operator import operator_page
from app.ui_reports import report_page
from app.ui_chat import chat_page
from app.ui_jobs import jobs_page


def render_app():
    st.set_page_config(page_title="電商訂單操作台", page_icon="📦", layout="wide")
    load_local_config()
    try:
        for key, value in st.secrets.to_dict().items():
            if isinstance(value, (str, int, float, bool)):
                os.environ.setdefault(key, str(value))
    except FileNotFoundError:
        pass
    # 此版本固定為展示：每個瀏覽器工作階段使用獨立模擬資料庫。
    if "database" not in st.session_state:
        handle, path = tempfile.mkstemp(suffix=".db", prefix="shipping_demo_")
        os.close(handle)
        st.session_state.database = path
    db_path = st.session_state.database
    settings = st.session_state.get("settings", load_settings())
    st.markdown("""<style>
      .stApp{background:#f6f8fa;color:#20313c}
      .block-container{padding:2rem 2rem;max-width:1440px}
      [data-testid=stSidebar]{background:#fff;border-right:1px solid #e6ebef;min-width:230px;max-width:230px}
      [data-testid=stSidebar] .stMainBlockContainer{padding:2rem 1.3rem}
      [data-testid=stSidebar] hr{margin:1rem 0}
      h1{font-size:1.85rem!important;letter-spacing:-.04em;font-weight:700!important}
      h2{font-size:1.3rem!important}h3{font-size:1.12rem!important}
      [data-testid=stMetric]{background:#fff;border:1px solid #e4eaf0;border-radius:12px;padding:16px 20px}
      [data-testid=stMetricValue]{font-size:1.9rem}
      [data-testid=stChatMessage]{background:#fff;border:1px solid #e6ebef;border-radius:12px;padding:16px}
      [data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]){background:transparent;border:0;padding:6px 16px}
      [data-testid=stChatMessageAvatarUser]{background:#e7edf3;color:#4b6375}
      [data-testid=stChatMessageAvatarAssistant]{background:#ddf2ec;color:#087e70}
      [data-testid=stChatInput]{border-radius:12px}
      [data-testid=stCaptionContainer]{color:#596e7b}
      .stButton>button,.stDownloadButton>button{border-radius:8px}
      [data-testid=stSidebar] [data-testid=stRadio] label{padding:5px 0}
    </style>""", unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### 電商訂單操作台")
        st.caption("訂單、文件與操作問答")
        st.divider()
        page = st.session_state.setdefault("page", "訂單作業")
        for label in ["訂單作業", "作業中心", "操作問答", "作業日報"]:
            if st.button(label, key="nav_" + label, type="primary" if page == label else "tertiary", width="stretch"):
                st.session_state.page = label
                st.rerun()
        st.divider()
        st.caption("管理")
        for label in ["系統設定"]:
            if st.button(label, key="nav_" + label, type="primary" if page == label else "tertiary", width="stretch"):
                st.session_state.page = label
                st.rerun()
        st.divider()
        with st.expander("關於此作品"):
            st.caption("使用自製訂單，未串接蝦皮或 Momo 正式 API。安排作業不會實際出貨；下載文件不可實際交寄。")
            st.caption("AI 問答與 n8n 日報依服務連線狀態運作。此網址依賴主機運行，工作階段資料不作正式保存。")
        st.caption(now().strftime("%m/%d %H:%M") + " · 台北時間")
    db = connect(db_path)
    try:
        if page == "訂單作業":
            operator_page(db, settings)
        elif page == "操作問答":
            chat_page(db, settings)
        elif page == "作業日報":
            report_page(db)
        elif page == "作業中心":
            jobs_page(db)
        else:
            settings_page(settings)
        if st.session_state.get("rendered_page") != page:
            # 只在切換工作區時回頁首；表單與聊天重跑保留原本的捲動位置。
            # 固定程式碼，不插入使用者輸入。
            st.html("""<script>requestAnimationFrame(() => {
                document.querySelector('[data-testid="stMain"]').scrollTo(0, 0);
            });</script>""", unsafe_allow_javascript=True)
            st.session_state.rendered_page = page
    finally:
        db.close()
