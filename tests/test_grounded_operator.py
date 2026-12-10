"""影子操作策略：原文、真實返回範圍與完整流程；不呼叫外部服務。"""
from copy import deepcopy
from unittest.mock import patch

import pytest

from app.chat import evidence_answer
from app.config import load_settings
from app.database import connect
from app.rag import ask
from app.rag_cache import selection_key
from app.rag_rules import load_policy, operator_context, query_terms


def chunk(name="operator_pick", step=1, score=.8, **changes):
    value = dict(id=f"{name}-{step}", document_id=name, version="1.0", title="跨頁勾選包裹",
                 section="勾選與保留", text=f"{step}. 跨頁勾選包裹後，返回原頁確認已選包裹。",
                 staff_text="只確認勾選。", shop="*", logistics="*", mode="*", order_status="*",
                 source="synthetic.md", step_order=step, score=score, cosine_distance=1-score,
                 band="answer_candidate" if score >= .6 else "reference_only")
    value.update(changes)
    return value


def policy(**changes):
    value = dict(min_score=.55, answer_min_score=.6, operator_strategy="grounded",
                 operator_answer_min_score=.6, local_min_overlap=2, local_min_coverage=.2, top_k=5)
    value.update(changes)
    return value


def audit(*rows, valid=True):
    return [dict(id=row["id"], score=row["score"], integrity_passed=valid) for row in rows]


def run(rows, hits=None, retrieval=None, question="跨頁勾選包裹", **rules):
    return operator_context(question, rows if hits is None else hits, rows,
                            audit(*rows) if retrieval is None else retrieval, policy(**rules))


def test_query_terms_remove_question_fillers_keep_business_words():
    terms = query_terms("請問如何跨頁勾選包裹？")
    assert {"跨頁", "勾選", "包裹"} <= terms
    assert not {"請問", "如何"} & terms


def test_true_original_business_words_and_complete_flow_are_accepted():
    rows = [chunk(step=2, score=.58), chunk(step=1, score=.7)]
    display, model, checks = run(rows)
    assert [row["step_order"] for row in model] == [1, 2]
    assert {row["id"] for row in display} == {row["id"] for row in rows}
    assert checks[0]["accepted"] and checks[0]["complete"]


@pytest.mark.parametrize("field", ["aliases", "staff_text"])
def test_aliases_and_staff_summary_cannot_replace_original_business_evidence(field):
    row = chunk(title="下載文件", section="列印", text="1. 開啟列印設定。",
                **{field: ["跨頁勾選包裹"] if field == "aliases" else "跨頁勾選包裹"})
    _, model, checks = run([row])
    assert model == [] and not checks[0]["accepted"]


def test_wrong_workflow_high_vector_score_cannot_become_answer():
    row = chunk(score=.99, title="下載寄件單", section="瀏覽器列印", text="1. 開啟 HTML 文件列印。")
    _, model, checks = run([row])
    assert model == [] and checks[0]["overlap"] == 0


@pytest.mark.parametrize("retrieval_kind", ["not_returned", "bad_integrity", "unknown_id", "invalid_score"])
def test_missing_or_unverified_neighbour_cannot_complete_flow(retrieval_kind):
    first, second = chunk(), chunk(step=2, score=.3)
    retrieval = []
    if retrieval_kind == "bad_integrity":
        retrieval = audit(second, valid=False)
    elif retrieval_kind == "unknown_id":
        retrieval = [dict(id="not-a-current-id", score=.8, integrity_passed=True)]
    elif retrieval_kind == "invalid_score":
        retrieval = [dict(id=second["id"], score=float("nan"), integrity_passed=True)]
    _, model, checks = run([first, second], hits=[first], retrieval=retrieval)
    assert model == [] and not checks[0]["complete"]


def test_low_score_verified_returned_neighbour_is_context_not_independent_anchor():
    first, second = chunk(score=.7), chunk(step=2, score=.3)
    display, model, _ = run([first, second], hits=[first], retrieval=audit(first, second))
    assert len(model) == len(display) == 2
    assert model[0]["band"] == "answer_candidate"
    assert model[1]["band"] == "workflow_context" and model[1]["score"] == .3
    assert run([second], hits=[], retrieval=audit(second))[1] == []


def test_same_document_other_section_cannot_fill_missing_neighbour():
    first, missing = chunk(), chunk(step=2, score=.3)
    other = chunk(step=3, section="下載寄件單", score=.9)
    _, model, checks = run([first, missing, other], hits=[first, other], retrieval=audit(first, other))
    assert first["id"] not in {row["id"] for row in model}
    assert not next(row for row in checks if row["section"] == first["section"])["complete"]


