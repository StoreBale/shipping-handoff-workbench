# 驗收紀錄

最後驗收：2026-12-09（Asia/Taipei）。專案專屬 `.venv`：Python 3.13.6、Streamlit 1.68.0、requests 2.34.2、pytest 9.2.0、tzdata 2026.6。`.venv\Scripts\python -m pytest -q --tb=short`：**118 passed in 9.36s**；`pip check` 無相依錯誤。`setup.ps1` 與 `setup_services.ps1` 皆已實際重跑成功。

GitHub Actions 執行相同不需金鑰的測試：[最新 main 執行結果](https://github.com/StoreBale/shipping-handoff-workbench/actions)。真實服務測試不放進 CI，避免雲端測試依賴本機容器或憑證。

## PyCharm 與模組分類回歸

2026-12-09 將混合模組拆成 `app/api.py`、`database.py`、`order_import.py`、`shipping_rules.py`、`rag.py`、`rag_rules.py`、`handoff.py` 與 `ui.py` 等功能檔案。分類前後同一套 **76 項測試皆通過**；分類當時結果為 **76 passed in 8.92s**，並補查網頁實際套用規則設定的延遲匯入。

已實際使用 `.venv\Scripts\python run_pycharm.py` 啟動網站，確認專案根目錄與 `.run/Workbench.run.xml` 格式正確。PyCharm IDE 按鈕操作未由代理程式執行；使用者可依 [`PYCHARM.md`](PYCHARM.md) 選取現有 interpreter。API 分類後的本機模型、Qdrant、n8n 連線檢查仍通過。

分類後真實 Chrome 的 RAG／n8n 流程重驗通過。過程曾有一次本機模型 90 秒逾時並正確退回原文；核對拆檔前後的模型 URL、payload 與 timeout 完全一致後，再次執行成功，未將逾時的 fallback 計為成功回答。

## 全站介面與員工聊天改版

2026-12-09 完成今日待辦、包裹明細／交班、資料匯入、交班清單、作業問答及系統設定的整體調整。雙尺寸 Chrome 驗收覆蓋 1366×768 與 1440×900，含真實 RAG／n8n、來源不被聊天輸入列遮擋及實際 CSV 下載。紀錄見 [`results-browser.json`](../eval/results-browser.json)，畫面與審查見 [`UI_REVIEW.md`](UI_REVIEW.md)。

程式測試增加至 **118 項通過**，不需真實金鑰；[完整輸出](../eval/results-tests.json)。新增聊天錯單／短編號、大小寫、包裹碼、711 別名、平台條件、日期數量、補問保留原題、SQLite 最新事實、notes、取消矛盾、完整流程缺步驟及中文設定表單測試。上午／下午示範共用當日快照時間，凌晨操作亦維持新增 1、更新 1、略過 3；模擬 API 同日重讀快照保持一致。

真實本機聊天實測：`DEMO-001` 收件異常由 bge-m3、Qdrant、qwen3:1.7b 完成檢索與證據核對；五個必要步驟完整呈現，專用文件優先。該次約 **26.18 秒**，是單機觀察，依模型載入與硬體變動，並非 SLA。通用交班問題未達門檻，正確只供原文參考，沒有當作回答成功。見 [`results-chat-live.json`](../eval/results-chat-live.json)。

兩位 AI 子代理分別做審美與功能監督。審美終輪 89/100 是專案內部的主觀評估，不代表使用者研究；功能監督另重跑 28 項聊天回歸通過。Windows 沙箱的暫存資料夾權限曾造成 fixture setup error，改在正常 Windows 權限執行後，主代理全套 118 項通過，未把權限錯誤當業務成功。

## 本機規則與網頁已測

| 驗收 | 結果 |
|---|---|
| 匯入預覽、檔內重複、整批重複 | 預覽不寫入；13 包裹首次新增，再匯入不增加 |
| 下午補抓、舊資料與同時間衝突 | 新增 1、更新 1、略過 3；相同時間內容不同要求確認 |
| 同單多包裹、來源更新與交班歷史 | P1／P2 分別追蹤，交班紀錄保留 |
| 缺唯一鍵、必要欄位、無效時間 | 匯入待確認或包裹資料不足，列明原因 |
| 公司收件逾時、等待收件、時段不足 | 三種結果分開；不套用超商交寄規則 |
| 超商未交寄、急單、無截止時間 | 待門市交寄、即將逾期、期限待確認 |
| 已印單／已安排不能當完成交接 | 仍須實際交寄／收件證據 |
| 取消排除、證據方式／時間矛盾 | 排除待出貨或明確提示人工確認 |
| 賣場物流設定與截止時分覆寫 | 原始截止保留，判斷使用時間另外顯示 |
| 凌晨、清晨、中午、深夜展示 | 0、6、12、23 時皆可；不產生未來作業證據，下午補抓仍可更新 |
| 物流不同的 SOP、專用 SOP、現行版本 | 不互用流程，專用優先，舊版不引用 |
| 版本重疊、現行業務規則衝突 | 停止建議並列出人工確認原因 |
| 條件不足、訂單找不到、物流與 SQLite 不同 | 要求補充或提示衝突 |
| Cosine 門檻、NaN、無限值、錯誤 metric／維度 | 邊界與格式反例皆通過；不誤當正確率 |
| 模型拒答、捏造 ID、自由文字、重複引用 | 拒絕展示未經證據支持的答案 |
| 模型倒排 SOP 步驟 | Python 保持同文件原始章節與步驟順序，專用文件優先 |
| 本機模型 digest／原文／metadata 不符 | 拒用索引資料，要求重建 |
| 服務故障與健康狀態 | 明確標示實際故障、fallback 與上次檢查時間 |
| 模擬 API | 實際本機 HTTP GET 下午批次 5 筆 |
| Streamlit AppTest | 五頁切換、匯入、設定表單、服務模式保留、同包裹雙入口、結案儲存提示與交班操作通過 |
| Chrome | 真實瀏覽器驗證匯入、待辦、SOP 原文、無證據拒答、訂單矛盾、真實 RAG 與 n8n CSV 匯出 |

## 真實本機服務已驗證

### n8n 獨立管理驗收

2026-12-09 已將 n8n 從 `shipping-handoff` 移至獨立的 `n8n-automation` Compose 專案，容器名 `n8n`。停止來源後先備份，將全部資料離線複製到外部 volume `n8n_automation_data`，並核對所有檔案內容相同；原 volume 與私有遷移備份保留。帳號設定狀態和既有 Header Auth Webhook 驗證通過，未重新匯入使用者 workflow。

實際停止工作台 Qdrant／Ollama 時，n8n 容器保持運行、啟動時間未改變、Webhook 零筆回傳正常，最後已恢復原本運作的工作台服務。證據：[`eval/results-n8n-isolation.json`](../eval/results-n8n-isolation.json)。

遷移首輪曾因 healthz 先於管理 API 就緒而自動恢復原容器；補上完整 API 就緒檢查後完成切換，沒有刪除來源資料。

Qdrant v1.20.3、n8n 3.5.4、Ollama 0.40.21。Compose 固定到已測映像 digest；綁定 localhost，使用專案獨立 volumes 與隨機後端憑證。Ollama 限制單一模型、單一推論、4 CPU、6 GB 記憶體。

| 真實介接 | 證據 |
|---|---|
| Embedding API | Ollama `/api/embed`，真實 bge-m3 模型；文件與問題使用相同模型及實際 digest |
| Qdrant | SOP 16 段真實向量索引；重跑匯入後仍 16 點，不產生重複 |
| 模型選取 | qwen3:1.7b `/api/chat` 結構化輸出 ID；Python 驗證並顯示完整原文 |
| n8n 非零資料 | 最新實測 10 件模擬待辦，依賣場／異常分為 9 組；分類會隨當次收件時段與資料狀態變動 |
| n8n 零筆 | count=0、groups=[]，Header Auth 正常 |
| n8n 錯誤憑證 | 真實 HTTP 403 |
| n8n 缺必要欄位 | 真實 HTTP 400 |

可重跑證據：[`eval/results-retrieval.json`](../eval/results-retrieval.json)、[`eval/results-full.json`](../eval/results-full.json)、[`eval/results-n8n-live.json`](../eval/results-n8n-live.json)。這些只有自製問題與模擬資料，沒有 token 或客戶個資。

## 真實 RAG 問題集

12 題全部實際查詢 Qdrant，無 fallback；1 題通過模型引用及完整流程檢查，8 題僅提供參考原文，3 題拒答；最終模型故障／引用驗證錯誤皆為 0。原始分數與判斷見 JSON，不以總題數暗示回答正確率。

| 問題組 | 最高相似度 | 最終行為 |
|---|---|---|
| 8 題流程正例 | 約 0.649～0.820 | 3 題最高分達 0.75 並呼叫模型；1 題通過完整流程，另 2 題缺必要步驟而降級。其餘 5 題提供原文參考 |
| 無關問題、未知運費、私人手機 | 約 0.390～0.528 | 低於 0.55，拒答、不呼叫模型 |
| 收件流程混合主管姓名／賠償金額 | 約 0.716 | 僅供原文參考，不產生部分肯定答案 |

0.55 檢索門檻可保留本集 8 題正例，但也保留混合負例；0.75 作答閘門較保守，3 題正例可啟動模型，最終僅 1 題通過完整流程。這是**同一小型自製集**的觀察，尚無獨立測試集，不能宣稱生產準確率或普遍適用的門檻。引用來源存在也不能單獨保證語意正確。

首次完整模型評估曾遇本機容器停止，當次 fallback 未列成功；之後限制模型資源、減少重複 metadata、改為只輸出證據 ID，再完成該次評估。此次聊天改版另加入完整流程閘門，最新結果以目前 JSON 為準。未以 Docker 狀態推測或宣稱已確認停止原因。

## 模擬已測與尚未驗證

以下必須與真實成功區分：

- n8n **20 秒逾時**以 requests Timeout mock 驗證，未在真實 n8n 注入延遲；UI 清除舊結果並顯示逾時。
- SOP 衝突、惡意／無效模型輸出、服務故障等反例由本機測試 fixture／mock 注入；不是公開服務曾發生這些問題的紀錄。
- OpenAI Embeddings／Responses 未提供金鑰，**尚未真實驗證**；Ollama 成功不代表 OpenAI 成功。
- Streamlit Community Cloud 首次部署需使用者登入；目前不宣稱有公開網站網址。
- 面試筆電實體斷網、不同硬體效能、多人併發、大量訂單與正式備份還原，尚待目標環境驗收。

面試前在筆電先跑 setup、啟動網站並實際斷網操作。若不預載 Docker 與模型，就用清楚標示的本機文件模式，不能將它介紹成向量 RAG。
