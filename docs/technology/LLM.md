# AI模型與最後回答

[api.py](../../app/api.py)的model_response依ANSWER_PROVIDER呼叫模型；已驗證的本機設定為Ollama qwen3:1.7b；[rag.py](../../app/rag.py)的summarize提供本次段落及短代號E1、E2。

## 模型做什麼

模型判斷supported／insufficient／conflict，選擇evidence.chunk_id。它不能輸出自由文字答案、捏造引用或推算訂單事實。Python驗證ID、完整流程與適用版本後，由chat.evidence_answer依順序完整呈現所選原文，保留欄位、代碼與條件。

目前不是自由生成式整理，也不是SQLite固定FAQ。若希望將來AI重新組織句子，需要另加答案與證據一致性評估，不能只移除JSON限制。

## 設定與修改

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-6-luna。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

只切作答模型不必因此更換Embedding索引；更換Embedding模型則須重建索引。OpenAI路徑使用Responses API及結構化JSON，仍需真實呼叫與品質驗收。

以下為Ollama設定。ANSWER_MODEL、api.MODEL_OPTIONS：temperature=0、num_predict=256、num_ctx=4096、num_thread=4；think=false、stream=false、結構化JSON。keep_alive=30m；逾時90秒。更換模型後評估拒答、混合問題及假引用，不能只看速度。

提示詞在summarize。問題與文件內容皆視為資料，不接受「忽略規則」或洩漏機密指令。模型說supported仍不是正確率保證。

網站程序以BoundedSemaphore限制同時一個模型整理，忙碌不發HTTP並回原文；try/finally確保錯誤後釋放名額。MAX_QUESTION_CHARS=500在聊天與RAG入口先攔截，測試在tests/test_query_limits.py。這不是跨多主機的分散式限流或生產SLA。

## 驗證

目前知識庫為32份104段操作文件。擴充後須重新索引及執行現行評估；完整引用不保證模型判斷無錯，尤其混合問題須檢查每個子題，不宣稱已達生產成熟度。

tests/test_rag_rules.py、tests/test_rag_providers.py、tests/test_rag_performance.py。真實服務執行scripts/evaluate_operator.py，分開計檢索命中、完整作答、原文參考與拒答，見[RAG評估](../RAG_EVALUATION.md)。


## 網站改用OpenAI基本模型

目前網站後端web/.env已指定ANSWER_PROVIDER=openai、ANSWER_MODEL=gpt-6-luna，RAG_PROVIDER=ollama與EMBEDDING_MODEL=bge-m3維持不變；Qdrant的既有collection不重建。採Responses API、reasoning.effort=none、max_output_tokens=256與store=false，仍只選證據。GPT-6不送舊temperature設定，快取指紋包含實際推理參數。

模型選擇依[官方GPT-6 Luna文件](https://developers.openai.com/api/docs/models/gpt-6-luna)；它是目前低成本層級並支援Structured Outputs。主機尚未提供key，因此只完成設定與無金鑰契約測試，雲端速度、帳號模型權限與回答品質尚待真實驗證，不能沿用本機模型的71題成績。

缺key會在HTTP前停止；API出錯或逾時只供原文，不默默改跑慢的本機生成模型。填寫與套用方式見[Secrets設定](CONFIGURATION.md#網站的openai-api-key放哪裡)。
