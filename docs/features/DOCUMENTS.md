# 示範文件下載與列印

用途：展示安排後取件文件的操作；不產生正式物流寄件單。

## 程式

[demo_operations.py](../../app/demo_operations.py)的list_demo_orders判斷label_available，demo_label回傳HTML；[ui_operator.py](../../app/ui_operator.py)提供下載按鈕。

## 規則

- 只有PROCESSED／SHIPPED／COMPLETED且有示範追蹤碼才能下載，取消一律停用。
- HTML醒目標示DEMO與非官方；不含客戶姓名、電話、地址或正式條碼。
- 文件內容用html.escape處理。下載是純讀，不新增安排或作業紀錄。
- 下載、列印與安排都不是實際交寄證據。

## 如何調整與驗證

版面改demo_label的HTML／CSS；欄位來源仍需白名單。不要移除DEMO標記或自行製造官方條碼。

`python -m pytest -q tests/test_demo_operations.py`

安排後下載兩次，確認資料庫作業數不增加；取消後不能下載；用瀏覽器開HTML列印。現行功能不是PDF產生器。
