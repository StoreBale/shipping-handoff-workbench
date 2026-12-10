# Python與專案分類

Python 3.13執行網站及業務規則。套件統一在[requirements.txt](../../requirements.txt)，不再提供每台電腦的啟動／安裝檔；訪客只用瀏覽器。

## 分層

- main.py：Streamlit入口；app/ui*.py：畫面與session。
- demo_operations、order_import、daily_report：模擬操作、來源更新及日報規則。
- shipping_rules：現行SQLite訂單證據守門；不代表已串正式物流。物流規則編輯表單與validation.py已退休。
- database：SQL；api：外部HTTP；chat／rag／rag_rules：問答分流與證據。
- scripts：維護、索引周邊與驗收；tests：回歸測試及專用資料。

## 修改方式

規則改業務模組，按鈕與排版改UI；不要在API檔決定訂單能否出貨。時間用app.common.now／dt，避免Windows與Linux時區不同。

維護環境依`python -m pip install -r requirements.txt`安裝。pytest用於無金鑰測試，Playwright用於真實Chrome驗收；不代表網站訪客需要安裝這些套件。Docker建置亦使用同一requirements。

## 驗證

`python -m pip check`及`python -m pytest -q`。外部服務測試另外執行，不能用本機服務可用掩蓋離線測試依賴機密的錯誤。
