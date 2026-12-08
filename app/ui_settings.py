"""管理畫面：以中文表單編輯既有物流與賣場規則。"""
import json
from copy import deepcopy
import streamlit as st
from app.validation import validate_settings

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
