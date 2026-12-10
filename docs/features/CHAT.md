# 員工聊天問答

用途：讓員工用自然語言問操作方式或查包裹狀態，不必操作檢索表單。

## 程式

- [ui_chat.py](../../app/ui_chat.py)：聊天、選項、引用與耗時。
- [chat.py](../../app/chat.py)：ask_employee、new_conversation，條件辨識及分流。
- [rag.py](../../app/rag.py)：適用SOP與證據流程。

## 回答來源

訂單狀態、安排資格、文件可下載性讀SQLite與Python；操作問題查operator_文件。知識庫目前32份104段，專注auto ship網頁demo用法，不提供正式物流政策。訂單資料不足或條件矛盾時補問，不能默認。

目前AI讀本次段落並選證據，Python驗證範圍、版本及完整流程後，以evidence_answer完整呈現所選原文，保留CSV欄位、狀態代碼與否定條件；不自由改寫最後句子。服務中斷只供本機原文。詳見[模型技術](../technology/LLM.md)。

## 操作手冊與服務設定

「操作手冊」直接查閱目前生效的operator_文件，先選「主題分類」再選文件，顯示名稱、版本、章節及完整原文，不呼叫Embedding、Qdrant或作答模型，不計入RAG作答覆蓋。

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-4.1-mini。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

## 如何調整

自然問法與分流改operator_topic、fact_question等辨識函式；流程知識改sops，不要把每個答案硬編在chat.py。未知新訂單不可沿用上一單，多包裹必須補問，物流衝突不能覆寫SQL。

公開展示每次最多500字，超長問題在讀SQL或呼叫服務前請使用者拆開。模型同一網站程序只接受一個整理請求，忙碌時直接供原文並請稍後詢問，不堆積模型等待。

## 驗證

`python -m pytest -q tests/test_chat.py tests/test_operator_chat.py`

問DEMO-002時確認補問包裹；安排後問同單，必須讀到新狀態；未知政策拒答。未知物流政策不得以操作文件湊出答案。新版知識庫需重新評估；模型可能漏掉混合問題子題，完整引用不等於整題必然正確。
