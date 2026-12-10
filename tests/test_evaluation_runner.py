"""補問沒有RAG結果是正常回覆，不得讓驗收在result:null時崩潰。"""
import json
import sys
from scripts import evaluate_operator


def test_employee_clarifications_with_null_or_missing_result(monkeypatch, tmp_path):
    source = tmp_path / "cases.json"
    output = tmp_path / "result.json"
    source.write_text(json.dumps({"cases": [
        {"id": str(i), "question": "查包裹", "evaluation_layer": "employee_chat", "expected_documents": [],
         "expected_behavior": "should_clarify"} for i in range(2)]}), encoding="utf-8")
    answers = iter([{"kind": "clarification", "text": "請提供訂單", "result": None},
                    {"kind": "clarification", "text": "請選包裹"}])
    monkeypatch.setattr(evaluate_operator, "load_local_config", lambda: None)
    def answer(*args, **kwargs):
        assert not output.exists()  # 完成全部題目後才原子發布，避免讀到半份報告。
        return next(answers), {}
    monkeypatch.setattr(evaluate_operator, "ask_employee", answer)
    monkeypatch.setattr(sys, "argv", ["evaluate_operator", "--cases", str(source), "--output", str(output)])
    evaluate_operator.main()
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["completed"] and report["planned_cases"] == 2
    assert all(row["decision"] == "clarification" and row["backend"] == "none" for row in report["cases"])
    assert [row["display_answer"] for row in report["cases"]] == ["請提供訂單", "請選包裹"]
    assert not output.with_suffix(".json.tmp").exists()
