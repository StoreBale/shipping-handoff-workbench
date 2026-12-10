# 模擬訂單欄位

CSV/JSON與首頁「新增範例資料」共用 `app/demo_operations.py::sample_orders()`。固定檔案是快照，首頁可產生當次展示日期。

| 欄位 | 用途 |
|---|---|
| platform / shop / order_id / package_id | 四欄共同識別一個包裹；order_id必須以DEMO-開頭 |
| workflow_state | 模擬平台作業狀態：READY_TO_SHIP、PROCESSED、SHIPPED、COMPLETED、UNPAID、CANCELLED |
| source_status | 人員可讀的原始狀態；不代替實際交接證據 |
| logistics | 七種物流的示範對照 |
| item_summary / quantity / amount | 自製商品、正整數件數、非負有限金額；不含買家資料 |
| tracking_number | DEMO-TK-開頭的示範編號，不能實際交寄 |
| source_updated_at | 來源更新時間；較舊或相同時間不覆蓋現有資料 |
| deadline / pickup_date | 延伸SOP的來源期限／收件日期，不從狀態字串猜測 |
| prepared_at / label_printed_at / arranged_at | 備貨、印單與來源安排證據，彼此分開 |
| collected_at / dropped_at | 實際物流收件／門市交寄的模擬證據 |

介面按鈕建立的安排另存在 `demo_arrangements`，不回寫為物流收件。來源取消後停用示範文件；原本作業紀錄仍保留。未知欄位不保存，請勿提供姓名、電話、地址或任何真實訂單。

初始為120張訂單／121個包裹，DEMO-002含P1與P2。新增範例可重複執行；模擬同步新增DEMO-121、更新DEMO-001並包含重複資料，第一次結果新增1／更新1／略過2，後續不重複新增。


工作入口為蝦皮一店、蝦皮二店、Momo；前兩者platform=蝦皮，後者platform=Momo。畫面只選一次工作來源，不再分店鋪。Momo物流為本專案自製示範對照，不代表官方規格。
