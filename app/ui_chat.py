"""員工聊天畫面；檢索細節收在查核資訊內。"""
import streamlit as st
from app.chat import ask_employee, new_conversation, evidence_answer
from app.sop_documents import applicable, documents
from app.ui_components import time_label
from app.rag_runtime import query_runtime, snapshot
from app.common import MAX_QUESTION_CHARS


def render_reply(message):
    st.markdown(message["text"])
    ctx = message.get("context", {})
    if ctx.get("order_id"):
        labels = [ctx['order_id'] + " · " + ctx.get('package_id', '包裹待確認')]
        labels.extend(ctx[k] for k in ["shop", "logistics"] if ctx.get(k))
        st.caption("本次查詢：" + " ／ ".join(labels))
    facts = message.get("facts")
    if facts:
        st.caption(f"出貨截止：{time_label(facts.get('effective_deadline'))} · 來源更新：{time_label(facts.get('source_updated_at'))}")
    result = message.get("result")
    if not result:
        return
    hits = result.get("display_evidence", result["hits"])
    sources = list(dict.fromkeys(f"{h['title']} v{h['version']}" for h in hits))
    if sources:
        st.caption(("依據：" if message["kind"] == "answer" else "相關文件：") + "、".join(sources))
        with st.expander("來源資訊" if message["kind"] == "answer" else "查看相關文件原文", expanded=bool(result.get("quick_lookup"))):
            shown = set()
            for hit in hits:
                section = (hit["document_id"], hit["version"], hit["section"])
                if section not in shown:
                    st.markdown(f"**{hit['title']} · v{hit['version']} · {hit['section']}**")
                    st.caption("來源：" + hit["source"] + " · 生效：" + time_label(hit["effective_from"]))
                    shown.add(section)
                if message["kind"] != "answer":
                    st.write(hit["text"])
    with st.expander("檢索與耗時"):
        condition = result["context"]
        if result.get("knowledge_scope") == "operator":
            st.caption("範圍：本展示的通用操作文件")
        else:
            st.caption("賣場：" + condition.get("shop", "未指定") + " ／ 物流：" + condition.get("logistics", "未指定"))
        backend = result["retrieval_backend"]
        st.caption("查詢方式：" + {"qdrant": "向量檢索", "local": "本機文件", "none": "未執行檢索"}.get(backend, backend))
        rule = result.get("policy", {})
        if backend == "qdrant":
            minimum, answer = rule.get("min_score", .55), rule.get("answer_min_score", .75)
            st.caption(f"Cosine 相似度越高越接近；距離 = 1 − 相似度。檢索門檻 {minimum:.2f}（距離 ≤ {1-minimum:.2f}），作答錨點 {answer:.2f}（距離 ≤ {1-answer:.2f}）。分數不代表答案正確率。")
            st.caption("每個操作流程至少一段達作答門檻，且必要步驟完整；無證據拒答，條件衝突請人工確認。")
        for hit in result.get("hits", []):
            if "score" in hit:
                cited = "已引用" if hit["id"] in result.get("selected_evidence", []) else "未引用"
                st.caption(f"{hit['title']} v{hit['version']} · {hit['section']} · 相似度 {hit['score']:.3f} · 距離 {hit['cosine_distance']:.3f} · {cited}")
        timing = result.get("timings", message.get("timings", {}))
        seconds = timing.get("seconds", {})
        if seconds:
            st.caption(" · ".join(f"{label} {seconds[key]:.2f} 秒" for key, label in [("embedding", "問題向量"), ("qdrant", "向量查詢"), ("model", "模型整理"), ("total", "本次總計")] if key in seconds))
            if timing.get("cache_hit"):
                st.caption("使用已驗證的文件選擇快取；本次已重新查詢訂單、檢索並核對適用條件，未重新呼叫作答模型。")


