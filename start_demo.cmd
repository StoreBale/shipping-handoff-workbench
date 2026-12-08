@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -m streamlit run main.py --server.address 127.0.0.1
  goto done
)
echo Please run setup.ps1 first to create the project environment.
:done
pause
