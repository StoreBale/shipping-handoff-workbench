# 網站版檔案清理紀錄

清理目標：訪客只開網站；根目錄不保留每台Windows電腦的啟動安裝檔，Python套件只用requirements.txt。實際依賴與回歸情境保留，不只按「舊」字刪除。

## 已移除

- start_demo.cmd、start_n8n.cmd、run_pycharm.py、.run/Workbench.run.xml、setup.ps1、setup_services.ps1、docs/PYCHARM.md。
- requirements-dev.txt：Playwright合併固定版本至requirements.txt。
- 舊異常交班的app/handoff.py、app/orders.py、n8n/group.js、build_workflow.py、handoff-workflow.json及對應退休workflow測試；目前保留日報workflow。
- 舊交班真實服務驗收腳本與歷史JSON、重複中間報告、舊匯入／結案截圖。
- 13包舊範例CSV及產生CLI；現行公開範例為30單31包的operator-demo.csv／json。
- 舊n8n管理文件合併至technology/N8N.md，不保留過時啟動說明。

## 搬移與保留原因

- bootstrap_local.py移至scripts/bootstrap_services.py：主機重建憑證及日報私有匯入檔仍需使用，已移除退休workflow生成。
- app/demo.py移至tests/shipping_samples.py：只供物流證據／來源時間回歸，網站不再載入舊示範產生器。
- shipping_rules.py、物流SOP與新舊版本仍被聊天及版本篩選使用，不能刪除；使用說明見features/SHIPPING_RULES.md。
- Dockerfile、三組Compose、Cloudflare範本、requirements及維護／驗收scripts皆為現行主機所需。
- .venv、機密、備份與暫存artifacts不在Git交付；不刪正在使用的主機環境、容器、volume或n8n內既有workflow。

## 驗證方式

確認Python匯入與Markdown連結不指向已刪檔，跑完整pytest；將現行程式重建網站後，重驗公開健康、服務連線及主要瀏覽器流程。退休功能測試移除會使測試數改變，不能把舊數字當作清理後結果。
