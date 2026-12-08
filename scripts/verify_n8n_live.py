"""本機真實 n8n 的零筆、分組與認證驗收；不輸出 token。"""
import json
import sys
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import connect, import_rows, load_settings, now, worklist
from demo import demo_rows
from services import config, handoff_payload, load_local_config, send_handoff

load_local_config()
db = connect(":memory:")
try:
    import_rows(db, demo_rows(), True)
    payload = handoff_payload(worklist(db, load_settings()))
    result = send_handoff(payload)
    empty = send_handoff({"simulated": True, "generated_at": now().isoformat(), "orders": []})
    wrong_auth = requests.post(config("N8N_WEBHOOK_URL"), json=payload, headers={"X-Workbench-Key": "intentionally-wrong-test-token"}, timeout=20)
    bad_body = requests.post(config("N8N_WEBHOOK_URL"), json={"orders": []}, headers={"X-Workbench-Key": config("N8N_HEADER_TOKEN")}, timeout=20)
    assert result["count"] == len(payload["orders"])
    assert empty["count"] == 0 and empty["groups"] == []
    assert wrong_auth.status_code in [401, 403]
    assert bad_body.status_code == 400
    report = {"checked_at": now().isoformat(), "service": "real local n8n", "nonzero_count": result["count"],
              "groups": len(result["groups"]), "zero_count": empty["count"], "invalid_auth_status": wrong_auth.status_code,
              "invalid_body_status": bad_body.status_code, "passed": True}
    output = Path("eval/results-n8n-live.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
finally:
    db.close()
