# 作業日報與CSV

用途：區分目前訂單快照與今天按過的作業，供交接及面試展示。

## 程式

[daily_report.py](../../app/daily_report.py)建立payload與核對回傳；[ui_reports.py](../../app/ui_reports.py)顯示、保存快照、匯出CSV；[daily_report.js](../../n8n/daily_report.js)在n8n做分組。

## 計數規則

- 訂單數依平台／賣場／訂單編號去重；包裹數逐包計算。
- 目前已安排包含來源PROCESSED；當日安排數只計demo_jobs今天實際確認的展示包裹，不代表真實平台出貨量。
- 每賣場列出六狀態及可下載文件數。資料非當日須警示未更新。
- 訂單、日期或作業變動後，舊日報標記過時，需重新產生。

## 如何調整

新增欄位需同步改report_payload白名單、local_report、n8n的JS、send_report精確核對、CSV欄名。修改JS後執行`python n8n/build_daily_workflow.py`重建JSON，再人工匯入／發布；不會自動覆蓋n8n內修改。

## 驗證

`python -m pytest -q tests/test_daily_report.py tests/test_report_csv.py`

真實服務用`python scripts/verify_demo_live.py`。零筆正常CSV仍有欄名；同件數但錯包裹／狀態必須拒絕；逾時清除舊成功畫面。
