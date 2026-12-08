"""純 Python 出貨判斷；不呼叫 API、不寫入資料庫。"""
from app.common import REQUIRED, TIMES, dt, now

def policy(row, settings):
    rule = dict(settings["logistics"].get(row["logistics"], {}))
    rule["urgent_hours"] = settings["urgent_hours"]
    for override in settings["overrides"]:
        if override["shop"] == row["shop"] and override["logistics"] == row["logistics"]:
            rule.update(override)
    return rule


def judge(row, settings, at=None):
    """所有業務判斷集中在此；每個分支均回傳原因及下一步。"""
    at = at or now()
    rule = policy(row, settings)
    problems = ["必要欄位缺漏：" + k for k in REQUIRED if not row.get(k)]
    mode = rule.get("mode")
    if not mode:
        problems.append("物流未對照")
    evidence = bool(row.get("collected_at") or row.get("dropped_at"))
    cancelled = row["source_status"] == "已取消"
    if cancelled and evidence:
        problems.append("狀態矛盾：已取消但有交接證據")
    if row["source_status"] in ["已交寄", "物流已收件", "已完成"] and not evidence:
        problems.append("狀態矛盾：來源稱完成但缺少交寄／收件證據")
    if (mode == "pickup" and row.get("dropped_at")) or (mode == "store" and row.get("collected_at")):
        problems.append("交接證據與物流方式衝突")
    for name in TIMES[:-1]:
        if name != "deadline" and row.get(name) and dt(row[name]) > at:
            problems.append("時間矛盾：" + name + " 在未來")
    if row.get("prepared_at"):
        for name in ["collected_at", "dropped_at"]:
            if row.get(name) and dt(row[name]) < dt(row["prepared_at"]):
                problems.append("時間矛盾：交接早於備貨")
    deadline = dt(row.get("deadline"))
    if deadline and rule.get("deadline_time"):
        # 只覆寫既有來源截止日期的時分；缺日期時不猜測。
        deadline = dt(deadline.date().isoformat() + "T" + rule["deadline_time"])
    urgency = "期限待確認" if not deadline else ("已逾期" if deadline < at else ("即將逾期" if (deadline-at).total_seconds() <= rule["urgent_hours"]*3600 else "一般"))
    category, reason, next_step = "待備貨", "尚無備貨證據", "完成備貨並回填來源證據"
    if cancelled:
        category, reason, next_step = "已取消", "來源已取消，排除待出貨", "確認取消作業"
    elif evidence and not problems:
        category, reason, next_step = "已完成交接", "已有交寄或物流收件時間證據", "核對回執並交班"
    elif row.get("prepared_at") and mode == "store":
        category, reason, next_step = "待門市交寄", "已備貨，尚無門市交寄紀錄", "送至門市並取得交寄證據"
    elif row.get("prepared_at") and mode == "pickup":
        if not rule.get("pickup_start") or not rule.get("pickup_end") or not row.get("pickup_date"):
            category, reason, next_step = "時段待確認", "缺少收件日期或收件時段", "確認本次收件日期及時段"
        else:
            end = dt(row["pickup_date"] + "T" + rule["pickup_end"])
            if at > end:
                category, reason, next_step = "待確認物流收件", "收件時段已結束，尚無收件紀錄", "確認司機是否到場，依 SOP 聯絡物流並交班"
            else:
                category, reason, next_step = "等待收件", "尚未超過當次收件時段，無收件證據", "等待收件並追蹤回執"
    if problems:
        category, reason, next_step = "交接資料不足", "；".join(problems), "人工確認來源資料及物流對照"
    if category in ["已取消", "已完成交接"]:
        urgency = "—"
    return dict(row, category=category, reason=reason, next_step=next_step, urgency=urgency,
                effective_deadline=deadline.isoformat() if deadline else "",
                pickup_window=f"{row.get('pickup_date', '')} {rule.get('pickup_start', '')}–{rule.get('pickup_end', '')}",
                pending=category not in ["已取消", "已完成交接"], cancelled=cancelled)
