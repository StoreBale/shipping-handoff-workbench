# 面試官一頁導覽

## 作品要解決什麼

既有auto ship處理日常訂單操作。本作品是auto ship的網頁模擬版，加上RAG查工具用法；保留單層來源切換、核心出貨操作、範例資料、每次作業報表與LOG。不是假設每天出貨都有大量異常，也沒有宣稱AI取代正式物流決策。

## 三分鐘看什麼

新增30單31包 → 跨頁選兩包 → 核對後模擬安排 → 下載DEMO文件 → 模擬同步 → 作業中心報表／LOG → 問操作SOP與單號狀態 → n8n日報CSV。完整稿見[INTERVIEW.md](INTERVIEW.md)。每個訪客session獨立，不會真的出貨。

| 能力 | 實際狀態 | 證據 |
|---|---|---|
| 拉單／出貨 | 目前為自製模擬；未串正式蝦皮API | sample_orders、arrange_demo及範例資料 |
| 資料工程 | 四欄唯一鍵、來源時間、原子交易、本機紀錄分開 | tests/test_demo_operations.py |
| AI使用助手 | 真實Embedding、Qdrant、模型證據選擇；完整SOP原文呈現 | app/rag.py、app/chat.py及[RAG規則](RAG_RULES.md) |
| RAG品質 | 32份104段操作知識、六類手冊；新版需重新索引與評估，分數非正確率 | [RAG評估](RAG_EVALUATION.md) |
| n8n整合 | 真實Webhook與Header Auth；驗證分組後回傳，無寄信或正式排程 | eval/results-demo-n8n-live.json |
| 網站 | 桌機Docker經Cloudflare Quick Tunnel可公開操作 | eval/results-deployment.json |
| 固定網址 | 擁有者已選先用Quick測試網址；Named留日後，沒有購買網域或假稱固定部署 | [部署說明](DEPLOYMENT.md) |
| 正式多人版 | 權限、共享持久化DB、來源API、備份監控仍需導入 | [SQLite](technology/SQLITE.md) |

## 我希望證明的工程能力

- 能把「不能錯單、不能重送、不能把安排當收件」轉成可讀規則與測試。
- 能串接真實服務，也能分清服務故障、沒證據、條件衝突與成功回答。
- 能區分檢索命中、完整作答、原文參考與拒答，不用命中率包裝正確率。
- 能交付可維護的分類程式、每項功能／技術MD與可重跑驗收。

尚未進行真實員工使用研究，沒有節省工時或正式準確率數字。小知識庫用搜尋也可能足夠，導入AI前應比較成本、速度與實際需求。

## 面試官接下來可看

[實測與限制](TEST_RESULTS.md) → [獨立考核](INTERVIEWER_REVIEW.md) → [架構](ARCHITECTURE.md) → [每項功能／技術索引](README.md)。
