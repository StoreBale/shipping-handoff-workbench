@echo off
cd /d "%~dp0"
docker compose up -d --no-deps n8n
if errorlevel 1 (
  echo Please start Docker Desktop and check the project .env file.
  pause
  exit /b 1
)
echo n8n is running in Docker: http://127.0.0.1:5678
echo Initial startup may take a short time.
echo Closing this window does not stop n8n.
pause
