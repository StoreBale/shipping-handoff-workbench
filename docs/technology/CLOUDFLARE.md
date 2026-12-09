# Cloudflare Tunnel網站入口

架構：訪客HTTPS → Cloudflare Tunnel → 桌機web容器。GitHub存程式；GitHub Pages不能執行現有Python／Streamlit。RAG與n8n仍只在桌機後端連線，不公開管理端。

## 兩種通道

- Quick profile：免帳號臨時trycloudflare.com網址，通道重啟可能變更，不保證固定或持續可用。
- Named profile：使用者自己的Cloudflare帳號及網域，connector token寫web/tunnel/.env，路由指向http://web:8501。

兩者不能把connector的localhost當網站。對容器而言localhost是自己，web才是同Compose網路中的網站名稱。

## 調整與驗證

指令與一次帳號設定見[DEPLOYMENT.md](../DEPLOYMENT.md)。不要把token寫Git或前端；不要另加5678／6333／11434的公開路由。

新增或改固定路由後，從筆電或外網驗健康、頁面、WebSocket互動、新增範例及真實問答／日報。只HTTP 200不代表聊天互動成功。

目前已驗Quick Tunnel；Named固定網址尚待使用者帳號與網域設定。桌機休眠、斷網或Docker停止均會中斷網站；這是桌機主機架構的限制。
