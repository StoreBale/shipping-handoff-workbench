"""真實 Chrome 操作驗收；pip install -r requirements-dev.txt，需已啟動網站。"""
import argparse
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def check(live=False):
    output = Path("artifacts/browser")
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, locale="zh-TW")
        page.set_default_timeout(30000)
        page.goto("http://127.0.0.1:8501")
        expect(page.get_by_role("heading", name="📦 出貨交接工作台")).to_be_visible()
        sidebar = page.get_by_test_id("stSidebar")
        sidebar.get_by_text("匯入訂單", exact=True).click()
        page.get_by_role("button", name="載入本次模擬快照", exact=True).click()
        page.get_by_role("button", name="確認寫入 SQLite", exact=True).click()
        expect(page.get_by_text("已寫入：", exact=False)).to_be_visible()
        sidebar.get_by_text("今日待處理", exact=True).click()
        expect(page.get_by_test_id("stMetricValue").first).not_to_have_text("0")
        page.screenshot(path=str(output / "today.png"), full_page=True)

        sidebar.get_by_text("SOP 查詢", exact=True).click()
        page.get_by_role("button", name="查詢適用 SOP", exact=True).click()
        expect(page.get_by_text("本次決策：僅供原文參考", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "sop-reference.png"), full_page=True)
        page.get_by_role("textbox", name="問題", exact=True).fill("火星量子電腦的退款政策")
        page.get_by_role("button", name="查詢適用 SOP", exact=True).click()
        expect(page.get_by_text("本次決策：無充分證據，拒答", exact=True)).to_be_visible()
        expect(page.get_by_text("找不到適用的 SOP", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "sop-refusal.png"), full_page=True)
        page.get_by_role("textbox", name="訂單編號（有編號時先查 SQLite）", exact=True).fill("DEMO-012")
        page.get_by_role("button", name="查詢適用 SOP", exact=True).click()
        expect(page.get_by_text("本次決策：資料或文件衝突，請人工確認", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "sop-conflict.png"), full_page=True)

        if live:
            page.get_by_role("textbox", name="訂單編號（有編號時先查 SQLite）", exact=True).fill("DEMO-001")
            page.get_by_role("textbox", name="問題", exact=True).fill("包裹已備好但物流沒來收，怎麼處理？")
            page.get_by_text("使用真實 Embedding + Qdrant + 模型（會呼叫外部服務）", exact=True).click()
            expect(page.get_by_role("checkbox", name="使用真實 Embedding + Qdrant + 模型（會呼叫外部服務）")).to_be_checked()
            page.get_by_role("button", name="查詢適用 SOP", exact=True).click()
            expect(page.get_by_text("Qdrant 與真實 Embedding 本次檢索成功", exact=False)).to_be_visible(timeout=120000)
            expect(page.get_by_text("本次決策：證據核對通過", exact=True)).to_be_visible()
            page.screenshot(path=str(output / "sop-live.png"), full_page=True)
            page.get_by_text("來源：", exact=False).first.scroll_into_view_if_needed()
            page.screenshot(path=str(output / "sop-live-answer.png"), full_page=True)

        sidebar.get_by_text("交班清單", exact=True).click()
        if live:
            page.get_by_text("n8n Webhook（真實連線）", exact=True).click()
        page.get_by_role("button", name="產生異常交班清單", exact=True).click()
        expect(page.get_by_text("產生時間", exact=False).last).to_be_visible()
        expect(page.get_by_role("button", name="匯出交班 CSV", exact=True)).to_be_visible()
        page.screenshot(path=str(output / "handoff.png"), full_page=True)
        assert page.get_by_test_id("stException").count() == 0
        browser.close()
    print("Chrome 操作通過：匯入、待辦、SOP 原文、無證據拒答、訂單衝突、交班匯出" + ("、真實服務" if live else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    check(parser.parse_args().live)
