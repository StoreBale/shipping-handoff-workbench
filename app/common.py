"""共用訂單欄位、專案路徑與台北時間；不做業務判斷。"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Taipei")
MAX_QUESTION_CHARS = 500
ROOT = Path(__file__).resolve().parents[1]
KEY = ["platform", "shop", "order_id", "package_id"]
TIMES = ["deadline", "source_updated_at", "prepared_at", "label_printed_at",
         "arranged_at", "collected_at", "dropped_at", "pickup_date"]
FIELDS = KEY + ["logistics", "source_status"] + TIMES
REQUIRED = KEY + ["logistics", "source_status", "source_updated_at"]

def now():
    return datetime.now(TZ)


def readable_reason(text):
    labels = dict(zip(FIELDS, ["平台", "賣場", "訂單編號", "包裹識別碼", "物流", "來源狀態", "出貨截止時間", "來源更新時間", "備貨時間", "印單時間", "安排出貨時間", "物流收件時間", "門市交寄時間", "收件日期"]))
    for key in sorted(labels, key=len, reverse=True):
        text = text.replace(key, labels[key])
    return text


def dt(value):
    if not value:
        return None
    result = datetime.fromisoformat(value)
    return result.replace(tzinfo=TZ) if result.tzinfo is None else result.astimezone(TZ)
