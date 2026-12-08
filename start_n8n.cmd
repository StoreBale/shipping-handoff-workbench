@echo off
cd /d "%~dp0"
docker volume create n8n_automation_data >nul
if errorlevel 1 goto failed
docker compose --env-file n8n/.env -f n8n/compose.yaml up -d
if errorlevel 1 (
  goto failed
)
echo n8n is running in Docker: http://127.0.0.1:5678
echo Initial startup may take a short time.
echo Closing this window does not stop n8n.
pause
exit /b 0
:failed
echo Please start Docker Desktop and check n8n/.env.
pause
exit /b 1
