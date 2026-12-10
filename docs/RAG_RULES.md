# RAG 證據、Cosine 距離與效能規則

本專案是使用模擬訂單的操作展示。問答協助查使用方法，訂單狀態、可否安排及文件是否可下載仍由 SQLite 與 Python 決定；聊天不執行安排、取消或通知。

## 知識範圍與文件管理

操作知識位於 `sops/operator-*.md`：**16 份文件、40 個段落**，每章一個小流程、兩個完整短步驟；目前回答呈現完整原文，已移除`staff_steps`摘要，避免雙重真相。涵蓋開始、同步、去重、搜尋、跨頁勾選、核對安排、六種狀態、HTML 文件、CSV、作業紀錄、日報、n8n、服務降級及 Cosine。連同延伸物流文件與保留的新舊版，索引來源共56段；真正查詢仍先排除過期或不適用文件。

操作題指定 `knowledge_scope="operator"`，只讓 `operator_` 文件進入候選，不混入舊交班 SOP。純操作 FAQ 不必先填賣場物流；未知而無條件的問題也可查此範圍，無依據就拒答。明確物流問題仍依賣場、物流等條件查對應 SOP。

若提供訂單編號，先由 SQLite 確認資料及唯一包裹；有多包就補問，不把未知新單號當成上一單。來源快照與本機安排紀錄分開，`demo_operations.list_demo_orders()` 每輪重新取得有效狀態。PROCESSED只表示已安排，不代替物流收件或門市交寄證據。

| 問題 | 依據 | 界線 |
|---|---|---|
| 勾選後怎麼安排？ | 現行操作 SOP | 必須核對同平台同賣場1–50包，不自動執行 |
| DEMO-001現在可以安排嗎？ | SQLite有效狀態 | 模型不決定實際安排資格 |
| DEMO-001可以下載嗎？ | SQLite的`label_available` | 不捏造文件存在 |
| 下載會再次出貨嗎？ | 文件下載規則 | HTML下載不重新安排 |
| 正式運費、賠償或私人電話？ | 本知識庫沒有所求依據 | 不填假政策、數字或個資 |

舊 auto ship 可取得官方PDF；本展示只有醒目標示DEMO的HTML文件，沒有真實收件資訊或官方條碼，不可實際交寄。

每段保存文件ID、版本、章節、原文、賣場、物流、狀態、生效時間、來源及固定UUID。只採用 published 且目前生效、範圍明確適用的版本。同文件有效版本重疊，或`decision_rules`同一決策出現不同作法，就交人工確認。

## Embedding、同義問法與索引

文件與問題使用同一個Embedding模型。文件輸入為「標題＋章節＋完整原文＋可選aliases」；沒有aliases或空清單時，保持原本的標題、章節與原文字串。aliases必須是非空文字組成的清單，格式錯誤會在呼叫Embedding或Qdrant前停止。

aliases是人工整理的自然問法，協助檢索，不是新的業務證據；回答仍取本次驗證後的完整原文。本機關鍵字查詢也比對aliases，但排除「是什麼／如何」等問句套語，避免無關問題靠套語湊滿命中數。

段落UUID依文件、版本、章節與段落位置固定。`python rag.py index`先整批upsert，成功後才清除此專案collection中已不在Markdown清單的舊草稿點，不碰其他collection。文件、標題、章節或aliases更新後都須重建索引。

檢索回傳的payload須與目前完整原文、metadata、Embedding供應者與模型一致；本機另核對實際模型digest。索引未更新就拒用，不能以舊向量搭配新文字回答。

## Cosine相似度與距離

Qdrant使用Cosine，查詢前確認metric與向量維度。不同metric或維度不能套用本門檻。

- 相似度 `s = dot(q,d) / (norm(q) × norm(d))`，範圍−1到1，越大越接近。
- 本系統顯示的距離 `d = 1 − s`，範圍0到2，越小越接近。
- 距離由相似度換算，不是Qdrant額外回傳的另一個獨立分數。0.8不代表80%正確率。

預設政策在`rag_policy.json`，實際值以本次查詢資訊為準：

