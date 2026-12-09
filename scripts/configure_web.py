"""一次建立 Docker 網站的私有連線設定；不覆寫既有檔、不輸出金鑰。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import ROOT
from app.config import config, load_local_config


def main():
    target = ROOT / "web/.env"
    if target.exists():
        print("web/.env 已存在，保留目前設定。")
        return
    load_local_config()
    names = ["RAG_PROVIDER", "OLLAMA_URL", "EMBEDDING_MODEL", "ANSWER_MODEL", "QDRANT_URL", "QDRANT_API_KEY",
             "N8N_WEBHOOK_URL", "N8N_REPORT_WEBHOOK_URL", "N8N_HEADER_TOKEN", "OPENAI_API_KEY"]
    rows = []
    for name in names:
        value = config(name)
        if not value:
            continue
        if name.endswith("_URL"):
            value = value.replace("http://127.0.0.1:", "http://host.docker.internal:").replace("http://localhost:", "http://host.docker.internal:")
        if "\n" in value or "\r" in value:
            raise ValueError("設定不可包含換行")
        rows.append(name + "=" + value)
    target.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("網站私有連線設定已建立；未輸出金鑰。")


if __name__ == "__main__":
    main()
