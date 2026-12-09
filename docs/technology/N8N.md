# n8n獨立容器與日報工作流

[n8n/compose.yaml](../../n8n/compose.yaml)的專案n8n-automation只有n8n容器，資料存外部volume n8n_automation_data。停止網站或RAG不停止它。

## 現行流程

Webhook shipping-demo-report → Code驗證及依賣場分組 → Respond。範本[daily-report-workflow.json](../../n8n/daily-report-workflow.json)，程式[daily_report.js](../../n8n/daily_report.js)。不寄信、不安排出貨，內建AI助手不是必要設定。

Header Auth名稱X-Workbench-Key，值與後端N8N_HEADER_TOKEN一致；production webhook需發布後使用。Python核對回傳包裹、狀態、件數及當日作業，不能只相信count。

## 修改方式

修改daily_report.js後執行`python n8n/build_daily_workflow.py`產生JSON；在n8n管理介面匯入、核對Header Auth再發布。不要把測試URL寫成長期production URL。首次重建主機可用scripts/bootstrap_services.py產生私有匯入檔，平常不重匯使用者已修改的流程。

管理介面僅http://127.0.0.1:5678；Cloudflare不公開它。容器管理指令：

```powershell
docker compose --env-file n8n/.env -f n8n/compose.yaml ps
docker compose --env-file n8n/.env -f n8n/compose.yaml logs --tail 50
```

## 資料與驗證

N8N_ENCRYPTION_KEY與volume需成對備份，不能重新產生後覆蓋現有金鑰。清理專案不會刪除n8n內既有工作流。

`python -m pytest -q tests/test_daily_report.py`；真實服務`python scripts/verify_demo_live.py`驗零筆、分組、錯認證與缺欄位。09:00排程需持續來源，不使用訪客session資料庫冒充全站當日來源。
