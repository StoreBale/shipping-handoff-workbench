"""員工聊天：取得條件與補問；事實交給 SQLite，SOP 交給既有 RAG 閘門。"""
import re
from copy import deepcopy
from app.common import now, dt, readable_reason
from app.config import config
from app.database import orders, history
from app.demo import demo_rows
from app.rag import ask
from app.shipping_rules import judge, policy

IDENTITY = ["order_id", "package_id", "platform", "shop", "logistics"]


def new_conversation():
    return {"context": {}, "question": "", "awaiting": False}


def mentioned(text, values, case_sensitive=False):
    found = []
    for value in sorted(set(values), key=len, reverse=True):
        if not value:
            continue
        left = r"(?<![A-Za-z0-9_-])" if value[0].isascii() else ""
        right = r"(?![A-Za-z0-9_-])" if value[-1].isascii() else ""
        if re.search(left + re.escape(value) + right, text, 0 if case_sensitive else re.I):
            found.append(value)
    return found


def general_topic(text):
    topic = re.search(r"交班|重複匯入|重複訂單|補抓|一單多包|同單多包|結案是什麼", text)
    shipping = re.search(r"收件|交寄|沒來|備貨|門市|超商|取消|物流", text)
    return bool(topic and not shipping)


def fact_question(text):
    if re.search(r"什麼狀態|目前狀態|現在狀態|交班狀態|內部狀態|處理中.*[嗎？?]|目前.*門檻|門檻.*多少|是否.*急單|是不是.*急單", text):
        return True
    if re.search(r"怎麼|如何|流程|步驟|什麼|印單|印好|代表|等於|處理", text):
        return False
    return bool(re.search(r"收件|交寄|交接|出貨|期限|截止|急單|狀態|結案|取消", text))


def reply(state, text, kind="clarification", choices=None, result=None, facts=None):
    return {"text": text, "kind": kind, "choices": choices or [], "result": result,
            "facts": facts, "context": deepcopy(state["context"]), "created_at": now().isoformat()}


