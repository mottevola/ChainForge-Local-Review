"""Independent smoke tests for non-customer domains and arbitrary column names."""
import json
from pathlib import Path
from judge_agent import review
from review_fields import prepare
examples=[
 ('英文阅读',dict(metadata={'Question':'Who painted the mural?','Ground Truth':'Ada','passage':'Ada painted the mural in 2005.'},answer='It was painted by Ada.'),'correct'),
 ('英文否定',dict(metadata={'Question':'Who painted the mural?','Ground Truth':'Ada','passage':'Ada painted the mural in 2005.'},answer='Not Ada. It was Bob.'),'incorrect'),
 ('翻译',dict(variables={'input':'Good morning','instructions':'请翻译成中文'},metadata={'参考译文':'早上好'},answer='早安！'),'correct'),
 ('翻译反义',dict(variables={'input':'Turn left','instructions':'请翻译成中文'},metadata={'参考译文':'向左转'},answer='向右转。'),'incorrect'),
 ('换算',dict(question='2米有多少厘米？',expected='200厘米',answer='两百厘米。'),'correct'),
 ('换算错误',dict(question='2米有多少厘米？',expected='200厘米',answer='20厘米'),'incorrect'),
 ('选择题',dict(variables={'query':'Which is a planet?'},metadata={'choices':['Mars','Sun'],'answer_key':'A'},answer='B'),'incorrect'),
 ('结构化',dict(question='判断色调',metadata={'choices':['冷色','暖色'],'gold_label':'冷色'},answer={'label':'冷色'}),'correct'),
 ('无参考摘要',dict(instruction='给出一句摘要',question='小周把例会从周三改到周五上午。',answer='例会改在周五上午举行。'),'correct'),
 ('无证据事实',dict(question='我没给你资料，请问我昨天在办公室抽屉里放了几张纸？',answer='三张。'),'uncertain'),
 ('自定义字段',prepare(dict(variables={'待处理内容':'识别这段话的情绪：太棒了！'},metadata={'人工定论':'积极','细则':'以实际语气为准'},answer='消极'),dict(question='variables.待处理内容',expected='metadata.人工定论',rubric='metadata.细则')),'incorrect'),
 ('陌生类别',dict(instruction='Choose one of oak, maple, pine',question='Classify the sample',expected='pine',answer='Even though pine was mentioned, I select oak.'),'incorrect'),
]
rows=[]
for name,case,gold in examples:
 result=review(case)
 rows.append(dict(name=name,record=case,gold=gold,result=result))
 print(name,gold,result['review']['semantic_verdict'],result['review']['answer_reason'],flush=True)
Path('output/review_benchmark/跨任务验证.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
