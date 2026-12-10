---
{"document_id":"operator_duplicates_packages","title":"重複訂單與一單多包裹辨識","version":"1.1","category":"同步與匯入","shop":"*","logistics":"*","mode":"*","order_status":"*","status":"published","effective_from":"2026-12-10T00:00:00+08:00","effective_to":null,"aliases":["DEMO002為什麼有兩列","同一張訂單兩包怎麼處理","重複匯入會多建嗎"]}
---
## 辨認重複與拆包
1. 相同platform、shop、order_id與package_id才是同一個包裹；僅order_id相同不足以判定重複。範例DEMO-002的P1與P2是不同包裹，應分列、分別勾選與保留文件。
2. 同一包裹再次匯入時依source_updated_at決定採用較新快照或略過，不能用CSV列號、商品名稱或畫面位置當唯一鍵。初始120張訂單有121包，是一單多包的正常結果。

## 分包安排與查詢
1. 只勾選P1時只安排P1，P2仍可維持待安排；兩包都要處理時須各別勾選。每批上限50指包裹數，不是訂單張數，核對時須同時看訂單與包裹。
2. 聊天只輸入DEMO-002時會請你指定包裹，請補P1或P2再查狀態。找不到某包時先確認工作來源、包裹識別與最新來源資料，不要把另一包的安排或文件當成這一包。
