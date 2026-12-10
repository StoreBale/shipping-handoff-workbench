# 電商訂單操作台 · AI使用助手

auto ship的網頁模擬版，用來展示「訂單操作＋有依據的操作問答＋日報工作流」。使用Python、Streamlit與SQLite；蝦皮一店、蝦皮二店及Momo都是自製模擬來源，不會真的拉單或出貨。

[開啟展示網站](https://maiden-youth-veterans-eclipse.trycloudflare.com)（臨時網址，桌機與通道須運作，重啟可能換網址） · [文件索引](docs/README.md) · [面試一頁導覽](docs/PROJECT_BRIEF.md)

![訂單工作台](docs/images/today.png)

## 第一次操作

訪客只用瀏覽器，不必安裝Python。

1. 在「訂單作業」按「載入訂單」，建立120張訂單、121個包裹；重複按不會新增重複包裹。
2. 選工作來源，搜尋商品或單號，勾選待安排包裹。每批同來源1–50包，切換來源會清除勾選。
3. 按「安排出貨」，核對精確包裹，再按「確認安排」。展開「包裹與寄件單」按「下載寄件單」取得DEMO HTML；下載不會再次安排，文件不可實際交寄。
4. 按「同步訂單」，看所選來源的新增、更新與略過；先前的本機安排仍保留。
5. 到「作業中心」查看剛才那次作業的報表與LOG；或到「操作問答」問用法、查單號。
6. 到「作業日報」查看各來源日報LOG，需要時再展開下載CSV或LOG。要展示真實n8n，先在系統設定切成「n8n 工作流」並檢查服務。

## 每頁做什麼

| 頁面 | 何時使用 | 主要結果 |
|---|---|---|
| 訂單作業 | 載入訂單、搜尋、勾選、安排出貨與確認安排 | 逐包狀態、補抓寄件單、下載寄件單、自製CSV匯入／匯出 |
| 作業中心 | 想知道某次操作處理了哪些包裹 | 當次快照報表CSV、作業紀錄JSON LOG |
| 操作問答 | 不知道按鈕或流程怎麼用，或想查單號狀態 | SOP原文與來源、SQLite訂單事實、分類操作手冊 |
| 作業日報 | 想看各來源目前件數及今日作業量 | 文字LOG、按需下載CSV／LOG |
| 系統設定 | 切換本機／連線模式或排查服務 | 模式、服務連線結果、收合的檢索紀錄 |

「作業中心」保存**某一次操作**；「作業日報」整理**目前快照及今日作業量**，兩者用途不同。

需要補文件時用「補抓寄件單」；上傳自製CSV後，先查看預覽，再按「確認匯入」。這些按鈕只操作展示資料，沒有呼叫正式平台出貨API。

## RAG與n8n負責的部分

RAG的知識來源是32份操作SOP、104段，分為快速開始、同步與匯入、篩選與出貨、寄件單與文件、報表與LOG、問答與服務六類。預設快速查詢由真實Embedding與Qdrant找適用原文，點「AI 核對」後模型才選原文證據，Python核對版本、範圍與完整流程後呈現原文；不是自由生成答案。單號狀態及安排資格直接讀SQLite。

預設Cosine檢索門檻0.55、流程作答錨點0.75，距離為1−相似度；分數不是正確率。缺證據只供相關原文或拒答，衝突請人工確認。自動完整作答覆蓋仍低，模型也可能漏掉混合問題的子題，不能保證無錯。「操作手冊」可按主題直接讀原文，不使用AI，也不依賴向量服務。

n8n只接收Python提供的模擬日報JSON，驗證欄位、按來源分組並回傳；Python再核對包裹與統計。它**不拉單、不出貨、不傳通知，也沒有已啟用的排程**。n8n未連線時可選本機預覽，介面會標示產生方式。

## 實作與服務狀態

| 範圍 | 狀態與界線 |
|---|---|
| 訂單、同步、安排、文件 | 全部模擬；未接正式蝦皮／Momo API，沒有官方PDF或完整重寄流程 |
| Embedding、Qdrant、本機模型、n8n | 有真實連線實測紀錄；當下是否可用以系統設定與本次查詢為準 |
| 雲端作答 | 已真實呼叫OpenAI gpt-6-luna；本機Embedding與Qdrant不變，仍有保守漏答與低完整作答覆蓋 |
| 網站 | 桌機Docker經Cloudflare臨時通道公開；不是固定網域或持續可用保證 |
| 資料保存 | 每個瀏覽器工作階段使用獨立模擬SQLite；不是正式多人共享資料庫 |
| 正式導入 | 來源API、權限、共享持久化與備份、監控及員工驗收尚需完成 |

[目前測試與限制](docs/TEST_RESULTS.md) · [RAG評估方法與結果](docs/RAG_EVALUATION.md) · [auto ship功能對照](docs/AUTOSHIP_WEB.md)

## 維護入口

GitHub保存程式，桌機Docker執行網站；Git推送不會自動更新桌機容器。網站、RAG及n8n分開管理，不需為更新網站而關閉n8n。

- [架構與程式分類](docs/ARCHITECTURE.md)、[部署](docs/DEPLOYMENT.md)、[設定與Secrets](docs/technology/CONFIGURATION.md)。
- [功能／技術索引](docs/README.md)、[知識內容](docs/KNOWLEDGE.md)、[三分鐘講稿](docs/INTERVIEW.md)、[15題口語追問與回答](docs/INTERVIEW_QA.md)。
- 模擬資料：[CSV](samples/operator-demo.csv)、[JSON](samples/operator-demo.json)、[欄位說明](samples/OPERATOR_FIELDS.md)。

```powershell
# 維護者安裝與測試；訪客不需執行
python -m pip install -r requirements.txt
python -m pytest -q
# 更新網站，不重啟n8n或通道
docker compose -f web/compose.yaml up -d --build --no-deps web
# 修改SOP後另重新索引，再核對結果
python rag.py index
```

套件僅維護[requirements.txt](requirements.txt)。Secrets放後端私有設定，不提交Git。持續公開需要桌機開機、連網、不休眠且Docker與通道運行；部署細節見部署文件。
