# 在 PyCharm 啟動

## 最快方式

1. 在 PyCharm 開啟專案資料夾 `C:\Users\stor\Desktop\FORMEN`。
2. 在設定中搜尋 Python Interpreter，選擇現有環境的 `C:\Users\stor\Desktop\FORMEN\.venv\Scripts\python.exe`。原本專案已指向 `.venv`，若右下角顯示正確環境就不必重建。
3. 開啟根目錄 `run_pycharm.py`，右鍵選 **Run 'run_pycharm'**。
4. 在瀏覽器開啟 http://127.0.0.1:8501 。

`run_pycharm.py` 使用 PyCharm 目前選擇的 Python，再透過 `python -m streamlit run main.py` 啟動網站；不會切換到別台電腦的絕對路徑。不要直接把 `main.py` 當一般 Python 腳本執行，因為網頁需要 Streamlit 的執行環境。

## 已提供的執行設定

專案附上 `.run/Workbench.run.xml`。重新載入專案後，在右上角執行設定選 **Shipping Workbench**，按綠色執行鍵。這個設定直接執行 Streamlit module，可供 Run／Debug 使用。

如果沒有自動出現，選 **Run → Edit Configurations → ＋ → Python**，填入：

| 欄位 | 值 |
|---|---|
| Name | Shipping Workbench |
| Target／Module name | `streamlit`（選 Module name，不是 Script path） |
| Parameters | `run main.py --server.address 127.0.0.1` |
| Working directory | `C:\Users\stor\Desktop\FORMEN` |
| Python interpreter | `C:\Users\stor\Desktop\FORMEN\.venv\Scripts\python.exe` |

PyCharm 版本不同，設定頁分類名稱可能略有不同；重點是選既有 interpreter、Module name 和正確工作目錄。參考：[Interpreter 官方說明](https://www.jetbrains.com/help/pycharm/configuring-python-interpreter.html)、[Python 執行設定官方說明](https://www.jetbrains.com/help/pycharm/run-debug-configuration-python.html)。

## 新筆電第一次準備

先安裝 Python 3.13，在 PyCharm Terminal 執行：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

再依上方選擇這台筆電新建立的 `.venv\Scripts\python.exe`，不要直接複製桌機的 `.venv` 當作安裝。

## 真實 RAG 與 n8n

單獨啟動網站即可操作匯入、SQLite、出貨判斷、交班與本機 SOP 原文。要操作真實 RAG 和 Webhook，先開 Docker Desktop，在 PyCharm Terminal 執行：

```powershell
docker compose --profile local-rag up -d
docker compose --env-file n8n/.env -f n8n/compose.yaml up -d
.\.venv\Scripts\python scripts/check_services.py
```

第一次尚未建立服務的電腦，改用：

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_services.ps1
```

這會下載模型，建立本機設定、workflow 與 SOP 索引；既有 Secrets 先備份。網站「系統設定 → 服務與查核 → 檢查服務連線」可以查看實際狀態。

## 常見啟動狀況

- **Port 8501 is already in use**：已有網站在執行。先開現有網址；若要從 PyCharm 重開，先停止原本的 Run 或終端程序，再啟動一次。
- **找不到 Streamlit**：確認 interpreter 指到專案 `.venv\Scripts\python.exe`，不是 WindowsApps 的 Python 或系統的另一個版本。
- **改程式後仍像舊版本**：先按紅色 Stop，關閉原啟動程序，再重新 Run。不要同時保留兩個網站程序。
- **RAG／n8n 服務無法使用**：確認 Docker Desktop 與容器已啟動；網站的離線核心仍可操作，不能將本機文件模式當作向量 RAG 成功。

目前已以專案 Python 實際驗證啟動入口與網站，並檢查執行設定 XML；PyCharm IDE 裡的 interpreter 選擇與按鈕顯示需由使用者在自己的 IDE 確認。
