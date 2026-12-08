# RAG 證據、拒答與衝突規則

本系統將「是否適用」「檢索相關性」「能否引用」「能否回答」分開。找到向量近鄰不代表有業務證據；任何一層不通過，都不能產生肯定的作業建議。

## 可查核的業務閘門

| 規則 | 實際業務問題 | 系統行為 |
|---|---|---|
| 唯一包裹 | 同一訂單可能有多包，甚至跨平台同號 | 先查 SQLite；不唯一要求平台／賣場／包裹資訊，不猜測 |
| 條件一致 | 使用者選超商，但訂單其實由公司收件 | 使用者物流與 SQLite 不同時提示衝突；不自動換物流 |
| 訂單證據一致 | 來源說已交寄卻沒有交寄時間 | Python 先攔截，顯示來源矛盾，模型不能補一個已交寄結論 |
| 明確適用範圍 | 不同物流用錯 SOP | 只允許賣場、物流、作業模式與來源狀態明確符合，`*` 為維護者標註的通用範圍 |
| 資訊不足先問 | SOP 依來源狀態分流，但只提供賣場物流 | 要求訂單編號確認狀態；不默認任何一種狀態 |
| 現行版本 | 舊版要求隔日追蹤，新版要求當班處理 | published 且 effective_from ≤ 現在 < effective_to；同文件有效版本重疊要求人工確認 |
| 業務作法衝突 | 兩份現行文件要求不同處理時間 | `decision_rules` 同一鍵出現不同值就停止；不因專用文件分數較高而隱藏矛盾 |
| 索引完整性 | SOP 已修改，或本機模型 tag 換了權重，索引仍是舊資料 | payload 必須與本機 metadata／完整原文／供應者／模型一致，本機另核對實際模型 digest，否則拒用該點並要求重建索引 |
| 分數門檻 | 搜尋一定有最近的點，但可能都不相關 | 低分拒答、中間分只供原文參考、高分才可交給模型；高分也不能跳過其他閘門 |
| 問題完整性 | 問了收件流程，同時要求 SOP 未載的賠償金額 | 模型須判斷整個問題是否有依據；有未支持的子題回 insufficient，不自行補金額 |
| 原文引用驗證 | 模型捏造文件、改寫關鍵否定詞或只截半句 | 模型只可選本次 chunk_id；Python 直接取用完整原文，不接受模型產生的新文字或截句 |
| 文字語意衝突 | 維護者尚未標註的文字矛盾 | 模型可回 conflict，必須附至少兩段本次原文；停止作業建議，交人員確認 |
| 服務故障 | 模型、向量服務斷線或回傳無效格式 | 清楚顯示失敗；本機模式只供查原文，不偽裝為向量回答成功 |

`decision_rules` 範例：現行收件文件與新竹補充都標 `pickup_no_show_followup: same_shift`；舊版標 `next_day` 但已過期，因此不造成現行衝突。未來文件若將同一決策寫成其他作法，需要維護者同步標註。這是可檢查的顯式規則，**不是能自動看懂所有自然語言矛盾的保證**。模型語意偵測只能補助，也會漏判；必要時仍須人工確認。

## 分數與距離標準

Qdrant collection 固定使用 Cosine。檢索前確認 collection metric 與本次向量維度；若被改成 Euclid、Dot 或其他維度，停止使用，不能把不同尺度的數字套入同一門檻。

相似度 `s = dot(q, d) / (norm(q) × norm(d))`，範圍 −1 到 1，越大越接近。介面另顯示 `cosine_distance = 1 − s`，範圍 0 到 2，越小越接近。這是本系統從相似度換算的距離，並非 Qdrant 額外回傳的第二種分數。0.8 不是 80% 正確率。

初始示範設定在 `rag_policy.json`：