| 相似度 | 換算距離 | 行為 |
|---|---|---|
| s < 0.55 | d > 0.45 | 拒用該段，不以它啟動模型 |
| 0.55 ≤ s < 0.75 | 0.25 < d ≤ 0.45 | 可作原文參考或完整流程的配套步驟，不能單獨啟動模型 |
| s ≥ 0.75 | d ≤ 0.25 | 可作該操作流程的作答錨點，仍須完整性與引用核對 |
| NaN、無限值、非數字或超出−1..1 | 無效 | 拒用，不計算距離 |

`RAG_MIN_SCORE`與`RAG_ANSWER_MIN_SCORE`可由後端覆寫，須滿足0 ≤ 前者 ≤ 後者 ≤ 1。這些是示範政策，不是服務商統一保證；換Embedding模型、切段或表徵後須重新評估，不能為提高示範回答率而臨時調低。

**min與anchor是不同角色。** 0.55是每段進入檢索候選的最低門檻；0.75是每個操作流程至少要有的一個高分錨點。不是所有步驟都要0.75，也不能因某個流程有高分，就讓另一個只有中間分數的流程一併進模型。

## 完整流程、引用與拒答

操作流程以`(document_id, version, section)`識別。送模型前，只保留本次命中完整必要步驟、且該流程至少一段達anchor的章節。其他達min的片段可供原文查閱，但不交給模型拼湊成答案。沒有合格完整流程就維持reference_only。

模型看到本次段落與E1、E2等短代號，只能輸出結構化選取：`outcome`為supported／insufficient／conflict，`evidence`只有chunk_id。程式驗證後才映回固定UUID。捏造或重複引用、額外自由文字欄位、拒答卻帶建議、衝突卻不足兩段，均停止展示模型答案。

supported仍要再次核對完整流程：模型選到章節的全部必要步驟必須都在本次hits；缺一步就降為原文參考。不能從未檢索的本機段落偷偷補答。`model_selected_evidence`保留模型原選，`selected_evidence`保留完整性核對後的必要步驟。章節是否真能代表完整流程，由文件維護者確認。

原文由維護者編寫，不讓模型自由改寫關鍵條件或否定詞。Python以`chat.evidence_answer`依原始步驟順序完整顯示所選原文，保留CSV欄位、狀態代碼與限制，不再輸出`staff_steps`摘要，並附名稱、版本、章節與來源。引用存在只代表來源可查，不保證語意或答案一定正確；模型認為整題或任何子題無依據時，必須insufficient。

服務故障、本機文件命中或未達anchor的結果，都不能稱為模型作答成功。本機模式要求至少兩個有效命中字詞、查詢詞覆蓋率至少0.2，只提供原文，不顯示虛構向量分數。

## 供應者與無AI手冊

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-4.1-mini。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點，未採降低門檻實驗；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

「操作手冊」直接查閱目前生效的operator_文件，依文件選擇顯示名稱、版本、章節及完整原文，不呼叫Embedding、Qdrant或作答模型，不計入RAG作答覆蓋。

## 速度、模型駐留與有界快取

本機Embedding與作答請求均設定`keep_alive="30m"`，Compose允許最多載入兩個模型，讓bge-m3與qwen3:1.7b可共存，減少切換重載。這不會消除首次推論的CPU成本，也不保證每個新問題都能即時回答。

只快取**已通過JSON格式與本次引用ID驗證的模型選取**，不是完整答案、訂單事實或Qdrant結果：

1. 程序內預設TTL五分鐘、容量128筆；到期移除、超量淘汰最久未使用者，重啟清空。`RAG_CACHE_ENABLED=0`可停用。
2. key包含原問題、有順序的段落ID／原文／metadata、作答模型與本機digest、端點、模型參數、schema、提示與政策；改變後不能沿用舊選取。分數等本次暫態欄位不當作固定原文。
3. 每輪仍重讀SQLite、篩現行適用文件、產生問題向量並查Qdrant。本次分數與流程錨點於使用快取前核對，命中後重驗ID與完整流程；不繞過取消、狀態或來源完整性守門。
4. 合法的insufficient或conflict選取也可能快取；「validated」不等於完整問題已成功作答。無效JSON或未驗證選取不保存。

