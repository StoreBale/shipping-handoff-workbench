# 電商訂單操作台 · AI 使用助手

參考既有 auto ship 的日常操作，做成可安全介紹的 **Python＋Streamlit＋SQLite 模擬展示版**：新增範例、同步、篩選勾選、核對安排、取得示範文件，再由 RAG 回答操作問題、n8n 彙整作業日報。

不把一般出貨包裝成大量異常。這個作品展示的是：**如何在既有作業工具旁加入有來源的使用助手與流程自動化。** 所有訂單、商品、金額與物流作業都是自製模擬，沒有收件人姓名、電話或地址，也沒有真實平台出貨連線。

[原始碼](https://github.com/StoreBale/shipping-handoff-workbench) · [測試](https://github.com/StoreBale/shipping-handoff-workbench/actions) · [驗收紀錄](docs/TEST_RESULTS.md) · [介面審查](docs/UI_REVIEW.md)

![訂單作業展示](docs/images/today.png)

## 三個工作區

| 工作區 | 可以做什麼 | 面試介紹重點 |
|---|---|---|
| 訂單作業 | 一鍵新增、模擬同步、篩選勾選、確認安排、下載示範寄件單、匯出與作業紀錄 | 實際流程、精確選取、狀態與資料庫交易 |
| 操作問答 | 問勾選限制、下載會否重送、同步與作業紀錄；查某包裹目前狀態 | 真實 RAG、來源引用、無證據拒答 |
| 作業日報 | 依賣場整理訂單數、包裹數、目前狀態及當日模擬作業，匯出 CSV | Python 提供事實，n8n 驗證及分組 |

## 開網站使用

桌機已建好Docker環境時，依[部署說明](docs/DEPLOYMENT.md)設定一次網站容器與Cloudflare Tunnel，之後直接開公開網址；不需要每次執行檔案。固定網址的首次登入／網域操作及更新方式也在該文件。

## 本機開發與離線備援

已建好環境：雙擊 `start_demo.cmd`，開啟 [本機網站](http://127.0.0.1:8501)。PyCharm 選 `.venv\Scripts\python.exe`，右鍵執行 `run_pycharm.py`。詳見 [PyCharm 說明](docs/PYCHARM.md)。

新電腦需先安裝 Python 3.13，連線執行一次：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\start_demo.cmd
```

環境安裝好後，訂單模擬操作、SQLite、HTML 示範文件及本機 SOP 原文查詢可獨立運作。真實 RAG 與 n8n 依當次實際連線狀態展示，不能把本機原文查詢稱為向量回答。

## 三分鐘走一次

1. 首頁按 **新增範例資料**：三個中性賣場，30 張訂單、31 個包裹，其中 DEMO-002 有 P1/P2。重複按不增加重複訂單。
2. 選賣場，篩選並勾選兩包。按 **核對並模擬安排**，對話框列出精確編號，再按 **確認模擬安排**。每批最多 50 個同賣場包裹；切換賣場清除勾選。
3. 到「訂單與文件」選剛安排的包裹，下載 **HTML 示範寄件單**。有醒目 DEMO／非官方標示，沒有正式收件資料，不能實際交寄。下載是純讀，不重送安排。
4. 按 **模擬同步**：新增 1、更新 1、略過 2。原有作業與備註保留。再次同步不再新增同一張單。
5. 到「操作問答」問「下載寄件單會再次安排出貨嗎？」或「DEMO-001 現在可以安排嗎？」。前者查操作文件，後者讀 SQLite；聊天不執行安排。
6. 到「作業日報」產生並下載 CSV。設定頁可將日報切換到 **n8n 工作流**，核對真實回傳。

`PROCESSED` 是已安排，與實際交寄／物流收件分開。「目前已安排包裹」包含來源原本的狀態；「當日模擬安排」只計算本展示按鈕建立的作業。訂單數與包裹數分開，避免一單多包重複算單。

每個瀏覽器工作階段使用獨立的模擬 SQLite；這是展示資料的生命週期，不是正式多人作業資料庫。

## 模擬資料與 API

可直接下載並執行：

- [範例 CSV](samples/operator-demo.csv)
- [範例 JSON](samples/operator-demo.json)
- [欄位與狀態說明](samples/OPERATOR_FIELDS.md)

固定檔案保留建立當時的快照。首頁按鈕會以本次展示時間生成資料，適合面試使用。CSV 可在首頁「範例資料」匯入；只保存作業白名單欄位，接受 `DEMO-` 訂單。

「模擬同步」使用內建快照，沒有呼叫蝦皮。若要另外展示 HTTP 回應形式：

```powershell
.\.venv\Scripts\python mock_api.py
# GET http://127.0.0.1:8765/demo/orders
# GET http://127.0.0.1:8765/demo/orders?batch=afternoon
```

模擬 API 與介面共用同一個資料產生器。同一日重複讀取維持相同快照，便於展示去重與更新規則。

## 真實 RAG

首次建立本機服務（需 Docker Desktop 已啟動）：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_services.ps1
```

建立 Qdrant、Ollama 與獨立的 n8n 容器，下載本機模型，匯入 Header Auth 工作流並建立向量索引。機密寫入 Git 排除的 `.env`、`n8n/.env`、`.streamlit/secrets.toml`。已有設定先備份；日常啟動服務不必重跑建置。

```powershell
docker compose --profile local-rag up -d
.\start_n8n.cmd
.\.venv\Scripts\python scripts/check_services.py
```

操作 FAQ 只查 `operator_` 文件範圍；訂單狀態、文件可用性及安排資格由 SQLite 決定。真實 Embedding API 產生向量，Qdrant 篩選現行適用段落，模型選取有依據的流程；Python 核對完整步驟，顯示人工編寫的簡明步驟及原文。缺步驟或分數不足只供原文參考，無證據拒答，衝突交人工。

相似度 0.55 為檢索門檻、0.75 為模型作答門檻；Cosine distance = 1 − similarity。分數不是正確機率。詳見 [RAG 規則](docs/RAG_RULES.md)與[評估設定及回答來源](docs/RAG_EVALUATION.md)。目前最後句子由人工SOP員工版呈現，模型選證據，不自由改寫。更新 SOP 後執行：

```powershell
.\.venv\Scripts\python rag.py index
```

段落以固定 UUID 更新；同一模型的專案 collection 在 upsert 成功後清理已刪除／改名章節留下的舊索引，不接觸其他 collection。目前保留原始物流版本驗收文件及新版操作文件；操作查詢不混用舊交班內容。

操作文件現為16份、40段；連同原物流驗收文件共56個向量點。CPU模型首次整理仍可能等待數十秒；已驗證的文件選取使用5分鐘快取，重複詢問仍重新檢索與核對訂單。耗時與是否命中快取均可展開查看，實測不作為固定SLA。

## n8n 作業日報

可匯入 [daily-report-workflow.json](n8n/daily-report-workflow.json)，流程為 **Webhook → 驗證與分組 → 回傳結果**。

- Header Auth：名稱 `X-Workbench-Key`，值與後端 `N8N_HEADER_TOKEN` 相同。
- 後端設定 `N8N_REPORT_WEBHOOK_URL`；本機範例為 `http://127.0.0.1:5678/webhook/shipping-demo-report`，遠端必須 HTTPS。
- 日報驗證模擬旗標、狀態、唯一包裹、件數與作業統計。Python 再核對精確包裹與狀態，拒絕同件數但錯單的回傳。
- 零筆正常；逾時不顯示舊成功結果，不視為已通知或已完成作業。
- 不寄信、不安排出貨、不修改訂單。整個流程只有模擬資料。

n8n 保持在獨立 `n8n-automation` Compose 專案及容器 `n8n`，有獨立持久化 volume。關閉工作台服務不影響它。見 [n8n Docker 說明](docs/N8N_DOCKER.md)。

日後若要每天 09:00 自動產生日報，需要持續運作的資料來源 API／資料庫，讓排程取得當天資料，再接 Schedule Trigger。此展示的瀏覽器 session 資料庫不當作無人值守來源；沒有當天來源時必須標示資料尚未更新。

## 程式分類

| 分類 | 檔案 |
|---|---|
| 啟動與網頁 | `main.py`、`run_pycharm.py`、`app/ui*.py` |
| 模擬資料與交易操作 | `app/demo_operations.py`、`app/database.py`、`app/order_import.py` |
| 外部 API | `app/api.py`；模擬 HTTP 伺服器 `mock_api.py` |
| 操作問答 | `app/chat.py`、`app/rag.py`、`app/rag_rules.py`、`app/sop_documents.py` |
| 日報與 n8n | `app/daily_report.py`、`n8n/daily_report.js`、工作流 JSON |
| SOP 與驗證 | `sops/`、`tests/`、`eval/`、`scripts/` |

完整導讀見 [架構](docs/ARCHITECTURE.md)，展示稿見 [三分鐘面試講稿](docs/INTERVIEW.md)。

## GitHub 與公開部署

目前採用桌機主機方案：**GitHub存程式 → Cloudflare Tunnel → 桌機的網站Docker容器 → 本機RAG／n8n**。使用者只需開網址；網站與n8n各自獨立，不必手動啟動Python。桌機須持續開機、連網並停用自動睡眠，Docker Desktop須啟動。GitHub Pages只能提供靜態網站，不能直接執行目前的Python／SQLite／Streamlit。

先依[部署說明](docs/DEPLOYMENT.md)建立網站容器與通道。Quick Tunnel供測試，網址會變；固定網址需要一次Cloudflare帳號與網域設定。只公開網站，不公開n8n管理頁、Ollama或Qdrant。更新程式後重新建置網站容器；SOP更新另執行向量匯入。

GitHub Actions執行不需真實金鑰的測試。Streamlit Community Cloud仍是替代方案，第一次需登入連接`main`分支與`main.py`，之後推送自動更新；它的localhost無法連桌機Docker，不能直接沿用本機服務網址。OpenAI路徑未配置金鑰，不能宣稱已真實驗證。

公開展示使用自製資料；正式導入需重新確認來源 API、存取權限、資料最小化、持久化資料庫與備份。不要將此模擬安排當作正式出貨系統。
