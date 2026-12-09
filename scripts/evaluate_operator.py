"""自製操作問答集：記錄真實拒答、引用及耗時，不將命中率當答案正確率。"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT, now
from app.config import load_local_config, load_settings
from app.database import connect
from app.demo_operations import seed_demo
from app.rag import ask


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--repeat-first", action="store_true")
    args = parser.parse_args()
    load_local_config()
    cases = json.loads((ROOT / "eval/operator_cases.json").read_text(encoding="utf-8"))["cases"]
    cases = cases[:args.limit] if args.limit else cases
    if args.repeat_first:
        cases = cases + [dict(cases[0], id=cases[0]["id"] + "_repeat")]
    db = connect(":memory:")
    seed_demo(db)
    records = []
    try:
        for case in cases:
            result = ask(db, case["question"], load_settings(), online=True, general=True, knowledge_scope="operator")
            hits = result["hits"]
            found = sorted({h["document_id"] for h in hits})
            selected = [h for h in hits if h["id"] in result["selected_evidence"]]
            record = dict(case, decision=result["decision"], reason=result["decision_reason"],
                          backend=result["retrieval_backend"], model_status=result["model_status"],
                          relevant_document_found=bool(set(case["expected_documents"]) & set(found)),
                          hits=[{k: h.get(k) for k in ["id", "document_id", "version", "section", "score", "cosine_distance"]} for h in hits],
                          selected_documents=sorted({h["document_id"] for h in selected}), timings=result["timings"])
            records.append(record)
            print(case["id"], record["decision"], record["model_status"], record["timings"]["seconds"]["total"], flush=True)
            report = {"generated_at": now().isoformat(), "metric": "Cosine", "cases": records,
                      "note": "Self-authored acceptance set, not independent accuracy or production latency SLA."}
            (ROOT / "eval/results-operator-live.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        db.close()


if __name__ == "__main__":
    main()
