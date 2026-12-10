# 網站部署：桌機當主機，Cloudflare 提供網址

目前選擇的主路徑是：**GitHub 保存原始碼，桌機 Docker 執行網站、RAG 與 n8n，Cloudflare Tunnel 提供 HTTPS 網址。** 日常使用只開網址，不必逐次開 PyCharm 或 Python 檔案。桌機必須持續開機、不進入睡眠，而且 Docker 與通道要保持運行。

```mermaid
flowchart LR
    GitHub[GitHub 原始碼] -->|更新時重建| Web[桌機網站容器]
    Visitor[面試官／筆電瀏覽器] -->|HTTPS| Tunnel[Cloudflare Tunnel]
    Tunnel --> Web
    Web -->|內部連線| RAG[桌機 Qdrant／Ollama]
    Web -->|模擬日報| N8N[獨立 n8n 容器]
```

公開的是模擬網站，沒有把 n8n 管理頁、Qdrant 管理端或 Ollama API 設為公開路由。所有訂單都是自製範例；新訪客按「新增範例資料」即可操作。

## 目前可用與固定網址的差別

| 方式 | 帳號與網域 | 網址生命週期 |
|---|---|---|
| Quick Tunnel | 不需 Cloudflare 帳號或自有網域 | 適合測試，通道重建後網址會變，沒有 uptime 保證 |
| Named Tunnel | Cloudflare 帳號；此部署方式需在 Cloudflare 管理的網域 | 可使用自己固定的 HTTPS 子網域，需一次登入設定 |
| Community Cloud（替代方案） | Streamlit 與 GitHub 帳號 | 有公開網址，但閒置可休眠；連桌機服務需另外配置連線 |

