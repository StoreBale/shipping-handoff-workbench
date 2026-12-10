# 系統設定與健康檢查

用途：切換展示模式並辨識實際故障，讓連線問題不混成「查無答案」。

## 程式

[ui_settings.py](../../app/ui_settings.py)管理session選項；[health.py](../../app/health.py)實際呼叫服務；[check_services.py](../../scripts/check_services.py)供維護時檢查。

## 介面設定

- 操作問答：自動連線／本機文件查詢。
- 日報：本機預覽／n8n工作流。
- 檢查服務：Qdrant collection、Ollama模型是否存在、n8n零筆日報實際驗證。
- 收合區：證據政策與聊天檢索紀錄；不提供物流規則編輯表單。

模式跨頁保留，session結束不保證保留。填了網址不等於服務成功；檢查時間與錯誤需明示。OpenAI健康檢查不自動呼叫計費模型。

## 如何調整與驗證

選項文字及顯示改settings_page；新增服務檢查改check_services。金鑰只放後端設定，不新增員工輸入金鑰流程。

`python -m pytest -q tests/test_health.py tests/test_ui_settings.py tests/test_workbench.py`

切換模式後離頁再回來，值應相同；模擬Qdrant中斷／n8n認證失敗，應呈現真實錯誤。
