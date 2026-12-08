"""員工聊天畫面；檢索細節收在查核資訊內。"""
import streamlit as st
from app.chat import ask_employee, new_conversation
from app.ui_components import time_label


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
        st.caption("依據：" + "、".join(sources))
        with st.expander("查看引用原文" if message["kind"] == "answer" else "查看相關文件原文"):
            for hit in hits:
                st.markdown(f"**{hit['title']} · v{hit['version']} · {hit['section']}**")
                st.write(hit["text"])
                st.caption("來源：" + hit["source"] + " · 生效：" + time_label(hit["effective_from"]))
    with st.expander("本次查詢條件"):
        condition = result["context"]
        st.caption("賣場：" + condition.get("shop", "未指定") + " ／ 物流：" + condition.get("logistics", "未指定"))
        st.caption("查詢方式：" + ("向量檢索" if result["retrieval_backend"] == "qdrant" else "本機文件"))
        for hit in hits:
            if "score" in hit:
                st.caption(f"{hit['title']} v{hit['version']} · 相似度 {hit['score']:.3f} · 距離 {hit['cosine_distance']:.3f}")


def chat_page(db, settings):
    a, b = st.columns([5, 1])
    a.title("作業問答")
    if b.button("新對話", width="stretch"):
        st.session_state.chat_messages = []
        st.session_state.conversation = new_conversation()
        st.rerun()
    if st.session_state.get("chat_messages"):
        st.caption("依本次訂單與適用文件回答。")
    messages = st.session_state.setdefault("chat_messages", [])
    state = st.session_state.setdefault("conversation", new_conversation())
    prompt = None
    if not messages:
        with st.container(border=True):
            st.markdown("#### 今天遇到什麼狀況？")
            st.write("直接描述問題或提供訂單編號。缺少條件時，我會接著問你。")
            for col, example in zip(st.columns(3), ["包裹備好了，物流沒來收怎麼辦？", "DEMO-002 交寄了嗎？", "交班要留下哪些紀錄？"]):
                if col.button(example, width="stretch"):
                    prompt = example
    for i, message in enumerate(messages):
        with st.chat_message(message["role"], avatar=":material/person:" if message["role"] == "user" else ":material/support_agent:"):
            if message["role"] == "user":
                st.write(message["text"])
            else:
                render_reply(message)
                if i == len(messages) - 1 and message.get("choices"):
                    columns = st.columns(min(len(message["choices"]), 4))
                    for j, choice in enumerate(message["choices"]):
                        if columns[j % len(columns)].button(choice, key=f"choice_{i}_{j}", width="stretch"):
                            prompt = choice
    typed = st.chat_input("輸入問題或訂單編號，例如：DEMO-001 物流沒來收怎麼處理？")
    prompt = typed or prompt
    if prompt:
        messages.append({"role": "user", "text": prompt})
        with st.spinner("確認訂單與適用文件…", show_time=True):
            try:
                offline = st.session_state.get("rag_mode") == "本機文件查詢"
                answer, state = ask_employee(db, prompt, settings, state, online=False if offline else None)
            except (ValueError, RuntimeError) as exc:
                answer = {"text": "目前無法完成查詢，請稍後再試或查閱本機文件。", "kind": "unavailable", "choices": [], "context": state["context"], "error": str(exc)}
        messages.append(dict(answer, role="assistant"))
        st.session_state.conversation = state
        st.rerun()
