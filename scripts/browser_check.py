"""以真實 Chrome 驗收模擬工作台；預設使用 Docker 網站的 18501。"""
import argparse
import csv
import io
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import now


def check(base_url="http://127.0.0.1:18501"):
    expect.set_options(timeout=30000)
    output = Path("artifacts/rebuild-final")
    output.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(channel="chrome", headless=True)
        for width, height in [(1366, 768), (1440, 900)]:
            page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-TW", accept_downloads=True)
            page.set_default_timeout(30000)
            page.goto(base_url)
            expect(page.get_by_role("heading", name="訂單作業", exact=True)).to_be_visible()
            checks = []

            def go(label):
                page.get_by_test_id("stSidebar").get_by_role("button", name=label, exact=True).click()
                page.wait_for_timeout(800)
                heading = page.get_by_role("heading", name=label, exact=True)
                expect(heading).to_be_visible()
                if label == "操作問答":
                    # 長對話會自動定位最新訊息；先回工具列再驗收新操作。
                    heading.scroll_into_view_if_needed()
                expect(heading).to_be_in_viewport()
                page.wait_for_timeout(700)

            def select(label, value):
                field = page.get_by_role("combobox", name=label, exact=True)
                field.click()
                if field.get_attribute("aria-expanded") != "true":
                    field.press("ArrowDown")
                page.get_by_role("option", name=value, exact=True).click()
                page.wait_for_timeout(700)

            def metrics(values):
                log = page.locator("pre").first
                for text in [f"訂單數 {values[0]}", f"包裹數 {values[1]}", f"今日同步 {values[2]} 次", f"今日安排 {values[3]} 包"]:
                    expect(log).to_contain_text(text)

            def shot(label):
                if label in {"orders", "scroll-selection", "arranged-document"}:
                    expect(page.get_by_test_id("stDataFrame").first.locator("canvas").first).to_be_visible()
                    page.wait_for_timeout(500)
                page.wait_for_timeout(300)
                errors=page.get_by_test_id("stException").all_text_contents()
                assert not errors, errors
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(output / f"{label}-{width}.png"))

            def send(question):
                count = page.get_by_test_id("stChatMessage").count()
                field = page.get_by_test_id("stChatInput").get_by_role("textbox")
                field.fill(question)
                field.press("Enter")
                expect(page.get_by_test_id("stChatMessage")).to_have_count(count + 2)
                reply = page.get_by_test_id("stChatMessage").last
                expect(reply).to_be_visible()
                return reply

            def download(label, filename):
                if label.startswith("下載日報"):
                    details = page.get_by_test_id("stExpander").filter(has=page.get_by_text("下載日報", exact=True)).locator("details")
                    if details.get_attribute("open") is None:
                        details.locator("summary").click()
                with page.expect_download() as pending:
                    page.get_by_role("button", name=label, exact=True).click()
                target = output / f"{width}-{filename}"
                pending.value.save_as(target)
                return target.read_text(encoding="utf-8-sig")

            go("系統設定")
            select("操作問答模式", "本機文件查詢")
            select("日報產生方式", "本機預覽")
            shot("settings")
            go("作業日報")
            page.get_by_role("button", name="產生作業日報", exact=True).click()
            metrics([0, 0, 0, 0])
            expect(page.get_by_text("目前沒有訂單", exact=False)).to_be_visible()
            assert len(list(csv.DictReader(io.StringIO(download("下載日報 CSV", "report-zero.csv"))))) == 0
            shot("report-zero")
            checks.append("零筆日報與 CSV")

            go("訂單作業")
            expect(page.get_by_role("button", name="同步訂單", exact=True)).to_have_count(0)
            page.get_by_role("button", name="載入訂單", exact=True).click()
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            select("工作來源", "Momo")
            page.get_by_role("button", name="更多", exact=True).click()
            exported = list(csv.DictReader(io.StringIO(download("匯出目前來源 CSV", "momo.csv"))))
            assert len(exported) == 40 and all(r["platform"] == r["shop"] == "Momo" for r in exported)
            select("工作來源", "蝦皮一店")
            page.keyboard.press("Escape")
            checks.append("工作來源單層切換蝦皮一店／蝦皮二店／Momo；Momo匯出僅含該平台訂單")
            expect(page.get_by_role("button", name="安排出貨", exact=True)).to_be_in_viewport(ratio=1)
            shot("orders")
            page.get_by_role("button", name="更多", exact=True).click()
            page.get_by_role("button", name="載入訂單", exact=True).click()
            page.keyboard.press("Escape")
            expect(page.get_by_text("資料已就緒：新增 0", exact=False)).to_be_visible()
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            checks.append("一鍵新增 120 訂單 121 包裹；重複匯入不新增；核對按鈕完整進入初始視野")
            page.get_by_role("button", name="更多", exact=True).click()
            page.get_by_role("button", name="匯入訂單", exact=True).click()
            page.locator('input[type="file"]').set_input_files("samples/operator-demo.csv")
            expect(page.get_by_text("匯入預覽，尚未寫入：", exact=False)).to_be_visible()
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            page.get_by_role("button", name="確認匯入", exact=True).click()
            expect(page.get_by_text("匯入完成：", exact=False)).to_be_visible()
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            page.keyboard.press("Escape")
            checks.append("CSV先顯示白名單預覽與計數，確認後才匯入；重複資料不新增包裹")
            go("操作問答")
            expect(send("DEMO-001 現在是什麼狀態？")).to_contain_text("READY_TO_SHIP")
            message_count = page.get_by_test_id("stChatMessage").count()
            page.get_by_role("button", name="操作手冊", exact=True).click()
            manual = page.get_by_role("dialog")
            expect(manual.get_by_role("heading", name="操作手冊", exact=True)).to_be_visible()
            expect(manual).to_contain_text("目前生效的操作原文，未使用AI")
            select("主題分類", "報表與LOG")
            field = manual.get_by_role("combobox", name="想看哪個操作", exact=True)
            field.click()
            if field.get_attribute("aria-expanded") != "true":
                field.press("ArrowDown")
            topics = page.get_by_role("option").all_text_contents()
            assert any("LOG欄位" in topic for topic in topics)
            assert not any("補抓文件與已取消" in topic for topic in topics)
            page.keyboard.press("Escape")
            select("主題分類", "全部主題")
            field = manual.get_by_role("combobox", name="想看哪個操作", exact=True)
            field.click()
            if field.get_attribute("aria-expanded") != "true":
                field.press("ArrowDown")
            # 文件較多時選單採虛擬捲動，搜尋名稱再檢查，不能只讀首屏選項。
            field.fill("捲動清單與保留勾選")
            expect(page.get_by_role("option", name="捲動清單與保留勾選 · v1.3", exact=True)).to_be_visible()
            expect(page.get_by_role("option", name="捲動清單與保留勾選 · v1.0", exact=True)).to_have_count(0)
            page.get_by_role("option", name="捲動清單與保留勾選 · v1.3", exact=True).click()
            expect(manual).to_contain_text("清單採向下捲動查看")
            expect(manual).to_contain_text("篩選看不到的包裹也可能仍在已選清單")
            expect(manual).to_contain_text("同步或來源取消後，不再符合待安排條件的勾選會移除")
            assert manual.evaluate("el => el.scrollWidth <= el.clientWidth")
            shot("manual-pagination")
            page.keyboard.press("Escape")
            expect(manual).to_have_count(0)
            expect(page.get_by_role("heading", name="操作問答", exact=True)).to_be_visible()
            expect(page.get_by_test_id("stChatMessage")).to_have_count(message_count)
            checks.append("操作手冊不呼叫AI；僅現行捲動清單v1.3，完整條件可讀無水平溢出，關閉返回保留對話")
            comparison = send("蝦皮一店和蝦皮二店怎麼切換？")
            expect(comparison).to_contain_text("本機文件")
            expect(comparison).not_to_contain_text("請先指定")
            checks.append("多來源操作比較問題直接查SOP，不誤要求先挑單一店鋪")
            go("訂單作業")
            expect(page.get_by_role("button", name="下一頁", exact=True)).to_have_count(0)
            canvas = page.get_by_test_id("stDataFrame").first.locator("canvas").first
            expect(canvas).to_be_visible()
            canvas.scroll_into_view_if_needed()
            box = canvas.bounding_box()
            page.mouse.click(box["x"] + 51, box["y"] + 53)
            expect(page.get_by_text("已選 1 包", exact=False)).to_be_visible()
            scroller = page.get_by_test_id("stDataFrame").first.locator(".dvn-scroller")
            scroller.evaluate("el => el.scrollTop = el.scrollHeight")
            page.wait_for_timeout(700)
            box = canvas.bounding_box()
            page.mouse.click(box["x"] + 51, box["y"] + box["height"] - 18)
            expect(page.get_by_text("已選 2 包", exact=False)).to_be_visible()
            scroller.evaluate("el => el.scrollTop = 0")
            page.wait_for_timeout(500)
            expect(page.get_by_text("已選 2 包", exact=False)).to_be_visible()
            shot("scroll-selection")
            page.get_by_role("button", name="安排出貨", exact=True).click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("heading", name="核對出貨", exact=True)).to_be_visible()
            expect(dialog).to_contain_text("DEMO-001 / P1")
            expect(dialog).to_contain_text("DEMO-035 / P1")
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            shot("confirm-modal")
            dialog.get_by_role("button", name="確認安排", exact=True).click()
            expect(dialog).to_have_count(0)
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            html = download("下載寄件單", "label.html")
            assert all(word in html for word in ["DEMO", "SAMPLE", "非官方", "DEMO-001", "P1"])
            expect(page.get_by_text("共 120 張訂單 · 121 個包裹", exact=True)).to_be_visible()
            shot("arranged-document")
            checks.append("實際捲動到清單底部勾選 DEMO-035/P1，與 DEMO-001/P1 一起返回保留、原生核對、安排及純讀 DEMO 文件下載")

            page.get_by_role("button", name="同步訂單", exact=True).click()
            expect(page.get_by_text("共 121 張訂單 · 122 個包裹", exact=True)).to_be_visible()
            checks.append("補抓新增與舊單更新")
            page.get_by_role("button", name="更多", exact=True).click()
            page.get_by_role("button", name="出貨檢查", exact=True).click()
            expect(page.get_by_text("檢查完成，報表已存至作業中心。", exact=True)).to_be_visible()
            page.get_by_role("button", name="補抓寄件單", exact=True).click()
            expect(page.get_by_text("寄件單已核對，可到作業中心查看報表。", exact=True)).to_be_visible()
            page.keyboard.press("Escape")
            go("作業中心")
            operation_rows = list(csv.DictReader(io.StringIO(download("下載本次作業報表", "operation.csv"))))
            assert operation_rows and all(r["來源"] == "蝦皮一店" for r in operation_rows)
            shot("jobs-top")
            page.get_by_text("查看 LOG", exact=True).click()
            operation_log = json.loads(download("下載作業 LOG", "operation.json"))
            assert operation_log["kind"] == "補抓示範寄件單"
            assert operation_log["summary"]["report_rows"]
            shot("jobs")
            checks.append("出貨檢查／補抓不重送；作業中心可下載當次逐包CSV與JSON LOG")
            go("操作問答")
            expect(send("DEMO-001 現在是什麼狀態？")).to_contain_text("PROCESSED")
            expect(send("DEMO-999 現在是什麼狀態？")).to_contain_text("找不到")
            page.get_by_role("button", name="新對話", exact=True).click()
            expect(page.get_by_test_id("stChatMessage")).to_have_count(0)
            shot("chat-empty")
            reply = send("下載寄件單會再次安排出貨嗎？")
            expect(reply).to_contain_text("本機文件")
            expect(reply.get_by_text("查看相關文件原文", exact=True)).to_be_visible()
            summary = reply.locator("summary").filter(has=page.get_by_text("查看相關文件原文", exact=True))
            shot("chat-collapsed")
            summary.click()
            expect(summary.locator("..")).to_contain_text("下載寄件單不會再次安排出貨")
            shot("chat-offline")
            page.get_by_role("button", name="新對話", exact=True).click()
            expect(page.get_by_test_id("stChatMessage")).to_have_count(0)
            reply = send("DEMO-001 火星量子電腦退款政策？")
            expect(reply).to_contain_text("找不到足")
            expect(reply).to_contain_text("請補充")
            expect(reply.get_by_text("查看引用原文", exact=True)).to_have_count(0)
            checks.append("SQL 即時狀態、未知訂單、本機原文、無資料拒答")

            go("作業日報")
            page.get_by_role("button", name="產生作業日報", exact=True).click()
            metrics([121, 122, 1, 2])
            shot("report-log")
            rows = list(csv.DictReader(io.StringIO(download("下載日報 CSV", "report.csv"))))
            log_text = download("下載日報 LOG", "report.log")
            assert all(word in log_text for word in ["訂單數 121", "包裹數 122", "今日同步 1 次", "今日安排 2 包"])
            assert len(rows) == 3
            assert sum(int(r["訂單數"]) for r in rows) == 121
            assert sum(int(r["包裹數"]) for r in rows) == 122
            shot("report")
            checks.append("日報以LOG區分訂單/包裹與今日作業；按需下載CSV與LOG件數一致")
            go("系統設定")
            expect(page.get_by_role("combobox", name="操作問答模式", exact=True)).to_have_value("本機文件查詢")
            expect(page.get_by_role("combobox", name="日報產生方式", exact=True)).to_have_value("本機預覽")
            checks.append("服務模式跨頁保留；無頁面錯誤與水平溢出")
            results.append({"viewport": f"{width}x{height}", "passed": checks})
            page.close()
        browser.close()
    report = {"tested_at": now().isoformat(), "base_url": base_url, "mode": "offline", "real_rag_verified": False,
              "real_n8n_verified": False, "results": results}
    Path("eval").mkdir(exist_ok=True)
    Path("eval/results-browser.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:18501")
    check(parser.parse_args().base_url)
