# n8n 在 Docker 獨立運行

n8n 使用自己的 `n8n/compose.yaml`，與工作台的 `compose.yaml` 分屬不同 Compose 專案。Docker Desktop 會顯示獨立的 `n8n-automation` 群組，裡面只有 `n8n` 容器；`shipping-handoff` 只管理 Qdrant 與 Ollama。停止工作台群組不會停止 n8n。

PyCharm 只啟動網站，按下交班按鈕時才呼叫 n8n Webhook；關閉 PyCharm 不會停止 n8n。

| 項目 | 目前設定 |
|---|---|
| Docker Compose 專案 | `n8n-automation` |
| n8n 容器 | `n8n` |
| 管理介面 | http://127.0.0.1:5678 |
| 持久化資料 | 外部 Docker volume `n8n_automation_data` |
| 加密金鑰設定 | `n8n/.env`，與工作台分開保存 |
| 時區 | Asia/Taipei |
| 重啟政策 | `unless-stopped` |

## 日常開啟與管理

先啟動 Docker Desktop，再雙擊專案根目錄 `start_n8n.cmd`；或在專案目錄執行：

```powershell
docker volume create n8n_automation_data
docker compose --env-file n8n/.env -f n8n/compose.yaml up -d
```

這只啟動 n8n，沿用原資料，不重新匯入 workflow，也不啟動 Streamlit、Ollama 或 Qdrant。`-d` 代表在背景運行，關閉終端視窗不會停止容器。

在 Docker Desktop 的 Containers 展開 `n8n-automation`，找到 `n8n`，即可查看狀態、Logs、Start／Stop。平常直接進 http://127.0.0.1:5678 管理 workflow。

第一次進入若要求建立 owner 帳號，請建立這個本機 n8n 的管理帳號；設定後登入即可管理已匯入的「模擬出貨異常交班」。這不是登入 n8n Cloud。

Workflow 可用名稱前綴及 tags 分類，例如 `出貨／異常交班`、`測試／Webhook 驗證`。修改後依 n8n 畫面完成儲存／發布；Production Webhook 需要發布的 workflow 才會生效。不要把編輯器測試 URL 當成長期使用的 Production URL。

**日常啟動不要重跑 `setup_services.ps1`。** 該檔用於建置環境，會重新匯入專案的 workflow 範本；日常編輯流程後使用上方啟動指令，保留你在 n8n 做的修改。

## AI 助手的 Connect a model 畫面

這是 n8n 內建 AI 助手的選用設定，不是啟動 n8n 或執行本作品交班流程的必要步驟。可先按右上角 × 關閉。

若要使用助手，Provider 必須與 API key 的供應商一致；選 Anthropic 時填自己的 Anthropic API key，Model 選該帳號有權限使用的模型。這會呼叫該供應商並依其 API 計費，與工作台 Python／Ollama 的 RAG 設定分開。現有交班 workflow 是 Webhook → Code → Respond，不需要 Anthropic 金鑰。

## 持續運作與 Windows 登入

目前已設定 `restart: unless-stopped`：Docker 運作時，容器異常退出可自動恢復；手動 Stop 的容器則保持停止，需再按 Start 或執行啟動指令。

如需 Windows 登入後自動啟動 Docker，在 Docker Desktop → Settings → General 勾選 **Start Docker Desktop when you sign in to your computer**。這是 Docker Desktop 的全機設定，不由 PyCharm 控制。

桌機必須開機、保持喚醒且 Docker 引擎運作，n8n 才能持續執行。關機或休眠期間無法執行排程；需要真正全天候的工作流時，部署主機本身也必須持續運行。

## 資料保存與維護

- Workflow、執行資料和 credentials 保存在獨立的 `n8n_automation_data` volume，停止容器不會刪除資料。
- `n8n/.env` 裡的 `N8N_ENCRYPTION_KEY` 是解密 credentials 所需設定，與 volume 一起妥善備份，不要提交 Git。
- 建議將重要 workflow 匯出 JSON 留存；JSON 範本不能代替完整 volume／金鑰備份。
- 停止 n8n：`docker compose --env-file n8n/.env -f n8n/compose.yaml stop`。
- 停止工作台：`docker compose --profile local-rag stop`，不包含 n8n。
- n8n 資料 volume 設為 external，不由工作台或 n8n Compose 的 down 指令刪除；仍需妥善備份，不要手動刪除該 volume。
- 本次從舊容器離線複製全部資料並核對檔案雜湊；舊 volume `shipping-handoff_n8n_data` 與 `data/local-services/` 的遷移備份保留，未重匯或重建既有 workflow。

參考：[Docker 自動重啟政策](https://docs.docker.com/engine/containers/start-containers-automatically/)、[Docker Desktop 登入啟動設定](https://docs.docker.com/desktop/settings-and-maintenance/settings/)、[n8n tags](https://docs.n8n.io/workflows/tags/)、[n8n Assistant](https://docs.n8n.io/deploy/host-n8n/configure-n8n/set-up-n8n-assistant)。
