"""管理畫面：以中文表單編輯既有物流與賣場規則。"""
import json
from copy import deepcopy
import streamlit as st
from app.validation import validate_settings
from app.health import check_services
from app.rag_rules import load_policy
from app.ui_components import time_label

MODES = {'公司收件': 'pickup', '門市交寄': 'store'}
FIELDS = {'shop':'賣場', 'logistics':'物流', 'mode':'交接方式', 'urgent_hours':'急單門檻（小時）',
          'pickup_start':'收件開始', 'pickup_end':'收件結束', 'deadline_time':'截止時刻'}


def build_settings(settings, urgent, carriers, overrides):
    """將表單轉回原本的 settings 格式，沿用同一份規則驗證。"""
    result = deepcopy(settings)
    result['urgent_hours'] = urgent
    result['logistics'] = {}
    for row in carriers:
        name = str(row.get('物流') or '').strip()
        if not name or name in result['logistics']:
            raise ValueError('物流名稱不可空白或重複')
        if row.get('交接方式') not in MODES:
            raise ValueError('請選擇公司收件或門市交寄')
        rule = deepcopy(settings['logistics'].get(name, {}))
        rule.update(mode=MODES[row['交接方式']])
        for key in ['pickup_start', 'pickup_end']:
            rule.pop(key, None)
            if row.get(FIELDS[key]):
                rule[key] = str(row[FIELDS[key]]).strip()
        result['logistics'][name] = rule
    result['overrides'] = []
    for row in overrides:
        rule = {}
        for key, label in FIELDS.items():
            value = row.get(label)
            if value is not None and value != '':
                rule[key] = MODES[value] if key == 'mode' else value.strip() if isinstance(value, str) else value
        result['overrides'].append(rule)
    validate_settings(result)
    return result


def rules_form(settings):
    st.caption('所有數值均為示範作業設定。僅套用本次工作階段；下載後可交由維護人員保存。')
    if st.session_state.get('settings_saved'):
        st.success('本次設定已套用，待辦與聊天將使用新規則。')
    with st.form('shipping_settings'):
        st.markdown('#### 急單判斷')
        urgent = st.columns([1, 2])[0].number_input('距截止幾小時內列為急單', min_value=0.0, max_value=72.0, value=float(settings['urgent_hours']), step=0.5)
        st.markdown('#### 物流交接方式')
        st.caption('公司收件請填當次收件時段，例如 14:00；門市交寄不使用此時段。')
        carriers = st.data_editor([
            {'物流': name, '交接方式': next(label for label, mode in MODES.items() if mode == rule['mode']),
             '收件開始': rule.get('pickup_start', ''), '收件結束': rule.get('pickup_end', '')}
            for name, rule in settings['logistics'].items()
        ], num_rows='dynamic', hide_index=True, width='stretch', key='carrier_editor',
            column_config={'交接方式': st.column_config.SelectboxColumn(options=list(MODES), required=True)})
        with st.expander('賣場專用設定'):
            st.caption('同時指定賣場與物流，僅填需要覆寫的欄位。空白表示沿用通用設定。')
            original = [{label: (next(label for label, mode in MODES.items() if mode == rule[key]) if key == 'mode' and rule.get(key) else rule.get(key))
                         for key, label in FIELDS.items()} for rule in settings['overrides']]
            overrides = st.data_editor(original or {label: [] for label in FIELDS.values()}, num_rows='dynamic', hide_index=True,
                width='stretch', key='override_editor', column_config={
                    '交接方式': st.column_config.SelectboxColumn(options=list(MODES)),
                    '急單門檻（小時）': st.column_config.NumberColumn(min_value=0, max_value=72)})
        save = st.form_submit_button('套用本次展示設定', type='primary')
    if save:
        try:
            if isinstance(overrides, dict):
                overrides = [dict(zip(overrides, values)) for values in zip(*overrides.values())]
            candidate = build_settings(settings, urgent, carriers, overrides)
            st.session_state.settings = candidate
            st.session_state.settings_saved = True
            st.session_state.pop('handoff', None)
            st.rerun()
        except (ValueError, KeyError, TypeError) as exc:
            st.error('設定無法套用：' + str(exc))
    st.download_button('下載目前設定', json.dumps(settings, ensure_ascii=False, indent=2), 'settings.json')
    with st.expander('檢視設定原始檔'):
        st.json(settings)


def settings_page(settings):
    st.title("系統設定")
    st.caption("展示資料與作業都存於本機 SQLite；此版本沒有真實蝦皮 API 憑證或出貨連線。")
    a, b = st.columns(2)
    rag_modes = ["自動連線", "本機文件查詢"]
    st.session_state.rag_mode = a.selectbox("操作問答模式", rag_modes,
        index=rag_modes.index(st.session_state.get("rag_mode", "自動連線")), key="rag_mode_widget")
    report_modes = ["本機預覽", "n8n 工作流"]
    st.session_state.report_service = b.selectbox("日報產生方式", report_modes,
        index=report_modes.index(st.session_state.get("report_service", "本機預覽")), key="report_mode_widget")
    st.caption("連線模式使用後端設定；查詢不會安排出貨，日報不會寄送通知。")
    if st.button("檢查服務連線"):
        with st.spinner("檢查向量、模型與日報工作流…"):
            st.session_state.service_health = check_services()
    check = st.session_state.get("service_health")
    if check:
        st.caption("上次檢查 " + time_label(check["checked_at"]))
        for name, status in check["checks"].items():
            (st.success if status["ok"] else st.warning)(name + "：" + status["message"])
    with st.expander("問答證據與分數規則"):
        st.json(load_policy())
        st.write("向量相似度不是正確率。版本、適用條件、原文與完整流程都須通過核對；資料不足只提供原文或拒答。")
        st.caption("本機模型仍可能漏答混合問題的部分子題；引用存在不代表整題正確。請一次詢問一個流程，必要時直接查閱操作手冊。")
    with st.expander("本次聊天檢索紀錄"):
        for message in st.session_state.get("chat_messages", []):
            result = message.get("result")
            if result:
                st.caption(time_label(message["created_at"]) + " · " + result["decision"])
                st.json(result)
            elif message.get("error"):
                st.warning(message["error"])
    with st.expander("物流規則（延伸文件範例）"):
        rules_form(settings)
