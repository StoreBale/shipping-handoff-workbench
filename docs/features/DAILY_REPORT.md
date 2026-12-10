# 作業日報LOG與按需匯出

用途：區分目前訂單快照與今天按過的作業，供交接及面試展示。

## 程式

[daily_report.py](../../app/daily_report.py)建立payload與核對回傳；[ui_reports.py](../../app/ui_reports.py)以文字LOG顯示、保存快照、按需匯出CSV與LOG；[daily_report.js](../../n8n/daily_report.js)在n8n做分組。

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


## 畫面與下載

畫面採帶時間戳的可讀文字LOG，不再鋪統計卡與表格。report_log以同一份已核對結果產生文字；依序顯示產生方式、全部來源訂單／包裹數、今日同步／安排，以及三來源六狀態。展開「下載日報」才顯示CSV與LOG下載，檔案與畫面使用同一快照。零筆也能閱讀及下載；舊快照與來源未更新警示仍保留。
