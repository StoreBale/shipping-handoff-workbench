# n8n 在 Docker 獨立運行

本專案的 n8n 已由 `compose.yaml` 建立在 Docker，與 PyCharm／Streamlit 網站分開。PyCharm 只啟動網站，按下交班按鈕時才呼叫 n8n Webhook；關閉 PyCharm 不會停止 n8n。

| 項目 | 目前設定 |
|---|---|
| Docker Compose 專案 | `shipping-handoff` |
| n8n 容器 | `shipping-handoff-n8n-1` |
| 管理介面 | http://127.0.0.1:5678 |
| 持久化資料 | Docker volume `shipping-handoff_n8n_data` |
| 時區 | Asia/Taipei |
| 重啟政策 | `unless-stopped` |

## 日常開啟與管理

先啟動 Docker Desktop，再雙擊專案根目錄 `start_n8n.cmd`；或在專案目錄執行：

```powershell
docker compose up -d --no-deps n8n
```

這只啟動 n8n，沿用原資料，不重新匯入 workflow，也不啟動 Streamlit、Ollama 或 Qdrant。`-d` 代表在背景運行，關閉終端視窗不會停止容器。

在 Docker Desktop 的 Containers 展開 `shipping-handoff`，找到 n8n，即可查看狀態、Logs、Start／Stop。平常直接進 http://127.0.0.1:5678 管理 workflow。

第一次進入若要求建立 owner 帳號，請建立這個本機 n8n 的管理帳號；設定後登入即可管理已匯入的「模擬出貨異常交班」。這不是登入 n8n Cloud。

Workflow 可用名稱前綴及 tags 分類，例如 `出貨／異常交班`、`測試／Webhook 驗證`。修改後依 n8n 畫面完成儲存／發布；Production Webhook 需要發布的 workflow 才會生效。不要把編輯器測試 URL 當成長期使用的 Production URL。

**日常啟動不要重跑 `setup_services.ps1`。** 該檔用於建置環境，會重新匯入專案的 workflow 範本；日常編輯流程後使用上方啟動指令，保留你在 n8n 做的修改。

## 持續運作與 Windows 登入

目前已設定 `restart: unless-stopped`：Docker 運作時，容器異常退出可自動恢復；手動 Stop 的容器則保持停止，需再按 Start 或執行啟動指令。

如需 Windows 登入後自動啟動 Docker，在 Docker Desktop → Settings → General 勾選 **Start Docker Desktop when you sign in to your computer**。這是 Docker Desktop 的全機設定，不由 PyCharm 控制。

桌機必須開機、保持喚醒且 Docker 引擎運作，n8n 才能持續執行。關機或休眠期間無法執行排程；需要真正全天候的工作流時，部署主機本身也必須持續運行。

## 資料保存與維護

- Workflow、執行資料和 credentials 保存在 `n8n_data` volume，停止容器不會刪除資料。
- `.env` 裡的 `N8N_ENCRYPTION_KEY` 是解密 credentials 所需設定，與 volume 一起妥善備份，不要提交 Git。
- 建議將重要 workflow 匯出 JSON 留存；JSON 範本不能代替完整 volume／金鑰備份。
- `docker compose stop n8n` 只停止 n8n；`docker compose --profile local-rag stop` 會停止整組服務。
- `docker compose down -v` 會刪除這份 Compose 的持久化 volumes，不能當作日常停止方式。

參考：[Docker 自動重啟政策](https://docs.docker.com/engine/containers/start-containers-automatically/)、[Docker Desktop 登入啟動設定](https://docs.docker.com/desktop/settings-and-maintenance/settings/)、[n8n tags](https://docs.n8n.io/workflows/tags/)。
