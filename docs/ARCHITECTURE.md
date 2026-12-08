# 程式分類與面試介紹順序

本專案使用 **Python＋Streamlit＋SQLite**。Streamlit 是網頁框架，`sqlite3` 管作業資料，`requests` 呼叫外部 API，Qdrant 存向量，Ollama／OpenAI 提供模型 API，n8n 處理交班自動化。

程式採「依功能分檔」的簡單分層。每個業務規則都是可直接閱讀、可單獨測試的 Python 函式。

## 資料夾與檔案

```text
FORMEN/
├─ main.py                 Streamlit／Cloud 入口
├─ run_pycharm.py          PyCharm 右鍵 Run 入口
├─ app/                    應用程式，只依功能分類
│  ├─ ui.py                網頁入口、導航、環境與資料庫
│  ├─ ui_operations.py     今日待辦、資料匯入、交班清單
│  ├─ ui_chat.py           聊天、原文與查詢條件
│  ├─ ui_settings.py       中文出貨規則表單
│  ├─ ui_components.py     包裹清單、時間、證據與交班表單
│  ├─ chat.py              對話條件、補問、換單及事實分流
│  ├─ api.py               HTTP、Embedding、模型、Qdrant、n8n API
│  ├─ database.py          SQLite 資料表、查單、交班歷史
│  ├─ order_import.py      CSV、匯入預覽、去重與來源更新順序
│  ├─ shipping_rules.py    出貨、收件、急單及資料矛盾判斷
│  ├─ orders.py            組合訂單、規則和交班資料，產生待辦
│  ├─ sop_documents.py     Markdown 切段、版本及適用範圍
│  ├─ rag.py               查訂單、檢索與回答的完整流程
│  ├─ rag_rules.py         分數、拒答、衝突、證據 ID 與順序核對
│  ├─ handoff.py           交班 JSON、本機分組、n8n 回傳核對
│  ├─ health.py            整合實際服務健康狀態
│  ├─ config.py            作業設定、Secrets、環境變數
│  ├─ validation.py        作業設定格式檢查
│  ├─ common.py            欄位、專案路徑、台北時間
│  └─ demo.py              自製上午／下午模擬訂單
├─ mock_api.py             模擬訂單 API 伺服器入口
├─ demo.py                 產生範例 CSV 的指令入口
├─ rag.py                  SOP 向量索引的指令入口
├─ evaluate_rag.py         自製問題集的評估入口
├─ sops/                   自製 SOP 原文與新舊版本
├─ n8n/                    獨立 Compose 專案、workflow 與分組程式
├─ samples/                CSV 範例與欄位說明
├─ tests/                  不需真實金鑰的測試
├─ eval/                   標記問題集與實測結果
├─ scripts/                真實服務及瀏覽器驗收
└─ docs/                   操作、規則、驗收與面試文件
```

根目錄保留必要的啟動／維護指令，實際業務程式集中在 `app/`。舊的 `core.py`、`services.py` 等混合模組已拆開並移除，避免兩份程式造成混淆。

## 每一類怎麼介紹

| 分類 | 先開哪個檔案 | 可以說的重點 |
|---|---|---|
| 網頁框架 | `app/ui.py` | 使用 Streamlit 建立可操作的待辦、匯入、交班及 SOP 頁面 |
| API 串接 | `app/api.py` | HTTP 逾時和錯誤集中處理；模型、向量庫與 n8n 的連線放在同一處 |
| 資料儲存 | `app/database.py` | 包裹唯一識別與交班歷史分開保存，查單不靠模型記憶 |
| 匯入處理 | `app/order_import.py` | 在交易中預覽；重複資料不新增，較舊來源時間不覆蓋新狀態 |
| 業務規則 | `app/shipping_rules.py` | 公司收件與門市交寄分開，判斷回傳原因與下一步 |
| 對話流程 | `app/chat.py` | 缺條件在對話中補問，未知新單號不能沿用前單；實際狀態從 SQLite 與規則取得 |
| RAG 流程 | `app/rag.py` | 先查 SQLite，再限定 SOP 範圍，檢索後才決定是否呼叫模型 |
| AI 控制規則 | `app/rag_rules.py` | 分數不是正確率；缺證據拒答，衝突交人工，模型不能編原文 |
| SOP 管理 | `app/sop_documents.py` | 固定段落 ID、現行版本、賣場物流及狀態適用條件 |
| 交班自動化 | `app/handoff.py`、`n8n/` | Python 判斷待辦，n8n 驗證與分組，人員確認後匯出 |
| 驗證 | `tests/`、`eval/` | 區分本機測試、模擬故障與真實服務實測，不將 mock 當成功串接 |

匯入的交易 SQL 放在 `order_import.py`，資料表及一般查詢放在 `database.py`；這讓同一批匯入的預覽、更新及回復保持在同一段可讀流程中。

## 操作資料流

```mermaid
flowchart LR
  UI[Streamlit 網頁] --> Import[匯入預覽與來源更新]
  Import --> DB[(SQLite)]
  DB --> Rules[Python 出貨規則]
  Rules --> List[今日待辦與交班]
  List --> API[API 連線]
  API --> N8N[n8n 分組回傳]
  DB --> RAG[RAG 查詢流程]
  SOP[現行 SOP] --> RAG
  RAG --> API
  API --> Vector[Embedding 與 Qdrant]
  API --> Model[模型選證據 ID]
  Model --> Guard[拒答與證據核對]
  Guard --> Answer[Python 顯示人工編寫員工步驟與原文]
```

## 面試時建議順序

1. 先用網頁展示實際問題：哪些包裹要先處理、缺什麼資料、下一班要做什麼。
2. 開 `order_import.py` 說明為什麼唯一鍵包含包裹，以及下午補抓如何保留交班紀錄。
3. 開 `shipping_rules.py` 的 `judge()`，說明「已安排出貨不等於已交接」的證據判斷。
4. 開 `rag_rules.py`，說明無證據、低分、版本與業務矛盾的處理。
5. 開 `api.py`，指出真實模型、Qdrant 與 n8n 端點；明確區分模擬訂單 API 與已實作的外部服務連線。
6. 最後用測試和實測紀錄說明驗證範圍，以及正式試用前仍需確認的來源、權限與備份。
