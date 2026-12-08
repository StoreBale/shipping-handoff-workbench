"""自製 Markdown SOP 切段、固定段落 ID 與適用版本篩選。"""
import json
import re
import uuid
from app.common import ROOT, dt, now

def documents():
    chunks = []
    for path in sorted((ROOT / "sops").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        _, metadata, body = text.split("---", 2)
        meta = json.loads(metadata)
        staff_steps = meta.pop("staff_steps", None)
        if staff_steps is not None and (not isinstance(staff_steps, list) or any(not isinstance(s, str) or not s.strip() for s in staff_steps)):
            raise ValueError(f"SOP 員工步驟必須是非空文字清單：{path.name}")
        required = ["document_id", "title", "version", "shop", "logistics", "mode", "order_status", "status", "effective_from"]
        if any(not isinstance(meta.get(k), str) or not meta[k].strip() for k in required):
            raise ValueError(f"SOP metadata 缺漏或格式錯誤：{path.name}")
        if meta["mode"] not in ["*", "store", "pickup"] or (meta.get("effective_to") and dt(meta["effective_to"]) <= dt(meta["effective_from"])):
            raise ValueError(f"SOP 作業方式或生效期間錯誤：{path.name}")
        decisions = meta.get("decision_rules", {})
        if not isinstance(decisions, dict) or any(not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip() for k, v in decisions.items()):
            raise ValueError(f"SOP decision_rules 必須是有值的文字對照表：{path.name}")
        step_order = 0
        for section in re.split(r"(?m)^## ", body):
            if not section.strip():
                continue
            title, _, content = section.strip().partition("\n")
            # 每個編號步驟為一段，保留章節與完整原文。
            for i, paragraph in enumerate(re.split(r"\n(?=\d+\. )", content.strip())):
                if paragraph:
                    chunk = dict(meta, section=title, text=paragraph, source=f"sops/{path.name}", position=i, step_order=step_order)
                    if staff_steps is not None:
                        if step_order >= len(staff_steps):
                            raise ValueError(f"SOP 員工步驟與原文數量不符：{path.name}")
                        chunk["staff_text"] = staff_steps[step_order]
                    step_order += 1
                    chunk["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{meta['document_id']}:{meta['version']}:{title}:{i}"))
                    chunks.append(chunk)
        if staff_steps is not None and step_order != len(staff_steps):
            raise ValueError(f"SOP 員工步驟與原文數量不符：{path.name}")
    return chunks


def applicable(chunks, ctx, at=None):
    at = at or now()
    result = []
    for c in chunks:
        if c["status"] != "published" or dt(c["effective_from"]) > at or (c.get("effective_to") and at >= dt(c["effective_to"])):
            continue
        if any(c[k] not in ["*", ctx.get(k)] for k in ["shop", "logistics"]):
            continue
        if c.get("mode", "*") not in ["*", ctx.get("mode")]:
            continue
        if ctx.get("source_status") == "*" and c["order_status"] != "*":
            raise ValueError("適用 SOP 會依來源狀態分流，請提供訂單編號以確認來源狀態")
        if c["order_status"] not in ["*", ctx.get("source_status")]:
            continue
        result.append(c)
    # 同一文件不可同時有兩個有效版本，避免模型自行選擇。
    versions = {}
    for c in result:
        versions.setdefault(c["document_id"], set()).add(c["version"])
    overlapping = [f"{key}：{', '.join(sorted(value))}" for key, value in versions.items() if len(value) > 1]
    if overlapping:
        raise ValueError("SOP 有效版本衝突，請人工確認文件生效期間；" + "；".join(overlapping))
    return result
