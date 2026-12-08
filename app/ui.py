"""網頁入口：環境與資料庫；各作業畫面分開維護。"""
import os
import tempfile
import streamlit as st
from app.common import ROOT, now
from app.config import config, load_local_config, load_settings
from app.database import connect
from app.orders import worklist
from app.ui_operations import today_page, import_page, handoff_page, settings_page
from app.ui_chat import chat_page


def render_app():
    st.set_page_config(page_title="出貨交接工作台", page_icon="📦", layout="wide")
    load_local_config()
    try:
        for key, value in st.secrets.to_dict().items():
            if isinstance(value, (str, int, float, bool)):
                os.environ.setdefault(key, str(value))
    except FileNotFoundError:
        pass
    public = config("APP_MODE", "public_demo") == "public_demo"
    if public:
        if "database" not in st.session_state:
            handle, path = tempfile.mkstemp(suffix=".db", prefix="shipping_demo_")
            os.close(handle)
            st.session_state.database = path
        db_path = st.session_state.database
    else:
        db_path = config("DATABASE_PATH", str(ROOT / "data/workbench.db"))
    settings = st.session_state.get("settings", load_settings())
    st.markdown("""<style>
      .stApp{background:#f6f8fa;color:#20313c}
      .block-container{padding:3rem 2.5rem;max-width:1440px}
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
      .stButton>button,.stDownloadButton>button{border-radius:8px}
      [data-testid=stSidebar] [data-testid=stRadio] label{padding:5px 0}
    </style>""", unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### 出貨交接工作台")
        st.caption("每日出貨・班別協作")
        st.divider()
        page = st.session_state.setdefault("page", "今日待辦")
        for label in ["今日待辦", "作業問答", "交班清單"]:
            if st.button(label, key="nav_" + label, type="primary" if page == label else "tertiary", width="stretch"):
                st.session_state.page = label
                st.rerun()
        st.divider()
        st.caption("管理")
        for label in ["資料匯入", "系統設定"]:
            if st.button(label, key="nav_" + label, type="primary" if page == label else "tertiary", width="stretch"):
                st.session_state.page = label
                st.rerun()
        st.divider()
        st.caption("示範資料 · 無客戶個資" if public else "內部作業環境")
        st.caption(now().strftime("%m/%d %H:%M") + " · 台北時間")
    db = connect(db_path)
    try:
        items = worklist(db, settings)
        if page == "今日待辦":
            today_page(db, items, settings)
        elif page == "作業問答":
            chat_page(db, settings)
        elif page == "交班清單":
            handoff_page(items)
        elif page == "資料匯入":
            import_page(db, public)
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
