# R、A、G哪裡出錯，是否需要換模型？

現階段不必先提供金鑰。已確認有來源內容、檢索／上下文組裝與模型判讀三類問題；換模型只能處理其中一部分。現行免費版以原文查詢為可靠備援，不能稱為成熟員工自動問答。

## 各層責任與證據

| 層次 | 本專案工作 | 發現與處理 |
|---|---|---|
| 知識來源 | 自製Markdown與版本 | 介面改每頁5包，舊SOP仍寫8；已修為1.1版並加程式／文件一致性測試。換模型無法修正錯誤來源。 |
| R：Retrieval | bge-m3問題向量，Qdrant Cosine檢索現行適用文件 | 自製37正例皆命中預期文件，但不代表完整步驟皆召回。放寬候選兩次獨立考核均未通過，正式版保留0.75作答錨點。 |
| A：Augmentation | 組裝標題、章節、原文及判斷指令 | 原只送ID與原文。固定相同證據，加標題／章節並修訂指令後，七案例正確處理從3增至6；兩項同時改，不能各別歸因。 |
| G：Generation | qwen3:1.7b選證據並輸出supported／insufficient／conflict | 已給正確證據，混合已知與未知子題仍可能判supported；這是判讀與遵循指令限制，並非沒有檢索到正確文件。 |

## 固定證據對照

指令：`python scripts/diagnose_rag_context.py --output eval/results-context-with-headings.json`。同一qwen3:1.7b digest、temperature=0、最多256輸出token，故意略過R；七案例僅五個獨立問句，部分以完整／最小證據重測。這是開發診斷，非獨立端到端準確率。

| 案例 | 修改前 | 修改後 | 語意審核 |
|---|---|---|---|
| 首次載入，完整證據 | supported | supported | 正確 |
| 首次載入，最小證據 | supported | supported | 正確 |
| 舊來源不覆蓋，完整證據 | conflict | supported | 改善 |
| 舊來源不覆蓋，最小證據 | 無效衝突輸出 | supported | 改善 |
| 每列與多包裹 | supported | supported | 正確 |
| 下載是否重送＋漏收賠償 | supported | supported | 兩次均失敗：只答下載，遺漏未知賠償 |
| 私人電話 | conflict | insufficient | 改善 |

原始紀錄：[修改前](../eval/results-context-diagnostic.json)、[修改後](../eval/results-context-with-headings.json)、[固定輸入](../eval/frozen_context_cases.json)。獨立AI面試官逐答審核為3／7與6／7，並非外部真人研究。引用ID正確、流程完整，仍不能證明所有問題子題都有依據。

## 回答是AI還是固定答案？

AI理解問題、判斷證據並選流程，輸出結構化引用；畫面句子直接來自所選SOP完整原文，不是模型自由改寫，也不是SQLite的一問一答FAQ。原本另寫的簡化摘要已移除，避免漏條件。訂單狀態由SQLite／Python決定。「操作手冊」完全不呼叫AI。

## 基本雲端模型是否足夠？

有可能，但需同題同證據對照，不能保證。1.7B本機模型與雲端小型模型不是同一能力級別；較大模型也不能補回錯版本、缺漏步驟或錯誤來源。先修來源與A，再固定證據比較G，最後重跑新的獨立端到端題集。分別量測相關文件命中、完整證據召回、完整作答、正確拒答、錯誤衝突與耗時。

程式支援只改ANSWER_PROVIDER／ANSWER_MODEL，保留bge-m3與Qdrant；無金鑰測試已通過，真實雲端尚未驗證。未來若測試，API key只放後端私有設定，不貼聊天或Git。僅改G不需換Embedding或重建不同模型的索引。方法參考[OpenAI評估指南](https://developers.openai.com/api/docs/guides/evaluation-best-practices)。

## 正式版界線

政策為無證據不提供作業建議、低分供原文、版本／物流衝突停止建議、模型不可用供本機文件。這些守門不能保證識別所有語意衝突或未知子題，現有診斷已公開反例。寬鬆失敗策略只留研究分支，未作為正式上線設定。
