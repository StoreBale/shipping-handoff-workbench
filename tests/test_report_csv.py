import csv
import io
from app.order_import import csv_bytes


def test_empty_report_csv_has_report_headers_and_no_fake_record():
    headers=['賣場','訂單數','包裹數','待安排','已安排','運送中','已完成','未付款','已取消','可下載文件']
    reader=csv.DictReader(io.StringIO(csv_bytes([],headers).decode('utf-8-sig')))
    assert reader.fieldnames==headers
    assert list(reader)==[]
