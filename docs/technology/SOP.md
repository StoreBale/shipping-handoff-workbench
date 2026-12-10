# Markdown知識與版本管理

[sop_documents.py](../../app/sop_documents.py)讀取[sops](../../sops)下Markdown。檔頭是JSON metadata，正文依「##章節＋編號步驟」切段。

## 需要保存的內容

document_id、title、version、shop、logistics、mode、order_status、status、effective_from／effective_to、來源。可選aliases供自然問法檢索。staff_steps已從SOP與解析器移除，僅維護一份完整原文，供聊天與操作手冊呈現，不再保存另一套摘要。

固定段落UUID由document_id／version／section／position推導。改章節或版本會改ID；不能假裝只是文字更新。operator_開頭是工具操作命名空間，物流專用文件另依條件過濾。

## 更新步驟

1. 修改完整原文，保留欄位、狀態代碼與否定條件，確認流程完整且不含客戶資料。
2. 新版本設定生效與舊版結束時間，不能同一文件同時兩有效版本。
3. 執行`python rag.py index`或容器內同指令。
4. 重跑範圍／版本／引用測試與真實問題集。桌機網站映像也要重建，才能讀到新Markdown。

索引與本機原文不符時拒用，不能先改文件後沿用舊向量當成功。

## 驗證

tests/test_rag_rules.py、tests/test_operator_retrieval.py。現行操作16份40段，連物流共56段；新增文件時數量應以實際文件和索引核對，不硬寫驗收成功。
