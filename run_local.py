"""Run ChainForge with a local experiment analysis view."""
from pathlib import Path
import json
import string
from collections import defaultdict

from flask import jsonify, send_from_directory
from chainforge.flask_app import app, PUBLIC_ENDPOINTS, page_globals_script
from chainforge.app import main
from review_fields import prepare, as_text

ROOT = Path(__file__).resolve().parent
RULES = {'strict': '逐字符匹配', 'normalized': '清理空白与句末标点', 'contains': '包含参考答案'}


def load_records(filename):
    # Only expose experiment files explicitly placed in the project root.
    path = next((p for p in ROOT.glob('*.cforge') if p.name == filename), None)
    if path is None:
        raise ValueError('请选择项目中的实验文件')
    data = json.loads(path.read_text(encoding='utf-8'))
    cache = data.get('cache', {})
    strings = cache.get('__s', [])

    def decode(value):
        return strings[value] if type(value) is int and 0<=value<len(strings) else value

    records = []
    seen = set()
    batches = [v for v in cache.values() if isinstance(v,list)] + [v['responses_last_run'] for v in cache.values() if isinstance(v,dict) and isinstance(v.get('responses_last_run'),list)]
    variants = {}
    for value in batches:
        if not isinstance(value, list) or not value or not isinstance(value[0], dict):
            continue
        # Use the scored response batch, avoiding duplicate prompt caches.
        for row in value:
            if not isinstance(row,dict) or 'responses' not in row or 'llm' not in row:
                continue
            meta = {k: decode(v) for k, v in row.get('metavars', {}).items()}
            variables = {k: decode(v) for k, v in row.get('vars', {}).items()}
            group = row['llm'].get('name',row['llm'].get('model','模型')) if isinstance(row['llm'], dict) else str(row['llm'])
            task = variables.get('country',len(records)+1)
            base = prepare(dict(id=task,variables=variables,metadata=meta,prompt=decode(row.get('prompt',''))))
            if base['instruction'] and base['instruction']!=base['prompt']:
                variant = variants.setdefault(base['instruction'],len(variants)+1)
                group += f' · 提示词 {variant}'
            scores = (row.get('eval_res') or {}).get('items', [])
            for index, answer in enumerate(row['responses']):
                identity=(row.get('uid',str(row)),index)
                if identity in seen:
                    continue
                seen.add(identity)
                records.append({**base, 'sample': index, 'group': group,
                    'answer': as_text(decode(answer)),
                    'archived': scores[index] if index < len(scores) else None,
                })
    if not records:
        raise ValueError('文件中没有已生成的文本回答')
    return records


def analyze(records):
    punctuation = string.punctuation + '。！？；，、'
    groups = defaultdict(lambda: dict(n=0, strict=0, normalized=0, contains=0, archived=0, archived_n=0))
    for row in records:
        answer, expected = row['answer'], row['expected']
        if not isinstance(answer, str) or not isinstance(expected, str) or not expected:
            raise ValueError('回答和参考答案必须是非空参考答案与文本回答')
        clean = lambda text: text.strip().rstrip(punctuation).strip().casefold()
        row['scores'] = {
            'strict': answer == expected,
            'normalized': clean(answer) == clean(expected),
            'contains': expected in answer,
        }
        group = groups[row['group']]
        group['n'] += 1
        for key, passed in row['scores'].items():
            group[key] += passed
        if isinstance(row['archived'], bool):
            group['archived_n'] += 1
            group['archived'] += row['archived']
    return {'records': records, 'groups': groups, 'rules': RULES}


@app.get('/analysis')
def analysis_page():
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    return html.replace('<title>', page_globals_script() + '<title>', 1)


