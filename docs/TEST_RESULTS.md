# 現行驗收結果

本輪包含OpenAI API正式套用、捲動訂單清單與文字LOG日報；日期採Asia/Taipei。自製訂單為120張、121個包裹，不包含客戶姓名、電話或地址。

## 不需真實金鑰的測試

完整pytest涵蓋唯一鍵／來源時間、來源隔離、批次確認與防重送、文件／逐次快照、日報契約、Cosine／引用／版本／衝突與快取；新增清單底部勾選、LOG快照不被修改，以及查單回覆無RAG結果時仍能重繪。最終261項通過（26.07秒）；項數與時間以[測試摘要](../eval/results-tests.json)及[GitHub Actions](https://github.com/StoreBale/shipping-handoff-workbench/actions)為準。

## 真實服務

- Embedding為本機Ollama bge-m3；Qdrant為原collection，Cosine／1024維／104段。已逐段核對ID與payload，沒有退休段落：[索引驗證](../eval/results-index-final.json)。
- OpenAI gpt-6-luna已真實呼叫，保留store=false及引用守門。71題的完整回答、原文、拒答與漏答分開記錄：[雲端題集](../eval/results-cloud-rag-live.json)／[評估說明](RAG_EVALUATION.md)。不把連線成功當答案正確率。
- 未知政策拒答、物流條件衝突、一單多包、未知訂單、安排前後SQL狀態、快取仍重新檢索，以及混合未知子題，見[分層驗收](../eval/results-cloud-acceptance.json)。
- n8n實際Webhook／Header Auth／零筆與計數：[服務驗收](../eval/results-demo-n8n-live.json)。公開LOG日報另有實際n8n模式驗證，見下方線上結果。逾時用單元測試模擬，沒有為此中斷其他工作流。

## 介面與公開網站

[雙尺寸Chrome](../eval/results-browser.json)實際捲到表格底部勾選DEMO-035/P1，再返回與DEMO-001/P1一起確認；來源切換、CSV預覽、安排、文件、報表與LOG下載均驗證。日報以文字LOG顯示，CSV及LOG下載在收合區，下載件數與畫面一致。

[公開網站驗收](../eval/results-cloud-public.json)另外測真實OpenAI回答、快取、SQL查單後重開聊天、無證據拒答，以及n8n文字LOG與下載一致。瀏覽器數字含網路和繪製，不等於API耗時。[介面配置](UI_REVIEW.md)。

## 限制

雲端仍可能保守漏答，完整作答覆蓋低；沒有真人新手研究或生產準確率／SLA。Embedding冷載入曾花23.87秒，已保留模型常駐；Ollama重啟後仍需首次載入。正式平台API、官方PDF、員工權限與多人持久化DB尚未導入。

Cloudflare為臨時網址；桌機、Docker與網路需持續運行，通道重啟可能換網址。公開SQLite是每個瀏覽器的暫存工作階段，不是正式共享訂單庫。文件本機連結驗證：[結果](../eval/results-docs.json)。
