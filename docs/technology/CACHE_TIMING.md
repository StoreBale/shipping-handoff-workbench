# 快取與查詢耗時

[rag_cache.py](../../app/rag_cache.py)保存模型已驗證的證據選擇；[rag_runtime.py](../../app/rag_runtime.py)用ContextVar隔離每次查詢計時。

## 快取規則

TTL=300秒、容量128筆、LRU淘汰、深拷貝與Lock。key包含問題、保持順序的段落全文與metadata、作答provider／endpoint／模型digest、schema、提示詞及政策。score等當次數值不放key，但每輪先重新檢索並重驗，不能沿用舊高分作答。

不快取SQLite事實、服務錯誤或無效模型輸出；命中後仍核對現行範圍、完整步驟及新衝突。RAG_CACHE_ENABLED=0可暫停，用於無快取量測。

快取保存的是證據ID選擇，不是摘要或自由生成答案；最終由evidence_answer呈現本次驗證後的完整原文。ANSWER_PROVIDER切換會改變作答模型指紋，使舊選擇失效；RAG_PROVIDER仍控制Embedding。雲端作答尚未真實驗證。

## 計時

Embedding、Qdrant、模型與總計分開顯示；本機Ollama若提供load_duration、prompt_eval_duration等數字會記錄。ContextVar不保存問題或金鑰，避免不同訪客混用計時。

## 如何調整與驗證

TTL／容量改SelectionCache初始化，改key需檢查文件與模型變更是否失效；不要為了速度省略每輪SQL或證據核對。

`python -m pytest -q tests/test_rag_performance.py`。真實首次與快取分開量測；2026-12-10公開重測個案約17.44秒與0.33秒API總計（完整原文與供應者拆分後），不是所有新問題的速度保證。
