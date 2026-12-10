"""員工聊天：取得條件與補問；事實交給 SQLite，SOP 交給既有 RAG 閘門。"""
import re
from copy import deepcopy
from app.common import now, dt, readable_reason, MAX_QUESTION_CHARS
from app.config import config
from app.database import orders, history
from app.demo_operations import SHOPS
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
    if operator_topic(text):
        return True
    topic = re.search(r"交班|重複匯入|重複訂單|補抓|一單多包|同單多包|結案是什麼", text)
    shipping = re.search(r"收件|交寄|沒來|備貨|門市|超商|取消|物流", text)
    return bool(topic and not shipping)


def operator_topic(text):
    """工具操作不依物流分流，不必為了查按鈕用法先填賣場與物流。"""
    if re.search(r"操作台|介面|按鈕|這個程式", text) and not logistics_topic(text):
        return True
    return bool(re.search(r"範例資料|示範資料|同步|篩選|過濾|勾選|寄件單|補抓文件|文件補抓|下載|匯出|報表|日報|作業紀錄|作業中心|出貨檢查|\bLOG\b|批次|每批|安排出貨|模擬安排|可.*安排|能.*安排|切換賣場|不同賣場|跨賣場|工作來源|切換來源|最新訂單|連線中斷|斷線|出貨失敗|重送|PROCESSED|READY_TO_SHIP|n8n", text, re.I))


def logistics_topic(text):
    return bool(re.search(r"備貨|門市|超商|收件|交寄|物流|沒來收|漏收", text))


def fact_question(text):
    if re.search(r"什麼狀態|目前狀態|現在狀態|交班狀態|內部狀態|處理中.*[嗎？?]|目前.*門檻|門檻.*多少|是否.*急單|是不是.*急單", text):
        return True
    if re.search(r"怎麼|如何|流程|步驟|什麼|印單|印好|代表|等於|處理", text):
        return False
    return bool(re.search(r"收件|交寄|交接|出貨|期限|截止|急單|狀態|結案|取消", text))


def reply(state, text, kind="clarification", choices=None, result=None, facts=None):
    return {"text": text, "kind": kind, "choices": choices or [], "result": result,
            "facts": facts, "context": deepcopy(state["context"]), "created_at": now().isoformat()}


def evidence_answer(evidence):
    """完整呈現引用，保留CSV欄位及狀態代碼，不用縮略摘要漏掉條件。"""
    parts = []
    for hit in evidence:
        text = hit["text"]
        parts.append(re.sub(r'^\d+\.\s*', '', text))
    return "\n\n".join(f"{i}. {text}" for i, text in enumerate(parts, 1))