| Cosine similarity | 換算距離 | 行為 |
|---|---|---|
| s < 0.55 | d > 0.45 | 拒用向量結果，不呼叫模型 |
| 0.55 ≤ s < 0.75 | 0.25 < d ≤ 0.45 | 僅顯示現行原文參考，不產生模型答案 |
| s ≥ 0.75 | d ≤ 0.25 | 允許模型選取證據；仍須完整引用驗證及問題充分性檢查 |
| NaN、無限值、超出 −1..1、非數字 | 無效 | 拒用該點，不做距離運算 |

門檻由後端設定，不能為了讓某一題出現答案而臨時調低。Embedding 模型或文件切段改變後須重新評估。OpenAI 與本機 bge-m3 使用不同 collection，即使都用 Cosine，也不能假設同一門檻有相同表現。環境變數 `RAG_MIN_SCORE` 與 `RAG_ANSWER_MIN_SCORE` 可覆寫；必須滿足 0 ≤ 前者 ≤ 後者 ≤ 1。檢索資訊保留本次實際值、供應者、模型與校準狀態。

本機關鍵字模式使用至少兩個命中字詞及查詢詞覆蓋率至少 0.2，純粹縮小原文清單，不產生向量分數。單一常見詞不算足夠證據；即使命中也只是 reference_only。

作答閘門看候選中的最高分：至少一段達 0.75 才啟用模型。此時會一併提供其他達 0.55 的候選作為上下文，避免步驟切段後只留下「先核對」，卻切掉較低分的「如何聯絡及交班」。每個輸出步驟仍須逐字引用，模型若認為整題證據不足必須拒答；中間分數本身不能單獨啟用模型。

## 回答形式與限制

模型只能輸出結構化 JSON：`outcome` 為 supported／insufficient／conflict，`evidence` 只有 chunk_id。Python 驗證 ID 後，直接取用本次完整原文及已知的文件名、版本、章節與來源排版，模型不能自行編造文字或引用資訊。supported 沒有證據、insufficient 卻帶建議、conflict 只有一段、重複引用、引用不屬於本次檢索，或擅自增加 answer／quote 等自由文字欄位，都會拒絕展示答案。

這個版本刻意採用「模型選取完整原文、Python 按原始步驟排序」的保守形式，避免自由改寫帶入未支持的事實。引用逐字吻合只能證明來源存在，不能單獨證明語意相關、問題完整或作法正確；高相似度與模型 supported 也不是正確率保證。訂單狀態、截止風險與完成交接以 SQLite／Python 為準，不能把模型選取當成物流證據。

模型只選取證據，Python 將專用文件優先，並依文件原始的章節及步驟順序顯示；不採用模型回傳的步驟排序。這避免把「交班」排在「核對與聯絡」之前。原文不合併改寫，因此專用與通用文件可能有重複說明，保留來源供查核。

## 可重跑的評估

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python evaluate_rag.py --mode local --output eval/results-local.json
# 真實服務與索引就緒後：
.\.venv\Scripts\python evaluate_rag.py --mode retrieval --output eval/results-retrieval.json
.\.venv\Scripts\python evaluate_rag.py --mode full --output eval/results-full.json
```

`eval/rag_cases.json` 有正例、無關問題、未知運費、私人手機號碼與部分有依據的混合問題。retrieval 模式記錄**實際**相似度，並列出不同門檻下正例／負例的通過數；不把未跑出的分數填成範例。full 才會測試模型最終拒答。這是小型自製驗收集，不能推論生產準確率；正式試用需保留獨立測試集，蒐集常見誤答、同義問法與新舊 SOP 衝突，重新校準並人工查核。

技術尺度參考：[Qdrant Collection 距離設定](https://qdrant.tech/documentation/manage-data/collections/)、[Query points](https://api.qdrant.tech/api-reference/search/query-points/)、[OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)、[Ollama Structured Outputs](https://docs.ollama.com/capabilities/structured-outputs)。分數門檻是本作品的作業政策，並非上述服務保證的統一標準。
