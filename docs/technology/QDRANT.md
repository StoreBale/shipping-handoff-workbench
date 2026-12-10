# Qdrant向量庫

[rag.py](../../app/rag.py)負責index_documents與remote_search；[api.py](../../app/api.py)負責HTTP及collection名稱。

## 索引與檢索

collection名稱依provider＋embedding model雜湊產生。使用單一向量Cosine，payload保留完整段落、條件、版本與Embedding模型digest。

索引用固定UUID upsert，成功後才刪除此專案collection中不在目前Markdown清單的點，避免章節改名留下草稿。不得把刪除邏輯套用到其他collection。

查詢先由Python篩現行版本、賣場、物流、狀態與命名空間，再以允許UUID限制Qdrant。回傳後重比原文及metadata完整性，檢查metric／維度，再依政策選最多5段。

## 如何調整與驗證

QDRANT_URL／QDRANT_API_KEY放後端。改模型、文件、切段後重新索引；不要刪整個volume。`python rag.py index`可重複執行，點數應與documents一致。

tests/test_rag_rules.py、tests/test_operator_retrieval.py測篩選、偽造payload與失效索引。重建後應為目前Markdown的104點、1024維、Cosine；實際核對結果見eval/results-index-final.json，不能只看預期數量當成功。
