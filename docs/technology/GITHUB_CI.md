# GitHub與自動測試

原始碼在StoreBale/shipping-handoff-workbench，main為交付分支。[workflow](../../.github/workflows/tests.yml)在push及pull request以Python 3.13執行requirements安裝及pytest。

CI明確準備Node 22執行真實n8n Code節點測試，並執行本地Markdown連結檢查；避免因執行器剛好沒Node就略過工作流驗證。這不是要求訪客安裝Node。

## 修改流程

1. 找對應[功能文件](../README.md)，修改業務程式及相關測試。
2. 本機`python -m pytest -q`，需要連線的驗收另外執行。
3. 確認Git沒有私有設定、客戶資料、DB及暫存輸出後提交推送。
4. 等GitHub Actions成功，再依部署文件重建桌機網站；SOP變更另重索引。

GitHub推送不會自動更新桌機Docker，GitHub Pages也不執行Python。現在沒有安裝自架Actions runner或允許遠端任意控制桌機。

## 測試分類

pytest預設以隔離環境及mock測外部服務，不需真實金鑰。Node存在時亦執行實際日報Code節點；Playwright腳本另外驗Chrome。真實n8n與RAG報告不能用CI單元測試替代。

文件修改後執行`python scripts/check_docs.py`檢查本地Markdown連結，避免刪檔後留下無法開啟的維護指引。

環境只有requirements.txt一份Python套件清單；Dockerfile及Compose為現行主機基礎設施設定，仍需保留。範例JSON／CSV是公開自製資料。
