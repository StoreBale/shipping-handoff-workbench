# 文件索引

日常使用直接開已部署網站。維護者從本頁找到要改的功能或技術；每份文件列出程式位置、規則、修改方式與驗證。

本版產品範圍與原程式對照：[auto ship網頁版](AUTOSHIP_WEB.md)。作業中心的每次報表／LOG與n8n作業日報分開使用。

- 面試閱讀：[一頁成果與限制](PROJECT_BRIEF.md) → [三分鐘講稿](INTERVIEW.md) → [實測結果](TEST_RESULTS.md)／[面試官考核](INTERVIEWER_REVIEW.md)。
- 維護閱讀：[整體架構](ARCHITECTURE.md) → 下方對應功能 → 對應技術與測試。

## 功能

| 功能 | 文件 |
|---|---|
| 範例資料、搜尋篩選、分頁勾選 | [訂單工作台](features/ORDERS.md) |
| CSV預覽、重複匯入、來源時間、補抓 | [匯入與同步](features/IMPORT_SYNC.md) |
| 核對視窗、同店批次、避免重送 | [模擬安排](features/ARRANGEMENT.md) |
| DEMO HTML、下載與列印 | [示範文件](features/DOCUMENTS.md) |
| 出貨檢查、補文件、每次作業報表與LOG | [作業中心對照](AUTOSHIP_WEB.md) |
| 聊天補問、SQLite事實、SOP回答 | [員工問答](features/CHAT.md) |
| 本機／n8n日報、件數與CSV | [作業日報](features/DAILY_REPORT.md) |
| 模式切換、實際服務檢查 | [系統設定](features/SETTINGS_HEALTH.md) |
| 物流、期限、收件證據與衝突 | [物流證據規則](features/SHIPPING_RULES.md) |

## 技術

| 技術 | 文件 |
|---|---|
| Python分類與套件環境 | [Python](technology/PYTHON.md) |
| Streamlit導航、session、dialog | [Streamlit](technology/STREAMLIT.md) |
| SQLite資料表與交易 | [SQLite](technology/SQLITE.md) |
| HTTP、模擬API與錯誤 | [API](technology/API.md) |
| Markdown、版本、段落、別名 | [SOP管理](technology/SOP.md) |
| 真實向量API與模型識別 | [Embedding](technology/EMBEDDING.md) |
| 向量庫、UUID與重建索引 | [Qdrant](technology/QDRANT.md) |
| AI證據選擇與完整原文 | [模型回答](technology/LLM.md) |
| TTL、失效條件與分段耗時 | [快取與計時](technology/CACHE_TIMING.md) |
| Webhook、Header Auth與流程維護 | [n8n](technology/N8N.md) |
| 三組容器、更新、資料備份 | [Docker](technology/DOCKER.md) |
| 臨時與固定網址、桌機主機 | [Cloudflare](technology/CLOUDFLARE.md) |
| 設定檔與Secrets位置 | [設定管理](technology/CONFIGURATION.md) |
| GitHub main與自動測試 | [GitHub及CI](technology/GITHUB_CI.md) |
| Cosine門檻與拒答規則 | [RAG規則](RAG_RULES.md) |
| 評估指標、題集與實際結果 | [RAG評估](RAG_EVALUATION.md) |
| 策略先固定、原始分數與保留集 | [RAG校準](RAG_CALIBRATION.md) |
| R／A／G故障定位與是否換模型 | [RAG診斷](RAG_DIAGNOSIS.md) |

## 整體與交付

- [架構導讀](ARCHITECTURE.md)、[網站部署](DEPLOYMENT.md)。
- [測試結果](TEST_RESULTS.md)、[介面審查](UI_REVIEW.md)、[三分鐘講稿](INTERVIEW.md)。
- [清理範圍](CLEANUP.md)：哪些舊檔已刪、哪些現行依賴保留。

修改功能後先跑對應測試，再跑完整pytest。程式更新需重建網站容器；SOP內容更新另需重新索引，不能只推送GitHub就認為已更新桌機網站。
