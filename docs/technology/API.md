# HTTP與模擬API

[api.py](../../app/api.py)集中requests、Embedding、模型與Qdrant；[daily_report.py](../../app/daily_report.py)呼叫n8n並核對業務回傳。

## 現行端點

| 服務 | 呼叫 |
|---|---|
| Ollama | GET /api/tags、POST /api/embed、POST /api/chat |
| Qdrant | collection設定／索引／points/query |
| n8n | POST /webhook/shipping-demo-report，X-Workbench-Key |
| 唯讀模擬API | GET /demo/orders；batch=afternoon回補抓快照 |

mock_api.py只提供自製資料的HTTP示範。首頁同步目前直接使用同一產生器，沒有呼叫真實蝦皮或這個HTTP端點。不要把介面「模擬同步」介紹為已串正式拉單。

## 如何調整

新增外部介接把HTTP放api層，資格與回傳事實核對留業務層。共用request將逾時／非JSON／HTTP錯誤轉RuntimeError；不能把錯誤吞掉當零筆成功。遠端Webhook要求HTTPS，localhost及Docker Desktop內部hostname例外。

## 驗證

tests/test_rag_providers.py與tests/test_daily_report.py驗證payload、錯格式與逾時；tests/test_workbench.py實際啟動隨機本機port驗模擬API。同日兩次GET應相同，避免測試資料每秒漂移。
