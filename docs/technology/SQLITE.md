# SQLite資料與交易

[database.py](../../app/database.py)負責建表、查單與內部歷史；[demo_operations.py](../../app/demo_operations.py)管理本次模擬安排。

| 資料表 | 用途 |
|---|---|
| orders | 來源白名單payload；四欄唯一鍵 |
| imports | 每次匯入摘要 |
| notes | 獨立內部處理歷史，來源更新不覆蓋 |
| demo_state | 初次範例時間錨點 |
| demo_jobs | 新增、同步、檢查、安排與補文件；summary保存當次逐包報表 |
| demo_documents | 補抓的本機DEMO文件識別，不回寫來源payload或物流證據 |
| demo_arrangements | 包裹獨立安排事實，order_pk唯一 |

## 如何調整

表格由connect內CREATE TABLE IF NOT EXISTS建立。新增欄位不代表舊DB會自動遷移；此版session可重建範例，但正式多人版需版本化資料遷移及持久化備份。

SQL參數使用placeholder，不拼接使用者輸入。安排用BEGIN IMMEDIATE重查再寫入；預覽匯入rollback；任何批次失敗整體rollback。來源payload不能代替內部操作紀錄。

## 驗證

tests/test_demo_operations.py測原子性、狀態重查及下載純讀；tests/test_workbench.py測來源時間、一單多包與notes保留。

公開版暫存DB不保證跨重啟保存；不要把它當正式訂單系統或n8n無人值守的來源。
