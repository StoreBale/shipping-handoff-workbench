# Streamlit介面與工作階段

[main.py](../../main.py)呼叫[ui.py](../../app/ui.py)；四主頁分別為ui_operator、ui_jobs、ui_chat、ui_reports，管理頁為ui_settings。

## 運作方式

按鈕及widget會觸發程式重跑。使用st.session_state保留頁面、勾選、聊天、設定與SQLite檔案位置；不能把全域變數當訪客狀態。每個新工作階段建立獨立暫存DB，避免公開訪客互改示範訂單。

確認安排使用st.dialog；它可獨立重跑，因此確認時另建SQLite連線並關閉。表格用唯一鍵保存勾選，widget key包含來源、篩選條件與revision，避免舊表格選取沿用。

## 如何調整

共用色彩及間距改ui.py的CSS；單頁改相對ui檔。聊天的技術細節收在expander，主要畫面呈現員工可讀步驟。一般導航會請求回頁首；聊天長歷史可由Streamlit定位到最新訊息。表單及對話重跑仍保留狀態，不以捲動位置判斷資料是否已重設。

## 驗證

AppTest：tests/test_workbench.py。瀏覽器：`python scripts/browser_check.py`，維護環境需Playwright與Chrome；預設連127.0.0.1:18501，也可透過`--base-url`驗指定網址。

檢查1366×768與1440×900、dialog、跨工作區設定、無水平溢出；只看靜態截圖不足以驗證canvas勾選。
