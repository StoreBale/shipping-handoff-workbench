---
{"document_id":"operator_csv","title":"模擬CSV欄位與匯入","version":"1.0","shop":"*","logistics":"*","mode":"*","order_status":"*","status":"published","effective_from":"2026-01-01T00:00:00+08:00","effective_to":null,"aliases":["範例CSV要哪些欄位","CSV匯入失敗怎麼辦","件數金額能不能空白"],"staff_steps":["用下載的模擬CSV當模板，保留平台、賣場、訂單、包裹與來源欄位；訂單須DEMO-開頭，狀態用六種代碼。","件數填正整數，金額填非負數，時間依範例ISO格式。匯入後核對結果；未知欄位不保存，允許欄位也不放個資。"]}
---
## 模擬CSV的必要欄位與限制
1. 使用「範例資料」中的下載模擬資料CSV作為格式。必要識別是platform、shop、order_id、package_id，另需來源更新時間、物流與來源狀態；workflow_state只接受本展示六種代碼，order_id必須以DEMO-開頭。
2. 商品欄位為item_summary、quantity、amount、tracking_number；件數須正整數、金額須非負有限數字，時間用ISO 8601。上傳後按「匯入模擬CSV」並核對結果；未知欄位不保存，勿將個資放入允許欄位。
