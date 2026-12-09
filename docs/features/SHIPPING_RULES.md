# 物流、期限與交接證據規則

用途：員工問特定包裹時，避免把「安排完成」誤認為「物流收到」。這仍被聊天使用，不是已退役的異常首頁。

## 程式與設定

[shipping_rules.py](../../app/shipping_rules.py)的judge、policy集中判斷；[settings.json](../../settings.json)保存物流、賣場覆寫與急單門檻；[validation.py](../../app/validation.py)驗證設定。

## 業務規則

- 所有時間Asia/Taipei；示範急單距截止2小時，缺截止為期限待確認。
- 備貨、印單、安排、門市交寄與物流收件各有證據，不互相替代。
- 公司收件需已備貨且超過設定時段仍無收件證據，才待確認；時段內等待，缺時段待確認。
- 超商已備貨無交寄證據列待門市交寄；不套用公司收件。
- 取消排除；物流未對照、矛盾與缺欄位列人工確認。原始狀態與判斷原因保留。

## 如何調整與驗證

改物流對照與門檻優先調settings.json；新規則需加可讀原因，不能靠聊天模型決定。版本相異的物流SOP保留，供現行版本篩選驗收。

`python -m pytest -q tests/test_workbench.py tests/test_chat.py tests/test_ui_settings.py`

測試情境在tests/shipping_samples.py，網站正常樣本在app/demo_operations.py，兩者用途不同。
