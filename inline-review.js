const cfOriginalFetch=window.fetch.bind(window);
window.fetch=(input,options={})=>{
 const url=new URL(typeof input==='string'?input:input.url,location.href);
 if(url.origin===location.origin&&url.pathname.startsWith('/local-ai/')){
  const headers=new Headers(options.headers||(input instanceof Request?input.headers:undefined));
  headers.set('X-ChainForge-Token',window.__CF_SESSION_TOKEN);
  if(options.body&&!headers.has('Content-Type'))headers.set('Content-Type','application/json');
  options={...options,headers};
 }
 return cfOriginalFetch(input,options);
};
window.addEventListener('chainforge-review',event=>{
 const {batch,strings,template,cache}=event.detail;
 const decode=v=>typeof v==='number'&&strings[v]!==undefined?strings[v]:v;
 const active=new Set(Array.from(document.querySelectorAll('.react-flow__node-prompt')).map(el=>el.dataset.id+'.json'));
 const batches=cache?Object.entries(cache).filter(([key,value])=>active.has(key)&&Array.isArray(value?.responses_last_run)).flatMap(([key,value])=>value.responses_last_run):[];
 const source=batches.length?batches:(Array.isArray(batch)?batch:batch?.responses_last_run);
 if(!source?.length){alert('请先运行当前提示词节点，生成回答后再审查。');return}
 const records=[];
 const scores=new Map();
 for(const batch of Object.values(cache||{})){
  if(!Array.isArray(batch))continue;
  for(const item of batch){
   if(item?.uid&&item.eval_res?.items&&!scores.has(item.uid))scores.set(item.uid,item);
  }
 }
 for(const row of source){
  const vars=Object.fromEntries(Object.entries(row.vars||{}).map(([k,v])=>[k,decode(v)]));
  const meta=Object.fromEntries(Object.entries(row.metavars||{}).map(([k,v])=>[k,decode(v)]));
  for(const [sample,response] of row.responses.entries()){
   const scored=scores.get(row.uid);
   const value=decode(response);
   const score=scored?.eval_res?.items?.[sample]??row.eval_res?.items?.[sample];
   records.push({
    id:String(records.length+1),sample,group:typeof row.llm==='string'?row.llm:row.llm?.name||'模型',
    prompt:decode(row.prompt)??'',template:meta.__pt||(!batches.length?String(template||''):''),
    answer:value,variables:vars,metadata:meta,archived:score??null
   });
  }
 }
 const modal=document.createElement('dialog');modal.style.cssText='width:90vw;height:90vh;padding:0;border:1px solid #bbcbd8;border-radius:10px';
 const close=document.createElement('button');close.textContent='关闭智能审查';close.style.cssText='position:absolute;right:20px;top:10px;z-index:10;padding:8px';close.onclick=()=>{modal.close();modal.remove()};
 const frame=document.createElement('iframe');frame.style.cssText='width:100%;height:100%;border:0';frame.src='/judge?embedded=1';
 frame.onload=()=>frame.contentWindow.postMessage({type:'chainforge-live-review',records},location.origin);
 modal.append(close,frame);document.body.append(modal);modal.showModal();
});
