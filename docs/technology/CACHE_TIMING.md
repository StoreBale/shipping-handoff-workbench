# 快取與查詢耗時

[rag_cache.py](../../app/rag_cache.py)保存模型已驗證的證據選擇；[rag_runtime.py](../../app/rag_runtime.py)用ContextVar隔離每次查詢計時。

## 快取規則

TTL=300秒、容量128筆、LRU淘汰、深拷貝與Lock。key包含問題、保持順序的段落全文與metadata、作答provider／endpoint／模型digest、schema、提示詞及政策。score等當次數值不放key，但每輪先重新檢索並重驗，不能沿用舊高分作答。

不快取SQLite事實、服務錯誤或無效模型輸出；命中後仍核對現行範圍、完整步驟及新衝突。RAG_CACHE_ENABLED=0可暫停，用於無快取量測。

快取保存的是證據ID選擇，不是摘要或自由生成答案；最終由evidence_answer呈現本次驗證後的完整原文。ANSWER_PROVIDER切換會改變作答模型指紋，使舊選擇失效；RAG_PROVIDER仍控制Embedding。雲端作答已真實驗證，仍須逐題核對引用與完整性。

## 計時

Embedding、Qdrant、模型與總計分開顯示；本機Ollama若提供load_duration、prompt_eval_duration等數字會記錄。ContextVar不保存問題或金鑰，避免不同訪客混用計時。

## 如何調整與驗證

TTL／容量改SelectionCache初始化，改key需檢查文件與模型變更是否失效；不要為了速度省略每輪SQL或證據核對。

`python -m pytest -q tests/test_rag_performance.py`。真實首次與快取分開量測；2026-12-10公開重測個案約17.44秒與0.33秒API總計（完整原文與供應者拆分後），不是所有新問題的速度保證。


## 快速查詢與按需AI

網站預設generate=False，先通過SQLite／適用版本／衝突／Cosine與原文完整性檢查，再提供檢索原文；它是檢索參考，不計為AI完整回答。完整流程按step_order排列。需要時才按「AI 核對」，重新檢索並使用原有模型與引用驗證；不是回傳寫死答案或降低門檻。若希望每題都核對，可在設定選自動連線。

本輪真實本機三題原文查詢0.439–0.611秒，SQLite查單0.013秒，見[量測](../../eval/results-quick-lookup-live.json)。這是本機API時間，不含公開網站網路與繪製；沒有呼叫生成模型。原模型路徑仍可能25–66秒，不能把原文速度宣稱成AI推理速度。


公開Chrome實測同一問題原文2.151秒可見，點AI核對後54.514秒完成；確認真實模型有呼叫、完整限制仍在、對話仍是原有兩則。見[公開查詢驗收](../../eval/results-quick-lookup-public.json)。外網數字只代表這次環境，沒有保證所有新題都在兩秒內。


## OpenAI套用後的實測

2026-12-11正式使用網站後端key。公開瀏覽器未命中選擇快取的完整回答4.087秒可見；同題快取0.944秒、SQLite查單0.932秒、無依據拒答1.376秒。[原始結果](../../eval/results-cloud-public.json)。這些包含網路與繪製，是一次實測，不是所有問題的保證。先前54.514秒是本機生成歷史結果，不再代表目前雲端路徑。

最終題集中真正呼叫雲端模型的4題，模型部分1.36–3.39秒、中位數2.05秒；其餘多數題僅供原文，不可用整批低中位數當AI速度。首次Embedding冷載入曾花23.87秒，已設常駐；服務重啟仍有冷啟動可能。[評估與限制](../RAG_EVALUATION.md)。
