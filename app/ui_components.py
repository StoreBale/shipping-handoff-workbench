"""共用台北時間顯示。"""
from app.common import dt


def time_label(value):
    if not value:
        return '待確認'
    try:
        return dt(value).strftime('%m/%d %H:%M')
    except (ValueError, TypeError):
        return str(value)