@app.get('/analysis/data')
def analysis_data():
    from flask import request
    files = sorted(p.name for p in ROOT.glob('*.cforge'))
    filename = request.args.get('file', files[0] if files else '')
    try:
        return jsonify(files=files, selected=filename, **analyze(load_records(filename)))
    except (ValueError, KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
        return jsonify(error=str(error), files=files), 400



@app.get('/judge/data')
def judge_data():
    from flask import request
    files=sorted(p.name for p in ROOT.glob('*.cforge'))
    filename=request.args.get('file',files[0] if files else '')
    try:
        return jsonify(files=files,selected=filename,records=load_records(filename))
    except (ValueError,KeyError,TypeError) as error:
        return jsonify(error=str(error)),400


@app.get('/judge')
def judge_page():
    html = (ROOT / 'judge.html').read_text(encoding='utf-8')
    return html.replace('<title>', page_globals_script() + '<title>', 1)


@app.post('/judge/review')
def judge_review():
    from flask import request
    from judge_agent import review
    try:
        body = request.get_json() or {}
        records = [body['live_record']] if isinstance(body.get('live_record'),dict) else load_records(body.get('file', ''))
        index = 0 if body.get('live_record') else body.get('index')
        if type(index) is not int or not 0 <= index < len(records):
            raise ValueError('请选择有效回答')
        record = dict(records[index])
        if body.get('instruction'):
            record['instruction'] = body['instruction']
        return jsonify(review(record))
    except Exception as error:
        app.logger.warning('Judge request failed: %s', type(error).__name__)
        return jsonify(error='评审失败：'+str(error)[:300]), 400


@app.post('/judge/batch')
def judge_batch():
    from flask import request
    from judge_agent import review_batch
    body=request.get_json() or {}
    rows=body.get('records') if isinstance(body,dict) else None
    if not isinstance(rows,list) or not 1<=len(rows)<=48 or not all(isinstance(r,dict) for r in rows):
        return jsonify(error='请提交 1 到 48 条回答'),400
    try:
        return jsonify(results=review_batch(rows,individual=body.get('individual') is True))
    except Exception as error:
        app.logger.warning('Review batch failed: %s',type(error).__name__)
        return jsonify(error='批量审查失败，请检查本地模型服务'),503


@app.post('/judge/prepare')
def judge_prepare():
    from flask import request
    body = request.get_json() or {}
    rows, mapping = body.get('records'), body.get('mapping',{})
    if not isinstance(rows,list) or not isinstance(mapping,dict) or not all(isinstance(r,dict) for r in rows):
        return jsonify(error='审查输入格式不正确'),400
    return jsonify(records=[prepare(r,mapping) for r in rows])



@app.post('/judge/trial')
def judge_trial():
    from flask import request
    from judge_agent import review, local_session
    try:
        body = request.get_json() or {}
        model = body.get('model')
        allowed = {'qwen2.5-local:1.5b', 'llama3.2:3b', 'deepseek-r1:1.5b'}
        if model not in allowed:
            raise ValueError('请选择已部署的生成模型')
        records = [body['live_record']] if isinstance(body.get('live_record'),dict) else load_records(body.get('file', ''))
        index = 0 if body.get('live_record') else body.get('index')
        if type(index) is not int or not 0 <= index < len(records):
            raise ValueError('请选择有效回答')
        record = dict(records[index])
        instruction = body.get('instruction', '')
        if not isinstance(instruction, str) or not instruction.strip() or len(instruction)>6000:
            raise ValueError('请输入有效的建议提示词')
        # Preserve placeholders in stored suggestions, fill the current input only for this trial.
        import re
        values = dict(record.get('variables',{}))
        values.setdefault('input',record['question'])
        values.setdefault('question',record['question'])
        prompt = re.sub(r'\{([^{}]+)\}', lambda m:as_text(values.get(m[1],m[0])), instruction)
        if record['question'] not in prompt:
            prompt += '\n待处理输入：'+record['question']
        response = local_session().post('http://127.0.0.1:11434/api/chat',json={
            'model':model,'stream':False,'keep_alive':0,
            'messages':[{'role':'user','content':prompt}],
            'options':{'temperature':0,'num_ctx':4096,'num_predict':2048},
        },timeout=300)
        response.raise_for_status()
        payload=response.json()
        if payload.get('done_reason')=='length':
            raise ValueError('生成被截断，请缩短输入')
        answer=payload['message']['content']
        record.update(answer=answer,instruction=instruction)
        return jsonify(answer=answer,evaluation=review(record))
    except Exception as error:
        return jsonify(error=str(error)[:300]),400



@app.post('/judge/improve')
def judge_improve():
    from flask import request
    from judge_agent import review
    try:
        body=request.get_json() or {}
        instruction=body.get('instruction','')
        cases=body.get('cases',[])
        if not isinstance(instruction,str) or not instruction.strip() or not isinstance(cases,list):
            raise ValueError('缺少原始提示词或审查结果')
        if not cases:
            raise ValueError('先完成全部回答的审查')
        # Bound the evidence packet while reporting exactly how many examples were used.
        selected=cases[:16]
        evidence=json.dumps(selected,ensure_ascii=False)
        while len(evidence)>6500 and len(selected)>1:
            selected=selected[:-1]
            evidence=json.dumps(selected,ensure_ascii=False)
        if len(evidence)>6500:
            raise ValueError('单条证据过长，请缩短后重试')
        result=review({
            'instruction':instruction,
            'question':'这是提示词改良任务。根据以下错误与易错证据汇总失败模式，生成专业完整的下一版提示词。保持原任务、变量占位符和输出契约，禁止写入测试答案。建议需在新样本验证。若无错误证据，应说明暂无明确改良依据。',
            'expected':'',
            'answer':evidence,
        }, improvement=True)
        import re
        placeholders=set(re.findall(r'\{[\w\u4e00-\u9fff]+\}',instruction))
        if not placeholders.issubset(set(re.findall(r'\{[\w\u4e00-\u9fff]+\}',result['review']['next_prompt']))):
            raise ValueError('建议缺失原提示词变量，请重新生成并检查')
        return jsonify(result=result,used=len(selected),available=len(cases))
    except Exception as error:
        return jsonify(error=str(error)[:300]),400



@app.route('/local-ai/api/<action>', methods=['GET', 'POST'])
def local_ai_proxy(action):
    from flask import request
    from judge_agent import local_session, MODEL
    if action == 'tags' and request.method == 'GET':
        return jsonify(models=[{'name':MODEL,'model':MODEL}])
    if action not in ('chat','generate') or request.method != 'POST':
        return jsonify(error='Unsupported local model action'),400
    try:
        body=request.get_json() or {}
        body['model']=MODEL
        body['stream']=False
        body['keep_alive']=0
        options=body.setdefault('options',{})
        options['num_ctx']=8192
        options['num_predict']=min(int(options.get('num_predict',2400)),4096)
        response=local_session().post('http://127.0.0.1:11434/api/'+action,json=body,timeout=300)
        return jsonify(response.json()),response.status_code
    except Exception as error:
        return jsonify(error=str(error)[:250]),400


PUBLIC_ENDPOINTS.update({'analysis_page', 'judge_page'})

if __name__ == '__main__':
    main()