目前 Quick Tunnel 的網址以實際通道輸出為準，不能把臨時網址稱為已完成固定網址部署。[Quick Tunnel 官方限制](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)、[Named Tunnel 設定](https://developers.cloudflare.com/tunnel/get-started/)。

本次擁有者已選擇「沒有網域，先保留目前測試網址」，因此交付採Quick Tunnel，不購買網域；Named設定保留作為日後選項。面試前先確認目前連結仍有效。

## 一次準備桌機

1. 安裝並啟動 Docker Desktop。維護主機的Python依賴用 `python -m pip install -r requirements.txt`；目前主機服務已建好，不需再安裝。新主機或復原時請依[Docker首次重建](technology/DOCKER.md#新主機的首次重建)完成volume、模型下載、日報匯入及發布；另參考[設定管理](technology/CONFIGURATION.md)，不覆寫既有n8n加密金鑰。
2. 日常啟動既有服務，保留 n8n 原本的獨立專案：

   ```powershell
   docker compose --profile local-rag up -d
   docker compose --env-file n8n/.env -f n8n/compose.yaml up -d
   ```

3. 一次產生網站的私有後端設定：

   ```powershell
   python scripts/configure_web.py
   ```

   此指令從本機後端設定建立 `web/.env`，把桌機的 `localhost` 轉成容器可用的 `host.docker.internal`，不輸出金鑰、不覆寫已存在的私有檔。沒有服務設定時仍可使用模擬訂單與本機原文模式。

4. Docker Desktop → Settings → General，開啟 **Start Docker Desktop when you sign in to your computer**。Windows 電源設定改為主機不自動睡眠，螢幕仍可正常關閉。

Compose 使用 `restart: unless-stopped`：Docker 恢復後會重新啟動原本運行的容器；手動停止的容器則需再次啟動。Windows 重新開機後仍需先登入，才會依 Desktop 的登入設定啟動；不能把關機或睡眠中的桌機當作運行中的主機。[Docker Desktop 設定](https://docs.docker.com/desktop/settings-and-maintenance/settings/)、[自動重新啟動規則](https://docs.docker.com/engine/containers/start-containers-automatically/)。

## 先用 Quick Tunnel 驗證

在專案根目錄執行一次：

```powershell
docker compose -f web/compose.yaml --profile quick up -d --build web quick-tunnel
```

本機網站為 [http://127.0.0.1:18501](http://127.0.0.1:18501)，不會占用 PyCharm 常用的 8501。公開網址從通道記錄取得：

```powershell
docker compose -f web/compose.yaml logs quick-tunnel
```

找到 `https://…trycloudflare.com`，用手機、筆電或其他網路開啟。初次連線可能需要等待通道完成啟動；應實際確認新增範例、聊天與日報能操作，而不是只看到容器 Running 就當作成功。

**只要通道程序沒有重建，平常開同一個網址即可。** Quick Tunnel 一旦重新啟動，網址可能改變，需重新取得；它是先驗證用途，長期分享請完成下一節的 Named Tunnel。[Quick Tunnel 說明](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)。

## 固定網址：一次登入 Cloudflare 設定

這部分需要使用者自己的帳號與網域，專案沒有購買網域、建立付費服務或代為修改 DNS。

1. 登入 [Cloudflare Dashboard](https://dash.cloudflare.com/)，加入自己擁有的網域，依 Cloudflare 指示完成 DNS／nameserver 設定，確認網站 zone 已啟用。
2. 到 **Networking → Tunnels → Create Tunnel**，輸入名稱，例如 `commerce-demo`。
3. 在 Setup Environment 選 Docker，從畫面上的 connector 指令取得 **tunnel token**。不要把 token 貼到公開聊天、GitHub 或 README，也不必另外執行一份重複的 `docker run`。
4. 參考 `web/tunnel/.env.example`，在本機建立被 Git 排除的 `web/tunnel/.env`，只填：

   ```dotenv
   TUNNEL_TOKEN=填入自己的connector-token
   ```

5. 有真實 token 後才啟動 Named Tunnel：

   ```powershell
   docker compose --env-file web/tunnel/.env -f web/compose.yaml --profile named up -d web tunnel
   ```

6. 回到 Cloudflare，確認通道為 Healthy。到該通道的 **Routes → Add route → Published application**。
7. Hostname 填例如 `orders`，選剛才的網域；Service URL 填 **`http://web:8501`**。這個名稱是同一 Compose 網路中的網站服務，不能改填 `localhost:8501`；對 connector 容器而言，localhost 是 connector 自己。
8. 儲存後開啟實際的 `https://orders.你的網域`，測試新增範例、查單、問答與日報。
9. 固定網址確認可用後，才停止先前的臨時通道：

   ```powershell
   docker compose -f web/compose.yaml --profile quick stop quick-tunnel
   ```

上述是官方目前的 dashboard 流程；只設定這個網站路由，不另外公開 `5678`、`6333`、`11434` 或 n8n 管理頁。未填 token 時不要啟動 `named` profile。[官方建立及發布步驟](https://developers.cloudflare.com/tunnel/get-started/)。

## 容器分工與後端設定

- `commerce-demo-web` Compose 專案：網站，以及選擇的 Quick／Named Tunnel。
- `shipping-handoff` Compose 專案：Qdrant、Ollama 等本機 RAG 服務。
- `n8n-automation` Compose 專案：獨立的 n8n 容器和資料 volume。

停止網站專案不會停止 n8n。公開連線只轉送網站；網站在後端讀取私有設定，再連本機服務。

| 網站容器要連的服務 | Docker Desktop 後端網址 |
|---|---|
| Qdrant | `http://host.docker.internal:6333` |
| Ollama | `http://host.docker.internal:11434` |
| n8n 日報 Webhook | `http://host.docker.internal:5678/webhook/shipping-demo-report` |

這些只寫在 `web/.env` 等後端設定，不讓瀏覽器直接呼叫。容器內的 `127.0.0.1` 是容器自己，Cloudflare hostname 則是公開網站入口；兩者都不能拿來代替上述桌機服務位址。遠端服務仍使用 HTTPS，Docker Desktop 專用 hostname 的 HTTP 僅用於本機容器連線。

`web/.env` 和 `web/tunnel/.env` 皆不提交 Git、不放進 Docker build context。Dockerfile 只複製自製程式、SOP、設定與範例，以非 root 帳號執行。健康端點為 `/_stcore/health`。網站程式更新時需重建映像；推送 GitHub 不會自動更新桌機容器。[Streamlit Docker 部署說明](https://docs.streamlit.io/deploy/tutorials/docker)。

```powershell
# 程式更新：先取得main，再只重建網站；既有通道可保持運行
git pull origin main
docker compose -f web/compose.yaml up -d --build web
# 查看網站與通道
docker compose -f web/compose.yaml ps
# 暫停或恢復網站，不停止獨立n8n
docker compose -f web/compose.yaml stop web
docker compose -f web/compose.yaml up -d web
```

SOP 內容更新後，還需以相同 Embedding 模型重建向量索引：

```powershell
python rag.py index
# 或網站容器已帶正確後端設定時：
docker compose -f web/compose.yaml exec web python rag.py index
```

本次容器設定需要 Compose 2.24 以上，使用可省略的 `web/.env`。沒有檔案也可以跑模擬操作；配置後端服務後才啟用真實 RAG／n8n。[Compose 可省略設定檔](https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/)。

## 模擬資料生命週期

每個瀏覽器工作階段建立獨立 SQLite 暫存資料庫。新工作階段、重建網站或主機重啟後，不保證保留先前安排與紀錄；按「新增範例資料」重新載入即可。它是面試展示的資料生命週期，不是正式多人作業資料庫。

n8n 無人值守排程不能靠訪客 session 資料庫取得完整當日狀態。日後需要 09:00 排程時，另接持續運作的模擬來源 API／共享資料庫；沒有當天資料時標示未更新。

## 替代方案：Community Cloud

若以後不想讓桌機承擔網站前端，可登入 [Streamlit Community Cloud](https://share.streamlit.io/)，選 repository `StoreBale/shipping-handoff-workbench`、branch `main`、entrypoint `main.py`，在 Advanced settings 選 Python 3.13。依賴由 `requirements.txt` 安裝。推送相同 main 分支後，Cloud 會更新網站。[官方部署流程](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)。

Cloud 不能用 localhost 直接連你的桌機 Docker；若採此架構，RAG／n8n 需另有受保護且可存取的服務端點與後端 Secrets。當前 Cloudflare 路由只發布網站，不是公開原始 Ollama、Qdrant 或 n8n API 的設定。沒有外部服務設定時，可先使用模擬訂單與本機文件查詢。

官方目前說明，連續 12 小時沒有流量的 Community Cloud App 會休眠，訪客可能需要喚醒；它不是全天候不中斷的承諾。[更新與休眠規則](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)。

## 驗證界線

目前可直接實測 Docker 建置、網站健康、Cloudflare 臨時 HTTPS／WebSocket、範例載入與後端連線。固定網域仍需使用者完成帳號、DNS 與 token；實體桌機重新開機和正式外網 DNS／憑證，需在設定後驗收。不以臨時通道成功宣稱固定網域已完成。

官方文件查核日期：2026-12-09。免費平台政策與 dashboard 名稱可能變動，部署時以官方頁面為準。
