"""無 n8n 服務也能用 Node 執行實際 workflow Code 節點。"""
import json
from pathlib import Path
import shutil
import subprocess
import pytest
from app.common import now


def run_code(body):
    if not shutil.which("node"):
        pytest.skip("Node 未安裝，n8n Code 契約需在有 Node 的環境測試")
    workflow = json.loads(Path("n8n/handoff-workflow.json").read_text(encoding="utf-8"))
    code = workflow["nodes"][1]["parameters"]["jsCode"]
    assert code == Path("n8n/group.js").read_text(encoding="utf-8")
    script = "const body = " + json.dumps(body, ensure_ascii=False) + "; const $input = {first: () => ({json: {body}})}; const run = () => {" + code + "}; process.stdout.write(JSON.stringify(run()[0].json));"
    completed = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(completed.stdout)


def test_workflow_zero_and_validation():
    result = run_code({"simulated": True, "generated_at": now().isoformat(), "orders": []})
    assert result["status"] == 200 and result["count"] == 0 and result["groups"] == []
    assert result["generated_at"].endswith("+08:00")
    assert run_code({"orders": []})["status"] == 400


def test_workflow_group_and_duplicate():
    row = dict(platform="模擬平台", shop="晴日館", order_id="DEMO-1", package_id="P1", logistics="7-11", category="待門市交寄", reason="無證據", next_step="交寄", internal_status="待確認", deadline="", note="")
    body = {"simulated": True, "generated_at": now().isoformat(), "orders": [row, dict(row, package_id="P2")]}
    result = run_code(body)
    assert result["count"] == 2 and result["groups"][0]["count"] == 2
    body["orders"].append(row)
    assert run_code(body)["status"] == 400
