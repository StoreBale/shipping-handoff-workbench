# 訂單工作台

用途：在同一頁完成範例載入、選工作來源、搜尋篩選與包裹勾選，接著進入安排或下載。

## 程式與資料

- [ui_operator.py](../../app/ui_operator.py)：首頁與表格。
- [demo_operations.py](../../app/demo_operations.py)：SOURCES、STATES、sample_orders、seed_demo、list_demo_orders。
- [範例CSV](../../samples/operator-demo.csv)、[欄位說明](../../samples/OPERATOR_FIELDS.md)。

首次按「載入訂單」產生蝦皮一店／蝦皮二店／Momo三個入口、120張訂單、121個包裹；DEMO-002分成P1／P2。時間以首次操作為錨點，重複載入不重建相同包裹；已有資料時可從「更多」再次載入。這些是自製展示資料，不是真實平台訂單。六狀態為待安排、已安排、運送中、已完成、未付款、已取消。

## 如何調整

樣本商品與比例改sample_orders；平台狀態文字改STATES。搜尋欄、物流及檢視選項改operator_page。改樣本數量時同步更新CSV／JSON、測試預期、日報與講稿。

勾選以四欄唯一鍵保存，不能用畫面列號當識別。切換工作來源清空勾選；跨頁同店勾選保留。非待安排不得確認。概覽為全部來源，清單是目前篩選範圍。

## 驗證

`python -m pytest -q tests/test_demo_operations.py tests/test_workbench.py`

瀏覽器：載入兩次仍120單121包；搜尋商品／訂單、從「更多」切物流、翻頁、切工作來源，確認勾選範圍正確。每個瀏覽器工作階段的資料彼此獨立。


訂單頁上方提供「同步訂單」；「更多」popover內有物流篩選、出貨檢查、補抓寄件單、匯出待出貨報表、匯出目前來源 CSV、匯入訂單、下載範例 CSV與載入訂單。勾選後按「安排出貨」，在「核對出貨」dialog按「確認安排」。明細與「下載寄件單」位於「包裹與寄件單」展開區；逐次報表與LOG只在作業中心。對照與限制見[auto ship網頁版](../AUTOSHIP_WEB.md)。
