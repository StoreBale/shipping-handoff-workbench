"""驗證獨立 n8n 日報工作流；僅使用本專案自製資料，不輸出憑證。"""
import json
import sys
from pathlib import Path
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import now
from app.config import config, load_local_config
from app.database import connect
from app.demo_operations import seed_demo, sync_demo, arrange_demo, list_demo_orders, key_of
from app.daily_report import report_payload, send_report, report_url


def main():
    load_local_config()
    db = connect(":memory:")
    try:
        empty = send_report(report_payload(db))
        assert empty["package_count"] == empty["order_count"] == 0
        seed_demo(db)
        initial = send_report(report_payload(db))
        assert (initial["order_count"], initial["package_count"], len(initial["groups"])) == (120, 121, 3)
        row = next(r for r in list_demo_orders(db) if r["workflow_state"] == "READY_TO_SHIP")
        arrange_demo(db, [key_of(row)])
        sync_demo(db)
        changed = send_report(report_payload(db))
        assert (changed["order_count"], changed["package_count"]) == (121, 122)
        assert changed["activity"] == {"sync_runs": 1, "arranged_packages": 1}
        payload = report_payload(db)
        bad_auth = requests.post(report_url(), json=payload, headers={"X-Workbench-Key": "invalid-demo-test"}, timeout=20)
        bad_body = requests.post(report_url(), json={"orders": []}, headers={"X-Workbench-Key": config("N8N_HEADER_TOKEN")}, timeout=20)
        assert bad_auth.status_code in [401, 403]
        assert bad_body.status_code == 400
        result = {"checked_at": now().isoformat(), "service": "real local n8n daily-report workflow",
                  "zero_packages": empty["package_count"], "initial_orders": initial["order_count"],
                  "initial_packages": initial["package_count"], "changed_orders": changed["order_count"],
                  "changed_packages": changed["package_count"], "activity": changed["activity"],
                  "invalid_auth_status": bad_auth.status_code, "invalid_body_status": bad_body.status_code,
                  "passed": True, "timeout_test": "mocked in pytest; no induced live outage"}
        Path("eval/results-demo-n8n-live.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
