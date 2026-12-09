# AI模型與最後回答

[api.py](../../app/api.py)的model_response呼叫Ollama qwen3:1.7b；[rag.py](../../app/rag.py)的summarize提供本次段落及短代號E1、E2。

## 模型做什麼

模型判斷supported／insufficient／conflict，選擇evidence.chunk_id。它不能輸出自由文字答案、捏造引用或推算訂單事實。Python驗證ID、完整流程與適用版本後，顯示人工staff_steps及原文。

目前不是自由生成式整理，也不是SQLite固定FAQ。若希望將來AI重新組織句子，需要另加答案與證據一致性評估，不能只移除JSON限制。

## 設定與修改

ANSWER_MODEL、api.MODEL_OPTIONS：temperature=0、num_predict=256、num_ctx=4096、num_thread=4；think=false、stream=false、結構化JSON。keep_alive=30m；逾時90秒。更換模型後評估拒答、混合問題及假引用，不能只看速度。

提示詞在summarize。問題與文件內容皆視為資料，不接受「忽略規則」或洩漏機密指令。模型說supported仍不是正確率保證。

網站程序以BoundedSemaphore限制同時一個模型整理，忙碌不發HTTP並回原文；try/finally確保錯誤後釋放名額。MAX_QUESTION_CHARS=500在聊天與RAG入口先攔截，測試在tests/test_query_limits.py。這不是跨多主機的分散式限流或生產SLA。

## 驗證

tests/test_rag_rules.py、tests/test_rag_providers.py、tests/test_rag_performance.py。真實服務執行scripts/evaluate_operator.py，分開計檢索命中、完整作答、原文參考與拒答，見[RAG評估](../RAG_EVALUATION.md)。
