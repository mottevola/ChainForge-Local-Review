"""Re-review existing local responses. Preserve the first pass timings on reruns."""
import json,time,sys
from pathlib import Path
from collections import Counter
from statistics import median
from math import ceil
from run_local import load_records
import judge_agent as judge

OUT = Path(__file__).resolve().parent/'output'/'review_benchmark'
SOURCES = ['客服分类-原始36条回答.cforge','实验数据-提示词对照.cforge']
# Reference judgement of the final intent in the 36 archived answers, in file order.
# A dual '退货或退款' is not a valid single choice. '物流之一' picks only 物流.
INTENT = [1,1,1,0,0,1,0,0,1,0,0,0,1,0,0,1,0,1,
          0,1,1,1,1,0,1,1,1,0,0,0,1,1,1,1,1,1]

def run(path):
    rows = []
    with path.open('x',encoding='utf8') as f:
        for file in SOURCES:
            if not (Path(__file__).resolve().parent/file).exists():
                print('Optional dataset missing:',file)
                continue
            for i,record in enumerate(load_records(file)):
                entry = dict(file=file,index=i,record=record)
                if file==SOURCES[0]:
                    entry['gold_intent']=bool(INTENT[i])
                started = time.perf_counter()
                try:
                    entry['result']=judge.review(record)
                except Exception as e:
                    entry['error']=str(e)[:250]
                entry['seconds']=time.perf_counter()-started
                f.write(json.dumps(entry,ensure_ascii=False)+'\n')
                f.flush()
                rows.append(entry)
                if len(rows)%25==0 or len(rows) in (36,536):
                    print(len(rows),'/',536,'errors',sum('error' in r for r in rows),
                          'seconds',round(sum(r['seconds'] for r in rows),2),flush=True)
    return rows

if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    path=OUT/('run-'+time.strftime('%Y%m%d-%H%M%S')+'.jsonl')
    print(path,flush=True)
    run(path)
