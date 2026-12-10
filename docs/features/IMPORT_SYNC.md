# 匯入與模擬同步

用途：來源快照可以重複取得，仍保留最新狀態及本機操作。

## 程式

- [order_import.py](../../app/order_import.py)：read_csv、import_rows、csv_bytes。
- [demo_operations.py](../../app/demo_operations.py)：import_demo_rows、seed_demo、sync_demo。
- [ui_operator.py](../../app/ui_operator.py)：從「更多」→「匯入訂單」開啟dialog，提供白名單前20列預覽與「確認匯入」；範例檔在「更多」→「下載範例 CSV」。

## 規則與修改位置

唯一鍵為platform／shop／order_id／package_id。只有較新的source_updated_at可以覆蓋來源；相同時間內容不同略過並提示待確認，較舊來源略過。商品、數量、金額等白名單欄位與狀態一起採用，不能另行覆蓋。

預覽實際演算後rollback，確認才commit；新增／更新／略過／錯誤包含檔內重複。新欄位需同步改EXTRA、匯入驗證、CSV欄名與文件，不能原樣存整份外部payload。

「同步訂單」使用內建下午快照，每個來源第一次新增1／更新1／略過2；畫面只同步目前選到的來源；再次不新增同單。本機demo_arrangements與demo_jobs獨立，來源補抓不清掉安排紀錄。這個按鈕不呼叫真實蝦皮API。

## 驗證

`python -m pytest -q tests/test_demo_operations.py tests/test_workbench.py`

必查：預覽不寫入、整批重複、較舊與同時間衝突、一單多包、附加欄位跟隨來源時間、安排後再同步紀錄保留。


畫面上傳後先以commit=False實際演算並rollback，顯示新增／更新／略過／錯誤與前20列白名單欄位；按確認匯入才寫入及保存LOG。來源已取消與workflow_state=CANCELLED必須一致，矛盾資料拒絕整份模擬CSV。
