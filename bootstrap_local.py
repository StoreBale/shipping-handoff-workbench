"""建立本機服務機密及匯入檔；不覆蓋既有設定、不輸出金鑰。"""
import json
import argparse
import secrets
import shutil
from pathlib import Path
from app.common import ROOT


def bootstrap(configure_local=False):
    env = ROOT / ".env"
    if not env.exists():
        values = {key: secrets.token_urlsafe(32) for key in ["QDRANT_API_KEY", "N8N_ENCRYPTION_KEY", "N8N_HEADER_TOKEN"]}
        env.write_text("\n".join(f"{k}={v}" for k, v in values.items()) + "\n", encoding="utf-8")
    values = dict(line.split("=", 1) for line in env.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#"))
    # n8n 有自己的部署設定；保留既有加密金鑰，才能讀取原 credentials。
    n8n_env = ROOT / "n8n/.env"
    if not n8n_env.exists():
        n8n_env.write_text(f'N8N_ENCRYPTION_KEY={values["N8N_ENCRYPTION_KEY"]}\n', encoding="utf-8")
    folder = ROOT / "data/local-services"
    folder.mkdir(parents=True, exist_ok=True)
    credentials = [{"id": "shipping-demo-header", "name": "Shipping Demo Header Auth", "type": "httpHeaderAuth",
                    "data": {"name": "X-Workbench-Key", "value": values["N8N_HEADER_TOKEN"]}}]
    (folder / "credentials.json").write_text(json.dumps(credentials), encoding="utf-8")
    workflow = json.loads((ROOT / "n8n/handoff-workflow.json").read_text(encoding="utf-8"))
    workflow["id"] = "shipping-demo-handoff"
    workflow["nodes"][0]["credentials"] = {"httpHeaderAuth": {"id": "shipping-demo-header", "name": "Shipping Demo Header Auth"}}
    (folder / "workflow.json").write_text(json.dumps(workflow, ensure_ascii=False), encoding="utf-8")
    report = json.loads((ROOT / "n8n/daily-report-workflow.json").read_text(encoding="utf-8"))
    report["id"] = "shipping-demo-daily-report"
    report["nodes"][0]["credentials"] = {"httpHeaderAuth": {"id": "shipping-demo-header", "name": "Shipping Demo Header Auth"}}
    (folder / "daily-report-workflow.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    secret_file = ROOT / ".streamlit/secrets.toml"
    if not secret_file.exists() or configure_local:
        if secret_file.exists() and not (folder / "secrets.before-local.toml").exists():
            shutil.copy2(secret_file, folder / "secrets.before-local.toml")
        secret_file.write_text(
            'APP_MODE = "public_demo"\n'
            'RAG_PROVIDER = "ollama"\n'
            'OLLAMA_URL = "http://127.0.0.1:11434"\n'
            'EMBEDDING_MODEL = "bge-m3"\n'
            'ANSWER_MODEL = "qwen3:1.7b"\n'
            'QDRANT_URL = "http://127.0.0.1:6333"\n'
            f'QDRANT_API_KEY = "{values["QDRANT_API_KEY"]}"\n'
            'N8N_WEBHOOK_URL = "http://127.0.0.1:5678/webhook/shipping-handoff"\n'
            'N8N_REPORT_WEBHOOK_URL = "http://127.0.0.1:5678/webhook/shipping-demo-report"\n'
            f'N8N_HEADER_TOKEN = "{values["N8N_HEADER_TOKEN"]}"\n', encoding="utf-8")
    print("本機機密與匯入檔已就緒（未輸出金鑰；明確切換設定時先備份既有 Secrets）。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--configure-local", action="store_true", help="明確切換到本機服務設定，先備份既有 Secrets")
    bootstrap(parser.parse_args().configure_local)
