# auto ship網頁模擬版的功能對照

產品範圍：將既有auto ship日常操作搬到網頁，提供自製範例、操作報表與LOG，再加RAG操作問答。不是另設異常工作台。頁面直接切換「蝦皮一店／蝦皮二店／Momo」，底下沒有店鋪階層。

本輪唯讀對照原專案frontend/operator_ui.py的訂單管理與作業中心；沒有載入client.local.json、Token、客戶訂單或原資料庫，沒有修改舊auto ship。

| 原auto ship | 本網站的模擬實作 |
|---|---|
| 切換工作賣場 | 單一工作來源選單；切換清除勾選與確認清單，文件／匯出隔離 |
| 同步訂單 | 模擬同步只更新所選來源，一筆新增、一筆更新與重複資料；不呼叫正式API |
| 搜尋、狀態、跨頁勾選 | 保留；每列是一個包裹，批次最多50包 |
| 出貨檢查 | 唯讀核對所選來源的狀態，保存逐包結果，不出貨 |
| 出貨所選訂單 | 核對精確包裹後模擬安排；提交時重查狀態，禁止重送 |
| 補抓寄件單 | 已安排等合格包裹補建本機DEMO文件資料，不改來源或重送 |
| 下載官方PDF | 本版僅自製DEMO HTML，不是官方PDF或條碼，不可實際交寄 |
| 匯出待出貨報表 | 匯出目前工作來源的待安排包裹CSV |
| 作業中心／報表 | 查每次新增、同步、檢查、安排及補文件作業；逐包CSV保存當次狀態 |
| LOG | 查看及下載實際模擬作業JSON紀錄；不是偽造的API執行日誌 |
| 新增RAG | 查工具操作SOP，訂單事實直接讀SQLite；無AI手冊作備援 |
| n8n附加功能 | 彙整目前快照與當日作業量，不替代每次作業報表 |

![作業中心報表與LOG](images/jobs.png)

## 程式分類

- app/demo_operations.py：模擬來源、同步、出貨檢查、安排、文件與逐包報表。
- app/ui_operator.py：訂單畫面與單層工作入口。
- app/ui_jobs.py：作業中心、歷史報表、LOG下載。
- app/api.py：HTTP、Embedding、模型及向量庫連線。
- app/chat.py／rag.py：聊天分流與有證據的SOP查詢。
- app/ui_reports.py／daily_report.py：日報與n8n。

SQLite保留platform＋shop＋order_id＋package_id四欄識別；shop是內部來源識別，並非要求使用者再選一層店鋪。蝦皮一店／二店的platform為蝦皮，Momo來源的platform為Momo，不能只改畫面名稱而繼續混用同一平台。

## 驗證與尚未提供的正式能力

tests/test_autoship_web.py驗來源同步隔離、三入口無次級店鋪、切換清除勾選與文件範圍、補抓不重送／不改來源，以及歷史報表不被後續作業改寫。瀏覽器驗收另跑scripts/browser_check.py。

這是模擬展示版，不是原auto ship正式API的完整替代：未接真實拉單／物流、未移植完整重寄與取消處理流程、正式PDF、遠端工作者與授權管理。RAG自動作答也仍有低覆蓋與混合子題漏答限制；不可宣稱已達正式出貨或成熟AI問答品質。
