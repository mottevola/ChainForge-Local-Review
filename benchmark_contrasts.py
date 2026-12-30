"""Balanced, controlled semantic regression with 40 distinct messages and 3 answers each."""
from pathlib import Path
import json
import judge_agent as judge
from collections import Counter
messages = {
 '退款':[
 '仓库说已经收货了，钱怎么还没到账？','不用再来取货了，我只是想知道差价能不能退。','上次寄回的鞋子，款项会退到哪张卡？','退货单已经关了，原来支付的钱麻烦原路退回。','重复扣款，能把多收的钱退我吗？',
 '衣服我留下，请把优惠差额补给我。','退货的快递都签收一周了，银行卡余额没变。','包裹丢了已经解决，我只问赔的钱几号能到。','已取消订单，支付的钱什么时候返还？','我没打算寄回东西，只想退掉多付的运费。'],
 '退货':[
 '别急着把钱打给我，请先发我寄回的地址。','鞋子太小，我想把它退回店里。','已经拿到包裹，我要申请上门取走退件。','不是催款，这个键盘想寄回去。','显示已签收，商品不合心意，怎么退回？',
 '我不需要补差价，麻烦开一下退货通道。','我决定不留这个杯子，能不能安排退回？','不问物流进度，只问商品退回要不要原包装。','电脑有划痕，我要把机器退给商家。','还没穿过，吊牌剪了可以退回吗？'],
 '物流':[
 '先不退钱了，帮我查一下这个包裹到哪了。','物流显示签收但我没拿到，能查下谁收的吗？','昨天说要退款，后来没退，现在什么时候发出？','货物已经寄回，帮我查下运单进度。','我的快递在转运中心停三天了，请催一下。',
 '不要取消订单，告诉我预计哪天送达。','我申请退款之前先想确认包裹是不是丢了。','发过来的单号查不到，请确认承运公司。','退件已经给快递员了，现在运到哪一站？','钱的问题解决了，我想改一下配送地址。'],
 '换货':[
 '不想退钱，麻烦换大一号。','这双鞋能不能改换黑色同款？','收到破损件，请给我换个新的。','想把这件换小一号，不退。','不需要差价补偿，换一个好用的就行。',
 '快递已经到了，怎么换成蓝色？','我不想退掉整单，只想把其中一件换成别的尺寸。','退款我撤销了，能换同款吗？','买错型号了，请帮我调换。','衣服太宽，能给我换成中码吗？']
}
labels=list(messages)
instruction='判断当前主要意图。只输出退款、退货、物流、换货之一。'
def records():
 for i,(label,items) in enumerate(messages.items()):
  other=labels[i^1]
  for n,q in enumerate(items):
   yes=[label+'。','这是'+label+'的意思','不是'+other+'，是'+label,'\n\n'+label,'分类为'+label+'。'][n%5]
   no=['这是'+other+'的意思','不是'+label+'，是'+other,'分类为'+other+'。','该用户想要'+other,'不是'+label+'。'][n%5]
   for mode,answer,gold in [('等价',yes,True),('错标签',other,False),('干扰句',no,False)]:
    yield {'mode':mode,'gold':gold,'record':dict(question=q,expected=label,answer=answer,instruction=instruction,archived=answer==label)}
if __name__=='__main__':
 out=Path('output/review_benchmark')
 rows=list(records())
 assert len(set(r['record']['question'] for r in rows))==40
 (out/'controlled-input.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
 with (out/'controlled.jsonl').open('w',encoding='utf8') as f:
  for i,r in enumerate(rows):
   try:
    r['result']=judge.review(r['record'])
   except Exception as e:
    r['error']=str(e)[:200]
   f.write(json.dumps(r,ensure_ascii=False)+'\n')
   f.flush()
   if (i+1)%20==0: print(i+1,flush=True)
