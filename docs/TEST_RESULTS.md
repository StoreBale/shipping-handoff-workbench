# 現行驗收結果

本輪移除退休物流／交班SOP與舊實驗成績，保留auto ship網頁模擬版的目前測試及原始報告。日期為Asia/Taipei。

## 不需金鑰的測試

完整pytest涵蓋匯入唯一鍵與來源時間、來源隔離、批次確認與防重送、補文件不改來源、逐次歷史報表／LOG、n8n契約、Cosine與版本／引用／矛盾守門、快取與分類手冊。本輪最終項數及耗時以[測試摘要](../eval/results-tests.json)為準，不沿用已退休功能的項數。

版本、物流範圍與衝突反例使用測試內臨時SOP，不把舊作業文件保留在正式知識庫。手冊可離線分類查原文且不呼叫API、不改訂單。

## 真實本機服務

目前知識庫為32份操作文件104段，分類與來源見[知識目錄](KNOWLEDGE.md)。真實索引需核對全部ID與本機清單一致、無退休物流ID，結果以[索引報告](../eval/results-index-final.json)為準；不能只看到文件數就說已更新向量。

新題集與本輪實測見[RAG評估](RAG_EVALUATION.md)。相關文件命中、原文參考與完整回答分開，未知／混合問題仍可能有語意誤判。不把舊知識庫成績移用到目前版本。

獨立n8n的真實Webhook、Header Auth、零筆與件數驗證見[服務報告](../eval/results-demo-n8n-live.json)；逾時案例為mock，不宣稱曾對真實服務製造中斷。OpenAI沒有呼叫付費API，雲端作答尚未真實驗證。

## 瀏覽器與公開網站

[雙尺寸Chrome](../eval/results-browser.json)與[公開入口驗收](../eval/results-autoship-public.json)保留實際操作證據：三來源、篩選勾選、安排、文件、報表、LOG與日報。新增主題分類也須實際核對。

公開網址為Cloudflare Quick Tunnel，桌機、Docker及通道需持續運行；重啟通道網址可能改變，Windows重開機與固定網域未驗收。公開SQLite是訪客暫存工作階段，不是正式持久化多人資料庫。沒有正式出貨API、官方PDF或完整重寄流程。

文件連結檢查見[結果](../eval/results-docs.json)，CI以[GitHub Actions](https://github.com/StoreBale/shipping-handoff-workbench/actions)實際狀態為準。


公開分類手冊與LOG原文的本輪實測見[結果](../eval/results-knowledge-public.json)；未使用AI，未冒稱向量回答。


現行完整pytest為252項通過；已退休的物流設定表單測試不再計入。71題真實RAG的決策分布與限制見[RAG評估](RAG_EVALUATION.md)，不將原文參考當成功回答。


本輪整體監督發現與修正見[審核紀錄](REVIEW.md)。CSV預覽先rollback、矛盾取消不得安排／下載、多來源操作問題與補文件新舊件數均有回歸測試；真實n8n日報已重新驗證，未動其他工作流。


[本輪公開監督驗收](../eval/results-supervision-public.json)實測n8n模式回傳120單121包、多來源操作問題不再誤補問，以及最新LOG原文同時解釋新增與可下載份數。該聊天案例為本機文件模式，沒有冒稱模型回答。


範例現為三來源各40張，共120張訂單／121個包裹；已驗來源範圍、重複匯入與同步新增編號不碰撞。真實n8n同步前120單121包、同步後121單122包。面試展示以[講稿](INTERVIEW.md)為準。


## 本輪介面精簡回歸

移除訂單頁四張統計卡及重複分頁，次要工具集中「更多」，包裹明細收合；作業中心移除重複歷史整表，LOG集中收合。日常按鈕採一般名稱，資料與正式能力界線集中「關於此作品」。詳見[介面監督](UI_REVIEW.md)。

本機完整pytest 252項通過（65.51秒）；索引改為4段批次後，索引相關8項再通過。雙尺寸Chrome完成跨頁勾選、確認、CSV預覽/匯入、報表及聊天原文查閱；公開網址另外核對主要入口，見[公開介面檢查](../eval/results-ui-public.json)。瀏覽器原文模式不算模型回答驗收，也沒有真人新手操作測試。


## 快速原文回覆

新增快速查詢先回原文、需要時AI核對。完整pytest 255項通過（58.75秒），包含無證據／衝突不繞過，以及AI核對替換同一回覆不重複訊息。本機真實速度見[四題量測](../eval/results-quick-lookup-live.json)；快速路徑沒有執行生成模型，不宣稱AI推理加速。


## 雲端核對與本機向量混合設定

網站改設OpenAI基本模型gpt-6-luna（reasoning=none），Embedding bge-m3與Qdrant仍在本機。無金鑰測試涵蓋路由與索引隔離、Structured Outputs、缺key不發HTTP、雲端失敗仍保留原文。API key尚未填入，沒有呼叫付費API或驗證雲端速度及品質。套用步驟見[設定文件](technology/CONFIGURATION.md#網站的openai-api-key放哪裡)。


本輪完整258項測試通過（24.29秒）；實際網站容器已確認ANSWER_PROVIDER=openai、模型gpt-6-luna，本機bge-m3／Cosine 1024維／104點與原collection未變。缺key實測仍能向量檢索及回原文，沒有呼叫付費API，見[切換驗證](../eval/results-cloud-setup.json)。這不是雲端服務已驗收。
