# 員工聊天問答

用途：讓員工用自然語言問操作方式或查包裹狀態，不必操作檢索表單。

## 程式

- [ui_chat.py](../../app/ui_chat.py)：聊天、選項、引用與耗時。
- [chat.py](../../app/chat.py)：ask_employee、new_conversation，條件辨識及分流。
- [rag.py](../../app/rag.py)：適用SOP與證據流程。

## 回答來源

訂單狀態、安排資格、文件可下載性讀SQLite與Python；操作問題查operator_文件。特殊物流問題需確認賣場／物流／包裹，不能默認。

目前AI讀本次段落並選證據，Python顯示人工staff_steps及原文，沒有自由改寫最後句子，也不是SQLite固定FAQ。服務中斷只供本機原文。詳見[模型技術](../technology/LLM.md)。

## 如何調整

自然問法與分流改operator_topic、fact_question等辨識函式；流程知識改sops，不要把每個答案硬編在chat.py。未知新訂單不可沿用上一單，多包裹必須補問，物流衝突不能覆寫SQL。

公開展示每次最多500字，超長問題在讀SQL或呼叫服務前請使用者拆開。模型同一網站程序只接受一個整理請求，忙碌時直接供原文並請稍後詢問，不堆積模型等待。

## 驗證

`python -m pytest -q tests/test_chat.py tests/test_operator_chat.py`

問DEMO-002時確認補問包裹；安排後問同單，必須讀到新狀態；未知政策拒答。一般操作FAQ不得混用舊物流催收流程。
