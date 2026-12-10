"""自製操作問答集：記錄真實拒答、引用及耗時，不將命中率當答案正確率。"""
import argparse
import json
import os
import sys
from time import perf_counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT, now
from app.config import load_local_config, load_settings
from app.database import connect
from app.demo_operations import seed_demo
from app.rag import ask
from app.chat import ask_employee, evidence_answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--repeat-first", action="store_true")
    parser.add_argument("--cases", default="eval/operator_cases.json")
    parser.add_argument("--output", default="eval/results-operator-live.json")
    parser.add_argument("--answer-min-score", type=float)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--operator-strategy", choices=["baseline", "grounded", "parent"])
    parser.add_argument("--thinking", action="store_true")
    parser.add_argument("--top-k", type=int)
    parser.add_argument("--offset", type=int, default=0)
    args = parser.parse_args()
    load_local_config()
    if args.answer_min_score is not None:
        os.environ["RAG_ANSWER_MIN_SCORE"] = str(args.answer_min_score)
        os.environ["RAG_OPERATOR_ANSWER_MIN_SCORE"] = str(args.answer_min_score)
    if args.operator_strategy:
        os.environ["RAG_OPERATOR_STRATEGY"] = args.operator_strategy
    if args.thinking:
        os.environ["ANSWER_THINKING"] = "1"
    if args.top_k is not None:
        os.environ["RAG_TOP_K"] = str(args.top_k)
    if args.no_cache:
        os.environ["RAG_CACHE_ENABLED"] = "0"
    cases = json.loads((ROOT / args.cases).read_text(encoding="utf-8"))["cases"]
    cases = cases[args.offset:]
    cases = cases[:args.limit] if args.limit else cases
    if not cases:
        parser.error("沒有可評估的題目")
    if args.repeat_first:
        cases = cases + [dict(cases[0], id=cases[0]["id"] + "_repeat")]
    db = connect(":memory:")
    seed_demo(db)
    records = []
    try:
        for case in cases:
            started = perf_counter()
            message = None
            if case.get("evaluation_layer") == "employee_chat":
                message, _ = ask_employee(db, case["question"], load_settings(), online=True)
                result = message.get("result") or {"decision": message["kind"], "decision_reason": message["text"], "hits": [],
                    "selected_evidence": [], "retrieval_backend": "none", "model_status": "not_called", "timings": {"seconds": {"total": round(perf_counter()-started, 4)}}}
            else:
                result = ask(db, case["question"], load_settings(), online=True, general=True, knowledge_scope="operator")
            hits = result["hits"]
            found = sorted({h["document_id"] for h in hits})
            selected = [h for h in hits if h["id"] in result["selected_evidence"]]
            order = {key: i for i, key in enumerate(result["selected_evidence"])}
            selected.sort(key=lambda h: order[h["id"]])
            record = dict(case, decision=result["decision"], reason=result["decision_reason"],
                          backend=result["retrieval_backend"], model_status=result["model_status"],
                          relevant_document_found=bool(set(case["expected_documents"]) & set(found)),
                          hits=[{k: h.get(k) for k in ["id", "document_id", "version", "section", "score", "cosine_distance", "band"]} for h in hits],
                          selected_documents=sorted({h["document_id"] for h in selected}),
                          display_answer=message["text"] if message else (evidence_answer(selected, True) if result["decision"] == "answered" else None),
                          evidence=[{k: h.get(k) for k in ["document_id", "version", "section", "text", "staff_text"]} for h in selected],
                          policy=result.get("policy"), operator_relevance=result.get("operator_relevance", []), timings=result["timings"])
            records.append(record)
            print(case["id"], record["decision"], record["model_status"], record["timings"]["seconds"]["total"], flush=True)
            report = {"generated_at": now().isoformat(), "metric": "Cosine", "source_cases": args.cases, "cases": records,
                      "offset": args.offset, "planned_cases": len(cases), "completed": len(records) == len(cases),
                      "note": "Self-authored acceptance set, not independent accuracy or production latency SLA."}
            (ROOT / args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        db.close()


if __name__ == "__main__":
    main()
