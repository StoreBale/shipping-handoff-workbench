"""可獨立測試的 RAG 閘門：證據、衝突、相似度、模型引用。"""
import json
import math
from app.common import ROOT
from app.config import config


class EvidenceError(RuntimeError):
    """模型有回應但證據驗證不通過，不展示其產生的內容。"""


def load_policy():
    rule = json.loads((ROOT / "rag_policy.json").read_text(encoding="utf-8"))
    rule["min_score"] = float(config("RAG_MIN_SCORE", str(rule["min_score"])))
    rule["answer_min_score"] = float(config("RAG_ANSWER_MIN_SCORE", str(rule["answer_min_score"])))
    if not 0 <= rule["min_score"] <= rule["answer_min_score"] <= 1:
        raise ValueError("RAG 門檻需滿足 0 ≤ min_score ≤ answer_min_score ≤ 1")
    if not isinstance(rule["top_k"], int) or not 1 <= rule["top_k"] <= 10:
        raise ValueError("RAG top_k 必須介於 1 到 10")
    if not 0 < rule["local_min_coverage"] <= 1 or rule["local_min_overlap"] < 1:
        raise ValueError("本機關鍵字門檻設定錯誤")
    return rule


def score_band(score, rule):
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not math.isfinite(score) or not -1 <= score <= 1:
        return "invalid"
    if score < rule["min_score"]:
        return "rejected"
    if score < rule["answer_min_score"]:
        return "reference_only"
    return "answer_candidate"


def decision_conflicts(chunks):
    """由 SOP 維護者標註同一業務決策；不同現行作法不能以排名掩蓋。"""
    decisions = {}
    for chunk in chunks:
        for key, value in chunk.get("decision_rules", {}).items():
            decisions.setdefault(key, {})[chunk["document_id"]] = {
                "value": value, "title": chunk["title"], "version": chunk["version"], "source": chunk["source"]}
    return [{"rule": key, "documents": list(docs.values())} for key, docs in decisions.items()
            if len({d["value"] for d in docs.values()}) > 1]


def verify_selection(selection, hits):
    """模型只可選本次 ID，完整原文由程式取用，防止改寫及斷章取義。"""
    if not isinstance(selection, dict) or set(selection) != {"outcome", "evidence"}:
        raise EvidenceError("模型輸出不符合證據格式")
    outcome = selection["outcome"]
    evidence = selection["evidence"]
    if outcome not in ["supported", "insufficient", "conflict"] or not isinstance(evidence, list):
        raise EvidenceError("模型輸出決策或引用格式無效")
    if outcome == "insufficient":
        if evidence:
            raise EvidenceError("模型拒答卻附帶處理步驟")
        return []
    if not evidence or len(evidence) > len(hits):
        raise EvidenceError("模型沒有可驗證的完整引用")
    allowed = {h["id"]: h for h in hits}
    selected, seen = [], set()
    for item in evidence:
        if not isinstance(item, dict) or set(item) != {"chunk_id"} or not isinstance(item["chunk_id"], str):
            raise EvidenceError("模型引用欄位不正確")
        chunk = allowed.get(item["chunk_id"])
        if not chunk or item["chunk_id"] in seen:
            raise EvidenceError("模型引用不在本次證據中或重複")
        seen.add(item["chunk_id"])
        selected.append(chunk)
    if outcome == "conflict" and len(selected) < 2:
        raise EvidenceError("模型提示衝突但未提供兩段證據")
    # 專用文件優先；同一文件維持原始步驟順序，不能由模型把交班排到核對之前。
    document_order = list(dict.fromkeys(h["document_id"] for h in hits))
    selected.sort(key=lambda h: (document_order.index(h["document_id"]), h["step_order"]))
    return selected


def complete_workflows(selected, hits, candidates):
    """章節是一個人工定義的流程；缺任一步就不能宣稱流程完整。"""
    def key(chunk):
        return chunk["document_id"], chunk["version"], chunk["section"]
    workflows = list(dict.fromkeys(key(c) for c in selected))
    complete = []
    for workflow in workflows:
        required = {c["id"] for c in candidates if key(c) == workflow}
        retrieved = [h for h in hits if key(h) == workflow]
        if not required or {h["id"] for h in retrieved} != required:
            return None
        complete.extend(sorted(retrieved, key=lambda h: h["step_order"]))
    return complete


def render_evidence(hits):
    return "\n\n".join(f"{h['text']}\n\n來源：{h['title']}／{h['version']}／{h['section']}（{h['source']}）"
                        for h in hits)
