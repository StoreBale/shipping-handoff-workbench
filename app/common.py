"""共用訂單欄位、專案路徑與台北時間；不做業務判斷。"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Taipei")
ROOT = Path(__file__).resolve().parents[1]
KEY = ["platform", "shop", "order_id", "package_id"]
TIMES = ["deadline", "source_updated_at", "prepared_at", "label_printed_at",
         "arranged_at", "collected_at", "dropped_at", "pickup_date"]
FIELDS = KEY + ["logistics", "source_status"] + TIMES
REQUIRED = KEY + ["logistics", "source_status", "source_updated_at"]

def now():
    return datetime.now(TZ)


def dt(value):
    if not value:
        return None
    result = datetime.fromisoformat(value)
    return result.replace(tzinfo=TZ) if result.tzinfo is None else result.astimezone(TZ)
