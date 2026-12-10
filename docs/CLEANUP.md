# 現行專案清理範圍

只保留auto ship網頁模擬版、RAG操作文件、模擬資料、每次報表／LOG及n8n日報。

## 本輪刪除

- 六份舊物流／交班SOP：store、reimport、pickup-v1、pickup-v2、hsinchu、handoff。
- 舊物流題集、校準與保留題、GPU與向量表徵實驗、固定證據診斷與舊問答成績JSON。
- 舊evaluate_rag.py與只供這些實驗使用的analyze_retrieval.py、diagnose_rag_context.py。
- samples/FIELDS.md舊欄位文件，改用現行OPERATOR_FIELDS.md。
- 退休物流規則編輯表單、validation.py及對應設定表單測試；RAG分數與引用驗證仍保留。
- 舊校準文件與過期評價，現行文件不再連到已刪資料。

前輪已移除Windows啟動／安裝檔、PyCharm入口、舊異常首頁與交班n8n workflow；Python套件只維護requirements.txt。

## 為何部分內部程式仍保留

shipping_rules.py仍被現行聊天與RAG用於訂單證據、取消與矛盾檢查，不能當成無依賴舊碼直接刪。tests/shipping_samples.py只產生測試資料與臨時SOP，用於驗證版本／範圍／矛盾守門，不進公開知識庫。此區別避免為刪舊資料而失去重要保護。

私有設定、現行服務憑證、Python環境與n8n資料卷是目前網站依賴，保留；未修改原auto ship專案或n8n其他工作流。Git提交歷史不等於現行網站資料，本輪不重寫歷史。

## 真正清掉向量

執行rag.py index後，比較Qdrant的全部payload ID與目前Markdown UUID清單，應完全相同，並全部為operator_命名空間。不能只刪Markdown卻留下可搜尋的舊向量。結果見eval/results-index-final.json。
