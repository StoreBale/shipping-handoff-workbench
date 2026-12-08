# 出貨交接與異常工作台

[GitHub 原始碼](https://github.com/StoreBale/shipping-handoff-workbench) · [Actions 測試](https://github.com/StoreBale/shipping-handoff-workbench/actions) · [驗收紀錄](docs/TEST_RESULTS.md)

以三個自製賣場、七種物流模擬多賣場出貨與班別交接。此作品將訂單事實、可查核規則、SOP 檢索及交班自動化分開，讓 AI 僅整理適用原文。名稱與資料皆為中性模擬，不代表任何公司或物流商的正式流程，也未整合真實賣場 API。

![今日待辦：逾期、急單與物流交接](docs/images/today.png)

## 立即操作

已安裝本專案套件的 Windows：雙擊 `start_demo.cmd`，瀏覽器開啟 http://127.0.0.1:8501 。目前專案使用 Python 3.13.6、專屬 `.venv` 與 Streamlit 1.68.0，主要依賴固定在 `requirements.txt`；實際驗證版本見 `docs/TEST_RESULTS.md`。

**PyCharm：**選擇專案 `.venv\Scripts\python.exe`，右鍵執行 `run_pycharm.py`，或選預設的 **Shipping Workbench** 執行設定。完整步驟見 [PyCharm 啟動說明](docs/PYCHARM.md)，分類及面試導讀見 [程式架構](docs/ARCHITECTURE.md)。

新電腦第一次安裝（需連線）：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\start_demo.cmd
```

啟動固定使用專案 `.venv`，缺環境會要求先跑 setup，不再悄悄切到系統 Python。setup 的 pip 使用 isolated 排除開發工具注入的 PIP_NO_INDEX，保留完整 HTTPS 憑證驗證。修改 Python 模組或 Secrets 後，先關閉原本啟動視窗，再重新啟動，避免開發程序保留舊模組或舊環境設定。

本機完整服務（需已安裝並啟動 Docker Desktop）：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_services.ps1
```

建立僅綁定 localhost 的 Qdrant、Ollama，以及獨立 Compose 專案的 n8n；產生 `.env` 與 `n8n/.env` 的機密、匯入並發布帶 Header Auth 的 workflow、下載 bge-m3 與 qwen3:1.7b，再索引 SOP。此指令明確切換 `.streamlit/secrets.toml` 為本機設定，舊檔先備份到被 Git 排除的 `data/local-services/`。首次需下載數 GB 容器映像及約 2.6 GB 模型，時間依網路而定；之後快取與資料保存在 Docker volumes。

網站 http://127.0.0.1:8501 、n8n 管理介面 http://127.0.0.1:5678 、Qdrant http://127.0.0.1:6333 、Ollama http://127.0.0.1:11434 。n8n 首次開管理介面需自行設定本機 owner 帳號，這不影響已配置的 Header Auth Webhook。用網站「系統設定 → 服務與查核 → 檢查服務連線」確認實際狀態；n8n 會實際送零筆模擬資料測認證，不只檢查 URL 是否填寫。

n8n 在 Docker Desktop 中位於獨立的 `n8n-automation` 群組，容器名為 `n8n`，與 `shipping-handoff` 工作台群組分開。日常只開 n8n，可雙擊 `start_n8n.cmd`；不要為了啟動而重跑會匯入範本的建置腳本。容器、自動啟動、資料保存與 workflow 管理見 [n8n Docker 說明](docs/N8N_DOCKER.md)。

停止工作台：`docker compose --profile local-rag stop`；再次啟動：`docker compose --profile local-rag up -d`，這些指令不包含 n8n。n8n 改用 `start_n8n.cmd` 獨立啟動，資料保存在外部 volume `n8n_automation_data`。工作台不要使用 `down -v`，會刪除其 SOP 向量與模型。這些是 localhost 開發設定，n8n 使用 HTTP cookie，不可直接拿去做公開部署。

1. 「資料匯入」→ 上午模擬資料 → 載入本次模擬快照 → 看預覽 → 確認匯入。
2. 「今日待辦」→ 看已逾期／即將逾期、收件異常與門市交寄；可依賣場、物流及類型篩選。
3. 展開首頁「查單與交班」→ 輸入訂單、選包裹 → 記錄處理中與下一步 → 儲存交班紀錄。
4. 再匯入下午補抓：應新增 1、更新 1、略過 3、錯誤 0；原來交班紀錄保留。重複匯入上午檔不增加訂單。
5. 「作業問答」直接輸入「DEMO-001 包裹已備好但物流沒來收，怎麼處理？」；再問「晴日館 7-11 怎麼交寄？」比較流程。輸入「DEMO-002 交寄了嗎？」會在對話中補問 P1／P2，不必先填條件表單。
6. 「交班清單」→ 產生異常交班清單 → 展開分組核對 → 匯出 CSV 與通知草稿。服務方式放在「系統設定 → 服務與查核」。

三個主要工作區為今日待辦、作業問答與交班清單；管理區放資料匯入及系統設定。聊天預設只顯示回答、訂單條件和來源，原文可展開；完整檢索診斷集中在系統設定。無證據不回答、流程缺必要步驟降為原文參考，衝突交人工確認。見 [介面與功能審查](docs/UI_REVIEW.md)。

模擬資料以當天日期生成；`DEMO-001` 預約前一天收件，可穩定展示收件逾時；`DEMO-003` 為已逾期，`DEMO-002/P1` 為 45 分鐘後到期。完成交接或取消的包裹排除待出貨；內部結案也會關閉待辦，但訂單明細仍保留原始證據。

## 程式導讀與規則對應

| 檔案 | 業務問題與責任 |
|---|---|
| `main.py` / `run_pycharm.py` / `app/ui*.py` | 啟動入口、導航、作業頁面、中文設定表單與共用元件 |
| `app/chat.py` | 對話條件、換單、多包裹補問與 SQLite 事實分流；不取代 RAG 證據閘門 |
| `app/database.py` / `app/order_import.py` | SQLite、交易式匯入預覽、複合唯一鍵、來源更新順序、獨立交班歷史 |
| `app/shipping_rules.py` / `app/orders.py` | `judge()` 集中判斷出貨，再組成今日待辦 |
| `app/api.py` | HTTP、Embedding、模型、Qdrant、n8n 的核心 API 連線 |
| `settings.json` / `app/config.py` / `app/validation.py` | 作業設定、後端 Secrets、環境變數及格式檢查 |
| `app/demo.py` / `mock_api.py` | 三賣場上午／下午自製模擬來源 |
| `app/rag.py` / `app/rag_rules.py` / `app/sop_documents.py` | 切段、索引、拒答、版本與業務衝突、分數分層及證據核對 |
| `app/handoff.py` / `n8n/` | 交班清單、回傳驗證、分組 workflow 與本機預覽 |
| `tests/` | 不需真實金鑰的驗收測試、Streamlit AppTest、實際 Code 節點 JS 測試 |

所有時間解讀與顯示以 Asia/Taipei 為準。來源狀態文字與 `prepared_at`、`label_printed_at`、`arranged_at`、`collected_at`、`dropped_at` 分開；只有交寄／收件證據且無資料矛盾，才顯示完成交接。公司收件要已備貨、當次時段已結束且無收件證據，才標記待確認收件；時段內為等待收件，日期或時段不足為時段待確認。門市物流已備貨未交寄則列待門市交寄。缺截止時間顯示期限待確認；狀態矛盾、必要欄位缺漏、物流未對照皆列明原因。取消且證據矛盾另列確認，不放入待出貨。

唯一鍵是平台＋賣場＋訂單＋包裹。相同或較舊來源時間略過；相同時間但內容不同顯示待確認，不自行選擇來源。缺唯一鍵無法歸戶，留在匯入錯誤／待確認清單；不建立猜測包裹。新快照為完整作業快照，但空白時間不自動撤銷既有備貨／交接證據。交班歷史另外 append，不受來源匯入覆蓋。

### 作業設定

預設新竹物流、蝦皮店到家、隔日到貨為公司收件，其餘指定物流為門市交寄，都是**專案示範設定**。急單門檻預設兩小時；「系統設定 → 出貨規則」可用中文表單修改物流、時段與賣場覆寫，套用本次工作階段並下載，替換 `settings.json` 後隨 Git 部署。優先順序為物流對照，再以賣場＋物流覆寫。例：

```json
{"shop":"晴日館","logistics":"新竹物流","urgent_hours":3,"pickup_start":"13:00","pickup_end":"15:00","deadline_time":"17:00"}
```

放入 `overrides` 陣列。`deadline_time` 選填，僅覆寫來源截止日期的時分；原始 deadline 保留，介面分別顯示來源及判斷使用時間。缺截止日期不推算。收件時段限同日，當次日期由包裹 `pickup_date` 提供。設定需由實際作業窗口確認後才適用於內部試用。

### CSV 與模擬 API

CSV 範例：`samples/morning.csv`、`samples/afternoon.csv`；完整欄位說明：[`samples/FIELDS.md`](samples/FIELDS.md)。固定檔案保留建立時日期，若要每天展示，使用網頁當日下載或執行 `py -3.13 demo.py` 重新生成。未知欄位不保存。

```powershell
py -3.13 mock_api.py
# 第二個終端啟動 Streamlit；選擇資料匯入 → 模擬 API
# GET http://127.0.0.1:8765/orders?batch=morning
# GET http://127.0.0.1:8765/orders?batch=afternoon
```

模擬 API 固定綁定 localhost，公開網站可用內建模擬資料或 CSV；Cloud 不能讀取你筆電的 localhost API。可於後端設定 `MOCK_API_URL` 指向受控模擬服務。

## 真實 RAG 設定與 SOP 更新

完整拒答、衝突、相似度與距離標準見 [`docs/RAG_RULES.md`](docs/RAG_RULES.md)。初始門檻：Cosine similarity < 0.55 拒用，0.55 到未滿 0.75 只查原文，≥ 0.75 才允許模型選證據；都不是正確率。實際設定與校準狀態會顯示在檢索資訊。

### 本機 API：不需雲端金鑰

`setup_services.ps1` 使用 Ollama 的真實 `/api/embed`，bge-m3 產生文件及問題向量，存入真實 Qdrant；qwen3:1.7b 透過 `/api/chat` 選取證據。不是用隨機向量或關鍵字假裝向量檢索。所有模型預下載後，可在足夠記憶體的電腦離線執行；面試筆電若無 Docker 或記憶體不足，仍可使用輕量的本機文件查詢。

網頁與 CLI 都讀取 `.streamlit/secrets.toml`，明確設定的環境變數優先。RAG_PROVIDER 使用 ollama 或 openai，供應者＋Embedding 模型決定 collection 名稱，不能混用。Ollama 冷啟動及模型選取最多等待 90 秒，n8n 仍固定 20 秒；UI 顯示實際失敗或等待狀態。

### OpenAI API：部署時另行設定

UI 選擇真實查詢時才呼叫設定的模型 API 與 Qdrant。未提供 OpenAI 憑證時不會假裝完成；本機 Ollama 成功不代表已驗證 OpenAI。離線關鍵字查詢標示為本機文件模式，並非向量 RAG。

1. 建立 OpenAI API key 與 Qdrant collection 所在的服務。Qdrant 可用本機 Docker 或雲端；本機例：`docker run -p 6333:6333 -v qdrant_storage:/qdrant/storage qdrant/qdrant`。
2. 網頁：複製 `.streamlit/secrets.example.toml` 為 `.streamlit/secrets.toml`，填入 OPENAI_API_KEY、QDRANT_URL、QDRANT_API_KEY。真實金鑰檔已被 Git 排除。
3. 索引 CLI 也會讀取本機 Secrets。若要暫時以環境變數覆寫，在自己的 PowerShell 安全設定相同值後執行：

```powershell
$env:EMBEDDING_MODEL = "text-embedding-3-small"
$env:RAG_PROVIDER = "openai"
$env:QDRANT_URL = "http://localhost:6333"
# OPENAI_API_KEY / QDRANT_API_KEY 請於本機設定，勿寫進 Git 或截圖
py -3.13 rag.py index
```

4. 在 UI 勾選真實查詢；成功時檢索資訊顯示實際使用的條件、文件、版本、原文及向量分數。ANSWER_MODEL 預設 gpt-4.1-mini，可在後端改為有存取權限的模型。

SOP 前置 metadata 使用 JSON（包在 `---` 中），包含文件 ID、標題、版本、賣場、物流、作業方式、適用訂單狀態、生效起迄時間。`*` 是明確標註的通用範圍。以標題和編號步驟切段，每段保留原文、章節、檔案來源及位置；文件 ID＋版本＋章節＋步驟位置生成固定 UUID，重跑為 upsert。文件與問題一律呼叫同一 EMBEDDING_MODEL，模型名稱的雜湊決定 collection 名稱，避免混用向量。

查詢訂單先由 SQLite 找唯一包裹；多包或跨平台同號先要求補充資訊。不帶編號時必須指定賣場和物流；若現行 SOP 依來源狀態分流，還須補訂單編號。先篩選 published、目前生效、賣場、物流、模式及訂單狀態，再將符合的固定段落 ID 放入 Qdrant filter。專用段落優先，但同文件版本重疊或同一 decision_rules 有不同作法時停止建議並要求人工確認。payload 必須與本機現行 SOP、供應者及模型一致，避免修改文件卻忘記重新索引時引用舊文。

更新 SOP：新增版本檔、設定舊版 effective_to 與新版 effective_from（結束時間不含當刻）、更新 Git，使用**與部署相同供應者、模型及 Qdrant 位置**重新執行 `.venv\Scripts\python rag.py index`，再驗證新舊版本查詢。舊點不自動刪除，但不在本機有效 ID 清單中的點不可能被本程式引用。沒有適用段落或相似度未達門檻不呼叫模型；服務失敗標明狀態並回本機文件查詢；模型失敗只提供原文參考。模型只選取結構化的證據 ID，Python 核對後直接取用完整原文並排版引用，不展示未經驗證的自由改寫。引用存在仍不保證語意正確，須由人員查核，不作為訂單事實或交接證據。

## n8n 異常交班

1. 匯入 [`n8n/handoff-workflow.json`](n8n/handoff-workflow.json)。流程為 Webhook → Validate and Group → Respond。
2. Webhook authentication 保持 Header Auth，建立 Header Auth credential：Name `X-Workbench-Key`，Value 為自行產生的長隨機值；為 Webhook 節點選取該 credential。JSON 不含憑證，未綁定時不能正常接受請求。
3. 啟用／Publish workflow，複製 Production URL。測試時可暫用 Test URL，且 n8n 要在 listen 狀態。
4. 在後端 Secrets 設定 `N8N_WEBHOOK_URL` 及 `N8N_HEADER_TOKEN`（與 credential Value 相同）。遠端必須 HTTPS；localhost 可 HTTP。
5. UI 選 n8n Webhook → 產生異常交班清單。Python 傳送已由規則判斷的未取消、未結案待辦；n8n 只驗證欄位、去重檢查及按賣場／類型分組，不重新猜測物流狀態。回傳 count、groups、generated_at；零筆回傳 0 及空 groups。欄位錯誤 HTTP 400，未授權由 n8n Header Auth 拒絕。Python 最長等待 20 秒，逾時清除舊結果並顯示錯誤。
6. 人員確認回傳結果，匯出 CSV 及通知草稿；本作品不自動發信。若 workflow Code 有變更，修改 `n8n/group.js`，執行 `py -3.13 n8n/build_workflow.py` 後重新匯入。

### 未來 09:00 排程

本交付不建立排程。在可持續運作且時區為 Asia/Taipei 的 n8n 加 Schedule Trigger，09:00 先取得**當天來源資料**，交給常駐的 Python 工作服務匯入同一個持久資料庫、執行相同 `app/shipping_rules.py` 規則，再進入分組流程。尚需建立有身分驗證的來源與 Python 服務；不要直接從 n8n 重寫判斷，也不要只讀昨天 CSV。若來源日期或各賣場最後同步日期不是當天，回傳「資料尚未更新」，不能將零筆誤當正常。Streamlit Cloud 的互動程式與面試筆電皆不保證 09:00 持續運作，不適合作為排程主機。

## GitHub 與 Streamlit Community Cloud

GitHub Actions 位於 `.github/workflows/tests.yml`，使用 Python 3.13，不需要任何真實服務金鑰；執行 pytest 與 Streamlit AppTest。Node 可用時也會執行 workflow 的實際 Code 節點；若無 Node 會標示 skip。

首次部署需使用者完成：

1. 登入 Streamlit Community Cloud，授權存取此 GitHub repo。
2. Create app → 選 repo、**main** 分支、`main.py`；Advanced settings 選 Python 3.13。
3. Secrets 預設 `APP_MODE="public_demo"`。需要真實服務才填上範例中的金鑰與 URL；不要把金鑰貼進公開討論或程式碼。
4. Deploy，確認五個頁面可操作，再執行上面的展示步驟。之後 push 到 main，Cloud 會依連結分支更新，Actions 同時跑測試。SOP 更新要另外執行向量重新索引，不是只 push 就完成。

參考：[Streamlit 部署與 Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app)、[OpenAI Embeddings](https://developers.openai.com/api/reference/resources/embeddings/methods/create)、[Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)、[Qdrant Query](https://api.qdrant.tech/api-reference/search/query-points/)、[n8n Webhook](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)。這些為技術介接參考；SOP 與業務流程均為自製。

## 公開展示、內部試用與離線筆電

公開模式只接受 DEMO- 模擬編號，每個瀏覽器 session 使用獨立暫存 SQLite，刷新工作階段可能重置；非永久保存。名稱、電話、地址沒有資料庫欄位；CSV 未知欄位會捨棄，但請在上傳前移除個資，不在備註填個資。公開網址不能連到內部真實資料或具有真實資料權限的 Webhook。

內部試用必須部署於有 SSO、VPN 或反向代理限制存取的環境，APP_MODE 設為 internal，DATABASE_PATH 指向可持久化磁碟。本程式尚未實作登入與角色權限，不能裸露公開網址作正式系統。正式試用前與窗口確認訂單來源、平台／賣場／物流對照、來源時間品質、結案權限及證據撤銷流程。備份使用 SQLite backup API 或停機一致性備份，並測試還原；多人高併發使用時評估資料庫遷移。Cloud 暫存磁碟不作正式資料庫。

筆電面試前安裝 Python 3.13 及套件、複製整份專案，實際斷網跑一次。離線仍可匯入內建資料／CSV、SQLite 查單、Python 規則、交班及本機 SOP 原文；不要勾選真實 RAG 或 n8n。可準備安裝包：在**相同 Windows 架構與 Python 版本**先執行 `python -m pip download -r requirements.txt -d wheelhouse`，筆電用 `python -m pip install --no-index --find-links wheelhouse -r requirements.txt`。wheelhouse 不提交 Git。開發機的 `.venv` 不可直接複製到另一台電腦當安裝方式。

測試狀態見 [`docs/TEST_RESULTS.md`](docs/TEST_RESULTS.md)，三分鐘面試稿見 [`docs/INTERVIEW.md`](docs/INTERVIEW.md)。

真實瀏覽器重跑（需已安裝 Chrome）：先以 `.venv\Scripts\python -m pip install -r requirements-dev.txt` 安裝開發驗證工具，啟動網站及本機服務後，執行 `.venv\Scripts\python scripts/browser_check.py --live`。不加 `--live` 只測離線功能。畫面會保存到不提交 Git 的 `artifacts/browser/`。
