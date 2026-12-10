---
{"document_id":"operator_csv_errors","title":"CSV匯入錯誤與欄位修正","version":"1.1","category":"同步與匯入","shop":"*","logistics":"*","mode":"*","order_status":"*","status":"published","effective_from":"2026-12-10T00:00:00+08:00","effective_to":null,"aliases":["CSV亂碼怎麼辦","匯入說缺欄位","數量金額錯誤怎麼修"]}
---
## 編碼與必要識別
1. 請從「更多」的「下載範例 CSV」取得本專案CSV，保留英文欄名與UTF-8編碼，建議使用UTF-8含BOM；讀取器使用utf-8-sig。若出現解碼錯誤或中文亂碼，先重新另存UTF-8，再匯入，不要靠改畫面字型修資料。
2. 每列須提供platform、shop、order_id、package_id與source_updated_at，order_id以DEMO-開頭；workflow_state須為本專案已定義狀態。缺少識別或來源時間會停止模擬匯入；來源狀態已取消與workflow_state=CANCELLED不一致時，也會拒絕整份模擬CSV，不可自行猜店鋪或包裹編號。

## 數量金額與時間
1. quantity須為大於零的整數，amount須為非負有限數字，不可填負數、NaN、Infinity或小數件數。請改來源CSV後重新匯入；不要把姓名、電話、地址塞入商品欄。
2. 時間使用ISO 8601並包含時區，例如2026-12-10T10:00:00+08:00。其餘時間格式錯誤的列可列入錯誤統計，匯入後務必核對新增、更新、略過及錯誤；同時間內容不同會略過，不會覆蓋成新資料。
