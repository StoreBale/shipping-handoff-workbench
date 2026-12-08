"""用自製標記問題集檢查門檻；檢索分數不代表模型答案正確率。"""
import argparse
import json
from pathlib import Path
from app.common import ROOT, now
from app.database import connect
from app.config import load_settings
from app.shipping_rules import policy
from app.sop_documents import applicable, documents
from app.rag import ask, local_search, remote_search
from app.api import embedding_model
from app.config import config, load_local_config


def evaluate(mode):
    cases = json.loads((ROOT / "eval/rag_cases.json").read_text(encoding="utf-8"))
    chunks = documents()
    results = []
    db = connect(":memory:")
    try:
        for case in cases:
            ctx = {"shop": case["shop"], "logistics": case["logistics"], "source_status": "*"}
            ctx["mode"] = policy(ctx, load_settings())["mode"]
            candidates = applicable(chunks, ctx)
            audit = []
            if mode == "full":
                answer = ask(db, case["question"], load_settings(), shop=case["shop"], logistics=case["logistics"], online=True)
                hits, audit = answer["hits"], answer["retrieval"]
                decision = answer["decision"]
                answer_text = answer["answer"]
                status = answer["status"]
                backend = answer["retrieval_backend"]
                model_status = answer["model_status"]
                decision_reason = answer["decision_reason"]
                model_evidence = answer["model_selected_evidence"]
                final_evidence = answer["selected_evidence"]
            else:
                hits = local_search(case["question"], candidates, audit) if mode == "local" else remote_search(case["question"], candidates, audit)
                decision, answer_text = "retrieval_only", ""
                status, backend, model_status = mode, ("local" if mode == "local" else "qdrant"), "not_called"
                decision_reason, model_evidence, final_evidence = "僅評估檢索", [], []
            valid = [r["score"] for r in audit if r.get("integrity_passed")]
            results.append(dict(case, max_similarity=max(valid) if valid else None,
                                documents=list(dict.fromkeys(h["document_id"] for h in hits)),
                                relevant_document_found=bool(set(case["expected_documents"]) & {h["document_id"] for h in hits}),
                                decision=decision, answer=answer_text, status=status, retrieval_backend=backend, model_status=model_status,
                                decision_reason=decision_reason, model_selected_evidence=model_evidence, selected_evidence=final_evidence,
                                hits=[{k: h.get(k) for k in ["id", "document_id", "version", "score", "cosine_distance"]} for h in hits]))
            print(case["id"], decision, results[-1]["max_similarity"], flush=True)
    finally:
        db.close()
    sweeps = []
    if mode != "local":
        for threshold in [0.45, 0.55, 0.65, 0.75, 0.85]:
            positives = [r for r in results if r["expected_documents"]]
            negatives = [r for r in results if not r["expected_documents"]]
            accepted = lambda r: r["max_similarity"] is not None and r["max_similarity"] >= threshold
            sweeps.append({"threshold": threshold, "positive_queries_above_threshold": sum(accepted(r) for r in positives),
                           "positive_queries": len(positives), "negative_queries_above_threshold": sum(accepted(r) for r in negatives),
                           "negative_queries": len(negatives)})
    return {"generated_at": now().isoformat(), "mode": mode, "provider": config("RAG_PROVIDER", "openai"),
            "embedding_model": embedding_model(), "answer_model": config("ANSWER_MODEL"), "cases": results, "threshold_sweep": sweeps,
            "note": "小型自製驗收集，非生產準確率；檢索命中不等於答案成立。full 才會測試模型拒答，local 不含任何向量分數。"}


if __name__ == "__main__":
    load_local_config()
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["local", "retrieval", "full"], default="local")
    parser.add_argument("--output", default="artifacts/rag-evaluation.json")
    args = parser.parse_args()
    report = evaluate(args.mode)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"報告：{output}")
