# 真實Embedding API

[api.py](../../app/api.py)的embed將文字送實際API，本機使用Ollama bge-m3，向量1024維。文件輸入為標題、章節、原文與aliases；問題直接向量化，兩者必須使用同一模型。

## 設定

RAG_PROVIDER=ollama、OLLAMA_URL、EMBEDDING_MODEL=bge-m3。OpenAI路徑亦實作，但未配置金鑰時不得稱已真實驗證。

embedding_revision從/api/tags取得本機模型digest；同名模型更換權重會拒用舊索引。embed驗證回傳模型、筆數、維度一致、有限非零向量；不接受NaN、無限值與錯誤序號。

## 如何調整

改模型前先取得實際向量維度，重建該模型collection並重新評估Cosine門檻。不要只改ANSWER_MODEL以為向量模型也變。修改文件表徵亦需重索引，aliases不是模型回答的證據替代品。

## 驗證

tests/test_rag_providers.py測格式與模型隔離，tests/test_operator_retrieval.py測別名及舊文字相容。真實索引：`python rag.py index`；每批4段，需本機服務持續可連線。本輪16段批次在本機負載下逾時，改4段後完成104段；全部向量完成後才發布，失敗不寫入半套索引。


## 閒置後的冷啟動

實測第一次本機模型載入約23.87秒，雲端核對本身約3.90秒，兩者必須分開量測。embed目前使用keep_alive=-1保留本機向量模型，避免原先30分鐘閒置後卸載；已透過/api/ps核對常駐。這會持續使用模型記憶體，Docker／Ollama重啟後仍可能需要首次載入，不能保證永遠沒有冷啟動。[Ollama記憶體設定說明](https://docs.ollama.com/faq#how-do-i-keep-a-model-loaded-in-memory-or-make-it-unload-immediately)
