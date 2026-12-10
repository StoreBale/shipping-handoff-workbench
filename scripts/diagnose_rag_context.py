"""固定正確證據診斷G：刻意略過R，不當作端到端RAG或獨立準確率。"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT, now
from app.config import load_local_config
from app.api import answer_signature
from app.rag import summarize
from app.rag_rules import EvidenceError
from app.chat import evidence_answer
from app.rag_runtime import query_runtime, snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="eval/results-context-diagnostic.json")
    args = parser.parse_args()
    load_local_config()
    os.environ["RAG_CACHE_ENABLED"] = "0"
    source = ROOT / "eval/frozen_context_cases.json"
    cases = json.loads(source.read_text(encoding="utf-8"))["cases"]
    signature = answer_signature()
    model = {k: signature[k] for k in ["provider", "model", "revision", "options"]}
    records = []
    for case in cases:
        with query_runtime() as timing:
            try:
                outcome, selected = summarize(case["question"], case["context"])
                record = dict(case, outcome=outcome, selected_ids=[h["id"] for h in selected],
                              display_answer=evidence_answer(selected) if outcome == "supported" else None,
                              expected_outcome_matched=outcome == case["expected_outcome"])
            except (RuntimeError, EvidenceError) as exc:
                record = dict(case, outcome="unavailable_or_invalid", error=str(exc), expected_outcome_matched=False)
            record["timings"] = snapshot(timing)
        records.append(record)
        report = {"checked_at": now().isoformat(), "kind": "G-only fixed-correct-context diagnostic; R intentionally bypassed",
                  "model": model, "context_file_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                  "completed": len(records) == len(cases), "cases": records,
                  "note": "Development diagnostic, not independent acceptance. Matching outcome still needs semantic review. No cloud service is claimed verified unless actually called."}
        (ROOT / args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(case["id"], record["outcome"], record["timings"]["seconds"]["total"], flush=True)


if __name__ == "__main__":
    main()
