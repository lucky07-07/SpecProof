const $=id=>document.getElementById(id);
const show=(id,on)=>$(id).hidden=!on;
function el(tag,value,cls){const n=document.createElement(tag);n.textContent=value??'';if(cls)n.className=cls;return n}
const warn=e=>$('alert').textContent=e.message||e;
let state,job,timer,rows,active;
async function api(path,body){
 const r=await fetch('/api/'+path,body?{method:'POST',headers:{'X-SpecProof':state.token,'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
 const j=await r.json();if(!r.ok)throw Error(j.error||'Request failed');return j;
}
async function init(){
 state=await api('state');
 $('mode').textContent=state.hosted?'Future AGI · Hosted enabled':'Local · Private staging';
 show('consent',state.hosted);
 $('category').replaceChildren(...state.categories.map(x=>new Option(x,x)));
 historyList();
}
function historyList(){
 $('history').replaceChildren(new Option('New review',''),...state.jobs.map(x=>new Option(new Date(x.created*1000).toLocaleString()+' · '+x.state,x.id)));
 $('history').value=active||'';
}
$('history').onchange=()=>watch($('history').value);
function setBatch(data){
 rows=data;for(const k of ['category','product','title','desc'])$(k).disabled=!!data;
 $('batch').replaceChildren();if(data){
  const reset=el('button','Clear import');reset.type='button';reset.onclick=()=>setBatch(null);
  $('batch').append(data.length+' products loaded ',reset);
 }
 $('file').value='';
}
$('sample').onclick=()=>{
 setBatch(null);const e=state.example;$('category').value=e.category;$('title').value=e.input_title;$('desc').value=e.input_description;$('product').value='sample';warn('');
};
$('file').onchange=async()=>{
 try{const arr=JSON.parse(await $('file').files[0].text());if(!Array.isArray(arr)||!arr.length)throw Error('Import an array of products.');setBatch(arr);warn('')}catch(e){warn(e)}
};
$('request').onsubmit=async e=>{
 e.preventDefault();warn('');const button=e.target.querySelector('.primary');button.disabled=true;
 try{
 const data=rows||[{id:$('product').value.trim(),category:$('category').value,input_title:$('title').value,input_description:$('desc').value}];
 const result=await api('jobs',{rows:data,share:$('share').checked});
 state=await api('state');active=result.id;historyList();watch(active);
 }catch(e){warn(e)}finally{button.disabled=false}
};
async function watch(id){
 clearTimeout(timer);active=id;show('idle',!id);show('activity',!!id);show('controls',false);
 if(!id)return;
 try{
 const j=await api('jobs/'+id);if(active!==id)return;job=j;
 $('status').textContent={running:'Investigating',queued:'Waiting for worker',done:'Staging verified',error:'Review stopped'}[j.state];
 $('events').replaceChildren(...j.events.map(e=>{const l=el('li','');l.append(el('time',new Date(e.at*1000).toLocaleTimeString()),e.detail);return l}));
 $('events').scrollTop=$('events').scrollHeight;
 $('trace').textContent=j.trace?'Trace '+j.trace+' · '+(j.receipt||'pending'):'';
 show('stop',j.state==='running');show('resume',j.state==='error');
 if(j.state==='done'){
  $('item').replaceChildren(...j.items.map((x,i)=>new Option(x.source.id,i)));
  show('controls',true);render();
 }
 if(['running','queued'].includes(j.state))timer=setTimeout(()=>watch(id),1000);
 else{state=await api('state');historyList()}
 }catch(e){warn(e)}
}
for(const op of ['stop','resume'])$(op).onclick=async()=>{try{await api('jobs/'+active+'/'+op,{});watch(active)}catch(e){warn(e)}};
function render(){
 const x=job.items[+$('item').value],r=x.decision.records,src=x.source;const g=x.assessment.grounding;
 $('source').replaceChildren(el('h2',src.input_title),el('p',src.input_description),el('small','FI readback '+x.assessment.readback.score+' · Hosted grounding '+(g.score??g.status)));
 $('tally').textContent=r.filter(c=>c.value).length+' accepted · '+r.filter(c=>c.action==='withheld').length+' withheld · '+r.filter(c=>c.action==='corrected').length+' corrected';
 const f=$('filter').value;
 const subset=r.filter(c=>!f||(f==='changes'?['corrected','withheld','recovered'].includes(c.action):f==='published'?!!c.value:c.action===f));
 $('fields').replaceChildren(...subset.map(c=>{
 const d=el('details'),s=el('summary');s.append(el('span','› '+c.field),el('span',c.value||'—'),el('em',c.action,c.action));
 d.append(s,el('p',c.draft_issue||c.reason),el('div','Original draft · '+(c.draft||'Empty')),el('div','Reviewer · '+c.review.toLowerCase().replaceAll('_',' ')));
 const proof=c.evidence||c.draft_evidence;
 if(proof){const str=src[proof.source],b=el('blockquote');b.append(str.slice(Math.max(0,proof.start-52),proof.start),el('mark',proof.quote),str.slice(proof.end,proof.end+52));d.append(el('small',c.evidence?'Source evidence':'Rejected draft context'),b)}
 if(c.alternatives.length)d.append(el('div','Candidates · '+c.alternatives.map(a=>a.value).join(' / ')));
 return d}));
 if(!subset.length)$('fields').append(el('p','No fields match this filter.'));
}
$('filter').onchange=$('item').onchange=render;
$('export').onclick=()=>{
 const data=job.items.map(x=>({id:x.source.id,fields:x.decision.predictions.specproof,audit:x.decision.records,assessment:x.assessment}));
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='catalog-'+job.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000)
};
function tab(on){show('catalog',!on);show('comparison',on);$('work').classList.toggle('sel',!on);$('bench').classList.toggle('sel',on)}
$('work').onclick=()=>tab(false);
$('bench').onclick=async()=>{
 tab(true);const box=$('scores');try{
 const data=await api('benchmark');box.replaceChildren();
 if(!data.methods){box.append(el('p','No scored run yet. '+data.collected+' prediction files collected.'));return}
 const pct=v=>(100*v).toFixed(2)+'%';
 const labels={rules:'Dictionary + rules',sequence:'Sequence model',reranked:'Reranked spans',qwen:'Qwen draft',literal:'Literal match',review:'Qwen review',specproof:'SpecProof'};
 const table=el('table'),thead=table.createTHead(),row=thead.insertRow(),tbody=table.createTBody();
 for(const h of ['Method','Unsupported','Correct','Precision','Recall','F1','Dropped by SpecProof'])row.append(el('th',h));
 for(const [name,s] of Object.entries(data.methods)){
  const r=tbody.insertRow();for(const v of [labels[name],s.unsupported,s.match,pct(s.precision),pct(s.recall),pct(s.f1),s.paired?.lost??'—'])r.append(el('td',v))
 }
 const area=el('div','','table');area.append(table);
 box.append(el('p',data.products+' public test products · '+data.fields+' field decisions · '+data.model),area,el('p','Unsupported means filled where the annotation is missing. Dropped counts individual correct baseline fields that SpecProof failed to preserve. Exact matches ignore case and whitespace.'),el('p','Future AGI · '+data.fi_measured+' local checks · '+data.grounding.filter(x=>x.status==='measured').length+' hosted checks · Trace receipt '+data.job.receipt));
 const checks=data.grounding.map(x=>x.id+' = '+(x.score??x.status)).join(' · ');
 box.append(el('p','Hosted grounding sample by product ID · '+checks));
 const best=Object.entries(data.methods).filter(([m])=>m!=='specproof').sort((a,b)=>b[1].f1-a[1].f1)[0];
 const [key,rec]=best;
 box.append(el('h2','Comparison with '+labels[key]),el('p','SpecProof gained '+rec.paired.gained+' correct fields and lost '+rec.paired.lost+'. Unsupported additions changed from '+rec.unsupported+' to '+data.methods.specproof.unsupported+'.'),el('p','Shared inference took '+Math.round(data.inference_wall_seconds)+' seconds across '+data.calls+' model calls. The dictionary, sequence model and reranked spans required no Qwen calls.'));
 }catch(e){warn(e)}
};
init().catch(warn);
