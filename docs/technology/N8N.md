# n8n：可選的作業日報工作流

## 現在做什麼

n8n負責驗證並彙整Python傳來的模擬訂單快照，回傳各來源件數與產生時間。它不拉單、不安排出貨、不呼叫RAG模型、不寄信；目前也沒有09:00排程。

```mermaid
flowchart LR
    A[網站按產生作業日報] --> B[Python讀SQLite與當日作業]
    B -->|JSON＋Header Auth| C[n8n Webhook]
    C --> D[Code驗證與分組]
    D --> E[Respond回傳]
    E --> F[Python核對精確包裹與件數]
    F --> G[網站顯示／CSV下載]
```

workflow只有三個節點，範本為[daily-report-workflow.json](../../n8n/daily-report-workflow.json)，Code原文為[daily_report.js](../../n8n/daily_report.js)。不用設定n8n內AI Assistant的Provider或API key；本專案RAG由Python連Ollama／Qdrant處理。

## 網站怎麼操作

1. 訂單作業按新增範例，先做同步、檢查或安排。
2. 系統設定將「日報產生方式」選為「n8n 工作流」。
3. 作業日報按「產生作業日報」，核對件數與模式，再下載CSV。

回傳包含目前訂單數、包裹數、來源六狀態、可下載文件數、當日同步次數與本機安排包裹數。「作業中心」的逐次報表／LOG直接讀SQLite，不經n8n。來源原本PROCESSED不算今天按過的安排。

## 為什麼用n8n

單純統計Python就能完成，本機預覽已實作相同結果；n8n不是基本出貨的必要元件。此處展示如何把工作流獨立管理、透過驗證契約串接，日後再按實際需求加排程或通知，而不是把目前沒有的自動化當成果。

## 驗證與錯誤

Header名稱為X-Workbench-Key，token只存在後端N8N_HEADER_TOKEN；production webhook須發布。Code檢查模擬旗標、四欄唯一鍵、重複包裹、六狀態、文件旗標與操作統計，再依來源名稱shop分組。內建三來源名稱唯一；自訂CSV若不同平台共用同名來源，日報會合併該名稱，正式支援此情境須調整Python與workflow的分組契約，不能宣稱已完整分平台。

Python再核對訂單、包裹、狀態、分組、日期及活動數；同件數但錯包裹也拒絕。零筆是合法結果，仍有空CSV欄名。逾時、認證或格式錯誤不能當成功，必要時明確切回本機預覽；健康檢查會實際送一次零筆請求。

## 獨立容器與維護

[n8n/compose.yaml](../../n8n/compose.yaml)是獨立n8n-automation專案，外部volume為n8n_automation_data，重啟策略unless-stopped。停止網站或RAG不停止n8n；資料卷及N8N_ENCRYPTION_KEY需成對備份，不能因清理專案刪掉。

管理介面僅http://127.0.0.1:5678，Cloudflare只公開網站。不要為更新本作而覆蓋使用者其他workflow。查看容器：

```powershell
docker compose --env-file n8n/.env -f n8n/compose.yaml ps
docker compose --env-file n8n/.env -f n8n/compose.yaml logs --tail 50
```

修改JS後執行`python n8n/build_daily_workflow.py`重建可匯入JSON，再匯入、核對Header Auth並發布；平常不要重新匯入覆蓋在n8n介面調整的版本。首次主機復原使用scripts/bootstrap_services.py產生私有匯入檔。

日後09:00排程必須在持續運作主機，能取得當天來源資料。訪客session的暫存SQLite不是共享排程來源；沒有當天資料就標示尚未更新。目前未提供自動拉單排程或通知。

驗證：`python -m pytest -q tests/test_daily_report.py`；真實服務：`python scripts/verify_demo_live.py`。真實驗收含零筆、件數、錯認證與缺欄位；逾時是mock案例，不冒稱曾製造真實服務中斷。
