"""只分析真實檢索的原始分數與完整流程，不呼叫模型、不改正式政策。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT, now
from app.config import load_local_config
from app.sop_documents import documents, applicable
from app.rag import remote_search, specificity
from app.rag_rules import load_policy, score_band, complete_workflows


def main():
    load_local_config()
    cases = json.loads((ROOT / "eval/operator_cases.json").read_text(encoding="utf-8"))["cases"]
    candidates = applicable([c for c in documents() if c["document_id"].startswith("operator_")],
                            {"shop": "*", "logistics": "*", "mode": "*", "source_status": "*"})
    indexed = {c["id"]: c for c in candidates}
    records = []
    policy = load_policy()
    for case in cases:
        audit = []
        remote_search(case["question"], candidates, audit)
        raw = [a for a in audit if a.get("integrity_passed")]
        scores = sorted(raw, key=lambda a: a["score"], reverse=True)
        trials = []
        for threshold in [.60, .65, .70, .75]:
            rule = dict(policy, answer_min_score=threshold)
            hits = [dict(indexed[a["id"]], score=a["score"], band=score_band(a["score"], rule))
                    for a in raw if a["score"] >= rule["min_score"]]
            hits = sorted(hits, key=lambda h: (specificity(h), h["band"] == "answer_candidate", h["score"]), reverse=True)[:rule["top_k"]]
            eligible = [h for h in hits if h["band"] == "answer_candidate" and complete_workflows([h], hits, candidates) is not None]
            trials.append({"anchor": threshold, "model_eligible": bool(eligible),
                           "expected_workflow_eligible": any(h["document_id"] in case["expected_documents"] for h in eligible)})
        records.append(dict(case, raw_max_score=scores[0]["score"] if scores else None,
                            raw_top=[{"document_id": indexed[a["id"]]["document_id"], "section": indexed[a["id"]]["section"],
                                      "score": a["score"], "distance": 1-a["score"]} for a in scores[:5]], trials=trials))
        print(case["id"], records[-1]["raw_max_score"], flush=True)
    summary = []
    for threshold in [.60, .65, .70, .75]:
        eligible = lambda r: next(t for t in r["trials"] if t["anchor"] == threshold)["model_eligible"]
        summary.append({"anchor": threshold, "positive_eligible": sum(eligible(r) for r in records if r["expected_documents"]),
                        "negative_eligible": sum(eligible(r) for r in records if not r["expected_documents"])})
    report = {"checked_at": now().isoformat(), "kind": "calibration retrieval only; no model answers", "summary": summary, "cases": records,
              "note": "Eligibility is not correctness. Do not use the independent holdout to choose a threshold."}
    (ROOT / "eval/results-calibration-retrieval.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
