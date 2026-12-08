"""真實服務聊天驗收：記錄實際決策，不把參考原文當作模型回答。"""
import json
import time
from pathlib import Path
from app.config import load_local_config, load_settings
from app.database import connect
from app.demo import demo_rows
from app.order_import import import_rows
from app.chat import ask_employee
from app.common import now

def main():
    load_local_config()
    db=connect(':memory:')
    import_rows(db,demo_rows(),True)
    results=[]
    for question in ['DEMO-001 包裹已備好但物流沒來收，怎麼處理？', '交班要留下哪些紀錄？']:
     started=time.monotonic()
     answer,state=ask_employee(db,question,load_settings(),online=True)
     result=answer.get('result',{})
     record={'question':question,'kind':answer['kind'],'seconds':round(time.monotonic()-started,2),'text':answer['text'],
      'decision':result.get('decision'),'backend':result.get('retrieval_backend'),'model_status':result.get('model_status'),
      'status':result.get('status'),'selected_evidence':result.get('selected_evidence'),
      'sources':[{k:h.get(k) for k in ['id','document_id','version','section','score','cosine_distance']} for h in result.get('hits',[])]}
     results.append(record)
     print(question,record['kind'],record['backend'],record['model_status'],record['seconds'],flush=True)
    Path('eval/results-chat-live.json').write_text(json.dumps({'generated_at':now().isoformat(),'cases':results},ensure_ascii=False,indent=2),encoding='utf-8')
    db.close()


if __name__ == "__main__":
    main()