def test_top_k_never_splits_a_model_workflow():
    big = [chunk("operator_big", step=i) for i in range(1, 4)]
    small = [chunk("operator_small", step=i, score=.7) for i in range(1, 3)]
    _, model, _ = run(big + small, top_k=4)
    assert {row["id"] for row in model} == {row["id"] for row in big}
    assert len(model) <= 4
    assert run(big, top_k=2)[1] == []


def test_specific_scope_precedes_higher_generic_coverage_and_score():
    generic = chunk("operator_generic", score=.99)
    specific = chunk("operator_specific", score=.65, shop="晴日館")
    _, model, _ = run([generic, specific])
    assert [row["document_id"] for row in model] == ["operator_specific", "operator_generic"]


def test_original_word_coverage_precedes_vector_score_within_same_scope():
    weak = chunk("operator_weak", score=.99, title="包裹", section="勾選", text="1. 選包裹。")
    strong = chunk("operator_strong", score=.65)
    _, model, _ = run([weak, strong])
    assert model[0]["document_id"] == "operator_strong"


@pytest.mark.parametrize("score,accepted", [(.599999, False), (.6, True), (.600001, True)])
def test_anchor_boundary_uses_unrounded_score(score, accepted):
    assert bool(run([chunk(score=score)])[1]) is accepted


def test_at_least_two_business_terms_and_coverage_are_both_required():
    row = chunk(title="包裹", section="其他", text="1. 列印。")
    assert run([row], question="包裹")[1] == []
    row = chunk(title="包裹 跨頁", section="其他", text="1. 列印。")
    assert run([row], question="包裹 跨頁 零售 優惠 稅額 合約 賠償 退款 取消 收件 配送 地址 電話 客戶 店員 費用")[1] == []


def test_grounded_output_preserves_second_subquestion_and_baseline_keeps_staff_summary():
    rows = [chunk(text="1. 跨頁勾選後需確認包裹。", staff_text="只確認勾選。"),
            chunk(step=2, text="2. 若已取消則不能下載；READY_TO_SHIP 需先安排。", staff_text="確認完成。")]
    grounded = evidence_answer(rows, grounded=True)
    assert "跨頁勾選" in grounded and "若已取消則不能下載" in grounded and "需先安排" in grounded
    assert "READY_TO_SHIP" not in grounded and "待安排" in grounded
    baseline = evidence_answer(rows)
    assert "只確認勾選" in baseline and "確認完成" in baseline
    assert "若已取消" not in baseline


@pytest.mark.parametrize("scope,expected", [("operator", "answered"), ("shipping", "reference_only")])
def test_grounded_policy_is_only_applied_to_operator_scope(monkeypatch, scope, expected):
    monkeypatch.setenv("RAG_OPERATOR_STRATEGY", "grounded")
    monkeypatch.setenv("RAG_OPERATOR_ANSWER_MIN_SCORE", ".6")
    row = chunk(score=.65, band="reference_only")
    def retrieve(question, candidates, audit_rows):
        audit_rows.extend(audit(row))
        return [row]
    db = connect(":memory:")
    try:
        with patch("app.rag.documents", return_value=[row]), patch("app.rag.applicable", return_value=[row]), \
             patch("app.rag.remote_search", side_effect=retrieve), \
             patch("app.rag.summarize", return_value=("supported", [row])) as model:
            result = ask(db, "跨頁勾選包裹", load_settings(), online=True, general=True, knowledge_scope=scope)
        assert result["decision"] == expected
        assert model.call_count == (1 if scope == "operator" else 0)
        assert result["policy"]["answer_min_score"] == (.6 if scope == "operator" else .75)
    finally:
        db.close()


def test_baseline_remains_default_and_policy_changes_invalidate_cache(monkeypatch):
    monkeypatch.delenv("RAG_OPERATOR_STRATEGY", raising=False)
    monkeypatch.delenv("RAG_OPERATOR_ANSWER_MIN_SCORE", raising=False)
    baseline = load_policy()
    assert baseline["operator_strategy"] == "baseline" and baseline["answer_min_score"] == .75
    key = lambda rule: selection_key("跨頁勾選包裹", [chunk()], {"model": "synthetic"}, {}, "核對證據", rule)
    grounded = deepcopy(baseline)
    grounded.update(operator_strategy="grounded", operator_answer_min_score=.6)
    assert key(grounded) != key(baseline)
    changed = dict(grounded, operator_answer_min_score=.65)
    assert key(changed) != key(grounded)
