"""自製上午／下午訂單情境，深夜與清晨也可操作。"""
from datetime import timedelta
from app.common import FIELDS, now
from app.order_import import csv_bytes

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
        row.update(platform=["模擬平台甲", "模擬平台乙", "模擬平台丙"][i % 3], shop=["晴日館", "山嶼館", "木禾館"][i % 3],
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


def write_samples():
    from pathlib import Path
    Path("samples").mkdir(exist_ok=True)
    for batch in ["morning", "afternoon"]:
        Path(f"samples/{batch}.csv").write_bytes(csv_bytes(demo_rows(batch)))
