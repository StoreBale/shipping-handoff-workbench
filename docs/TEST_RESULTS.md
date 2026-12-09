# 重建版驗收紀錄

驗收日期：2026-12-09（Asia/Taipei）。本輪以訂單作業、操作問答、作業日報為主；前版118項測試與89分評價不能代表本輪結果。

## 不需真實金鑰的本機測試

最新`python -m pytest -q --tb=short`：**223 passed in 25.62s**。清理前為224項，退休交班4測試移除後220項，再補3項公開問答長度、忙碌與名額釋放測試；現行日報零筆、逾時、認證與實際JS測試保留。`pip check`無相依錯誤。見[摘要](../eval/results-tests.json)；CI實際狀態以[GitHub Actions](https://github.com/StoreBale/shipping-handoff-workbench/actions)為準。

| 範圍 | 驗證行為 |
|---|---|
| 匯入 | 30單31包、重複匯入、下午新增1更新1略過2、舊來源與同時間衝突、附加欄位同交易 |
| 安排 | 精確包裹、同店1–50包、重複／取消／非待安排整批拒絕、交易原子性 |
| 文件 | DEMO非官方HTML、取消不可下載、重複下載純讀且不再次安排 |
| 聊天 | SQLite最新事實、多包裹補問、未知編號不套舊單、條件衝突、聊天不執行安排 |
| RAG | 現行版本、專用範圍、Cosine邊界、錯metric／維度、索引原文及模型digest、缺步驟、假ID拒絕 |
| 快取 | TTL／容量／深拷貝、模型與全文metadata失效、每輪重新檢索及SQL、低分和新衝突不可沿用答案 |
| 日報 | 零筆、單數與包數分開、當日作業、錯單／狀態／逾時／格式、空CSV欄名、Node執行Code節點 |
| 網頁 | AppTest新增、同步、模式跨頁保留、核對後才安排、dialog獨立資料庫連線 |
| 原物流 | 公司收件逾時、門市交寄、取消、證據矛盾、急單、缺時段等回歸保留 |

逾時與錯誤回應案例使用模擬API，不冒稱所有失敗均曾對真實服務製造故障。

## 真實本機RAG

實際使用Ollama bge-m3、Qdrant Cosine與qwen3:1.7b。已重新索引56段：16份操作文件40段，加原物流16段；文件與問題使用同一Embedding模型及實際digest。

[41題自製操作集](../eval/operator_cases.json)有37正例與4負例。[實測報告](../eval/results-operator-live.json)另附1題重複詢問；排除重複題，37正例皆命中預期文件，但只有**2題完整作答、35題僅原文參考**。4題未知費用／賠償／私人電話／無關問題皆拒答。不能宣稱37題皆答對，也不是獨立生產準確率。

門檻為檢索0.55、作答錨點0.75；距離=1−相似度。每個操作流程至少一段達作答門檻且必要步驟完整，高分仍須證據核對。沒有為了正例回答率直接降低門檻。[4種表徵比較](../eval/results-embedding-representation.json)亦未證明全域更換較好，故保留現有方式。

[冷啟動API剖析](../eval/results-rag-baseline.json)約26.15秒，其中模型載入約7.99秒。[重複問答實測](../eval/results-rag-warm-cache.json)第一次仍約26.45秒，後續約0.42／0.32秒；後兩次使用已驗證的文件選擇快取，但重新執行Embedding、Qdrant與條件核對。不同階段的觀察不能宣稱首次速度已改善或作為SLA。

模型改為同時保留兩模型、keep_alive 30分鐘，單一推論、4CPU、6GB；實際ollama ps確認雙模型已載入。OpenAI未配置金鑰，尚未真實驗證。

另測GTX1650 SUPER 4GB的Docker GPU：nvidia-smi可見，但兩種Flash Attention設定皆無法在90秒內完成模型初始化，因此**未採用GPU，已恢復CPU**，見eval/results-runtime-experiments.json。不把GPU可見當作加速成功。公開問題上限500字、同網站程序單一模型整理；忙碌供原文，不宣稱生產級限流或SLA。

## 真實本機n8n

新日報workflow已匯入並發布於獨立n8n容器；網站與RAG不與它共用Compose生命週期。執行`python scripts/verify_demo_live.py`通過，見[實測](../eval/results-demo-n8n-live.json)：

- 零筆0單0包；範例30單31包、3個賣場。
- 安排1包並同步後31單32包，當日同步1次、安排1包。
- 錯誤Header Auth回傳403，缺漏資料400。
- Python核對精確包裹、狀態與統計；沒有外部通知或真實出貨。

## Chrome與公開部署

Chrome 1366×768與1440×900皆通過實際勾選、確認、下載、同步、聊天、日報與設定持久驗收，見[瀏覽器報告](../eval/results-browser.json)。

Cloudflare臨時HTTPS網址亦以Chrome實測，[公開整合報告](../eval/results-public-live.json)：n8n回傳30單31包；RAG首次瀏覽器約15.22秒（模型14.10秒、API總計14.55秒），第二次約1.02秒（API總計0.42秒，已驗證快取）。介面實際展開Cosine分數、距離、引用版本及耗時。這是本次單機觀察，不是首次速度保證。

部署步驟與限制見[部署說明](DEPLOYMENT.md)。Quick Tunnel已成功，但不等於完成Cloudflare帳號及固定網域設定；固定網址與桌機重開機仍需另驗收。

公開展示只用自製資料，每個瀏覽器工作階段獨立SQLite。正式多人試用需另外處理持久化、備份與存取權限。
