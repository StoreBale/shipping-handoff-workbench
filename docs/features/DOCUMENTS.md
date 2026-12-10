# 示範文件下載與列印

用途：展示安排後取件文件的操作；不產生正式物流寄件單。

## 程式

[demo_operations.py](../../app/demo_operations.py)的list_demo_orders判斷label_available，demo_label回傳HTML；[ui_operator.py](../../app/ui_operator.py)在「包裹與寄件單」展開區提供「下載寄件單」按鈕。

## 規則

- 只有PROCESSED／SHIPPED／COMPLETED且有示範追蹤碼才能下載，取消一律停用。
- HTML醒目標示DEMO與非官方；不含客戶姓名、電話、地址或正式條碼。
- 文件內容用html.escape處理。下載是純讀，不新增安排或作業紀錄。
- 下載、列印與安排都不是實際交寄證據。

## 如何調整與驗證

版面改demo_label的HTML／CSS；欄位來源仍需白名單。不要移除DEMO標記或自行製造官方條碼。

`python -m pytest -q tests/test_demo_operations.py`

安排後下載兩次，確認資料庫作業數不增加；取消後不能下載；用瀏覽器開HTML列印。現行功能不是PDF產生器。


## 補抓與資料表

從「更多」點「補抓寄件單」呼叫documents_demo，為已安排／運送中／已完成但缺識別的包裹寫入demo_documents；order_pk唯一，重複補抓不多建。來源payload與安排事實不修改；未安排及已取消不補。

list_demo_orders綜合來源追蹤碼、本機安排及補抓資料決定label_available。原始來源已取消時有效狀態優先取消，既有文件也停用；新CSV若取消與workflow_state矛盾，匯入拒絕。demo_label只產生目前有效的DEMO HTML，不是官方PDF。

補抓的LOG分開記錄new_documents（本次新增份數）及available_documents（目前可下載份數）。不是「可下載5份」就代表本次新增5份。另見[作業中心](JOBS.md)。
