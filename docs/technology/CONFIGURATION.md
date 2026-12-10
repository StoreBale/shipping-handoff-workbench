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

ANSWER_PROVIDER 未填時沿用 RAG_PROVIDER；可獨立設定 ollama 或 openai，只改證據判讀模型，不改 Embedding。可保留原本 bge-m3 與 Qdrant，另指定 ANSWER_PROVIDER、ANSWER_MODEL 和私有 OPENAI_API_KEY。此混合設定已完成真實雲端呼叫與本機向量驗收，見[結果](../../eval/results-cloud-acceptance.json)；連線成功不能保證回答正確率。

## 如何調整

員工展示模式在session切換；settings.json由維護者管理，不透過已退休的物流規則編輯表單。維護者改web/.env後需重建或重新建立網站容器，使新環境生效。改Embedding／SOP需重索引，不只是重啟。

scripts/configure_web.py首次將本機設定轉為Docker Desktop內部位址，不覆寫已存在的web/.env。scripts/bootstrap_services.py只供主機初次建置或復原，不是訪客啟動程式；不應對既有n8n重產加密金鑰。

## 驗證

scripts/check_services.py實際驗證後端。公開文件只放example值；提交前核對Git沒有.env、secrets.toml、資料庫或私有匯入JSON。


## 網站的OpenAI API key放哪裡

目前Docker網站只需編輯專案的web/.env；不要填在GitHub、n8n節點、settings.json或聊天視窗。該檔已被Git及Docker建置排除，執行時只交給後端容器。

```dotenv
RAG_PROVIDER=ollama
EMBEDDING_MODEL=bge-m3
ANSWER_PROVIDER=openai
ANSWER_MODEL=gpt-6-luna
OPENAI_API_KEY=在這裡貼入自己的API_key
```

其他OLLAMA_URL、QDRANT_URL、QDRANT_API_KEY與n8n設定保持原值。在[OpenAI API Keys](https://platform.openai.com/api-keys)建立自己的key後，填在既有OPENAI_API_KEY=後，不重複新增同名行。只告知維護者已填好，不傳key內容。

存檔後，在專案根目錄的Terminal執行：

```powershell
docker compose -f web/compose.yaml up -d --no-deps web
```

這會重新建立網站容器以載入新環境，不需重建向量，也不會停止獨立n8n。網站工作階段可能重設。若希望每題都交給雲端核對，在系統設定將操作問答模式設為自動連線；快速查詢則仍要按AI核對才呼叫計費API。

只有填設定不等於API已通過；還需實際提問確認速度、有效引用及拒答。系統設定檢查不會自動呼叫計費模型。本機Python／CLI另讀.streamlit/secrets.toml，網站web/.env不會自動同步到CLI，兩者不可混用主機網址。