@st.dialog("操作手冊", width="large")
def show_manual():
    st.caption("直接查閱目前生效的操作原文，未使用AI。")
    try:
        chunks = applicable([c for c in documents() if c["document_id"].startswith("operator_")],
                            {"shop": "*", "logistics": "*", "mode": "*", "source_status": "*"})
    except ValueError:
        st.error("操作文件格式或版本需要維護人員確認。")
        return
    choices = list(dict.fromkeys(c["document_id"] for c in chunks))
    if not choices:
        st.info("目前沒有已生效的操作文件。")
        return
    labels = {c["document_id"]: c["title"] + " · v" + c["version"] for c in chunks}
    category = st.selectbox("主題分類", ["全部主題"] + sorted({c.get("category", "其他") for c in chunks}), key="manual_category")
    if category != "全部主題":
        choices = [key for key in choices if any(c["document_id"] == key and c.get("category", "其他") == category for c in chunks)]
    initial = choices.index("operator_demo_scope") if "operator_demo_scope" in choices else 0
    selected = st.selectbox("想看哪個操作", choices, index=initial, format_func=lambda key: labels[key], key="manual_document")
    selected_chunks = sorted([c for c in chunks if c["document_id"] == selected], key=lambda c: c["step_order"])
    for section in dict.fromkeys(c["section"] for c in selected_chunks):
        st.markdown("#### " + section)
        st.markdown(evidence_answer([c for c in selected_chunks if c["section"] == section]))


def chat_page(db, settings):
    a, manual, b = st.columns([4, 1.2, 1])
    a.title("操作問答")
    if manual.button("操作手冊", width="stretch"):
        show_manual()
    if b.button("新對話", width="stretch"):
        st.session_state.chat_messages = []
        st.session_state.conversation = new_conversation()
        st.rerun()
    if st.session_state.get("chat_messages"):
        st.caption("依本次訂單與適用文件回答。")
    messages = st.session_state.setdefault("chat_messages", [])
    state = st.session_state.setdefault("conversation", new_conversation())
    prompt = None
    review_index = None
    if not messages:
        with st.container(border=True):
            st.markdown("#### 想知道怎麼操作？")
            st.write("輸入操作問題，或提供訂單編號查詢狀態。")
            for col, example in zip(st.columns(3), ["勾選包裹後怎麼安排出貨？", "下載寄件單會再次安排出貨嗎？", "DEMO-002 目前狀態是什麼？"]):
                if col.button(example, width="stretch"):
                    prompt = example
    for i, message in enumerate(messages):
        with st.chat_message(message["role"], avatar=":material/person:" if message["role"] == "user" else ":material/support_agent:"):
            if message["role"] == "user":
                st.write(message["text"])
            else:
                render_reply(message)
                if i == len(messages) - 1 and (message.get("result") or {}).get("model_status") == "deferred":
                    if st.button("AI 核對", key=f"review_{i}", help="呼叫目前設定的模型核對證據；雲端 API 依用量計費。"):
                        prompt = messages[i - 1]["text"]
                        review_index = i
                if i == len(messages) - 1 and message.get("choices"):
                    columns = st.columns(min(len(message["choices"]), 4))
                    for j, choice in enumerate(message["choices"]):
                        if columns[j % len(columns)].button(choice, key=f"choice_{i}_{j}", width="stretch"):
                            prompt = choice
    typed = st.chat_input("詢問操作方式或訂單狀態…", max_chars=MAX_QUESTION_CHARS)
    prompt = typed or prompt
    if prompt:
        if review_index is None:
            messages.append({"role": "user", "text": prompt})
            with st.chat_message("user", avatar=":material/person:"):
                st.write(prompt)
        with st.status("確認訂單與查詢條件…", expanded=False) as status:
            try:
                mode = st.session_state.get("rag_mode", "快速查詢")
                offline = mode == "本機文件查詢"
                with query_runtime(progress=lambda label: status.update(label=label)) as timing:
                    answer, state = ask_employee(db, prompt, settings, state, online=False if offline else None,
                                                 generate=review_index is not None or mode == "自動連線")
                    answer["timings"] = snapshot(timing)
            except (ValueError, RuntimeError) as exc:
                answer = {"text": "目前無法完成查詢，請稍後再試或查閱本機文件。", "kind": "unavailable", "choices": [], "context": state["context"], "error": str(exc)}
            status.update(label="查詢完成", state="complete")
        if review_index is None:
            messages.append(dict(answer, role="assistant"))
        else:
            messages[review_index] = dict(answer, role="assistant")
        st.session_state.conversation = state
        st.rerun()
