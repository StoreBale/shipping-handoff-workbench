# 驗收紀錄

日期：2026-12-08（Asia/Taipei）。Windows 開發機；Python 3.13.6、Streamlit 1.64.0。指令 `py -3.13 -m pytest -q --tb=short`：**19 passed in 4.54s**。無真實服務金鑰。

GitHub Actions 亦已真實執行：[成功紀錄](https://github.com/StoreBale/shipping-handoff-workbench/actions/runs/48073918752)，Ubuntu／Python 3.13、Streamlit 1.68.0：**19 passed in 2.85s**（包含 Node workflow Code 測試，無 skip）。

## 本機已測

| 驗收 | 結果 |
|---|---|
| 匯入預覽不寫 DB、檔內重複、整批重複匯入 | 通過；13 包裹首次新增，再匯入不增加 |
| 下午補抓、舊資料不覆蓋新狀態 | 通過；新增 1、更新 1、略過 3 |
| 同時間內容衝突 | 通過；略過並提示待確認，不覆蓋 |
| 一單多包裹、獨立交班歷史 | 通過；P1/P2 分開，重新匯入後備註保留 |
| 缺唯一鍵、無效時間、必要欄位缺漏 | 通過；匯入錯誤或包裹待確認，列明原因 |
| 公司收件已逾時、等待收件、缺收件日期 | 通過；三種結果分別判斷 |
| 超商未交寄、急單、缺截止時間 | 通過；待門市交寄／即將逾期／期限待確認 |
| 已安排出貨／已印單不算交接完成 | 通過；仍列待處理 |
| 完成交接證據、取消排除、證據方式矛盾 | 通過 |
| 未來證據、交接早於備貨 | 通過；顯示資料矛盾 |
| 賣場／物流急單及截止時分覆寫、來源原值保留 | 通過 |
| 物流不同，同一問題採不同 SOP | 通過；公司收件與門市交寄不互用 |
| 專用 SOP 優先、僅現行版本、有效版本衝突 | 通過；新版公司收件 2.0，衝突要求人工確認 |
| 訂單不存在、多包裹條件不足、SOP 無答案 | 通過；要求補充或顯示找不到適用 SOP |
| 固定段落 UUID、索引原文已過期防護 | 通過；拒絕與現行原文不符的 payload |
| 模擬 API HTTP | 通過；本機實際 HTTP GET 下午批次 5 筆 |
| 網頁操作 | Streamlit AppTest 六頁切換、匯入確認、待辦指標與產生交班清單皆無例外 |
| Streamlit 伺服器 | 實際啟動於 localhost:8501；GET /_stcore/health 回傳 HTTP 200 / ok |

## 模擬已測

| 外部依賴 | 範圍 |
|---|---|
| RAG 服務故障 | mock 真實檢索錯誤，確認明確顯示故障及本機文件 fallback |
| Qdrant | mock query response，確認 ID filter 與過期原文防護；未驗證遠端向量品質 |
| n8n HTTP | mock requests：Header Auth、零筆成功、20 秒逾時例外、回傳件數不符 |
| n8n workflow Code | Node 執行 JSON 內的實際 jsCode：零筆、群組件數、重複包裹、格式錯誤；非 n8n 引擎 |

## 真實服務尚未驗證

OpenAI Embeddings／Responses、Qdrant 服務、n8n Webhook 引擎與 Header Auth 尚未使用真實憑證驗證。程式有實際 HTTP 實作，不能將上述 mock 測試當作真實串接成功。Streamlit Community Cloud 首次部署需使用者登入；尚未宣稱有公開網站網址。GitHub Actions 的雲端執行結果請查看 repo Actions；本紀錄的 19 項為本機執行。

筆電實體斷網演練與視覺瀏覽器操作尚待使用者於面試機完成。離線核心已以無金鑰／不呼叫服務方式測過，但不代表已在另一台筆電安裝成功。未做大量訂單效能或多人併發驗證。

## 設好服務後的最後驗收

1. 同模型執行 `rag.py index` 兩次，確認段落數不膨脹，UI 查詢顯示 Qdrant 與模型整理成功。
2. 比較公司收件與 7-11，檢視文件、版本、章節和原文；停用向量服務，應改本機文件模式。
3. 新舊 SOP 生效切換後重新索引，確認不引用過期原文；詢問無關問題應無適用答案。
4. n8n 綁定 Header Auth 並啟用，UI 測一般件數與空清單。錯誤 token 應 HTTP 401／403；不可把拒絕當零筆成功。
5. 用受控測試 Webhook 延遲超過 20 秒，確認 UI 顯示逾時且不留下上一筆成功結果。
6. Cloud 部署 main 後重新跑首頁、匯入、交班及 SOP；面試筆電斷網重跑同樣流程（外部服務不勾選）。
