# 核對與安排出貨

用途：只處理人員明確勾選並確認的包裹，避免跨店、重送與狀態變動。

## 程式

[ui_operator.py](../../app/ui_operator.py)在按「安排出貨」後開啟「核對出貨」dialog，列出精確清單；[demo_operations.py](../../app/demo_operations.py)的arrange_demo處理資料庫交易。此流程只操作展示資料，不呼叫正式平台出貨API。

## 核心規則

1. 每批1–50個不重複包裹，必須同平台與同賣場。
2. 按「確認安排」後才BEGIN IMMEDIATE，重新讀取全部所選狀態。
3. 任何包裹不存在、已取消或不是READY_TO_SHIP，整批拒絕並rollback。
4. 建立一筆demo_jobs及逐包demo_arrangements，全部成功才commit；order_pk唯一防止再次安排。
5. PROCESSED表示已安排，不能視為物流已收件；不寫交寄或收件時間。

## 如何調整與驗證

限制需改arrange_demo及介面提示，兩邊保持一致；不要只放寬按鈕。dialog重跑時建立自己的SQLite連線，不沿用另一執行緒的連線。

`python -m pytest -q tests/test_demo_operations.py tests/test_workbench.py`

人工勾兩包→核對返回不寫入→再次確認只改那兩包→重送被拒。聊天不能代替這個確認動作。
