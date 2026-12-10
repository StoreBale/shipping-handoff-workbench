# 文件索引

這是auto ship的網頁模擬版。先從用途找文件，再看對應程式；不必一次讀完所有技術說明。

## 建議閱讀順序

- 第一次使用：[專案首頁](../README.md) → 下方頁面導覽。
- 準備面試：[一頁作品與限制](PROJECT_BRIEF.md) → [三分鐘講稿](INTERVIEW.md) → [15題口語追問與回答](INTERVIEW_QA.md) → [測試結果](TEST_RESULTS.md)。
- 修改程式：[架構分類](ARCHITECTURE.md) → 對應功能文件 → 對應技術文件。
- 架設主機：[部署](DEPLOYMENT.md) → [Docker](technology/DOCKER.md) → [私有設定](technology/CONFIGURATION.md)。

## 頁面與功能

| 要做什麼 | 頁面與文件 |
|---|---|
| 載入訂單、選來源、搜尋與跨頁勾選 | 訂單作業：[工作台](features/ORDERS.md) |
| 同步訂單、匯入訂單、重複與舊資料處理 | 訂單作業：[匯入同步](features/IMPORT_SYNC.md) |
| 安排出貨、核對包裹後確認安排，避免重送 | 訂單作業：[安排規則](features/ARRANGEMENT.md) |
| 補抓寄件單、下載寄件單，了解文件不會重送 | 訂單作業：[示範文件](features/DOCUMENTS.md) |
| 查某次操作結果、下載CSV或JSON LOG | 作業中心：[報表與LOG](features/JOBS.md) |
| 聊天查用法、查單號，或開分類操作手冊 | 操作問答：[聊天](features/CHAT.md)、[知識目錄](KNOWLEDGE.md) |
| 看各來源快照及今日作業量 | 作業日報：[日報](features/DAILY_REPORT.md) |
| 切換本機／真實服務並檢查連線 | 系統設定：[模式與健康檢查](features/SETTINGS_HEALTH.md) |
| 理解狀態、時間與實際交寄證據的區別 | [SQLite訂單事實](features/ORDER_FACTS.md) |

作業中心是「某一次操作的紀錄」；作業日報是「目前與今日的彙總」。n8n只驗證、分組並回傳日報，不負責拉單、出貨、通知或已啟用排程。

上述按鈕操作的都是自製展示資料，沒有送出正式平台出貨；下載文件保留DEMO標示，不可實際交寄。

## 技術分類

| 分類 | 文件 |
|---|---|
| Python、畫面與資料庫 | [Python](technology/PYTHON.md)、[Streamlit](technology/STREAMLIT.md)、[SQLite](technology/SQLITE.md) |
| HTTP與模擬來源 | [API](technology/API.md) |
| 操作知識與索引 | [SOP](technology/SOP.md)、[Embedding](technology/EMBEDDING.md)、[Qdrant](technology/QDRANT.md) |
| 模型證據選擇與效能 | [LLM](technology/LLM.md)、[快取與計時](technology/CACHE_TIMING.md) |
| 門檻、拒答、衝突與品質 | [RAG規則](RAG_RULES.md)、[RAG評估](RAG_EVALUATION.md) |
| 日報工作流 | [n8n](technology/N8N.md) |
| 網站主機、憑證與更新 | [Docker](technology/DOCKER.md)、[Cloudflare](technology/CLOUDFLARE.md)、[設定](technology/CONFIGURATION.md)、[GitHub及CI](technology/GITHUB_CI.md) |

## 驗證

[測試結果](TEST_RESULTS.md)記錄無金鑰測試、真實服務及瀏覽器驗收的範圍；[介面審查](UI_REVIEW.md)記錄可讀性與介紹限制。模型只選證據，完整原文、相關文件命中及成功作答要分開判讀。

修改後跑對應測試，再跑完整pytest。程式更新需重建網站容器；SOP更新另須重建向量索引。推送GitHub不等於已更新桌機網站。


[整體監督審核](REVIEW.md)集中記錄本輪發現、修正與尚未完成事項，不另保留重複的歷輪審查檔。
