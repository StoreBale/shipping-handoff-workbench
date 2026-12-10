# RAG評估設定與回答來源

## 現在是否有AI整理答案

有呼叫真實模型，但目前採「模型選證據，程式核對並呈現」：AI讀取本次檢索段落，判斷supported／insufficient／conflict，回傳段落ID。Python核對後，以chat.evidence_answer完整呈現本次所選原文，保留CSV欄位、狀態代碼與否定條件，不再用staff_steps摘要作答。**目前沒有讓模型自由改寫最後的句子。**

因此它不是SQLite預存的一問一答，也不是自由生成式問答；你看到的作業步驟文字是維護者寫好的完整SOP原文，由AI依問題選擇適用流程。訂單狀態與安排資格直接查SQLite，不交給模型推算。沒有足夠證據時不得拿固定答案補上。

文件原文在sops/；Qdrant保存向量、原文與metadata；SQLite保存模擬訂單及操作事實。快取只保存已驗證的證據選擇，不是訂單狀態或整份固定聊天回答。

## 目前實際設定

以rag_policy.json為預設，環境變數RAG_MIN_SCORE／RAG_ANSWER_MIN_SCORE可以覆寫。網頁的「檢索與耗時」顯示當次實際門檻。

| 項目 | 目前值／行為 |
|---|---|
| Embedding | Ollama bge-m3，1024維；文件與問題同模型與digest |
| 作答模型 | 已驗證設定為Ollama qwen3:1.7b，只產生證據選擇JSON；可另設ANSWER_PROVIDER，雲端尚未真實驗證 |
| 向量度量 | Cosine，相似度越高越接近；distance = 1 − similarity |
| 檢索門檻 | similarity ≥ 0.55，distance ≤ 0.45 |
| 作答錨點 | similarity ≥ 0.75，distance ≤ 0.25 |
| 最大證據段數 | top_k = 5；先限縮有效日期、版本、賣場與物流 |
| 操作流程完整性 | 每個提供給模型的操作章節至少一段達作答門檻，且必要步驟全部命中；不能拿未檢索原文補齊 |
| 模型輸出 | temperature 0、num_predict 256、num_ctx 4096、think false |
| 模型逾時 | 90秒；失敗只供本次相關原文，不當作成功回答 |
| 快取 | TTL 300秒、最多128筆；文件全文、metadata、模型digest、問題、政策等變更會失效 |
| 每輪重驗 | 重新讀訂單、重新Embedding／Qdrant檢索及適用性核對；快取不能繞過新衝突或低分 |
| 本機降級 | 至少2個關鍵字命中、覆蓋率≥0.2；只供原文，不宣稱向量RAG或AI回答 |

0.55與0.75是本作品保守的示範門檻，不是所有Embedding通用的業界標準，也不是正確率。替換模型或知識庫後應重新評估。

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-4.1-mini。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點，未採降低門檻實驗；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

「操作手冊」直接查閱目前生效的operator_文件，依文件選擇顯示名稱、版本、章節及完整原文，不呼叫Embedding、Qdrant或作答模型，不計入RAG作答覆蓋。

## 必須拒答或停止建議

- 沒有適用現行文件、沒有分數達標證據，或問題有部分子題沒有依據。
- 物流／訂單條件矛盾、現行版本重疊、文件決策規則衝突：提示人工確認，不自行選邊。
- 模型捏造ID、自由文字、引用不屬於本次段落、supported沒有證據、必要步驟缺漏：不展示未驗證建議。
- 原文、metadata、Embedding模型digest或向量維度與索引不符：拒用索引資料，要求重建或回本機原文模式。
- 模型不得推算實際出貨、物流收件或安排資格；這些以SQLite與Python規則為準。

## 怎麼評估

固定題集為eval/operator_cases.json：37題正例、4題負例。逐題記錄命中文件、Cosine分數與距離、實際引用版本、最後決策、模型狀態及分段耗時。

| 指標 | 判定方式 |
|---|---|
| 檢索命中 | 預期文件是否在hits內；不代表答案成立 |
| 可回答覆蓋 | 最後decision是否answered；reference_only不得算成功答案 |
| 負例拒答 | 未知費用、賠償、私人資料及無關問題不得產生操作建議 |
| 引用有效性 | 僅本次ID、現行版本、正確範圍與完整流程；程式測試加人工閱讀 |
| 衝突處理 | 用測試構造版本／業務規則／訂單條件衝突，須停止建議 |
| 延遲 | 分Embedding、Qdrant、模型、總耗時；首次與快取命中分開 |

以下是原文回答與供應者拆分修改前的歷史實測，保留失敗結果，不代表本輪已重跑：37題正例皆命中預期文件，只有2題完整作答，35題只供原文參考；4題負例拒答。**目前可回答覆蓋仍偏低，不能說整體問答已達生產可用。** 這是自製驗收集，不是獨立測試準確率；沒有人工標註的整體語意正確率或LLM評分數據。

2026-12-10公開網址重測常見問法「下載寄件單會再次安排出貨嗎？」：首次API總計17.44秒，第二次快取0.33秒；瀏覽器觀察約17.90與0.95秒，非SLA。詳見eval/results-public-live.json。

## 重跑指令

```powershell
# 不需真實金鑰的證據、衝突及快取測試
python -m pytest -q
# SOP或模型變更後先索引
python rag.py index
# 真實41題，另外附第一題重複詢問
python scripts/evaluate_operator.py --repeat-first
```

輸出eval/results-operator-live.json；保留原始決策，不把reference_only改算answered。若要改成「AI根據證據重新整理句子」，需另設生成答案的引用核對、事實一致性及不完整／混合問題評估；不是目前這版已完成的能力。


## 本輪收尾補充（2026-12-10）

[正式41題重跑](../eval/results-operator-final.json)維持2題answered、35題原文參考、4題拒答，無快取。完整原文、現行版本與分數守門均不等於整題語意正確；固定正確證據診斷仍發現混合未知子題漏答。這是已知限制，不能宣稱所有無證據子題必然被識別。詳見[RAG分層診斷](RAG_DIAGNOSIS.md)及[未通過的候選](RAG_CALIBRATION.md)。