歷史本機單次暖機案例見[`results-rag-warm-cache.json`](../eval/results-rag-warm-cache.json)：同題首次約26.45秒，後兩次約0.42及0.32秒；後兩次標示cached_validated，仍重新檢索與查核。這是同機同題觀察，不是首次問題、跨機或多人使用的SLA。

每次查詢獨立計時，保留問題向量、Qdrant、模型、總計及可取得的模型載入／推論指標。資料庫查單不借用模型選取快取。

## 自製評估與表徵研究

[`operator_cases.json`](../eval/operator_cases.json)有**37個預期具備適用證據的正例、4個負例**。正例不代表每題都能達門檻或完整作答；這是依自製文件寫的驗收題，並非獨立測試集或生產準確率。

下列是原文回答與供應者拆分修改前的歷史真實服務結果，不代表本輪已重跑。見[`results-operator-live.json`](../eval/results-operator-live.json)：

| 固定41題 | answered | reference_only | refused |
|---|---:|---:|---:|
| 37個證據正例 | 2 | 35 | 0 |
| 4個負例 | 0 | 0 | 4 |

檔案另有`start_repeat`重複題，這次仍是reference_only，**另列，不加進固定41題分母**。不能把42筆紀錄說成42題獨立驗收，也不能把只供參考的結果說成模型全部可答。舊物流問題集`eval/rag_cases.json`屬於另一組驗收，不與這41題混算。

[`results-embedding-representation.json`](../eval/results-embedding-representation.json)為歷史表徵實驗，用單次20筆真實Embedding比較四題代表段落的「原文＋aliases／無aliases原文／員工步驟／僅標題章節」。不同題目的較佳表徵不一致；該研究不是全庫召回測試，也沒有證明應全面替換表徵。保留目前表徵及0.75門檻，不為回答率硬改。索引必須保留完整原文與否定條件。

```powershell
python -m pytest -q
python rag.py index
# 真實服務就緒後，預設跑固定41題；可另附重複首題：
python scripts/evaluate_operator.py --repeat-first
```

重跑會使用當時模型、索引與機器資源，應保存實際結果與時間；沒有跑出的分數不填為示範值。正式導入仍需另外蒐集員工問法、未支持子題與衝突案例，再人工查核。

## 介面查核位置與網站界線

員工在「操作問答」直接輸入，或按「操作手冊」開啟無AI原文對話框；多包裹以聊天選項補問。文件名稱與版本隨回答顯示，原文可展開；reference_only標成「相關文件」，不冒充已採用的答案引用。

展開回答下的「檢索與耗時」，可看範圍、實際查詢方式、每段Cosine相似度與距離、是否引用、min／anchor及分段耗時。快取命中也會明示，不假裝重新呼叫模型。

「系統設定」直接提供「操作問答模式」（自動連線／本機文件查詢）、「日報產生方式」（本機預覽／n8n 工作流）、「檢查服務連線」。完整政策與原始查核結果在「問答證據與分數規則」及「本次聊天檢索紀錄」，沒有舊的「服務與查核」分頁路徑。

公開展示採整個Streamlit網站經Cloudflare Tunnel連回桌機的架構；Qdrant、Ollama與n8n仍是後端私有服務，金鑰不交給瀏覽器，不另外公開模型或向量API。是否已完成公開URL驗證及持續運作設定，以部署文件與實測為準；不能只因程式碼有串接就稱已上線。

延伸文件：[Qdrant距離設定](https://qdrant.tech/documentation/manage-data/collections/)、[Query points](https://api.qdrant.tech/api-reference/search/query-points/)、[OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)、[Ollama Structured Outputs](https://docs.ollama.com/capabilities/structured-outputs)。本作品的門檻與守門政策不代表上述服務保證的統一標準。


## 本輪收尾補充（2026-12-10）

[正式41題重跑](../eval/results-operator-final.json)維持2題answered、35題原文參考、4題拒答，無快取。完整原文、現行版本與分數守門均不等於整題語意正確；固定正確證據診斷仍發現混合未知子題漏答。這是已知限制，不能宣稱所有無證據子題必然被識別。詳見[RAG分層診斷](RAG_DIAGNOSIS.md)及[未通過的候選](RAG_CALIBRATION.md)。
