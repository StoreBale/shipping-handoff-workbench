"""僅供物流證據與來源時間回歸測試的自製資料；網站使用demo_operations。"""
from datetime import timedelta
from app.common import FIELDS, now


def sop_chunks():
    """測試專用物流章節；不依賴或寫回網站的操作知識庫。"""
    result = []
    workflows = [
        ("pickup", "1.0", "舊測試收件流程", "pickup", "*", "*", "2021-01-01T00:00:00+08:00", "next_day"),
        ("pickup", "2.0", "現行測試收件流程", "pickup", "*", "*", None, "same_day"),
        ("hsinchu", "1.0", "測試專用收件流程", "pickup", "蝦皮一店", "新竹物流", None, "same_day"),
        ("store", "1.0", "測試門市交寄流程", "store", "*", "*", None, None),
    ]
    for document_id, version, title, mode, shop, logistics, end, followup in workflows:
        texts = (["1. 包裹備好但物流沒來收，核對備貨時間與當次收件紀錄。",
                  "2. 物流沒來收時記錄問題，交由當班負責人確認後續處理。"] if mode == "pickup" else
                 ["1. 包裹備好後送到門市交寄，不等待物流到公司收件。",
                  "2. 門市交寄完成後保存交寄回執，核對包裹與交寄時間。"])
        for step, text in enumerate(texts):
            result.append(dict(id=f"test:{document_id}:{version}:{step}", document_id=document_id,
                               version=version, title=title, section="測試完整流程", text=text,
                               shop=shop, logistics=logistics, mode=mode, order_status="*", status="published",
                               effective_from="2020-01-01T00:00:00+08:00", effective_to=end,
                               source="tests/shipping_samples.py", position=step, step_order=step,
                               decision_rules={"pickup_no_show_followup": followup} if followup else {}))
    return result

def demo_rows(batch="morning", at=None):
    at = at or now()
    day = at.replace(hour=0, minute=0, second=0, microsecond=0)
    def stamp(hour):
        return (day + timedelta(hours=hour)).isoformat()
    # 深夜或清晨展示也不能產生「未來的備貨／收件證據」；下午批次仍晚於上午。
    morning_time = min(day + timedelta(hours=9), at - timedelta(seconds=2))
    afternoon_time = min(day + timedelta(hours=14), at - timedelta(seconds=1))
    prepared_time = min(day + timedelta(hours=8), morning_time - timedelta(minutes=1))
    afternoon_drop = min(day + timedelta(hours=13), afternoon_time - timedelta(milliseconds=1))
    carriers = ["新竹物流", "7-11", "全家", "萊爾富", "蝦皮店到店", "蝦皮店到家", "隔日到貨", "未對照物流", "7-11", "新竹物流", "全家", "7-11"]
    rows = []
    for i, carrier in enumerate(carriers):
        row = dict.fromkeys(FIELDS, "")
        row.update(platform=["模擬平台甲", "模擬平台乙", "模擬平台丙"][i % 3], shop=["蝦皮一店", "蝦皮二店", "Momo"][i % 3],
                   order_id=f"DEMO-{i+1:03}", package_id="P1", logistics=carrier,
                   source_status="已備貨", deadline=stamp(18), source_updated_at=morning_time.isoformat(),
                   prepared_at=prepared_time.isoformat(), pickup_date=day.date().isoformat())
        if i == 0:
            row["pickup_date"] = (day-timedelta(days=1)).date().isoformat()
        if i == 1:
            row["deadline"] = (at+timedelta(minutes=45)).isoformat()
        if i == 2:
            row["deadline"] = (at-timedelta(hours=1)).isoformat()
        if i == 8:
            row["source_status"], row["dropped_at"] = "已交寄", morning_time.isoformat()
        if i == 9:
            row["source_status"], row["prepared_at"] = "已取消", ""
        if i == 10:
            row["deadline"], row["source_status"], row["prepared_at"] = "", "待備貨", ""
        if i == 11:
            row["source_status"] = "已交寄"  # 缺證據的矛盾案例
        rows.append(row)
    second = dict(rows[1], package_id="P2", dropped_at=morning_time.isoformat(), source_status="已交寄")
    rows.append(second)
    if batch == "afternoon":
        updated = dict(rows[1], source_updated_at=afternoon_time.isoformat(), dropped_at=afternoon_drop.isoformat(), source_status="已交寄")
        fresh = dict(rows[3], order_id="DEMO-014", source_updated_at=afternoon_time.isoformat())
        older_time = min(day + timedelta(hours=8), morning_time - timedelta(seconds=1))
        return [updated, fresh, rows[3], dict(rows[3]), dict(updated, source_updated_at=older_time.isoformat(), source_status="待備貨")]
    return rows


