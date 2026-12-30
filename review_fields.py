"""Shared interpretation of .cforge response fields for live and saved workflows."""
import json
import re

ALIASES = {
    'expected': ('参考答案','标准答案','正确答案','参考译文','参考结论','目标答案','真值','期望输出','预期输出','期望','答案','expected','expected_answer','expected_output','reference_answer','reference','ground_truth','gold_answer','gold_label','gold','correct_answer','target','answer_key','answer','capital'),
    'question': ('题目','问题','消息','输入','原文','待处理文本','文本','query','question','input','source_text','text','sentence','request'),
    'instruction': ('指令','提示词','任务要求','instruction','instructions','prompt_template','system_prompt','template','__pt'),
    'options': ('选项','候选项','候选标签','标签集合','options','choices','classes','labels','candidates'),
    'context': ('上下文','材料','背景','原文','context','passage','document','source','article'),
    'rubric': ('评分标准','评价标准','评估标准','criteria','rubric','evaluation_criteria'),
    'id': ('题号','编号','样本编号','sample_id','question_id','id'),
}

def norm(key):
    return re.sub(r'[\s_-]+','',key).casefold()

def as_text(value):
    if value is None:
        return ''
    if isinstance(value,str):
        return value
    return json.dumps(value,ensure_ascii=False)

def available(record):
    fields = {}
    for source in ('metadata','variables'):
        for key,value in (record.get(source) or {}).items():
            if (key.startswith(('LLM_','stat_')) or norm(key) in
                {'llm','model','模型','评分','score','archived','归档判定','apikey','password','token'}):
                continue
            fields[source+'.'+key] = value
    return fields

def prepare(record, mapping=None):
    fields = available(record)
    mapping = mapping or {}
    names = {}
    for path,value in fields.items():
        if value is not None and value!='':
            names.setdefault(norm(path.split('.',1)[1]),path)
    selected = {}
    for role,aliases in ALIASES.items():
        path = mapping.get(role)
        if not path:
            path = next((names[norm(k)] for k in aliases if norm(k) in names),None)
        if path == '-':
            selected[role] = ''
        elif path:
            selected[role] = as_text(fields.get(path))
        else:
            selected[role] = as_text(record.get(role))
    selected['instruction'] = selected['instruction'] or as_text(record.get('template')) or as_text(record.get('prompt'))
    selected['question'] = selected['question'] or as_text(record.get('prompt')) or selected['instruction']
    selected['id'] = selected['id'] or as_text(record.get('id'))
    return {**record,**selected,'answer':as_text(record.get('answer')),'field_map':mapping}

def context_for(record):
    # Preserve arbitrary template variables. Only selected evidence is taken from metadata.
    excluded = {norm(k) for values in ALIASES.values() for k in values}
    mapping = record.get('field_map') or {}
    context = {}
    for path,value in available(record).items():
        source,key = path.split('.',1)
        if source=='variables' and norm(key) not in excluded and path not in mapping.values():
            context[key] = value
    for role in ('context','options','rubric'):
        value=record.get(role)
        if value and value!='[]':
            if role=='options' and isinstance(value,str):
                try:
                    value=json.loads(value)
                except ValueError:
                    pass
            context[role] = value
    return context
