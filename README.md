# 電商訂單操作台 · AI使用助手

auto ship的網頁模擬版，加上RAG操作問答；採Python＋Streamlit＋SQLite模擬作品：新增範例、搜尋勾選、核對安排、下載示範文件，再用RAG查操作SOP、n8n產生日報。全部是中性名稱及自製資料，沒有真實蝦皮連線或客戶個資。

[測試網站](https://maiden-youth-veterans-eclipse.trycloudflare.com)（Cloudflare臨時網址，通道重啟可能改變） · [完整文件索引](docs/README.md) · [GitHub Actions](https://github.com/StoreBale/shipping-handoff-workbench/actions)

![訂單作業](docs/images/today.png)

## 直接開網站

訪客只需瀏覽器，不必下載程式、安裝Python或啟動檔案。首頁按「新增範例資料」即可操作蝦皮一店／蝦皮二店／Momo三個入口、30張訂單、31個包裹。DEMO-002有P1／P2，重複新增不重建相同包裹。

| 工作區 | 功能與維護文件 |
|---|---|
| 訂單作業 | [搜尋篩選與勾選](docs/features/ORDERS.md)、[匯入同步](docs/features/IMPORT_SYNC.md)、[核對安排](docs/features/ARRANGEMENT.md)、[示範文件](docs/features/DOCUMENTS.md) |
| 作業中心 | [每次作業報表與LOG](docs/AUTOSHIP_WEB.md) |
| 操作問答 | [聊天分流與事實](docs/features/CHAT.md)、[RAG規則](docs/RAG_RULES.md)、[評估設定及回答來源](docs/RAG_EVALUATION.md) |
| 作業日報 | [件數與CSV](docs/features/DAILY_REPORT.md)、[n8n](docs/technology/N8N.md) |
| 系統設定 | [模式與健康檢查](docs/features/SETTINGS_HEALTH.md)、[物流證據規則](docs/features/SHIPPING_RULES.md) |

完整功能對照與限制：[auto ship網頁版](docs/AUTOSHIP_WEB.md)。

## 展示順序

1. 新增範例，直接切換蝦皮一店／蝦皮二店／Momo，再選物流或商品，勾選兩包。
2. 按「核對並模擬安排」，核對精確清單，再確認。每批1–50包、同店、提交前重新讀狀態；不是真實出貨。
3. 下載DEMO HTML示範寄件單。下載不會再次安排；PROCESSED也不等於物流已收件。
4. 選好工作來源後按「模擬同步」，第一次新增1／更新1／略過2，本機操作保留。此按鈕使用內建快照，不呼叫真實蝦皮API。
5. 問「下載寄件單會再次安排出貨嗎？」或查「DEMO-001現在可以安排嗎？」；分別展示RAG與SQLite事實。
6. 到「作業中心」查看每次作業報表及LOG，下載CSV／JSON。
7. 切「作業日報」產生及匯出CSV。系統設定可切n8n模式，檢查實際回傳。

每個瀏覽器工作階段是獨立模擬SQLite，不作正式多人共用資料庫。無人值守09:00排程需另有持續來源；沒有當天資料時不能當即時日報。

## RAG現在的能力

操作知識17份44段，連物流版本驗收文件共60段。真實bge-m3 Embedding寫入Qdrant，使用Cosine；0.55為檢索門檻、0.75為作答錨點，distance=1−similarity。分數不是正確率。

模型讀本次段落並選取證據，Python核對範圍、版本與完整流程，以evidence_answer完整呈現所選原文，保留欄位、代碼及條件，不再用staff_steps摘要作答；**目前不自由改寫最後句子，也不是SQLite固定FAQ**。缺證據拒答、衝突提示人工、服務不可用只供本機原文。

本次入口與SOP調整前的正式設定曾重跑41題，37正例皆命中相關文件，仍只有2題完整作答、35題只供原文；4負例拒答。可回答覆蓋仍待改善，不宣稱生產準確率。本輪公開個案首次約18秒、同題再次約1秒，快取仍重新檢索，非固定SLA。

「操作手冊」直接查閱目前生效的operator_文件，依文件選擇顯示名稱、版本、章節及完整原文，不呼叫Embedding、Qdrant或作答模型，不計入RAG作答覆蓋。

RAG_PROVIDER決定文件與問題的Embedding供應者；ANSWER_PROVIDER可獨立指定證據選擇模型供應者（ollama／openai），未設定時沿用RAG_PROVIDER。ANSWER_MODEL指定作答模型；本機預設qwen3:1.7b，OpenAI預設gpt-4.1-mini。模型仍只能選證據，不能自由生成。正式main維持0.55檢索門檻與0.75作答錨點，未採降低門檻實驗；雲端作答路徑尚未真實驗證，不能以可設定等同已驗收。

固定證據診斷顯示上下文組裝與模型判讀皆影響結果；混合未知子題仍可能漏答，詳見[R／A／G診斷](docs/RAG_DIAGNOSIS.md)。

詳見[評估設定與實測](docs/RAG_EVALUATION.md)、[測試紀錄](docs/TEST_RESULTS.md)。

## 主機與維護

GitHub存程式，Cloudflare Tunnel連回桌機的網站容器，網站再透內部網路連RAG與獨立n8n。桌機需持續開機、連網、喚醒且Docker運行；固定網址需要一次Cloudflare帳號與網域設定。只公開網站，不公開n8n管理頁、Qdrant或Ollama。

- [部署與固定網址](docs/DEPLOYMENT.md)、[Docker分工](docs/technology/DOCKER.md)、[設定管理](docs/technology/CONFIGURATION.md)。
- [架構分類](docs/ARCHITECTURE.md)、[每項功能／技術MD](docs/README.md)、[清理紀錄](docs/CLEANUP.md)。
- [三分鐘講稿](docs/INTERVIEW.md)、[介面審查](docs/UI_REVIEW.md)。

Python套件只維護[requirements.txt](requirements.txt)。網站以Dockerfile執行；已移除每台電腦的啟動／安裝檔及PyCharm專用設定。修改程式後重建網站，更新SOP另重建索引；推送GitHub不會自動更新桌機容器。

```powershell
# 維護環境安裝與無金鑰測試；訪客不需執行
python -m pip install -r requirements.txt
python -m pytest -q
# 網站更新；不重啟通道或n8n
docker compose -f web/compose.yaml up -d --build --no-deps web
# SOP更新後
python rag.py index
```

現行公開樣本：[CSV](samples/operator-demo.csv)、[JSON](samples/operator-demo.json)、[欄位說明](samples/OPERATOR_FIELDS.md)。原物流欄位另見[FIELDS.md](samples/FIELDS.md)。正式試用需另確認來源API、權限、資料最小化、持久化與備份。
