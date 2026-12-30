from pathlib import Path
from statistics import median
from math import ceil
from collections import Counter
import json,csv
import judge_agent as judge

out=Path('output/review_benchmark')
def read(p):
    return [json.loads(line) for line in p.read_text(encoding='utf8').splitlines()]

def timing(rows):
    times=sorted(r['seconds'] for r in rows if 'result' in r and not r['result']['cached'])
    return {'n':len(rows),'inference':len(times),'hits':sum(bool(r.get('result',{}).get('cached')) for r in rows),
            'failed':sum('error' in r for r in rows),'elapsed':round(sum(r['seconds'] for r in rows),2),
            'median_inference':round(median(times),3) if times else None,
            'p95_inference':round(times[ceil(.95*len(times))-1],3) if times else None}

def category(r):
    return r.get('result',{}).get('review',{}).get('category','失败')

def verdict(r):
    return r.get('result',{}).get('review',{}).get('semantic_verdict')

def agreement(rows):
    gold=lambda r:r.get('gold',r.get('gold_intent'))
    return dict(n=len(rows),match=sum(verdict(r)==('correct' if gold(r) else 'incorrect') for r in rows),
                false_positive=sum(verdict(r)=='correct' and not gold(r) for r in rows),
                false_negative=sum(verdict(r)=='incorrect' and gold(r) for r in rows),
                pending=sum(verdict(r) in ('uncertain',None) for r in rows))

def write_report():
    first=read(sorted(out.glob('run-*.jsonl'))[-1])
    assert len(first)==536
    controls=read(out/'controlled.jsonl')
    assert len(controls)==120
    data=[]
    for row in first+controls:
        val=judge.review(row['record'])
        data.append({**row,'result':val,'first_category':category(row)})
    customer,archive,controlled=data[:36],data[36:536],data[536:]
    summary={'first_pass':timing(first),'archive_first':timing(first[36:]),'customer_first':timing(first[:36]),
             'warm_hits':sum(r['result']['cached'] for r in data),
             'warm_seconds':round(sum(r['result']['elapsed_s'] for r in data),2),
             'changed_by_checks':sum(category(r)!=r['first_category'] for r in data),
             'speed':{name:timing(json.loads((out/(name+'.json')).read_text(encoding='utf8'))) for name in ['before','after']},
             'customer':agreement(customer),'controlled':agreement(controlled),
             'slices':{mode:agreement([r for r in controlled if r['mode']==mode]) for mode in ['等价','错标签','干扰句']},
             'categories':{k:Counter(map(category,v)) for k,v in [('customer',customer),('archive',archive),('controlled',controlled)]},
             'archive_questions':len({r['record']['question'] for r in archive}),
             'archive_same':sum(verdict(r)==('correct' if r['record']['archived'] else 'incorrect') for r in archive),
             'changed_to_wrong':sum(r['record']['archived'] and category(r)=='错误' for r in archive),
             'controlled_first_failures':sum('error' in r for r in controls)}
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    with (out/'逐条结果.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['数据集','分组','题号','问题','参考','回答','原判','独立预标注','首次分类','最终分类','判定理由','首次用时秒','首次复用'])
        for i,r in enumerate(data):
            q=r['record']
            w.writerow([r.get('file','人工构造对照'),q.get('group',r.get('mode')),q.get('id',i-535),q['question'],q['expected'],q['answer'],
                        q['archived'],r.get('gold',r.get('gold_intent','')),r['first_category'],category(r),
                        r['result']['review']['answer_reason'],round(r.get('seconds',0),3) if 'seconds' in r else '',
                        first[i]['result']['cached'] if i<536 and 'result' in first[i] else ''])
            if i>=536 and verdict(r)!=('correct' if r['gold'] else 'incorrect'):
                print(q['question'],q['expected'],q['answer'],category(r),r['result']['review']['answer_reason'])
if __name__=='__main__':
    write_report()