def ask_employee(db, text, settings, previous=None, online=None, generate=True):
    state = deepcopy(previous or new_conversation())
    text = text.strip()
    if not text:
        return reply(state, "請告訴我遇到的作業問題。"), state
    if len(text) > MAX_QUESTION_CHARS:
        return reply(state, f"每次請在{MAX_QUESTION_CHARS}字內詢問一個作業問題，較長內容請拆開詢問。"), state
    rows = orders(db)
    if any(r.get("workflow_state") for r in rows):
        # 安排紀錄與來源快照分開保存；每輪重新讀取有效作業狀態。
        from app.demo_operations import list_demo_orders
        effective = {r["id"]: r for r in list_demo_orders(db, settings)}
        rows = [effective.get(r["id"], r) for r in rows]
    shops = sorted({r["shop"] for r in rows} or set(SHOPS))
    platforms = sorted({r["platform"] for r in rows})
    known_ids = {r["order_id"] for r in rows}
    known_packages = {r["package_id"].casefold() for r in rows}
    condition_tokens = {v.casefold() for v in shops + platforms + list(settings["logistics"])} | known_packages | {"711", "n8n"}
    ids = mentioned(text, known_ids, case_sensitive=True) or mentioned(text, known_ids)
    explicit_ids = re.findall(r"(?<![A-Za-z0-9_-])DEMO-\d+(?![A-Za-z0-9_-])", text, re.I)
    explicit_ids += re.findall(r"(?:訂單|單號)\s*[:：#]?\s*([A-Za-z0-9][A-Za-z0-9_-]*)", text)
    # 未知的新編號也必須換單查找，不能靜默拿上一張訂單回答。
    for match in re.finditer(r"(?<![A-Za-z0-9_-])[A-Za-z0-9][A-Za-z0-9_-]*(?![A-Za-z0-9_-])", text):
        token = match.group()
        if token.isdigit():
            # 「一次最多勾選50」是在問批次數量，不是查編號50；明確單號仍由前綴保留。
            if re.search(r"每批|最多|一次|上限", text) and operator_topic(text):
                continue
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
    logistics_question = logistics_topic(question)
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
    elif not state["awaiting"] and not logistics_question and not fact_question(question) and not re.search(r"這單|這張|同一張|原本", text):
        # 新的無條件知識題，不沿用上一張訂單去猜它的業務條件。
        state["context"] = {}
    state.update(question=question, awaiting=True)
    ctx = state["context"]
    general_operation = not ctx.get("order_id") and (operator_topic(question) or not logistics_question)
    for values, field, label in [(found_shops, "shop", "賣場"), (found_platforms, "platform", "平台"), (carriers, "logistics", "物流"), (packages, "package_id", "包裹")]:
        if general_operation:
            continue  # 比較操作入口／篩選方式，不是指定一單，不要求挑單一條件。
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
    operation = operator_topic(question) or (not ctx.get("order_id") and not logistics_question)
    if operation:
        instruction = bool(re.search(r"怎麼|如何|流程|步驟|勾選後|不同賣場|跨賣場|每批|最多|上限|會.*(?:重送|重新|再次|重複|再安排|再出貨)|失敗|為什麼|為何|什麼意思", question))
        explicit_state = bool(re.search(r"安排.*了嗎|是否已|現在.*狀態|可.*(?:下載|安排)|能.*(?:下載|安排)|有.*寄件單", question))
        is_fact = not instruction and bool(selected or explicit_state)
    if selected:
        facts = judge(selected, settings)
        if facts["category"] == "交接資料不足":
            state["awaiting"] = False
            return reply(state, "這筆資料有需要人工確認的地方：" + readable_reason(facts["reason"]) + "。", "conflict", facts=facts), state
    if selected and not is_fact and (not operation or facts["cancelled"]):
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
        workflow = selected.get("workflow_state")
        workflow_text = ""
        if workflow:
            workflow_text = f"作業狀態：{selected.get('workflow_label', workflow)}（{workflow}）。\n\n"
            if workflow == "PROCESSED":
                workflow_text += "已安排出貨，不能據此認定物流已收件或已門市交寄。\n\n"
            if re.search(r"寄件單|下載", question):
                available = bool(selected.get("label_available"))
                workflow_text += "示範寄件單：" + ("可下載 HTML，醒目標示 DEMO，非官方寄件單。" if available else "目前不可下載；請先核對作業狀態與安排紀錄。") + "\n\n"
            if re.search(r"(?:可以|能不能|可不可以|能).*?(?:安排|出貨)", question):
                workflow_text += ("此包裹目前可勾選進入模擬安排，仍須在確認畫面核對。" if workflow == "READY_TO_SHIP" else "此包裹不屬於待安排，不能再次安排出貨。") + "\n\n"
        extra = ""
        if "門檻" in question:
            extra = f"\n\n本單急單門檻為距截止 {policy(selected, settings)['urgent_hours']} 小時，依目前作業設定判斷。"
        if re.search(r"結案|處理中|交班狀態|內部狀態", question):
            records = history(db, selected["id"])
            extra += "\n\n內部處理狀態：「" + (records[0]["status"] if records else "未建立處理紀錄") + "」。內部結案不代表物流完成交接。"
        status = "" if workflow else f"目前列為「{facts['category']}」。"
        if facts['urgency'] != "—":
            status += f"期限狀態是「{facts['urgency']}」。"
        return reply(state, workflow_text + f"{evidence}\n\n" + status + extra, "facts", facts=facts), state
    use_general = operation or (selected is None and general_topic(question) and not ctx.get("logistics") and not ctx.get("shop"))
    if not use_general and selected is None:
        missing = [label for key, label in [("shop", "賣場"), ("logistics", "物流")] if not ctx.get(key)]
        if missing:
            if "賣場" in missing:
                return reply(state, "這是哪個賣場的作業？可以選賣場，或直接提供訂單編號。", choices=shops), state
            return reply(state, "使用哪一家物流？不同物流的交接方式會不同。", choices=list(settings["logistics"])), state
    if online is None:
        online = bool(config("QDRANT_URL") and (config("RAG_PROVIDER", "openai") == "ollama" or config("OPENAI_API_KEY")))
    try:
        scope = {"knowledge_scope": "operator"} if operation else {}
        result = ask(db, question, settings, **{k: ctx.get(k, "") for k in IDENTITY}, online=online, general=use_general, generate=generate, **scope)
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
        answer = evidence_answer(evidence)
        return reply(state, answer, "answer", result=result, facts=result.get("order_judgement")), state
    if decision == "reference_only":
        message = "目前只能找到可能相關的文件，還不能確認足以回答這個問題。你可以先查看下方原文，或補充情況。"
        if result.get("quick_lookup") and result["retrieval_backend"] == "qdrant":
            message = "以下是檢索到的現行原文，尚未經 AI 核對是否完整回答問題。"
        elif result["retrieval_backend"] == "local":
            message = "目前使用本機文件查詢，只提供原文參考，不產生作業建議。"
        elif result["model_status"] == "unavailable":
            message = "目前有其他問題正在整理，請稍後再問；先提供相關文件原文。" if "忙碌" in result["status"] else "問答服務暫時無法完成，先提供相關文件原文供查閱。"
        return reply(state, message, "reference", result=result, facts=result.get("order_judgement")), state
    if decision == "conflict":
        return reply(state, "資料或現行文件有不一致的地方，需要人工確認後才能繼續處理。", "conflict", result=result, facts=result.get("order_judgement")), state
    return reply(state, "找不到足夠且適用的作業依據。我不會猜測答案，請補充情況或向作業窗口確認。", "refused", result=result, facts=result.get("order_judgement")), state
