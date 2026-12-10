# 作業中心、報表與LOG

用途：查某一次操作當時的結果。它與「作業日報」的所有來源目前快照不同，不由n8n產生。

## 程式與儲存

- app/ui_jobs.py：來源篩選、作業選擇、逐包表格及CSV／JSON下載。
- app/demo_operations.py：record_job、activity_log、operation_rows。
- demo_jobs：kind、shop、created_at與summary；summary.report_rows保存當次逐包快照。

載入訂單、匯入訂單、同步訂單、出貨檢查、確認安排與補抓寄件單會記錄成功完成的本機操作。安排或匯入失敗回滾時不會在這裡留下失敗作業；目前不是完整running／failed工作佇列，不能宣稱所有失敗都有稽核LOG。

## 怎麼看

1. 選工作來源與某次作業，核對編號、時間和作業名稱。
2. 查看逐包結果，下載本次作業CSV；報表保留當時狀態，不隨之後同步改寫。
3. 在作業中心展開LOG看summary，再下載JSON保存完整紀錄；訂單頁不顯示LOG。下載不重新執行作業。

「本機操作完成」只代表函式已完成，不是每個包裹都出貨成功。檢查會列出可安排與略過；匯入看新增／更新／略過／錯誤；補文件的new_documents是本次新補份數，available_documents及舊count是目前可下載份數，兩者不能混稱本次補抓量。

## 修改與驗證

新增作業類型時，先明確定義summary各數字的單位及逐包結果，再加record_job；勿只把任意count都稱為成功包數。

`python -m pytest -q tests/test_autoship_web.py tests/test_demo_operations.py`

須驗歷史報表不被新安排改寫、補抓重複不新增文件、下載純讀、來源識別與CSV／JSON內容。公開session資料庫重建後不保證保留，正式版另需持久化、備份及完整失敗稽核。
