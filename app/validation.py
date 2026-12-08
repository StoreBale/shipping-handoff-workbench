from datetime import time


def validate_settings(settings):
    if not isinstance(settings["urgent_hours"], (int, float)) or not 0 <= settings["urgent_hours"] <= 72:
        raise ValueError("urgent_hours 必須是 0 到 72 小時")
    for rule in list(settings["logistics"].values()) + settings["overrides"]:
        if "mode" in rule and rule["mode"] not in ["pickup", "store"]:
            raise ValueError("mode 必須是 pickup 或 store")
        if "urgent_hours" in rule and (not isinstance(rule["urgent_hours"], (int, float)) or not 0 <= rule["urgent_hours"] <= 72):
            raise ValueError("覆寫急單門檻必須介於 0 到 72 小時")
        start, end = rule.get("pickup_start"), rule.get("pickup_end")
        if start and end and time.fromisoformat(start) >= time.fromisoformat(end):
            raise ValueError("收件開始時間必須早於結束時間（同日收件）")
        for value in [start, end]:
            if value:
                time.fromisoformat(value)
        if rule.get("deadline_time"):
            time.fromisoformat(rule["deadline_time"])
    for rule in settings["overrides"]:
        if not rule.get("shop") or not rule.get("logistics"):
            raise ValueError("overrides 必須指定 shop 和 logistics")
    if not isinstance(settings["demo_setting"], str):
        raise ValueError("請填寫設定說明")
