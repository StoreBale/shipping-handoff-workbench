# AI模型與最後回答

[api.py](../../app/api.py)依ANSWER_PROVIDER呼叫模型；[rag.py](../../app/rag.py)提供本次SOP與短代號E1、E2。網站目前採OpenAI gpt-6-luna；Embedding與Qdrant仍在本機。雲端已真實呼叫，結果見[雲端驗收](../../eval/results-cloud-acceptance.json)及[完整題集](../../eval/results-cloud-rag-live.json)。

## 模型的工作

模型只判斷supported／insufficient／conflict與選擇evidence.chunk_id，不自由改寫公司規則。Python核對引用、現行版本與完整流程，再由chat.evidence_answer呈現原文。訂單狀態直接查SQLite；聊天不執行出貨。

網站預設快速查詢先顯示原文，按「AI 核對」才呼叫模型；系統設定選自動連線可每題自動核對。原文參考不算AI作答。未知政策、混合問題、版本與衝突仍須評估，引用存在不等於答完整題。

## 目前設定

- RAG_PROVIDER=ollama、EMBEDDING_MODEL=bge-m3；問題與文件使用同一個1024維模型。
- ANSWER_PROVIDER=openai、ANSWER_MODEL=gpt-6-luna；Responses API、reasoning.effort=none、max_output_tokens=256、store=false、結構化JSON；不送舊temperature參數。
- 檢索0.55、作答錨點0.75、top_k=5；沒有為提高回答率調低門檻。
- 只改作答模型不重建向量；改SOP或Embedding才需索引更新。[官方模型規格](https://developers.openai.com/api/docs/models/gpt-6-luna)。

本機qwen3:1.7b仍是可明確設定的替代路徑，temperature=0、num_predict=256、num_ctx=4096、num_thread=4、think=false；沒有在雲端失敗時自動切回慢的本機生成。

## 故障、快取與驗證

缺key在HTTP前停止；API錯誤或逾時保留檢索原文。網站程序只允許一個模型請求，忙碌不排長隊，finally釋放名額。問句最多500字，沒有跨主機分散式限流保證。

快取只保存已驗證的證據選取；每輪仍重讀SQLite、重新檢索並檢查版本／新衝突。模型參數與金鑰指紋改變會失效。原文查詢速度與模型推理速度需分開說明，見[耗時](CACHE_TIMING.md)。

測試涵蓋tests/test_answer_provider.py、test_rag_rules.py、test_rag_providers.py、test_rag_performance.py。真實評估仍有保守漏答及低完整作答覆蓋，不能把雲端連線成功說成員工問答已成熟。
