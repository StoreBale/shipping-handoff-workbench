# 設定檔與Secrets

[config.py](../../app/config.py)讀取後端設定。環境變數優先；CLI的load_local_config讀本機.streamlit/secrets.toml且不覆蓋已存在環境值，網站亦讀Streamlit Secrets。

| 檔案 | 內容與用途 |
|---|---|
| settings.json | SQLite證據守門使用的物流對照、示範時段與門檻；無網頁編輯表單 |
| rag_policy.json | Cosine門檻、top_k、本機比對、校準狀態 |
| .streamlit/config.toml | 主題及Streamlit顯示設定，無機密 |
| .streamlit/secrets.toml | 主機維護環境的私有API設定，不入Git |
| .env | RAG Compose與服務初始化私有金鑰 |
| web/.env | 網站容器的後端網址及憑證 |
| web/tunnel/.env | Named Tunnel的TUNNEL_TOKEN |
| n8n/.env | n8n加密金鑰，與volume成對備份 |

## 重要變數

RAG_PROVIDER、OLLAMA_URL、EMBEDDING_MODEL、ANSWER_MODEL、QDRANT_URL／API_KEY、N8N_REPORT_WEBHOOK_URL、N8N_HEADER_TOKEN。RAG_MIN_SCORE／RAG_ANSWER_MIN_SCORE覆寫政策，RAG_CACHE_ENABLED可關閉快取。

ANSWER_PROVIDER 未填時沿用 RAG_PROVIDER；可獨立設定 ollama 或 openai，只改證據判讀模型，不改 Embedding。可保留原本 bge-m3 與 Qdrant，另指定 ANSWER_PROVIDER、ANSWER_MODEL 和私有 OPENAI_API_KEY。此混合設定僅通過無金鑰測試，尚未做真實雲端考核，不能宣稱會提高準確率。

## 如何調整

員工展示模式在session切換；settings.json由維護者管理，不透過已退休的物流規則編輯表單。維護者改web/.env後需重建或重新建立網站容器，使新環境生效。改Embedding／SOP需重索引，不只是重啟。

scripts/configure_web.py首次將本機設定轉為Docker Desktop內部位址，不覆寫已存在的web/.env。scripts/bootstrap_services.py只供主機初次建置或復原，不是訪客啟動程式；不應對既有n8n重產加密金鑰。

## 驗證

scripts/check_services.py實際驗證後端。公開文件只放example值；提交前核對Git沒有.env、secrets.toml、資料庫或私有匯入JSON。
