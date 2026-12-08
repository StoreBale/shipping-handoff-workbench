"""Chrome 全站驗收；先啟動 Streamlit。--live 另驗真實 RAG 與 n8n。"""
import argparse
import json
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.common import now


def check(live=False):
    output = Path('artifacts/browser')
    output.mkdir(parents=True, exist_ok=True)
    reports = []
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(channel='chrome', headless=True)
        for width, height in [(1366,768),(1440,900)]:
            page = browser.new_page(viewport={'width':width,'height':height}, locale='zh-TW')
            page.set_default_timeout(30000)
            page.goto('http://127.0.0.1:8501')
            expect(page.get_by_role('heading',name='今日待辦',exact=True)).to_be_visible()
            sidebar = page.get_by_test_id('stSidebar')

            def go(label):
                sidebar.get_by_role('button',name=label,exact=True).click()
                expect(page.get_by_role('heading',name=label,exact=True)).to_be_visible()
                expect(page.get_by_role('heading',name=label,exact=True)).to_be_in_viewport()
                page.wait_for_timeout(500)

            def shot(label):
                page.wait_for_timeout(500)
                page.screenshot(path=str(output / f'{label}-{width}.png'))
                assert page.get_by_test_id('stException').count() == 0
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')

            def expand(label):
                summary=page.locator('summary').filter(has=page.get_by_text(label,exact=True))
                panel=summary.locator('..')
                opened=panel.evaluate("el => el.open")
                if not opened:
                    summary.click()
                return panel

            def send(text):
                entry=page.get_by_test_id('stChatInput').get_by_role('textbox')
                count=page.get_by_test_id('stChatMessage').count()
                entry.fill(text)
                entry.press('Enter')
                expect(page.get_by_test_id('stChatMessage')).to_have_count(count+2,timeout=150000)
                expect(page.get_by_test_id('stChatMessage').last).to_be_visible(timeout=150000)

            # 由設定選擇服務方式，離開頁面後也必須保留。
            go('系統設定')
            page.get_by_role('tab',name='服務與查核',exact=True).click()
            for label, value in [('作業問答模式','本機文件查詢'),('交班清單產生方式','本機預覽')]:
                page.get_by_role('combobox',name=label,exact=True).click()
                page.get_by_role('option',name=value,exact=True).click()
            go('交班清單')
            page.get_by_role('button',name='產生異常交班清單',exact=True).click()
            expect(page.get_by_text('已整理 0 個包裹',exact=True)).to_be_visible()
            expect(page.get_by_text('今天的來源資料尚未更新',exact=False)).to_be_visible()
            shot('handoff-zero')

            go('資料匯入')
            page.get_by_role('button',name='載入本次模擬快照',exact=True).click()
            expect(page.get_by_test_id('stMetricValue').first).to_have_text('13')
            shot('import-preview')
            page.get_by_role('button',name='確認匯入',exact=True).click()
            expect(page.get_by_text('匯入完成：',exact=False)).to_be_visible()
            expect(page.get_by_test_id('stMetricValue').nth(2)).to_have_text('13')
            go('今日待辦')
            expect(page.get_by_test_id('stMetricValue').first).to_have_text('10')
            shot('today')
            expand('查單與交班')
            query=page.get_by_role('textbox',name='訂單編號',exact=True)
            query.fill('DEMO-001');query.press('Enter')
            expect(page.get_by_role('heading',name='DEMO-001 · P1',exact=True)).to_be_visible()
            page.wait_for_timeout(500)
            form=page.get_by_test_id('stForm').first
            form.scroll_into_view_if_needed()
            form.get_by_text('處理中',exact=True).click()
            form.get_by_role('textbox',name='備註與下一步',exact=True).fill('已聯絡窗口，15:30 再確認。')
            form.get_by_role('button',name='儲存交班紀錄',exact=True).click()
            expect(page.get_by_text('交班紀錄已儲存：',exact=False)).to_be_visible()
            page.get_by_text('交班紀錄已儲存：',exact=False).scroll_into_view_if_needed()
            shot('detail-saved')
            form=page.get_by_test_id('stForm').first
            form.scroll_into_view_if_needed()
            shot('detail-form')

            go('作業問答')
            shot('chat-start')
            page.get_by_role('button',name='DEMO-002 交寄了嗎？',exact=True).click()
            expect(page.get_by_role('button',name='P2',exact=True)).to_be_visible()
            shot('chat-clarification')
            page.get_by_role('button',name='P2',exact=True).click()
            expect(page.get_by_text('P2 已有實際交接紀錄：',exact=False)).to_be_visible()
            shot('chat-facts')
            send('ABC-999 交寄了嗎？')
            expect(page.get_by_test_id('stChatMessage').last).to_contain_text('找不到這張訂單')
            send('DEMO-001 物流沒來收怎麼處理？')
            expect(page.get_by_test_id('stChatMessage').last).to_contain_text('本機文件查詢')
            shot('chat-offline')
            send('DEMO-001 火星量子電腦退款政策？')
            expect(page.get_by_test_id('stChatMessage').last).to_contain_text('找不到足夠且適用')
            shot('chat-refusal')
            send('DEMO-012 怎麼交寄？')
            expect(page.get_by_test_id('stChatMessage').last).to_contain_text('人工確認')
            shot('chat-conflict')
            go('今日待辦')
            go('作業問答')
            before=page.get_by_test_id('stChatMessage').count()
            page.get_by_role('button',name='新對話',exact=True).click()
            expect(page.get_by_test_id('stChatMessage')).to_have_count(0)
            assert before > 0

            go('資料匯入')
            page.get_by_text('下午補抓模擬資料',exact=True).click()
            page.get_by_role('button',name='載入本次模擬快照',exact=True).click()
            expect(page.get_by_test_id('stMetricValue').nth(0)).to_have_text('1')
            expect(page.get_by_test_id('stMetricValue').nth(1)).to_have_text('1')
            expect(page.get_by_test_id('stMetricValue').nth(2)).to_have_text('3')
            page.get_by_role('button',name='確認匯入',exact=True).click()
            expect(page.get_by_text('匯入完成：',exact=False)).to_be_visible()
            go('今日待辦')
            expand('查單與交班')
            query=page.get_by_role('textbox',name='訂單編號',exact=True)
            query.fill('DEMO-001');query.press('Enter')
            expect(page.get_by_role('heading',name='DEMO-001 · P1',exact=True)).to_be_visible()
            expand('查看歷次紀錄（1）')
            expect(page.get_by_text('已聯絡窗口，15:30 再確認。',exact=True)).to_be_visible()

            go('系統設定')
            shot('settings')
            if live and width==1366:
                page.get_by_role('tab',name='服務與查核',exact=True).click()
                for label,value in [('作業問答模式','自動連線'),('交班清單產生方式','工作流服務')]:
                    page.get_by_role('combobox',name=label,exact=True).click()
                    page.get_by_role('option',name=value,exact=True).click()
                go('作業問答')
                send('DEMO-001 包裹已備好但物流沒來收，怎麼處理？')
                message=page.get_by_test_id('stChatMessage').last
                expect(message).to_contain_text('依據：',timeout=150000)
                expect(message.get_by_text('查看引用原文',exact=True)).to_be_visible(timeout=150000)
                page.get_by_test_id('stChatMessage').nth(-2).scroll_into_view_if_needed()
                shot('chat-live-answer')
                expand('本次查詢條件')
                expect(page.get_by_text('查詢方式：向量檢索',exact=True)).to_be_visible()
                message.locator('summary').last.scroll_into_view_if_needed()
                shot('chat-live-bottom')
                # 來源區可以捲到輸入列上方；未靠裁切隱藏長答案。
                source=message.get_by_text('依據：',exact=False)
                source.scroll_into_view_if_needed()
                source_box=source.bounding_box();input_box=page.get_by_test_id('stChatInput').bounding_box()
                assert source_box['y']+source_box['height'] <= input_box['y']
                shot('chat-live-sources')
            go('交班清單')
            page.get_by_role('button',name='產生異常交班清單',exact=True).click()
            expect(page.get_by_text('已整理',exact=False)).to_be_visible()
            with page.expect_download() as download:
                page.get_by_role('button',name='匯出交班 CSV',exact=True).click()
            destination=output/f'handoff-{width}.csv'
            download.value.save_as(str(destination))
            assert 'DEMO-' in destination.read_text(encoding='utf-8-sig')
            expand('晴日館 ／ 待確認物流收件　1 件')
            expect(page.get_by_text('新竹物流 · 處理中',exact=False)).to_be_visible()
            shot('handoff')
            go('今日待辦')
            panel=expand('查看包裹原因與交班')
            panel.get_by_test_id('stForm').scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            panel.get_by_test_id('stForm').get_by_text('已結案',exact=True).click()
            panel.get_by_role('button',name='儲存交班紀錄',exact=True).click()
            saved=page.get_by_text('交班紀錄已儲存：',exact=False)
            expect(saved).to_contain_text('已結案')
            expect(page.get_by_test_id('stMetricValue').first).to_have_text('9')
            saved.scroll_into_view_if_needed()
            shot('closed-saved')
            reports.append({'viewport':f'{width}x{height}', 'passed':True,
                'checks':['匯入預覽','重複匯入','交班儲存確認','結案離開待辦仍顯示成功','下午補抓1/1/3','交班歷史保留','多包裹補問','未知訂單','本機原文','無證據拒答','資料矛盾','新對話','CSV下載','頁面無例外','來源不被輸入列遮擋' if live and width==1366 else '全站操作'],
                'real_rag':bool(live and width==1366), 'handoff_backend':'n8n' if live and width==1366 else 'local'})
            print(f'{width}x{height}: all pages, import, notes, refresh, chat, handoff CSV passed',flush=True)
            page.close()
        browser.close()
    Path('eval/results-browser.json').write_text(json.dumps({'generated_at':now().isoformat(),'runs':reports},ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    check(parser.parse_args().live)
