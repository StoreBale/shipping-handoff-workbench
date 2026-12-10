"""中文設定表單轉換的業務驗收。"""
from copy import deepcopy
import pytest
from app.config import load_settings
from app.ui_settings import build_settings


def carriers(settings):
    return [{'物流':name,'交接方式':'公司收件' if rule['mode']=='pickup' else '門市交寄',
             '收件開始':rule.get('pickup_start',''),'收件結束':rule.get('pickup_end','')}
            for name,rule in settings['logistics'].items()]


def test_form_preserves_base_and_applies_shop_override():
    settings=load_settings()
    settings['logistics']['新竹物流']['deadline_time']='17:00'
    original=deepcopy(settings)
    actual=build_settings(settings,3,carriers(settings),[{'賣場':'蝦皮一店','物流':'新竹物流','急單門檻（小時）':1.5,'收件結束':'16:30'}])
    assert settings==original
    assert actual['urgent_hours']==3
    assert actual['logistics']['新竹物流']['deadline_time']=='17:00'
    assert actual['overrides']==[{'shop':'蝦皮一店','logistics':'新竹物流','urgent_hours':1.5,'pickup_end':'16:30'}]


def test_form_rejects_duplicate_carrier_and_invalid_window():
    settings=load_settings()
    rows=carriers(settings)
    with pytest.raises(ValueError,match='重複'):
        build_settings(settings,2,rows+[rows[0]],[])
    rows[0]['收件開始']='18:00'
    with pytest.raises(ValueError,match='早於'):
        build_settings(settings,2,rows,[])


def test_form_keeps_zero_hour_override():
    settings=load_settings()
    actual=build_settings(settings,2,carriers(settings),[{'賣場':'蝦皮一店','物流':'7-11','急單門檻（小時）':0}])
    assert actual['overrides'][0]['urgent_hours']==0
