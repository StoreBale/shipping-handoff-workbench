# RAG評估與現行結果

目前由OpenAI gpt-6-luna選取證據，Python呈現完整原文；Embedding bge-m3與Qdrant保留本機。32份操作SOP、104段，版本及原文已逐段核對索引一致。[知識目錄](KNOWLEDGE.md) · [索引結果](../eval/results-index-final.json)。

## 閘門與指標

| 項目 | 目前規則／如何解讀 |
|---|---|
| 向量 | bge-m3、1024維、Cosine；距離=1−相似度 |
| 候選 | 相似度至少0.55，top_k=5；分數不是答案正確率 |
| 作答 | 流程至少一段達0.75，且必要步驟完整、目前生效、來源符合 |
| 無證據／衝突 | 找不到適用SOP時拒答，條件或決策矛盾請人工確認 |
| 引用 | 只准選本次ID；Python驗證、依步驟順序呈現原文 |
| 訂單事實 | SQLite及Python判定，不交給模型猜 |
| 決策分類 | answered、reference_only、refused分開，原文參考不算成功作答 |
| 快速模式 | 僅檢索原文；點AI核對或選自動連線才呼叫模型 |

模型使用reasoning.effort=none、256輸出token、store=false。沒有為提高作答率調低門檻。正式運費、賠償金額與私人電話不在知識庫，不能編造。

## 真實雲端71題

2026-12-11已關閉選擇快取，在網站容器使用真實API、本機Embedding及Qdrant執行完整71題。67操作正例中63題命中預期文件；最終4題answered、63題reference_only、4題refused。[完整報告](../eval/results-cloud-rag-live.json)。

四個完整回答已逐答核對：取消後下載、出貨檢查、確認失敗、補文件後交寄。重要的「結果不明先查紀錄、不直接重送」與「文件不可實際交寄」均保留，引用為目前有效原文。四個負例由檢索閘門攔截、未呼叫模型，不能稱為模型4／4拒答。

63／67是文件命中，不是正確率。完整作答覆蓋仍低，多數問題只能看原文；換雲端模型沒有解決所有檢索及完整流程門檻。這是自製驗收題集，非獨立員工研究。select_pages題已依捲動介面更新問法，不將不同版本題集當嚴格相同實驗。

第一輪曾有同題「確認失敗可以重按嗎」被模型保守拒答；UI/SOP更新後重跑才作答。報告保留前輪分布與此漏答，不能以最後成功宣稱判斷穩定或沒有漏答。另以固定證據單獨測G，混合未知賠償金額時回insufficient；這是分層測試，不算另一題端到端成功。[分層與作業驗收](../eval/results-cloud-acceptance.json)。

## 速度需分開看

最終四次雲端核對1.36–3.39秒，中位數2.05秒；包含檢索的四題總計3.27–5.94秒。71題總耗時中位數1.29秒含大量未呼叫模型的題目，不能拿來當AI推理速度。測試時另有瀏覽器負載，並非SLA。

首次冷啟動總計28.23秒，其中本機Embedding載入23.87秒、雲端模型3.90秒。向量模型已改常駐，服務重啟後仍可能重新載入。公開瀏覽器包含網路及繪製的數字另見[線上驗收](../eval/results-cloud-public.json)，不可把API耗時當整個畫面耗時。

原本本機qwen3:1.7b的71題為4完整、63參考、4拒答，模型中位數46.03秒、最大65.83秒；僅作歷史基準，[原始報告](../eval/results-operator-live.json)。環境與題集版本不同，不宣稱公平性能排名或生產準確率。

## 重跑與維護

無金鑰測試：`python -m pytest -q`。SOP更新後：`python rag.py index`。題集：eval/operator_cases.json；現有評估器scripts/evaluate_operator.py支援--no-cache及--output。

CLI讀.streamlit/secrets.toml，網站讀web/.env，兩者不自動同步。若在CLI重跑雲端評估，需在CLI的私有設定明確指定同樣的ANSWER_PROVIDER、ANSWER_MODEL與key；不能把預設本機生成結果誤標成雲端。金鑰不要出現在命令列、輸出報告或Git。[設定說明](technology/CONFIGURATION.md)。
