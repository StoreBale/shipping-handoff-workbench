---
{"document_id":"operator_log_reading","title":"LOG欄位作業編號與重複紀錄","version":"1.1","category":"報表與LOG","shop":"*","logistics":"*","mode":"*","order_status":"*","status":"published","effective_from":"2026-12-10T00:00:00+08:00","effective_to":null,"aliases":["LOG裡的job_id是什麼","載入訂單怎麼有很多LOG","匯入CSV有沒有紀錄"]}
---
## 查看與保存LOG
1. 到作業中心依工作來源選擇一次作業，展開「查看LOG」或下載JSON。id與job_id識別這個工作階段的作業，kind是操作名稱，shop是來源，created_at是時間，summary是件數等結果。補文件時new_documents是這次新補份數，available_documents是目前可下載份數，不能把可下載總數說成這次新增數。
2. 下載的JSON另包含summary.report_rows逐包快照，可和該次CSV對照。它是本機模擬操作紀錄，不是正式平台API呼叫或物流回執；請勿把job_id當成平台訂單編號或追蹤碼。

## 重複紀錄與匯入
1. 重複載入訂單、同步或補抓可各留一筆操作紀錄，但資料唯一鍵與文件識別避免多建包裹或重送。作業紀錄多一筆不代表真的出貨多一次，應看kind、summary及包裹狀態。
2. 從「更多」的「匯入訂單」上傳CSV並確認匯入，也會保存「匯入訂單」的報表與LOG。略過列可能出現在匯入後快照，新增／更新／略過／錯誤總數以summary為準，不把快照每列都視為新增成功。