def ask_employee(db, text, settings, previous=None, online=None):
    state = deepcopy(previous or new_conversation())
    text = text.strip()
    if not text:
        return reply(state, "請告訴我遇到的作業問題。"), state
    rows = orders(db)
    shops = sorted({r["shop"] for r in rows} or {r["shop"] for r in demo_rows()})
    platforms = sorted({r["platform"] for r in rows})
    known_ids = {r["order_id"] for r in rows}
    known_packages = {r["package_id"].casefold() for r in rows}
    condition_tokens = {v.casefold() for v in shops + platforms + list(settings["logistics"])} | known_packages | {"711"}
    ids = mentioned(text, known_ids, case_sensitive=True) or mentioned(text, known_ids)
    explicit_ids = re.findall(r"(?<![A-Za-z0-9_-])DEMO-\d+(?![A-Za-z0-9_-])", text, re.I)
    explicit_ids += re.findall(r"(?:訂單|單號)\s*[:：#]?\s*([A-Za-z0-9][A-Za-z0-9_-]*)", text)
    # 未知的新編號也必須換單查找，不能靜默拿上一張訂單回答。
    for match in re.finditer(r"(?<![A-Za-z0-9_-])[A-Za-z0-9][A-Za-z0-9_-]*(?![A-Za-z0-9_-])", text):
        token = match.group()
        if token.isdigit():
            before, after = text[:match.start()], text[match.end():]
            if before.endswith((":", "/", ".")) or after.startswith((":", "/", ".")) or re.match(r"\s*(小時|分鐘|天|點|時|分|件|包|個|筆|元|年|月|日|秒)", after):
                continue
        is_id = token.isdigit() or any(c.isdigit() for c in token) and any(c.isalpha() for c in token)
        if is_id and not re.fullmatch(r"P\d+", token, re.I) and token.casefold() not in condition_tokens:
            explicit_ids.append(token)
    resolved_ids = []
    for value in ids + explicit_ids:
        variants = sorted(v for v in known_ids if v.casefold() == value.casefold())
        options = [value] if value in known_ids else variants or [value]
        for option in options:
            if option not in resolved_ids:
                resolved_ids.append(option)
    ids = resolved_ids
    found_shops = mentioned(text, shops)
    found_platforms = mentioned(text, platforms)
    carriers = mentioned(text, settings["logistics"])
    if not carriers and re.search(r"小七|(?<!\d)711(?!\d)", text) and "7-11" in settings["logistics"]:
        carriers = ["7-11"]
    packages = mentioned(text, {r["package_id"] for r in rows})
    if not packages:
        packages = re.findall(r"(?<![A-Za-z0-9])P\d+(?![A-Za-z0-9])", text, re.I)
    has_question = bool(re.search(r"[？?]|怎麼|如何|嗎|什麼|幾點|多久|狀態|截止|期限", text))
    residual = text
    for value in ids + found_shops + found_platforms + carriers + packages:
        residual = re.sub(re.escape(value), "", residual, flags=re.I)
    residual = re.sub(r"這是|物流|賣場|平台|包裹|訂單|單號|我|在|用|要查|請查|請問|查|是|的|[\s？?，,。:：]", "", residual)
    question = state["question"] if state["awaiting"] and (not has_question or not residual) else text
    if not state["awaiting"]:
        question = text
    if len(ids) > 1:
        state.update(context={}, question=question, awaiting=True)
        return reply(state, "一次先確認一張訂單。你要查哪一張？", choices=ids), state
    if ids:
        # 明確換單時不攜帶上一單的賣場、物流或包裹。
        state["context"] = {"order_id": ids[0]}
    elif not state["awaiting"] and (found_shops or carriers) and not re.search(r"這單|這張|同一張|原本", text):
        state["context"] = {}
    elif not state["awaiting"] and general_topic(text) and not re.search(r"這單|這張|同一張|原本", text):
        state["context"] = {}
    state.update(question=question, awaiting=True)
    ctx = state["context"]
    for values, field, label in [(found_shops, "shop", "賣場"), (found_platforms, "platform", "平台"), (carriers, "logistics", "物流"), (packages, "package_id", "包裹")]:
        if len(values) > 1:
            return reply(state, f"你提到了多個{label}，請先指定這次要確認的{label}。", choices=values), state
        if values:
            ctx[field] = values[0]
    selected = None
    if ctx.get("order_id"):
        matches = [r for r in rows if r["order_id"] == ctx["order_id"]]
        if not matches:
            state.update(context={}, awaiting=False)
            return reply(state, "找不到這張訂單。請確認編號，或先匯入今天的訂單。", "not_found"), state
        for field in ["platform", "shop", "package_id"]:
            if ctx.get(field):
                matches = [r for r in matches if r[field].casefold() == ctx[field].casefold()]
        if not matches:
            return reply(state, "訂單與你提供的賣場、平台或包裹對不上，請重新確認。", "conflict"), state
        if len(matches) > 1:
            for field, label in [("platform", "平台"), ("shop", "賣場"), ("package_id", "包裹")]:
                options = sorted({r[field] for r in matches})
                if len(options) > 1:
                    return reply(state, f"{ctx['order_id']} 有多個{label}，你要查哪一個？", choices=options), state
        selected = matches[0]
        if carriers and carriers[0] != selected["logistics"]:
            # SQLite 訂單條件不被聊天覆寫。清掉衝突條件，讓下一輪可明確補充。
            ctx.pop("logistics", None)
            return reply(state, f"這張訂單記錄的物流是「{selected['logistics']}」，與你提到的「{carriers[0]}」不同。請先確認；我不會變更訂單資料。", "conflict"), state
        ctx.update({k: selected[k] for k in IDENTITY})
    is_fact = fact_question(question)
    if selected:
        facts = judge(selected, settings)
        if facts["category"] == "交接資料不足":
            state["awaiting"] = False
            return reply(state, "這筆資料有需要人工確認的地方：" + readable_reason(facts["reason"]) + "。", "conflict", facts=facts), state
    if selected and not is_fact:
        if facts["cancelled"] or facts["category"] == "已完成交接":
            state["awaiting"] = False
            message = "這張訂單已取消，已排除待出貨，不建議繼續安排交寄或催收。" if facts["cancelled"] else "這個包裹已有實際交接紀錄，已完成交接。"
            return reply(state, message + "如需查一般流程，請另問賣場與物流的作業方式。", "facts", facts=facts), state
    if is_fact and selected is None:
        return reply(state, "請提供訂單編號，我才能確認實際狀態與出貨期限。"), state
    if selected and is_fact:
        state["awaiting"] = False
        evidence = "目前尚未取得實際交接紀錄。"
        if facts["category"] == "已完成交接":
            field, label = ("collected_at", "物流收件") if selected.get("collected_at") else ("dropped_at", "門市交寄")
            evidence = f"{selected['package_id']} 已有實際交接紀錄：{label} {dt(selected[field]).strftime('%m/%d %H:%M')}。"
        if facts["cancelled"]:
            evidence = "這張訂單已取消，已排除待出貨。"
        extra = ""
        if "門檻" in question:
            extra = f"\n\n本單急單門檻為距截止 {policy(selected, settings)['urgent_hours']} 小時，依目前作業設定判斷。"
        if re.search(r"結案|處理中|交班狀態|內部狀態", question):
            records = history(db, selected["id"])
            extra += "\n\n內部處理狀態：「" + (records[0]["status"] if records else "待確認") + "」。內部結案不代表物流完成交接。"
        status = f"目前列為「{facts['category']}」。"
        if facts['urgency'] != "—":
            status += f"期限狀態是「{facts['urgency']}」。"
        return reply(state, f"{evidence}\n\n" + status + extra, "facts", facts=facts), state
    use_general = selected is None and general_topic(question) and not ctx.get("logistics") and not ctx.get("shop")
    if not use_general and selected is None:
        missing = [label for key, label in [("shop", "賣場"), ("logistics", "物流")] if not ctx.get(key)]
        if missing:
            if "賣場" in missing:
                return reply(state, "這是哪個賣場的作業？可以選賣場，或直接提供訂單編號。", choices=shops), state
            return reply(state, "使用哪一家物流？不同物流的交接方式會不同。", choices=list(settings["logistics"])), state
    if online is None:
        online = bool(config("QDRANT_URL") and (config("RAG_PROVIDER", "openai") == "ollama" or config("OPENAI_API_KEY")))
    try:
        result = ask(db, question, settings, **{k: ctx.get(k, "") for k in IDENTITY}, online=online, general=use_general)
    except ValueError as exc:
        message = str(exc)
        conflict = "衝突" in message
        return reply(state, message, "conflict" if conflict else "clarification"), state
    state["awaiting"] = False
    decision = result["decision"]
    if decision == "answered":
        chosen = set(result["selected_evidence"])
        evidence = [h for h in result["hits"] if h["id"] in chosen]
        rank = {value: i for i, value in enumerate(result["selected_evidence"])}
        evidence.sort(key=lambda h: rank[h["id"]])
        result["display_evidence"] = deepcopy(evidence)
        answer = "\n\n".join(f"{i}. {re.sub(r'^\d+\.\s*', '', h.get('staff_text', h['text']))}" for i, h in enumerate(evidence, 1))
        return reply(state, answer, "answer", result=result, facts=result.get("order_judgement")), state
    if decision == "reference_only":
        message = "目前只能找到可能相關的文件，還不能確認足以回答這個問題。你可以先查看下方原文，或補充情況。"
        if result["retrieval_backend"] == "local":
            message = "目前使用本機文件查詢，只提供原文參考，不產生作業建議。"
        elif result["model_status"] == "unavailable":
            message = "問答服務暫時無法完成，先提供相關文件原文供查閱。"
        return reply(state, message, "reference", result=result, facts=result.get("order_judgement")), state
    if decision == "conflict":
        return reply(state, "資料或現行文件有不一致的地方，需要人工確認後才能繼續處理。", "conflict", result=result, facts=result.get("order_judgement")), state
    return reply(state, "找不到足夠且適用的作業依據。我不會猜測答案，請補充情況或向作業窗口確認。", "refused", result=result, facts=result.get("order_judgement")), state
