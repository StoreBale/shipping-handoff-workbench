# 程式分類與面試導讀

框架保持Python＋Streamlit＋SQLite，依功能分檔。新版是auto ship流程的安全模擬展示，加上操作RAG與日報工作流；沒有連真實賣場。

| 分類 | 主要檔案 | 業務責任 |
|---|---|---|
| 網站入口 | main.py / Dockerfile | Docker執行Streamlit，訪客直接開網址 |
| 導航與session | app/ui.py | 四個工作區、獨立模擬DB、切頁回頁首 |
| 訂單介面 | app/ui_operator.py | 一鍵資料、篩選勾選、確認對話框、文件與紀錄 |
| 問答介面 | app/ui_chat.py | 聊天補問、來源與檢索條件、無AI操作手冊 |
| 作業中心 | app/ui_jobs.py | 每次作業報表、LOG及CSV／JSON下載 |
| 日報介面 | app/ui_reports.py | 快照與當日作業統計、CSV匯出 |
| 管理設定 | app/ui_settings.py | 模式切換、健康檢查與診斷 |
| 模擬操作 | app/demo_operations.py | 範例產生、同步、同賣場1–50包、狀態重查、HTML文件 |
| SQLite | app/database.py | 訂單、獨立安排、作業紀錄、來源錨點 |
| 匯入 | app/order_import.py | 複合唯一鍵、來源時間順序、白名單同交易更新 |
| API | app/api.py | HTTP、真實Embedding、模型、Qdrant；不包含蝦皮正式API |
| 日報 | app/daily_report.py | SQL事實、統計、n8n回傳精確核對 |
| 對話 | app/chat.py | 通用操作FAQ、訂單查詢分流、缺條件補問、evidence_answer完整原文；不能執行安排 |
| RAG流程 | app/rag.py | 適用範圍、namespace、真實檢索、完整流程閘門 |
| RAG規則 | app/rag_rules.py | 分數、版本、引用、缺步驟與衝突 |
| 文件 | app/sop_documents.py / sops/ | Markdown完整原文切段、版本與固定UUID |
| n8n | n8n/daily_report.js / daily-report-workflow.json | 模擬旗標、狀態、唯一包裹、按賣場統計 |
| 模擬HTTP | mock_api.py | /demo/orders唯讀示範回應 |

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-4.1-mini。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

「操作手冊」直接查閱目前生效的operator_文件，先選主題分類再選文件，顯示名稱、版本、章節及完整原文，不呼叫Embedding、Qdrant或作答模型，不計入RAG作答覆蓋。

## 資料流

```mermaid
flowchart LR
  Seed[新增範例或模擬同步] --> Import[白名單與來源時間驗證]
  Import --> DB[(SQLite訂單)]
  DB --> List[篩選及勾選]
  List --> Confirm[核對精確包裹]
  Confirm --> Tx[同賣場與狀態重查交易]
  Tx --> Jobs[(獨立安排與作業紀錄)]
  Jobs --> Label[HTML示範寄件單]
  DB --> Facts[訂單事實查詢]
  Facts --> Chat[聊天回覆]
  SOP[現行操作SOP] --> Embed[Embedding與Qdrant]
  Embed --> Model[模型選流程]
  Model --> Guard[引用與完整步驟核對]
  Guard --> Chat
  DB --> Report[Python日報快照]
  Jobs --> Report
  Report --> N8N[n8n驗證分組]
  N8N --> Verify[Python核對回傳]
  Verify --> CSV[顯示及CSV]
```

## 為什麼分開保存

- orders保存來源快照；demo_arrangements保存按鈕已安排的事實，來源補抓不會清掉本機紀錄。
- demo_jobs保留新增範例、模擬同步與安排紀錄。日報的當日安排量來自它，不把初始樣本中的PROCESSED算成今天按過。
- notes保留既有獨立內部紀錄，匯入不覆蓋。
- 對話框確認會獨立重跑，因此每次確認建立自己的SQLite連線並關閉，不跨執行緒沿用連線。
- 下載文件是純讀。HTML顯示DEMO／非官方，不能當正式寄件單。

## 規則怎麼對應真實操作

| 規則 | 避免的問題 |
|---|---|
| 四欄唯一鍵 | 同號跨賣場或一單多包混在一起 |
| 較舊／同時間不覆蓋 | 補抓時把較新狀態、商品或金額蓋回舊版 |
| 一批同賣場、最多50包 | 選錯賣場或超出確認範圍 |
| 提交前BEGIN IMMEDIATE重查 | 勾選後狀態改變仍送出或兩次安排 |
| 唯一order_pk安排紀錄 | 重複按確認造成重送 |
| 來源取消優先、關閉文件 | 取消後仍提供可操作文件 |
| PROCESSED與交寄時間分開 | 將已安排誤說成物流已收件 |
| 聊天只讀 | 語言模型替使用者執行未確認的操作 |
| operator namespace | 問答限定目前工具操作文件，避免混用不相干規範 |
| 完整流程與來源ID | 只有一小段證據就拼成完整建議 |
| n8n精確回傳核對 | 同件數但錯單、重複包裹、偽造狀態 |

目前知識庫僅保留32份operator SOP、104段，按六類操作主題管理。shipping_rules保留於SQLite訂單證據守門；系統設定不提供物流規則編輯表單，validation.py已退休。每項功能與技術的維護方式由[文件索引](README.md)進入。


本輪改為auto ship網頁模擬版：單層工作來源直接切換蝦皮一店／蝦皮二店／Momo；app/ui_jobs.py為新增的作業中心，提供當次報表及LOG。詳細對照見[AUTOSHIP_WEB](AUTOSHIP_WEB.md)。
