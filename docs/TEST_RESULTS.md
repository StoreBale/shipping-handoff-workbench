# 重建版驗收紀錄

最新驗收日期：2026-12-10（Asia/Taipei）；下列有明示日期的舊報告保留為歷史測量。本輪以訂單作業、操作問答、作業日報為主；前版118項測試與89分評價不能代表本輪結果。

## 不需真實金鑰的本機測試

最新`python -m pytest -q --tb=short`：**240 passed in 14.55s**。新增完整原文／CSV代碼保留、無AI手冊唯讀、作答供應者拆分、評估result=null與SOP分頁一致性測試。`pip check`無相依錯誤。見[摘要](../eval/results-tests.json)；CI實際狀態以[GitHub Actions](https://github.com/StoreBale/shipping-handoff-workbench/actions)為準。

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

實際使用Ollama bge-m3、Qdrant Cosine與qwen3:1.7b。已重新索引60段：17份操作文件44段，加原物流16段；文件與問題使用同一Embedding模型及實際digest。

[41題自製操作集](../eval/operator_cases.json)有37正例與4負例。[改為三入口與更新SOP前的歷史正式報告](../eval/results-operator-final.json)完整41題，關閉快取；37正例皆命中預期文件，但只有**2題完整作答、35題僅原文參考**。4題未知費用／賠償／私人電話／無關問題皆拒答。不能宣稱37題皆答對，也不是獨立生產準確率。

門檻為檢索0.55、作答錨點0.75；距離=1−相似度。每個操作流程至少一段達作答門檻且必要步驟完整，高分仍須證據核對。沒有為了正例回答率直接降低門檻。[4種表徵比較](../eval/results-embedding-representation.json)亦未證明全域更換較好，故保留現有方式。

[冷啟動API剖析](../eval/results-rag-baseline.json)約26.15秒，其中模型載入約7.99秒。[重複問答實測](../eval/results-rag-warm-cache.json)第一次仍約26.45秒，後續約0.42／0.32秒；後兩次使用已驗證的文件選擇快取，但重新執行Embedding、Qdrant與條件核對。不同階段的觀察不能宣稱首次速度已改善或作為SLA。

以下耗時報告為本輪提示／原文改動前的歷史觀察，不代表現行首次速度保證。模型設定同時保留兩模型、keep_alive 30分鐘，單一推論、4CPU、6GB；實際ollama ps確認雙模型已載入。OpenAI未配置金鑰，尚未真實驗證。

另測GTX1650 SUPER 4GB的Docker GPU：nvidia-smi可見，但兩種Flash Attention設定皆無法在90秒內完成模型初始化，因此**未採用GPU，已恢復CPU**，見eval/results-runtime-experiments.json。不把GPU可見當作加速成功。公開問題上限500字、同網站程序單一模型整理；忙碌供原文，不宣稱生產級限流或SLA。

## 真實本機n8n

新日報workflow已匯入並發布於獨立n8n容器；網站與RAG不與它共用Compose生命週期。執行`python scripts/verify_demo_live.py`通過，見[實測](../eval/results-demo-n8n-live.json)：

- 零筆0單0包；範例30單31包、3個賣場。
- 安排1包並同步後31單32包，當日同步1次、安排1包。
- 錯誤Header Auth回傳403，缺漏資料400。
- Python核對精確包裹、狀態與統計；沒有外部通知或真實出貨。

## Chrome與公開部署

Chrome 1366×768與1440×900皆通過實際勾選、確認、下載、同步、聊天、日報與設定持久驗收，見[瀏覽器報告](../eval/results-browser.json)。

三入口與SOP修改前，Cloudflare臨時HTTPS網址曾以Chrome實測，[公開整合報告](../eval/results-public-live.json)：n8n回傳30單31包；RAG首次瀏覽器約17.90秒（模型16.77秒、API總計17.44秒），第二次約0.95秒（API總計0.33秒，已驗證快取）。介面實際展開Cosine分數、距離、引用版本及耗時。這是本次單機觀察，不是首次速度保證。

部署步驟與限制見[部署說明](DEPLOYMENT.md)。Quick Tunnel已成功，但不等於完成Cloudflare帳號及固定網域設定；固定網址與桌機重開機仍需另驗收。

公開展示只用自製資料，每個瀏覽器工作階段獨立SQLite。正式多人試用需另外處理持久化、備份與存取權限。


## 最後R/A/G診斷與考核

正式0.75設定重跑41題仍為2 answered、35 reference_only、4 refused；兩個完整回答逐讀均符合所問下載／取消情境。未以放寬門檻提高表面回答率。研究分支兩輪候選語意正例7／14及4／14，均未達接受標準。固定正確證據A/G對照由3／7改善為6／7，但混合未知子題仍漏答，不是端到端準確率。詳見[RAG診斷](RAG_DIAGNOSIS.md)、[校準](RAG_CALIBRATION.md)。

目前移除重複摘要metadata，以完整原文為唯一依據，[實際核對Qdrant索引](../eval/results-index-final.json)60段、Cosine1024維且無重複摘要欄位；分頁SOP為1.2版、每頁5包。操作手冊無AI、無HTTP且不改資料庫，已有AppTest驗證。真正OpenAI作答與混合供應者配置未呼叫付費服務，僅契約測試，不宣稱真實驗證。


## auto ship網頁版調整

三個單層工作來源為蝦皮一店／蝦皮二店／Momo，無次級店鋪。新增出貨檢查、補抓本機示範文件、逐次作業中心、CSV報表及JSON LOG；來源同步隔離、補文件不改來源／不出貨、歷史報表不隨後續操作改寫均由tests/test_autoship_web.py驗證。原41題RAG與固定證據結果為更新SOP前的歷史，不冒稱本輪新知識庫的完整作答率。


[本輪公開入口驗收](../eval/results-autoship-public.json)另驗證三來源直接切換、Momo檢查與報表／LOG下載。雙尺寸本機Chrome也已驗證來源CSV隔離、出貨檢查與作業中心。
