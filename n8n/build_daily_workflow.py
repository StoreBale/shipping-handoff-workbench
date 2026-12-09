"""python -m n8n.build_daily_workflow：產生可匯入的日報工作流。"""
import json
from pathlib import Path


def build():
    root = Path(__file__).parent
    workflow = {
        "name": "模擬訂單作業日報", "active": False,
        "nodes": [
            {"id": "report-hook", "name": "Demo Report Webhook", "type": "n8n-nodes-base.webhook", "typeVersion": 2,
             "position": [0, 0], "webhookId": "shipping-demo-report",
             "parameters": {"httpMethod": "POST", "path": "shipping-demo-report", "authentication": "headerAuth", "responseMode": "responseNode", "options": {}}},
            {"id": "report-group", "name": "Validate and Summarize", "type": "n8n-nodes-base.code", "typeVersion": 2,
             "position": [260, 0], "parameters": {"mode": "runOnceForAllItems", "jsCode": (root / "daily_report.js").read_text(encoding="utf-8")}},
            {"id": "report-response", "name": "Report Response", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.4,
             "position": [520, 0], "parameters": {"respondWith": "json", "responseBody": "={{ $json }}", "options": {"responseCode": "={{ $json.status }}"}}}],
        "connections": {"Demo Report Webhook": {"main": [[{"node": "Validate and Summarize", "type": "main", "index": 0}]]},
                        "Validate and Summarize": {"main": [[{"node": "Report Response", "type": "main", "index": 0}]]}},
        "settings": {"executionOrder": "v1"}, "pinData": {}, "tags": []}
    (root / "daily-report-workflow.json").write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build()
