# 現行RAG操作知識目錄

知識庫只包含auto ship網頁模擬版的目前操作。共32份文件、104個完整步驟段落，按六類整理；並非平台官方規範、FAQ固定答案或答案正確率。

每份Markdown是唯一原文來源；更新後執行`python rag.py index`。畫面可開操作手冊，先選主題分類，再選文件，不使用AI。

![分類操作手冊](images/manual.png)

## 同步與匯入

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [CSV匯入錯誤與欄位修正](../sops/operator-csv-errors.md) | 1.0 | 2章／4段 |
| [模擬CSV欄位與匯入](../sops/operator-csv.md) | 1.0 | 1章／2段 |
| [重複訂單與一單多包裹辨識](../sops/operator-duplicates-packages.md) | 1.0 | 2章／4段 |
| [模擬同步的新增更新略過如何核對](../sops/operator-sync-reconcile.md) | 1.0 | 2章／4段 |
| [找不到最新訂單：新增範例與模擬同步](../sops/operator-sync.md) | 1.1 | 2章／4段 |

## 問答與服務

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [操作問答來源服務與Cosine距離](../sops/operator-assistant.md) | 1.0 | 2章／4段 |
| [n8n日報失敗逾時與本機模式](../sops/operator-n8n-failures.md) | 1.0 | 2章／4段 |
| [問答引用低分拒答與混合問題](../sops/operator-rag-evidence.md) | 1.0 | 2章／4段 |
| [問答變慢斷線與本機原文查詢](../sops/operator-service-recovery.md) | 1.0 | 2章／4段 |

## 報表與LOG

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [日報舊快照零筆與來源日期](../sops/operator-daily-freshness.md) | 1.0 | 2章／4段 |
| [匯出目前來源與日報CSV](../sops/operator-export.md) | 1.2 | 1章／2段 |
| [作業紀錄的內容與查核順序](../sops/operator-history.md) | 1.1 | 1章／2段 |
| [出貨檢查、補抓文件與作業中心](../sops/operator-jobs.md) | 1.0 | 2章／4段 |
| [LOG欄位作業編號與重複紀錄](../sops/operator-log-reading.md) | 1.0 | 2章／4段 |
| [本機日報與n8n模式零筆逾時](../sops/operator-n8n.md) | 1.1 | 1章／2段 |
| [待出貨報表作業報表與日報的差別](../sops/operator-report-types.md) | 1.0 | 2章／4段 |
| [n8n作業日報的用途與產生方式](../sops/operator-report.md) | 1.1 | 2章／4段 |

## 寄件單與文件

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [補抓文件與已取消包裹處理](../sops/operator-document-recovery.md) | 1.1 | 1章／4段 |
| [下載寄件單會再次安排出貨嗎](../sops/operator-documents.md) | 1.0 | 2章／4段 |
| [示範寄件單為何可下載或不可下載](../sops/operator-label-availability.md) | 1.1 | 1章／2段 |

## 快速開始

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [展示版的用途與資料界線](../sops/operator-demo-scope.md) | 1.1 | 1章／2段 |
| [第一次操作與示範順序](../sops/operator-quickstart.md) | 1.0 | 2章／4段 |
| [工作來源切換與統計範圍](../sops/operator-source-isolation.md) | 1.1 | 2章／4段 |

## 篩選與出貨

| 文件 | 版本 | 章節／段落 |
|---|---|---|
| [出貨檢查報表的判讀](../sops/operator-check-results.md) | 1.0 | 2章／4段 |
| [確認失敗重複送出與結果不明](../sops/operator-confirmation-errors.md) | 1.1 | 1章／4段 |
| [安排前核對與返回修改](../sops/operator-confirmation.md) | 1.1 | 1章／2段 |
| [跨頁勾選與清除選取](../sops/operator-pagination.md) | 1.2 | 1章／2段 |
| [連線中斷或出貨失敗要不要重送](../sops/operator-retry.md) | 1.1 | 1章／2段 |
| [賣場物流狀態與商品搜尋](../sops/operator-search.md) | 1.1 | 1章／2段 |
| [看不到的勾選與批次送出前核對](../sops/operator-selection-safety.md) | 1.0 | 2章／4段 |
| [勾選包裹後怎麼安排出貨](../sops/operator-selection.md) | 1.1 | 1章／2段 |
| [平台作業狀態與實際交接](../sops/operator-states.md) | 1.0 | 1章／2段 |

各段保留名稱、版本、章節、分類、生效時間、來源、適用條件與原文。正式索引不含退休物流／交班SOP；版本及物流守門的反例改用測試內臨時資料，不混進公開檢索。
