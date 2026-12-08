"""修改 group.js 後重新產生可匯入 workflow。"""
import json
from pathlib import Path

folder = Path(__file__).parent
workflow = {
    "name": "模擬出貨異常交班",
    "nodes": [
        {"id": "webhook", "name": "Handoff Webhook", "type": "n8n-nodes-base.webhook", "typeVersion": 2,
         "position": [0, 0], "webhookId": "shipping-handoff-demo",
         "parameters": {"httpMethod": "POST", "path": "shipping-handoff", "authentication": "headerAuth", "responseMode": "responseNode", "options": {}}},
        {"id": "group", "name": "Validate and Group", "type": "n8n-nodes-base.code", "typeVersion": 2,
         "position": [260, 0], "parameters": {"mode": "runOnceForAllItems", "jsCode": (folder / "group.js").read_text(encoding="utf-8")}},
        {"id": "respond", "name": "Respond", "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.4,
         "position": [520, 0], "parameters": {"respondWith": "json", "responseBody": "={{ $json }}", "options": {"responseCode": "={{ $json.status }}"}}}
    ],
    "connections": {"Handoff Webhook": {"main": [[{"node": "Validate and Group", "type": "main", "index": 0}]]},
                    "Validate and Group": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]}},
    "settings": {"executionOrder": "v1"}, "active": False,
    "pinData": {}, "tags": []
}
(folder / "handoff-workflow.json").write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
