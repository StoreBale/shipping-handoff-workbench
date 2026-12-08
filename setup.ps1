$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    py -3.13 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw '請先安裝 Windows Python 3.13。' }
}

# isolated 避免開發工具注入的 PIP_NO_INDEX；仍完整驗證 HTTPS 憑證。
& .\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw '套件安裝失敗，請檢查連線或系統憑證。' }
& .\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw '套件相依檢查失敗。' }
Write-Host '環境已就緒。執行 .\start_demo.cmd 啟動網站。可另執行 bootstrap_local.py 建立本機服務設定。'
