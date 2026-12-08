"""網頁畫面與操作：待辦、匯入、交班、SOP、清單及設定。"""
import json
import os
import tempfile
import streamlit as st
from app.common import FIELDS, ROOT, now
from app.database import add_note, connect, history
from app.order_import import csv_bytes, import_rows, read_csv
from app.config import config, load_local_config, load_settings
from app.orders import worklist
from app.demo import demo_rows
from app.rag import ask
from app.rag_rules import load_policy
from app.handoff import handoff_payload, local_handoff, send_handoff
from app.api import request
from app.health import check_services
def render_app():
    st.set_page_config(page_title="出貨交接工作台", page_icon="📦", layout="wide")
    load_local_config()
    try:
        for key in ["RAG_PROVIDER", "OLLAMA_URL", "OPENAI_API_KEY", "EMBEDDING_MODEL", "ANSWER_MODEL", "QDRANT_URL", "QDRANT_API_KEY", "N8N_WEBHOOK_URL", "N8N_HEADER_TOKEN", "MOCK_API_URL", "APP_MODE", "DATABASE_PATH", "RAG_MIN_SCORE", "RAG_ANSWER_MIN_SCORE"]:
            if key in st.secrets:
                os.environ.setdefault(key, str(st.secrets[key]))
    except FileNotFoundError:
        pass

    public = config("APP_MODE", "public_demo") == "public_demo"
    if public:
        # 公開網站每個瀏覽器 session 獨立 DB，避免訪客互相改到交班資料。
        if "database" not in st.session_state:
            handle, path = tempfile.mkstemp(suffix=".db", prefix="shipping_demo_")
            os.close(handle)
            st.session_state.database = path
        db_path = st.session_state.database
    else:
        db_path = config("DATABASE_PATH", str(ROOT / "data/workbench.db"))
    db = connect(db_path)
    settings = st.session_state.get("settings", load_settings())

    st.markdown("<style>.block-container{padding-top:2rem}div[data-testid=stMetric]{background:#f1f5f9;border-radius:12px;padding:16px}h1{letter-spacing:-1px}</style>", unsafe_allow_html=True)
    st.title("📦 出貨交接工作台")
    st.caption("多賣場 · 多物流 · 證據判斷 · SOP 查核｜自製模擬訂單，無客戶個資")
    with st.sidebar:
        st.subheader("作業控制台")
        st.info("公開展示模式：僅允許 DEMO- 訂單" if public else "內部模式：請由部署環境限制存取")
        st.caption("Asia/Taipei · " + now().strftime("%Y/%m/%d %H:%M"))
        page = st.radio("前往", ["今日待處理", "匯入訂單", "訂單與交班", "SOP 查詢", "交班清單", "規則設定"])
        st.caption(settings["demo_setting"])
        if st.button("重新整理判斷", use_container_width=True):
            st.rerun()
        st.divider()
        st.caption("外部服務設定狀態（不代表連線成功）")
        rag_configured = config("QDRANT_URL") and (config("RAG_PROVIDER", "openai") == "ollama" or config("OPENAI_API_KEY"))
        st.write("RAG：" + (f"{config('RAG_PROVIDER', 'openai')} 已設定，查詢時驗證" if rag_configured else "未完整設定 · 可查本機原文"))
        st.write("n8n：" + ("已設定，送出時驗證" if config("N8N_WEBHOOK_URL") and config("N8N_HEADER_TOKEN") else "未完整設定 · 可本機預覽"))
        if st.button("檢查服務連線"):
            with st.spinner("檢查實際連線…"):
                st.session_state.service_health = check_services()
        if "service_health" in st.session_state:
            check = st.session_state.service_health
            st.caption("上次檢查：" + check["checked_at"])
            for name, state in check["checks"].items():
                st.caption(("✅ " if state["ok"] else "⚠️ ") + name + "：" + state["message"])

    items = worklist(db, settings)
    pending = [r for r in items if r["pending"] and not r["cancelled"] and r["internal_status"] != "已結案"]
    columns = ["shop", "order_id", "package_id", "logistics", "urgency", "category", "reason", "next_step", "effective_deadline", "deadline", "pickup_window", "internal_status", "note"]


    def table(rows):
        st.dataframe([{k: r.get(k, "") for k in columns} for r in rows], use_container_width=True, hide_index=True,
                     column_config={"shop": "賣場", "order_id": "訂單", "package_id": "包裹", "logistics": "物流", "urgency": "期限", "category": "待辦類型", "reason": "判斷原因", "next_step": "下一步", "effective_deadline": "判斷使用截止時間", "deadline": "來源截止時間", "pickup_window": "本次收件時段", "internal_status": "交班狀態", "note": "交班備註"})


    if page == "今日待處理":
        st.subheader("今日待處理")
        st.write("先看期限，再看交接證據；每個包裹各自追蹤。")
        latest = max((r["source_updated_at"] for r in items if r["source_updated_at"]), default="")
        if not latest or not latest.startswith(now().date().isoformat()):
            st.warning("資料尚未更新：未取得當天來源資料，請先匯入；不是即時訂單。")
        else:
            st.caption("最新來源更新時間：" + latest + "（不代表所有賣場均已同步）")
        for col, label, value in zip(st.columns(4), ["待處理包裹", "已逾期", "即將逾期", "交接資料不足"], [len(pending), sum(r["urgency"] == "已逾期" for r in pending), sum(r["urgency"] == "即將逾期" for r in pending), sum(r["category"] == "交接資料不足" for r in pending)]):
            col.metric(label, value)
        a, b, c = st.columns(3)
        shops = a.multiselect("賣場", sorted({r["shop"] for r in items}))
        carriers = b.multiselect("物流", sorted({r["logistics"] for r in items}))
        categories = c.multiselect("異常／待辦類型", sorted({r["category"] for r in pending}))
        visible = [r for r in pending if (not shops or r["shop"] in shops) and (not carriers or r["logistics"] in carriers) and (not categories or r["category"] in categories)]
        if not items:
            st.info("先到「匯入訂單」預覽並確認上午模擬資料，即可開始展示。")
        elif not visible:
            st.success("目前條件下沒有待處理包裹。")
        table(visible)
        cancelled_conflicts = [r for r in items if r["cancelled"] and r["category"] == "交接資料不足"]
        if cancelled_conflicts:
            with st.expander("取消訂單資料矛盾（排除待出貨，但需確認）"):
                table(cancelled_conflicts)
        st.download_button("匯出目前待辦 CSV", csv_bytes([{k: r.get(k, "") for k in columns} for r in visible]), "today.csv", "text/csv")

    elif page == "匯入訂單":
        st.subheader("匯入訂單")
        st.caption("先預覽、再寫入 SQLite；只保留欄位說明中的作業欄位。")
        source = st.radio("來源", ["上午模擬資料", "下午補抓模擬資料", "CSV", "模擬 API"], horizontal=True)
        rows = None
        if source in ["上午模擬資料", "下午補抓模擬資料"]:
            batch = "afternoon" if source.startswith("下午") else "morning"
            if st.button("載入本次模擬快照"):
                st.session_state.snapshot = {"source": source, "rows": demo_rows(batch)}
            snapshot = st.session_state.get("snapshot", {})
            if snapshot.get("source") == source:
                rows = snapshot["rows"]
            st.download_button("下載範例 CSV（今日日期）", csv_bytes(demo_rows(batch)), f"{batch}.csv", "text/csv")
        elif source == "CSV":
            upload = st.file_uploader("UTF-8 CSV（公開展示只匯入自製 DEMO- 訂單）", type="csv")
            if upload:
                try:
                    rows = read_csv(upload.getvalue())
                except (UnicodeError, ValueError) as exc:
                    st.error(f"CSV 無法讀取：{exc}")
        else:
            st.code("py mock_api.py\n# GET http://127.0.0.1:8765/orders?batch=morning")
            batch = st.selectbox("API 批次", ["morning", "afternoon"])
            if st.button("讀取模擬 API"):
                try:
                    result = request("GET", config("MOCK_API_URL", "http://127.0.0.1:8765/orders"), params={"batch": batch})
                    if result.get("simulated") is not True or not isinstance(result.get("orders"), list):
                        raise RuntimeError("API 必須回傳 simulated=true 及 orders 清單")
                    st.session_state.api_snapshot = result["orders"]
                except RuntimeError as exc:
                    st.error(str(exc))
            rows = st.session_state.get("api_snapshot")
        if rows is not None:
            if public and any(not str(r.get("order_id", "")).startswith("DEMO-") for r in rows):
                st.error("公開展示只接受 DEMO- 模擬訂單；請勿上傳真實客戶資料。")
            else:
                counts, details = import_rows(db, rows)
                st.write("匯入預覽", counts)
                st.dataframe([{k: r.get(k, "") for k in FIELDS} for r in rows], hide_index=True)
                st.dataframe(details, hide_index=True)
                if st.button("確認寫入 SQLite", type="primary"):
                    counts, details = import_rows(db, rows, commit=True)
                    st.success(f"已寫入：{counts}；交班紀錄已保留。")
                    st.session_state.pop("handoff", None)
        with st.expander("CSV 欄位說明與缺漏處理"):
            st.markdown((ROOT / "samples/FIELDS.md").read_text(encoding="utf-8"))

    elif page == "訂單與交班":
        st.subheader("訂單與交班")
        query = st.text_input("查詢訂單編號（可輸入部分）")
        matches = [r for r in items if query.lower() in r["order_id"].lower()]
        if not matches:
            st.info("訂單找不到，請確認編號或先匯入來源資料。")
        else:
            selected = st.selectbox("選擇包裹", matches, format_func=lambda r: f"{r['platform']} / {r['shop']} / {r['order_id']} / {r['package_id']}")
            table([selected])
            a, b = st.columns(2)
            with a:
                st.markdown("**來源狀態與時間證據**")
                st.json({k: selected.get(k) for k in ["source_status"] + FIELDS[6:]})
            with b:
                st.markdown("**內部處理紀錄（獨立保存）**")
                records = history(db, selected["id"])
                st.dataframe(records, hide_index=True)
                with st.form("note"):
                    status = st.selectbox("交班狀態", ["待確認", "處理中", "已結案"])
                    note = st.text_area("備註／下一班要做什麼（勿填個資）")
                    st.caption("結案只關閉內部待辦，不代表物流完成交接；此示範未實作權限控管。")
                    if st.form_submit_button("儲存交班紀錄"):
                        add_note(db, selected["id"], status, note)
                        st.session_state.pop("handoff", None)
                        st.rerun()

    elif page == "SOP 查詢":
        st.subheader("依作業條件查 SOP")
        st.write("訂單事實與出貨判斷以 SQLite 及 Python 為準。無適用證據就拒答；條件或現行文件衝突時請人工確認。")
        with st.expander("RAG 拒答與分數標準"):
            try:
                rules = load_policy()
            except (ValueError, KeyError, TypeError) as exc:
                st.error(f"RAG 規則設定錯誤，已停止查詢：{exc}")
                st.stop()
            st.write(f"Cosine similarity：低於 {rules['min_score']} 的段落拒用；候選最高分未滿 {rules['answer_min_score']} 時只供原文參考；至少一段達 {rules['answer_min_score']} 才能交給模型核對整組達檢索門檻的證據。")
            st.write("Cosine distance = 1 − similarity，距離越小越接近。相似度範圍 −1 到 1，距離範圍 0 到 2；不是答案正確機率。分數通過仍須符合適用範圍、版本與原文核對。")
            st.caption(rules["calibration_status"])
            st.write("本機模式只比對關鍵字，不顯示向量分數、不產生模型答案。模型必須引用本次檢索到的完整步驟，任何改寫、捏造引用或證據不足皆不展示答案。")
        with st.form("sop"):
            question = st.text_input("問題", "包裹已備好但物流沒來收，怎麼處理？")
            order_id = st.text_input("訂單編號（有編號時先查 SQLite）", "DEMO-001")
            a, b, c = st.columns(3)
            shop = a.selectbox("賣場（無編號時必填）", [""] + ["晴日館", "山嶼館", "木禾館"])
            logistics = b.selectbox("物流（有訂單編號時由 SQLite 決定）", [""] + list(settings["logistics"]))
            package = c.text_input("包裹識別碼（多包裹時填寫）")
            platform = st.text_input("平台（跨平台同號時填寫）")
            online = st.checkbox("使用真實 Embedding + Qdrant + 模型（會呼叫外部服務）")
            submit = st.form_submit_button("查詢適用 SOP", type="primary")
        if submit:
            try:
                with st.spinner("查詢中…"):
                    result = ask(db, question, settings, order_id.strip(), shop, logistics, package.strip(), platform.strip(), online)
                st.info(result["status"])
                labels = {"answered": "證據核對通過", "reference_only": "僅供原文參考", "refused": "無充分證據，拒答", "conflict": "資料或文件衝突，請人工確認"}
                st.write("**本次決策：" + labels[result["decision"]] + "**")
                st.caption(result["decision_reason"])
                ctx = result["context"]
                if ctx.get("id"):
                    table([r for r in items if r["id"] == ctx["id"]])
                st.write(result["answer"])
                for hit in result["hits"]:
                    with st.expander(f"{hit['title']} · {hit['version']} · {hit['section']}", expanded=True):
                        st.caption(f"來源：{hit['source']}｜生效：{hit['effective_from']}｜原文")
                        if "score" in hit:
                            st.caption(f"Cosine similarity {hit['score']:.4f}｜Cosine distance {hit['cosine_distance']:.4f}｜{hit['band']}")
                        st.text(hit["text"])
                with st.expander("本次檢索資訊"):
                    st.json({k: result[k] for k in ["context", "decision", "decision_reason", "retrieval_backend", "model_status", "policy", "candidate_count", "collection", "retrieval", "conflicts", "selected_evidence", "hits"]})
            except (ValueError, RuntimeError) as exc:
                st.warning(str(exc))

    elif page == "交班清單":
        st.subheader("異常交班清單")
        st.caption("使用全體未結案待處理包裹，不受首頁篩選影響。產生後請人工確認。")
        payload = handoff_payload(items)
        mode = st.radio("產生方式", ["本機預覽（非 n8n）", "n8n Webhook（真實連線）"], horizontal=True)
        if st.button("產生異常交班清單", type="primary"):
            st.session_state.pop("handoff", None)
            try:
                with st.spinner("產生中…"):
                    result = send_handoff(payload) if mode.startswith("n8n") else local_handoff(payload)
                st.session_state.handoff = {"result": result, "mode": mode, "snapshot": json.dumps(payload["orders"], sort_keys=True, ensure_ascii=False)}
            except RuntimeError as exc:
                st.error(str(exc))
        saved = st.session_state.get("handoff")
        if saved:
            st.info(saved["mode"])
            if saved["snapshot"] != json.dumps(payload["orders"], sort_keys=True, ensure_ascii=False):
                st.warning("判斷結果已變動，請重新產生。下列為上次快照。")
            result = saved["result"]
            st.success(f"共 {result['count']} 件｜產生時間 {result['generated_at']}")
            export = [r for group in result["groups"] for r in group["orders"]]
            st.json(result)
            st.download_button("匯出交班 CSV", csv_bytes(export), "handoff.csv", "text/csv")
            draft = "【出貨異常交班草稿，請人工確認】\n" + "\n".join(f"{g['shop']}／{g['category']}：{g['count']} 件" for g in result["groups"])
            st.text_area("通知草稿（不會自動寄送）", draft)
            st.download_button("匯出通知草稿", draft, "notification.txt")

    else:
        st.subheader("集中管理出貨規則")
        st.caption("收件日期來自包裹 pickup_date；截止時間來自來源 deadline，不由狀態字串猜測。設定僅影響本次瀏覽器工作階段；下載後替換 settings.json 才會隨部署保存。")
        text = st.text_area("物流對照、收件時段、急單門檻與賣場覆寫", json.dumps(settings, ensure_ascii=False, indent=2), height=450)
        st.code('{"shop":"晴日館","logistics":"新竹物流","urgent_hours":3,"pickup_start":"13:00","pickup_end":"15:00","deadline_time":"17:00"}')
        st.caption("賣場與物流專用設定放入 overrides 陣列。mode 只接受 pickup 或 store。選填 deadline_time 會覆寫來源截止日期的時分；來源沒有截止日期時仍標示期限待確認。來源原值會保留。")
        if st.button("套用本次展示設定"):
            try:
                from app.validation import validate_settings
                candidate = json.loads(text)
                validate_settings(candidate)
                st.session_state.settings = candidate
                st.rerun()
            except (ValueError, KeyError, TypeError) as exc:
                st.error(f"設定無法套用：{exc}")
        st.download_button("下載目前設定", json.dumps(settings, ensure_ascii=False, indent=2), "settings.json")

    db.close()
