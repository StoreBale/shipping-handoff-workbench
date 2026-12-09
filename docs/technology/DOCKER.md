# Docker服務分工與維護

| Compose | 專案 | 管理內容 |
|---|---|---|
| web/compose.yaml | commerce-demo-web | 網站與選用的Cloudflare通道 |
| compose.yaml | shipping-handoff | Qdrant、Ollama |
| n8n/compose.yaml | n8n-automation | 獨立n8n及外部volume |

## 運行與資料

服務採restart: unless-stopped；Docker重啟後恢復原運行容器，手動停止者不自動啟動。Windows需持續開機、喚醒、連網，Docker Desktop需運作；登入後自啟為Docker Desktop的設定，不能保證未登入也運行。

網站Dockerfile以非root帳號執行，依requirements安裝，僅複製程式／自製SOP／範例，不複製Secrets。網站對本機18501，健康端點/_stcore/health。內部服務在localhost，網站容器透host.docker.internal連回桌機。

Qdrant、Ollama與n8n各有volume；不要用刪volume當作程式更新。網站session暫存DB則不保證跨重建保留。

## 更新與驗證

```powershell
docker compose -f web/compose.yaml up -d --build --no-deps web
docker compose -f web/compose.yaml ps
```

這只重建網站，不重啟通道或n8n。SOP更新另重索引。詳見[部署步驟](../DEPLOYMENT.md)。

變更Compose前檢查port、volume名稱與環境檔；不要輸出含完整機密的docker compose config到公開紀錄。驗證健康後再以瀏覽器實際新增／安排／問答／日報，不能只看容器Running。

## 新主機的首次重建

現行主機不需重跑。只有新主機或復原時，在安裝requirements後執行以下步驟；既有主機先備份volume及原加密金鑰，不重產覆蓋。

```powershell
python scripts/bootstrap_services.py
docker compose --profile local-rag up -d
docker volume create n8n_automation_data
docker compose --env-file n8n/.env -f n8n/compose.yaml up -d
docker compose exec -T ollama ollama pull bge-m3
docker compose exec -T ollama ollama pull qwen3:1.7b
```

n8n健康後，首次匯入自製日報及Header Auth，再發布；這會建立或更新專案範本，不用於日常啟動：

```powershell
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n import:credentials --input=/files/credentials.json
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n import:workflow --input=/files/daily-report-workflow.json
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n publish:workflow --id=shipping-demo-daily-report
python rag.py index
python scripts/configure_web.py
```

最後依部署文件建立網站與通道、實測健康與日報。首次n8n管理登入由主機擁有者完成，不將管理頁公開。
