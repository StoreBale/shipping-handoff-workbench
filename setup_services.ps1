$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw '請先執行 setup.ps1。' }
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw '請先安裝並啟動 Docker Desktop。' }

docker info --format '{{.ServerVersion}}' 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Docker 引擎未啟動，請先開啟 Docker Desktop。' }
& $pythonPath bootstrap_local.py --configure-local
if ($LASTEXITCODE -ne 0) { throw '本機設定建立失敗。' }
docker compose --profile local-rag up -d --quiet-pull
if ($LASTEXITCODE -ne 0) { throw '本機服務啟動失敗，請檢查連接埠與 Docker 日誌。' }
docker volume create n8n_automation_data
if ($LASTEXITCODE -ne 0) { throw 'n8n 資料 volume 建立失敗。' }
docker compose --env-file n8n/.env -f n8n/compose.yaml up -d --quiet-pull
if ($LASTEXITCODE -ne 0) { throw '獨立 n8n 啟動失敗。' }

$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $response = Invoke-WebRequest -Uri 'http://127.0.0.1:5678/healthz' -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch { }
    Start-Sleep -Seconds 2
}
if (-not $ready) { throw 'n8n 尚未就緒，稍後重跑此指令；不會刪除已保存資料。' }

docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n import:credentials --input=/files/credentials.json
if ($LASTEXITCODE -ne 0) { throw 'n8n 憑證匯入失敗。' }
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n import:workflow --input=/files/workflow.json
if ($LASTEXITCODE -ne 0) { throw 'n8n workflow 匯入失敗。' }
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n publish:workflow --id=shipping-demo-handoff
if ($LASTEXITCODE -ne 0) { throw 'n8n workflow 發布失敗。' }

docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n import:workflow --input=/files/daily-report-workflow.json
if ($LASTEXITCODE -ne 0) { throw '日報 workflow 匯入失敗。' }
docker compose --env-file n8n/.env -f n8n/compose.yaml exec -T n8n n8n publish:workflow --id=shipping-demo-daily-report
if ($LASTEXITCODE -ne 0) { throw '日報 workflow 發布失敗。' }

docker compose exec -T ollama ollama pull bge-m3
if ($LASTEXITCODE -ne 0) { throw 'Embedding 模型下載失敗。' }
docker compose exec -T ollama ollama pull qwen3:1.7b
if ($LASTEXITCODE -ne 0) { throw '作答模型下載失敗。' }
& $pythonPath rag.py index
if ($LASTEXITCODE -ne 0) { throw 'SOP 索引失敗。' }
& $pythonPath scripts/check_services.py
if ($LASTEXITCODE -ne 0) { throw '部分服務尚未通過實際驗證，請依上方狀態處理。' }
Write-Host '本機服務建置完成。執行 start_demo.cmd；n8n 管理介面 http://127.0.0.1:5678 。'
