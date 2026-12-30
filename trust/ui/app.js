import {mountGuide, impact} from './guide.js';
import {icon as I} from './icons.js';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=n=>Number(n).toLocaleString('en-US'), pct=n=>n==null?'—':(100*n).toFixed(1)+'%', sec=n=>n==null?'—':n<1?Math.round(n*1000)+' ms':n.toFixed(2)+' s';
const stamp=t=>t?new Date(t*1000).toLocaleString('en-US',{month:'short',day:'numeric',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'}):'—';
const datekey=t=>new Date(t*1000).toISOString().slice(0,10);
const short=x=>x?x.slice(0,8):'—', nice=x=>String(x).replaceAll('_',' ').replace(/^./,l=>l.toUpperCase());
const pages={guide:'Guided demo',impact:'Impact calculator',overview:'Overview',playground:'Playground',claims:'Claim inspector',monitor:'Agent monitor',evaluations:'Future AGI',lab:'Research lab',recovery:'Recovery',api:'Developer API'};
const labels={verified:'Verified',unsupported:'Unsupported',incorrect:'Incorrect',uncertain:'Uncertain',blank:'No value',conflict:'Conflict',withdrawn:'Withdrawn',done:'Completed',queued:'Queued',running:'Running',error:'Failed',local_only:'Local only',confirmed:'Confirmed',match:'Exact match',different:'Incorrect',missed:'Missed',abstain:'Withheld',accept:'Accepted',reject:'Protected',escalate:'Escalated',rollback:'Rolled back'};
const models={local:'Evidence first',hybrid:'Recorded comparison'};
const groups={natural:'Natural listings',challenge:'Stress tests',retrospective:'WDC archive'};
const methodNames={rules:'Dictionary rules',typed_rules:'Typed rules',guarded:'Guarded rules *',sequence:'Sequence model',reranked:'Span ranker',qwen:'Raw Qwen',literal:'Literal filter',review:'Qwen self-review',specproof:'Original extractor',consensus:'Historical hybrid',no_llm:'Without Qwen',no_lock:'Without evidence lock',no_calibration:'Raw selection scores',no_typed:'No typed proposals',no_semantics:'Weaker role checks'};
const badge=(v,text)=>`<span class="badge b-${esc(v)}"><i></i>${esc(text||labels[v]||nice(v))}</span>`;
const btn=(action,label,icon='',cls='',attrs='')=>`<button type="button" data-act="${action}" class="${cls}" ${attrs}>${icon?I(icon):''}${esc(label)}</button>`;
const ico=(action,key,name)=>btn(action,'',key,'square',`aria-label="${name}" title="${name}"`);
const opt=(values,current)=>Object.entries(values).map(([k,v])=>`<option value="${esc(k)}" ${String(current)===k?'selected':''}>${esc(v)}</option>`).join('');
const no=(title,desc='',buttons='')=>`<section class="empty">${I('stack',28)}<h2>${esc(title)}</h2><p>${esc(desc)}</p>${buttons}</section>`;
const pair=(label,value)=>`<div class="pair"><span>${esc(label)}</span><strong>${value}</strong></div>`;
const msg=(t,kind='')=>`<div class="message ${kind}">${I(kind==='bad'?'alert':'info')}<span>${t}</span></div>`;
const file=(url,label)=>`<a class="btn" href="${url}" download>${I('download')}${esc(label)}</a>`;
const code=x=>`<pre tabindex="0"><code>${esc(typeof x==='string'?x:JSON.stringify(x,null,2))}</code></pre>`;
let cfg,run,mode='recorded',job='natural',page='overview',runs=[],products=[],fields=[],ticket=0,poll,toastTimer,selected=null,offset=0;
let filter={status:'',model:'',date:'',dataset:''},search='',labSet='natural',compare='qwen',bench=null,external=null,trial=null;
const drawer=$('#drawer'),saved={};
const recorded=()=>mode==='recorded';
const route=(suffix='')=>'/api/runs/'+encodeURIComponent(job)+suffix;
const current=()=>runs.find(r=>r.id===job);
const tab=(id,label)=>`<a href="#${id}" class="nav ${page===id?'active':''}" ${page===id?'aria-current="page"':''}>${I(id==='guide'?'play':id==='impact'?'lab':id,18)}${label}</a>`;
function notify(t,error=false){clearTimeout(toastTimer);$('#notice').className=error?'bad':'';$('#notice').textContent=t;toastTimer=setTimeout(()=>$('#notice').textContent='',4500)}
async function api(url,data,key){
 const headers={'X-SpecProof':'1'};
 if(data)headers['Content-Type']='application/json';
 if(key)headers['Idempotency-Key']=key;
 const r=await fetch(url,{method:data?'POST':'GET',headers,body:data?JSON.stringify(data):undefined,signal:AbortSignal.timeout(65000)});
 const out=await r.json();
 if(!r.ok){if(r.status===401&&!url.endsWith('login'))login();throw new Error(out.error||'Request failed')}
 return out
}
function login(){
 clearTimeout(poll);drawer.close();$('#root').innerHTML=`<main class="login"><img alt="" src="/mark.svg" width="44"><h1>Sign in to SpecProof</h1><p>Use your workspace access key.</p><form id="signin"><label>Access key<input type="password" name="key" autocomplete="current-password" required></label><button class="primary">Sign in</button><p role="alert" id="authError"></p></form></main>`;
 $('#signin').onsubmit=async e=>{e.preventDefault();try{await api('/api/login',{key:e.target.elements.key.value});await boot()}catch(err){$('#authError').textContent=err.message}}
}
function setTheme(v){document.documentElement.dataset.theme=v;localStorage.setItem('spTheme',v)}
setTheme(localStorage.getItem('spTheme')==='dark'?'dark':'light');
function themeButton(){return ico('theme',document.documentElement.dataset.theme==='light'?'moon':'sun','Toggle color theme')}
function shell(){
 $('#root').innerHTML=`<div class="veil" data-act="menu"></div><aside aria-label="Workspace navigation">
 <div class="brand"><img src="/mark.svg" alt="" width="30">SpecProof</div>
 <nav><small>Workspace</small>${['overview','playground','claims','monitor'].map(id=>tab(id,pages[id])).join('')}
 <small>Reliability</small>${['evaluations','lab','recovery'].map(id=>tab(id,pages[id])).join('')}
 <small>Business</small>${tab('guide',pages.guide)}${tab('impact',pages.impact)}
 <small>Integrate</small>${tab('api',pages.api)}</nav>
 <div class="asidefoot"><div class="footicon">${I('stack',19)}</div><div><b>Catalog workspace</b><span>${cfg.desktop?'Local workstation':'Private workspace'}</span></div>${cfg.desktop?'':ico('logout','logout','Sign out')}</div></aside>
 <div class="workspace"><header><div class="crumb"><span class="mobile">${ico('menu','menu','Open navigation')}</span><span class="desktop">Workspace</span>${I('right',13)}<b>${pages[page]}</b></div>
 <div class="row"><div class="switch" aria-label="Data mode" ${['guide','impact'].includes(page)?'hidden':''}>${['recorded','live'].map(m=>btn(m,nice(m),m==='live'?'live':'clock',mode===m?'selected':'',`aria-pressed="${mode===m}"`)).join('')}</div>
 <span id="theme">${themeButton()}</span></div></header>
 <main id="main" tabindex="-1"><div class="loading" role="status">Loading workspace…</div></main></div>`
}
function go(name){
 if(page==='playground'&&name!=='monitor')capture();
 if(location.hash==='#'+name)load();else location.hash=name
}
function chooseMode(m){
 mode=m;job=runs.find(x=>x.mode===mode)?.id||'';filter={status:'',model:'',date:'',dataset:''};search='';offset=0;
 if(m==='live'&&['lab'].includes(page))go('overview');else if(page==='playground'&&m==='recorded')go('overview');else load()
}
function header(title,subtitle,actions=''){
 return `<div class="heading"><div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div><div class="row">${actions}</div></div>`
}
const newRun=()=>btn('new','New verification','plus','primary');
function picker(){
 const names=Object.fromEntries(runs.filter(r=>r.mode===mode).map(r=>[r.id,r.name+(recorded()?'':' · '+short(r.id))]));
 return `<div class="picker">${I('stack')}<select id="chooseRun" aria-label="Dataset or run">${opt(names,job)}</select></div>`
}
function context(){
 return `<div class="context">${picker()}<span class="subtle">${recorded()?'Recorded execution':'Live workspace · source checks only'} · ${esc(stamp(run.created))}</span></div>`
}
function emptyWorkspace(){
 return header(pages[page],'Live workspace')+no('No live verifications yet','Enter a listing or upload a catalog to run Omega locally.',newRun()+btn('recorded','Explore recorded runs','clock'))
}
function applyFilter(){
 if(!run)return [];
 if((filter.model&&run.model!==filter.model)||(filter.dataset&&run.dataset!==filter.dataset)||(filter.date&&datekey(run.created)!==filter.date))return [];
 return fields.filter(c=>(!filter.status||c.status===filter.status||filter.status==='changed'&&c.changed||filter.status==='regression'&&c.regression||filter.status==='reject'&&c.action==='reject')&&(!search||[c.id,c.title,c.field,c.original,c.value].join(' ').toLowerCase().includes(search.toLowerCase())))
}
function filters(){
 const n=Object.values(filter).filter(Boolean).length;
 return `<div class="filters"><div class="row">${picker()}${btn('filters','Filters'+(n?' · '+n:''),'filter',n?'tinted':'')}${n?btn('reset','Clear','','link'):''}</div>
 <span class="subtle">${I('clock',14)} ${recorded()?'Recorded':'Started'} ${esc(stamp(run.created))}</span></div>`
}
function modal(title,body,wide=false){
 drawer.className=wide?'wide':'';
 drawer.innerHTML=`<div class="modalHead"><h2>${esc(title)}</h2>${ico('close','close','Close dialog')}</div><div class="inner">${body}</div>`;
 if(!drawer.open)drawer.showModal();drawer.scrollTop=0;
}
function showFilters(){
 modal('Filter decisions',`<form id="filterform"><label>Dataset<select name="dataset">${opt({'':'Any dataset',...groups,workspace:'Live workspace'},filter.dataset)}</select></label>
 <label>Model<select name="model">${opt({'':'Any model',...models},filter.model)}</select></label>
 <label>Date (UTC)<input type="date" name="date" value="${esc(filter.date)}"></label>
 <label>Verification status<select name="status">${opt({'':'All statuses',verified:'Verified',unsupported:'Unsupported',incorrect:'Incorrect',uncertain:'Uncertain',conflict:'Conflicting',blank:'No value',changed:'Changed claims',regression:'Lost ranker matches',reject:'Rejected replacements',withdrawn:'Withdrawn'},filter.status)}</select></label>
 <div class="row"><button class="primary">Apply filters</button>${btn('reset','Reset')}</div></form>`)
 $('#filterform').onsubmit=e=>{
 e.preventDefault();filter=Object.fromEntries(new FormData(e.target));offset=0;drawer.close();
 const match=runs.find(r=>r.mode===mode&&(!filter.dataset||r.dataset===filter.dataset)&&(!filter.date||datekey(r.created)===filter.date)&&(!filter.model||r.model===filter.model));
 if(match&&job!==match.id){job=match.id;load()}else render()}
}
function expand(list){
 return list.flatMap(p=>p.fields.map(c=>({...c,id:p.id,title:p.title,category:p.category,key:p.id+'~'+c.field})))
}
const shown=v=>v?esc(v):'<span class="muted">—</span>';
function tableRows(list){
 return list.map(c=>`<tr><td><button class="cell" data-act="inspect" data-key="${esc(c.key)}"><b>${esc(c.field)}</b><span>${esc(c.title)}</span></button></td>
 <td class="wrap">${shown(c.original)}</td><td class="wrap strong">${shown(c.value)}</td><td>${badge(c.status,c.status==='verified'?(recorded()?'Matched':'Source checked'):null)}</td><td class="numeric">${pct(c.confidence)}</td><td>${btn('inspect','','right','square',`data-key="${esc(c.key)}" aria-label="Inspect ${esc(c.field)}"`)}</td></tr>`).join('')
}
function table(list,all=false){
 const n=all?14:6;
 if(!list.length)return no('No matching claims','Try a different status, dataset, or search term.',btn('reset','Reset filters','refresh'));
 const rows=all?list.slice(offset,offset+n):list.slice(0,n);
 return `<div class="scroll" tabindex="0"><table class="decisions"><thead><tr><th>Field / product</th><th>${recorded()?'Raw Qwen':'Original'}</th><th>SpecProof</th><th>Status</th><th class="numeric">Confidence</th><th></th></tr></thead><tbody>${tableRows(rows)}</tbody></table></div>`+
 (all?`<div class="paginate"><span>${offset+1}–${Math.min(offset+n,list.length)} of ${num(list.length)} fields</span><div class="row">${btn('prev','Previous','','',offset?'':'disabled')}${btn('next','Next','','',offset+n<list.length?'':'disabled')}</div></div>`:'')
}

const kpi=(label,value,desc,icon,tone='')=>`<div class="kpi"><div>${I(icon,17)}${esc(label)}</div><strong class="${tone}">${esc(value)}</strong><span>${esc(desc)}</span></div>`;
function ring(parts,center,cap){
 const total=parts.reduce((a,b)=>a+b[1],0);let start=0;
 const draws=parts.map(([name,n,cls])=>{
  const len=n/total*100;const circle=n?`<circle cx="72" cy="72" r="59" class="${cls}" pathLength="100" stroke-dasharray="${Math.max(len-.3,len*.85)} 100" stroke-dashoffset="-${start}" />`:'';
  start+=len;return circle}).join('');
 return `<div class="split"><div class="donut"><svg viewBox="0 0 144 144" aria-hidden="true">${draws}</svg><div><strong>${center}</strong><small>${cap}</small></div></div><div class="legend">${parts.map(([name,n,cls])=>`<div><i class="${cls}"></i><span>${name}</span><b>${num(n)}</b></div>`).join('')}</div></div>`
}
function panel(title,body,action='',cls=''){
 return `<section class="panel ${cls}"><div class="panelHead"><h2>${title}</h2>${action}</div>${body}</section>`
}
function overview(){
 const list=applyFilter(),total=list.length,count=f=>list.filter(f).length;
 const lead=header('Verification overview',recorded()?'Compare raw Qwen and SpecProof against frozen labels.':'Source checks only. Accuracy needs independent labels.',btn('guide','Guided demo','play')+newRun())+filters();
 if(!total)return lead+table([]);
 const valid=count(x=>x.status==='verified'),bad=count(x=>x.original_check==='unsupported'),open=count(x=>['uncertain','conflict','incorrect','unsupported'].includes(x.status)),blanks=count(x=>x.status==='blank'),changed=count(x=>x.changed),reject=count(x=>x.action==='reject');
 const success=count(x=>x.corrected), replaced=count(x=>x.changed&&x.status==='verified');
 const precision=count(x=>x.result==='match'||x.result==='blank')/total;
 const executed=products.filter(p=>list.some(x=>x.id===p.id));
 const calls=executed.reduce((a,p)=>a+p.calls,0),tokens=executed.reduce((a,p)=>a+p.tokens,0);
 const elapsed=run.finished-run.created;
 const parts=[[recorded()?'Matched values':'Source checked',valid,'green'],['No value',blanks,'silver'],['Needs review',open,'orange'],['Withdrawn',total-valid-blanks-open,'red']].filter(x=>x[1]||x[0]!=='Withdrawn');
 const raw=count(c=>c.original),added=count(c=>!c.original&&c.value);
 const note=recorded()?'Reference matches include correct blanks.':'Source checks only. No independent reference supplied.';
 const rows=list.slice().sort((a,b)=>Number(b.original_check==='unsupported'&&b.changed)-Number(a.original_check==='unsupported'&&a.changed)||Number(b.changed)-Number(a.changed)||Number(!!b.original)-Number(!!a.original)||Number(!!b.value)-Number(!!a.value));
 return lead+`<section class="kpis">
 ${kpi('Claims processed',num(total),num(executed.length)+' products in view','stack')}
 ${kpi(recorded()?'Matched values':'Source checked',num(valid),pct(valid/total)+' of all fields','evaluations','positive')}
 ${kpi('Unsupported drafts',num(bad),recorded()?'Absent in reference':'Missing trusted evidence','alert','warning')}
 ${kpi(recorded()?'Corrections vs Qwen':'Changes with evidence',num(recorded()?success:replaced),num(reject)+(reject===1?' rejected replacement':' rejected replacements'),'magic')}</section>
 <div class="two overview">
 ${panel('Verification outcomes',ring(parts,recorded()?pct(precision):pct(valid/total),recorded()?'Field accuracy':'Coverage')+`<div class="caption">${note}</div>`,btn('definitions','','info','square','aria-label="Metric definitions"'))}
 ${panel('Run performance',`<div class="perform"><div class="mini"><span>Model calls</span><b>${num(calls)}</b></div><div class="mini"><span>Tokens</span><b>${num(tokens)}</b></div><div class="mini"><span>Run time</span><b>${sec(elapsed)}</b></div></div><div class="inset">
 ${pair('Pipeline',models[run.model])}${pair('Local inference','Unmetered') }
 ${pair('Hosted charges','Unavailable')}</div>
 <div class="caption">${recorded()?'Selective model usage only. ':''}Usage covers matching products. Time covers the whole run.</div>`,btn('monitor','View run','next','link'))}</div>
 ${panel('Claim decisions',table(rows),btn('claims','View all','next','link'))}
 <div class="footnote">${num(raw)} nonempty draft fields · ${num(added)} new values · ${num(changed)} changes · ${num(open)} unresolved. ${recorded()?'Recorded reference data.':'Accuracy unavailable for unlabeled products.'}</div>`
}
function claimPage(){
 return header('Claim inspector',recorded()?'The matches export uses labels. Audit JSON retains all errors.':'A source match alone cannot establish correctness.',file(route('/audit'),'Audit JSON')+file(route('/outputs'),recorded()?'Reference matches JSON':'Source-checked JSON'))+filters()+
 `<section class="panel"><div class="searchbar">${I('search')}<input type="search" id="search" aria-label="Search claims" placeholder="Search product, SKU, field or value" value="${esc(search)}"></div><div id="claimTable">${table(applyFilter(),true)}</div></section>`
}
function highlight(source,e){
 const parts=[];
 for(const key of ['input_title','input_description']){
  const value=source[key];
  let text=esc(value||'No description supplied.');
  if(e?.source===key){
    const chars=Array.from(value);
    const quote=chars.slice(e.start,e.end).join('');
    if(quote===e.quote)text=esc(chars.slice(0,e.start).join(''))+'<mark tabindex="-1">'+esc(quote)+'</mark>'+esc(chars.slice(e.end).join(''))
  }
  parts.push(`<div><small>${key==='input_title'?'Title':'Description'}</small><p>${text}</p></div>`)
 }return parts.join('')
}
function moveEvidence(e){
 const dest=$('#sourceText');
 if(!dest||!selected)return;
 dest.innerHTML=highlight(selected.product.source,e);
 const m=dest.querySelector('mark');
 if(m){m.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});m.focus({preventScroll:true})}
}
function comparison(review,k,value){
 const r=review.checks[k],how=r.rule&&r.rule===value?'Protected by source rules':value?'Recovered from the listing':r.verdict==='conflict'?'Conflicting evidence':'Withheld for review';
 return '<h3>Evidence verification</h3>'+pair('Rule candidate',shown(r.rule))+pair('Learned candidate',shown(r.learned))+pair('Review suggestion · no export authority',shown(review.proposals?.[k]))+
 (r.suggestion&&r.suggestion!==review.proposals?.[k]&&!r.rule?pair('Title hint · unverified',shown(r.suggestion)):'')+
 pair('Draft assessment',esc(nice(r.verdict)))+pair('Outcome',esc(how))+pair('Generative calls',num(review.calls))+
 '<p>Title hints cannot authorize an edit. A source check does not establish independent accuracy.</p>'
}
async function inspect(key,sku,field){
 const entry=key?fields.find(c=>c.key===key):{id:sku,field};
 if(!entry)return;
 const target=job;
 const p=await api(route('/products/'+encodeURIComponent(entry.id)));
 if(target!==job)return;
 const c=p.fields.find(c=>c.field===entry.field)||p.fields[0],d=c.detail,h=d.history[0];
 selected={product:p,c};
 const quotes=d.candidates;
 const ev=d.evidence||c.original_quote||quotes.find(x=>x.value===c.previous_version)?.evidence||quotes.find(x=>x.evidence)?.evidence;
 const origins=d.provenance.map(nice).join(' · ')||'No selected candidate';
 const evidenceButton=(e,id)=>e?btn('locate','Show '+(e.source==='input_title'?'title':'description')+' ['+e.start+', '+e.end+')','search','link',`data-ref="${id}"`):'';
 modal(c.field,`<div class="line">${badge(c.status,c.status==='verified'?(recorded()?'Matched':'Source checked'):null)}<span class="subtle">SKU ${esc(p.id)}</span></div><h3>${esc(p.title)}</h3>
 ${recorded()&&c.previous_version&&c.previous_version!==c.original?pair('Original extractor · '+esc(nice(c.previous_result)),shown(c.previous_version)):''}
 <div class="compare"><div><small>${esc(c.original_source)}</small><b>${shown(c.original)}</b>${evidenceButton(c.original_quote,'draft')}</div>${I('next')}<div><small>SpecProof · ${esc(c.review_status)}</small><b>${shown(c.value)}</b>${evidenceButton(d.evidence,'final')}</div></div>
 ${msg(esc(c.reason),c.status==='verified'?'good':'')}
 ${c.reference?pair('Frozen reference',esc(c.reference==='n/a'?'Absent':c.reference)):''}
 ${pair('Draft assessment',esc(labels[c.original_check]||nice(c.original_check)))}${pair('Confidence',pct(c.confidence))}
 ${pair('Extractor support',esc(origins))}
 ${p.review.checks?.[c.field]?comparison(p.review,c.field,c.value):''}
 <h3>Source evidence</h3><div id="sourceText" class="source">${highlight(p.source,ev)}</div>
 <h3>Field association</h3>
 ${quotes.length?quotes.map((q,i)=>`<div class="alternative"><div><b>${esc(q.value)}</b>${evidenceButton(q.evidence,i)}</div><span>${esc(nice(q.check))} · ${pct(q.confidence)} · ${esc(q.provenance.join(', '))}</span><span>${esc(q.roles.join(', '))}</span></div>`).join(''):'<p>No extraction candidate passed to the selector.</p>'}
 <h3>Correction history</h3>${pair('Initial protected candidate',shown(h.before))}${pair('Best proposal',shown(h.proposed))}${pair('Preflight selection',shown(h.preflight))}
 ${pair('Evidence lock',h.locked?'Protected':'Not locked') }${pair('Model vote',h.review?esc(h.review.choice||'Abstain'):'No vote') }
 ${pair('Resolution',badge(c.action))}${pair('Final stored value',shown(h.after))}
 ${c.regression?msg('This change lost a previously correct span-ranker match.','bad'):''}
 <details><summary>Journal and verification checks</summary>${code({events:p.journal,checks:p.assessments,reference:p.reference_checks})}</details>
 ${!recorded()&&!p.withdrawn?btn('withdraw','Withdraw product revision','recovery','redbtn'):''}`,true)
}

const defaultFields=['Brand','Color(s)','Manufacturer Stock Number','Pack Quantity','Page Yield'];
const scenarios=[
 ['Straightforward','Brookline - Toner Cartridge 2-Pack - Cyan','Manufacturer model: BL-454. Yields up to 1,500 pages.'],
 ['Missing details','Brookline - Toner Cartridge','Designed for the home office.'],
 ['Conflicting counts','Elm - Printer Ink 2-Pack - Red','Current retail pack quantity: 5 units. Prints 420 pages.'],
 ['Hallucinated claim','Northfield - Ink Cartridge 2-Pack - Cyan','Yields up to 450 pages. Compatible with printer PR-4500.',{'Color(s)':'Black','Pack Quantity':'6-Pack','Page Yield':'3000'}],
 ['Interrupted workflow','Parkside - Printer Ink 4-Pack - Black','Yields up to 800 pages. Manufacturer model: PS-802.']
];
let form={category:'Office Products',id:'sample-01',name:'Catalog review',title:'',description:'',claims:'',fields:defaultFields,model:'local',kill:false,hosted:false,example:-1};
let batch=null,preview=null,requestKey=null;
function capture(){
 if(!$('#verifyForm'))return;
 for(const k of ['category','id','name','title','description','claims'])form[k]=$('#f_'+k).value;
 for(const k of ['kill','hosted'])form[k]=$('#f_'+k).checked;
 form.fields=$$('[name=field]:checked').map(x=>x.value)
}
function fieldOptions(){
 return cfg.schemas[form.category].map(k=>`<label class="toggle"><input type="checkbox" name="field" value="${esc(k)}" ${form.fields.includes(k)?'checked':''}>${esc(k)}</label>`).join('')
}
function example(i){
 const [name,title,description,claims]=scenarios[i];
 form={...form,category:'Office Products',fields:defaultFields,title,description,claims:claims?JSON.stringify(claims,null,2):'',example:i,kill:i===4,id:'sample-0'+(i+1),name,hosted:false};
 batch=null;preview=null;requestKey=null;render()
}
function playground(){
 const built=scenarios.map((x,i)=>btn('example',x[0],'',form.example===i?'tinted':'',`data-index="${i}"`)).join('');
 return header('Supplier playground','Supply source evidence and check the claims that belong to this product.')+
 `<section class="samples"><div class="line"><b>Constructed examples</b><span class="subtle">Editable inputs · real execution</span></div><div class="row">${built}${btn('regression','Protected correction ↗','','link')}</div></section>
 <form id="verifyForm"><div class="playgrid">
 <div class="panel pad">
 <div class="line"><h2>Source material</h2><label class="btn upload">${I('download')} Import file<input type="file" id="upload" accept=".txt,.json"></label></div>
 <p>UTF-8 text or JSON array · up to 25 products · 200 KB. ${btn('sampleFile','Download schema example','','link')}</p>
 ${batch?msg(esc(batch.length)+' products loaded. Individual row settings will be used. '+btn('clearBatch','Remove file','close','link')):''}
 <div ${batch?'hidden':''}>
 <div class="two"><label>Product ID<input id="f_id" maxlength="60" value="${esc(form.id)}"></label><label>Category<select id="f_category">${opt(Object.fromEntries(Object.keys(cfg.schemas).map(k=>[k,k])),form.category)}</select></label></div>
 <label>Product title<input id="f_title" maxlength="400" value="${esc(form.title)}" placeholder="Paste the original listing title"></label>
 <label>Product description<textarea rows="5" id="f_description" maxlength="1600" placeholder="Include specifications, units and packaging details…">${esc(form.description)}</textarea></label>
 <details ${form.claims?'open':''}><summary>Existing AI claims <span class="muted"> · optional JSON</span></summary>
 <p>Values supplied here replace the corresponding draft values for comparison. They never serve as source evidence.</p>
 <textarea id="f_claims" aria-label="Existing AI claims" rows="4" placeholder='{"Brand":"Example"}'>${esc(form.claims)}</textarea></details>
 <details><summary>Extraction fields <span id="fieldCount">· ${form.fields.length} selected</span></summary><div class="row">${btn('allFields','Select all','','link')}${btn('clearFields','Clear','','link')}</div><div id="fieldOptions">${fieldOptions()}</div></details></div>
 ${batch?code(batch.map(r=>r.id+' · '+r.input_title)):''}</div>
 <div class="panel pad"><h2>Run settings</h2>
 <label>Run name<input id="f_name" maxlength="64" value="${esc(form.name)}"></label>
 <strong>Evidence first</strong>
 <p id="modelInfo">${modelHelp()}</p>
 <label class="toggle"><input type="checkbox" id="f_kill" ${form.kill?'checked':''}>Interrupt after staging</label>
 <p>Stop the Omega worker after commit and automatically resume from its checkpoint.</p>
 <label class="toggle"><input type="checkbox" id="f_hosted" ${form.hosted?'checked':''} ${cfg.hosted?'':'disabled'}>Future AGI hosted evaluation</label>
 <p>${cfg.hosted?'Sends trace metadata and the first product’s source and selected values to Future AGI. Use public or de-identified data only.':'No credentials configured. FI checks and traces will stay local.'}</p>
 <div class="stack"><button class="primary" type="submit">${I('play')}Run verification</button>${btn('preview','Preview local baseline','stack')}</div>
 <div id="formError" role="alert"></div></div></div></form>
 <div id="preview">${preview?previewContent():''}</div>`
}
function modelHelp(){return 'Protect explicit specifications. Investigate gaps with learned spans. Require source and regression checks before export.'}
function payload(){
 capture();let rows=batch;
 if(!rows){
  if(!form.title.trim())throw Error('Enter a product title or select an example.');
  if(!form.fields.length)throw Error('Select at least one extraction field.');
  let claims={};if(form.claims.trim()){try{claims=JSON.parse(form.claims)}catch{throw Error('Existing claims must be a valid JSON object.')}}
  rows=[{id:form.id,input_title:form.title,input_description:form.description,category:form.category,fields:form.fields,claims}]
 }
 return {name:form.name,rows,model:'local',interrupt_after_stage:form.kill,hosted:form.hosted}
}
function previewContent(){return panel('Local baseline · unverified',`<div class="pad smallpad">${preview.products.map(x=>`<b>${esc(x.id)}</b>${code(x.values)}`).join('')}</div>`)}
async function sendForm(previewOnly){
 const f=$('#verifyForm');$('#formError').textContent='';
 try{
  const data=payload();f.querySelectorAll('button').forEach(x=>x.disabled=true);
  $('#formError').classList.add('working');$('#formError').textContent=previewOnly?'Extracting the learned baseline…':'Saving run…';
  if(previewOnly){
   preview=await api('/api/baseline',{rows:data.rows});
   $('#preview').innerHTML=previewContent();$('#preview').scrollIntoView({block:'nearest'});$('#formError').textContent='';
  }else{
   const sig=JSON.stringify(data);
   if(requestKey?.sig!==sig)requestKey={sig,key:crypto.randomUUID()};
   const out=await api('/api/runs',data,requestKey.key);requestKey=null;job=out.id;mode='live';filter={};search='';offset=0;form.hosted=false;
   go('monitor')
  }
 }catch(e){if($('#formError'))$('#formError').textContent=e.message}
 finally{f.querySelector('#formError')?.classList.remove('working');f.querySelectorAll('button').forEach(x=>x.disabled=false)}
}
async function upload(fileObj){
 if(!fileObj)return;
 capture();
 if(fileObj.size>204800||!/\.(txt|json)$/i.test(fileObj.name))throw Error('Only .txt and .json files up to 200 KB are accepted.');
 const raw=new TextDecoder('utf-8',{fatal:true}).decode(await fileObj.arrayBuffer());
 if(raw.includes('\0'))throw Error('Binary documents are unsupported.');
 if(/\.json$/i.test(fileObj.name)){
  const parsed=JSON.parse(raw);
  if(!Array.isArray(parsed)||parsed.length<1||parsed.length>25||parsed.some(x=>!x||typeof x.id!=='string'||typeof x.input_title!=='string'))throw Error('Use an array of 1–25 products with string IDs and titles.');
  batch=parsed
 }else{
  const [title,...rest]=raw.trim().split(/\r?\n/);if(title.length>400||rest.join('\n').length>1600)throw Error('The first line must fit 400 characters and remaining text 1,600.');
  batch=null;form.title=title;form.description=rest.join('\n');form.claims=''
 }
 form.example=-1;form.hosted=false;preview=null;render();notify('Source loaded. Review it before running.')
}
const stepName={queue:'Input saved',prepare:'Preparing engine',ready:'Engine ready',start:'Omega started',extract:'Extraction',evidence:'Evidence retrieval',review:'Dispute review',arbitration:'Model arbitration',repair:'Verification and correction',conflict:'Conflict detection',decision:'Correction decision',stage:'Transactional staging',verify:'Independent evaluation',readback:'Readback verified',complete:'Workflow completed',interrupted:'Worker interrupted',resume:'Checkpoint resumed',retry:'Retry',withdraw:'Revision withdrawn',control:'Operator control',error:'Execution error',escalation:'Escalation'};
function timeline(events){
 return `<div class="timeline">${events.map((e,i)=>`<details class="${esc(e.step)}"><summary><time>${new Date(e.at*1000).toISOString().slice(11,23)}</time><b>${esc(stepName[e.step]||nice(e.step))}</b><span>${esc(e.detail)}</span></summary><div class="eventinfo">${esc(stamp(e.at))} · event ${i+1}${i?' · '+sec(e.at-events[i-1].at)+' after previous event':''}${code(e)}</div></details>`).join('')}</div>`
}
function flowPanel(){
 const done=run.state==='done', stages=['extract','review','repair','stage','verify'];
 return `<div class="flow">${stages.map((name,i)=>{
 const ok=run.completed.includes(name),started=run.events.some(e=>e.step===name);
 return `<div class="${ok?'passed':started?'progress':''}"><span>${ok?I('check',16):i+1}</span>${['Extract','Review','Correct','Stage','Verify'][i]}</div>`}).join('')}</div>
 <div class="runSummary">${badge(run.state)}<b>${run.verified_items} / ${run.total} products checked</b><span class="muted">${run.finished?'Elapsed '+sec(run.finished-run.created):esc(run.events.at(-1)?.detail||'Queued')}</span></div>
 ${run.failure?msg(esc(run.failure),'bad'):''}`
}
function monitor(){
 const actions=run.state==='running'?btn('interrupt','Interrupt worker','pause','redbtn',run.stop_requested?'disabled':''):run.state==='error'?btn('retry','Retry checkpoint','refresh','primary'):run.state==='done'?btn('claims','Inspect output','next','primary'):'';
 return header('Agent monitor',recorded()?'Recorded Omega workflow. Event times are from the original execution.':'The monitor reads durable workflow events as they are written.',actions)+context()+
 panel(esc(run.name),flowPanel(),btn('recovery','Recovery','recovery','link'))+
 panel('Execution events · UTC',timeline(run.events),`<span class="subtle">${recorded()?'Recorded history':run.state==='done'?'Saved history':'Checking for updates'}</span>`)+
 (run.state==='done'?`<div class="row end">${file(route('/outputs'),recorded()?'Reference matches JSON':'Source-checked JSON')}${recorded()?'':file(route('/catalog'),'Review queue')+'<button data-act="readyFeed">Export ready catalog</button><span id="feedStatus" role="status"></span>'}${file(route('/audit'),'Full audit')}</div>`:'')
}

function recovery(){
 const alerts=run.events.filter(e=>['interrupted','retry','resume','error','withdraw','warning','degraded','control'].includes(e.step));
 const rows=fields.filter(c=>c.action==='reject'||c.action==='rollback'||c.status==='withdrawn');
 return header('Recovery','Checkpoints, retried effects and reversible changes.',btn('monitor','Agent monitor','monitor'))+context()+
 `<section class="kpis">${kpi('Interruptions',run.events.filter(e=>e.step==='interrupted').length,'Omega process stops','pause')}
 ${kpi('Retries',run.events.filter(e=>e.step==='retry').length,'Worker and job restarts','recovery')}
 ${kpi('Staged products',run.count,run.duplicates+' duplicate rows','stack')}
 ${kpi('Withdrawals',run.withdrawals,'Whole product revisions','alert')}</section>`+
 panel('Durable checkpoint',flowPanel()+`<div class="pad smallpad">${pair('Completed nodes',esc(run.completed.join(' → ')||'Waiting for first checkpoint'))}${pair('Job ID','<code>'+esc(run.workflow_id||run.id)+'</code>')}</div>`)+
 panel('Recovery history · UTC',alerts.length?timeline(alerts):no('No recovery events','Start a new run with “Interrupt after staging” enabled.',newRun()))+
 panel('Protected, rolled back or withdrawn fields',rows.length?table(rows)+`<div class="caption">Showing ${Math.min(rows.length,6)} of ${rows.length}. Open any field for its journal.</div>`:no('No rejected changes or withdrawals'),btn('rejects','Review rejected changes','right','link'))
}
function traceBlock(title,trace,receipt){
 if(!trace)return '';
 return `<div class="trace"><div class="line"><b>${title}</b>${badge(receipt||'pending')}</div><div class="line"><code>${esc(trace)}</code>${btn('copy','','copy','square',`aria-label="Copy trace ID" data-text="${esc(trace)}"`)}</div></div>`
}
function evaluations(){
 const samples=products.filter(p=>p.assessments.grounding.status!=='outside_sample'),fi=run.fi;
 const checks={readback:'Journal readback',schema:'Output schema',evidence:'Evidence checks'};
 const names={correctness:'All labels correct',sufficiency:'No wrong fills',non_regression:'Ranker matches retained',correction:'All changed fields correct'};
 const failed=recorded()&&job==='retrospective'?bench.old:null;
 return header('Future AGI evaluations','Inspect trace receipts, evidence checks and sampled hosted judgments.',file(route('/audit'),'Audit JSON'))+context()+
 `<div class="two">${panel('Trace history',`<div class="pad smallpad">${traceBlock('Omega workflow',run.trace,run.receipt)}${fi?traceBlock('Reference evaluation',fi.trace,fi.receipt):''}
 <p>Evidence · ${recorded()?'Recorded study':run.hosted?'Live hosted run':'Live local SDK'}</p><p>Confirmed means Future AGI returned the matching trace ID. A receipt does not grade the product.</p>
 ${cfg.hosted&&run.receipt==='confirmed'?btn('receipt','Check hosted receipt','refresh'):''}
 <div id="traceResult" role="status"></div></div>`)}
 ${panel('Local SDK checks',`<div class="pad smallpad">${Object.entries(checks).map(([k,n])=>pair(n,products.filter(p=>p.assessments[k]?.score===1).length+' / '+products.length)).join('')}
 ${fi?Object.entries(names).map(([k,v])=>pair(v,fi[k].passed+' / '+fi[k].measured)).join(''):'<p>Label-based accuracy and regressions require independent annotations.</p>'}
 <p>FI JSON schema and equality checks. Correction quality excludes unchanged products.</p></div>`)}</div>
 ${panel('Hosted groundedness · Turing Flash',`<div class="pad smallpad">${samples.length?samples.map(p=>{
 const g=p.assessments.grounding;
 const q=p.quality,grade=t=>t?.status==='measured'?t.score+' / 1':nice(t?.status||'unavailable');
 const before=q?.before_grounding;
 const quality=q?.preflight?'<h3>Correction check</h3>'+pair('Required claims · local SDK',grade(q.preflight)+' → '+grade(q.postflight))+pair('Protected values kept · local SDK',grade(q.regression))+
 pair('Hosted grounding · before and after',grade(before)+' → '+grade(g))+
 '<p>'+esc(before?.reason||'No initial hosted grade.')+'</p>':'';
 return `<article class="grade"><div class="line"><b>${esc(p.title)}</b>${badge(g.score===1?'verified':g.score===0?'error':'blank',g.status==='measured'?'Score '+g.score+' / 1':nice(g.status))}</div>${quality}<p>${esc(g.reason||g.error||'No hosted grade was returned for this item.')}</p>${btn('product','Inspect product','right','link',`data-sku="${esc(p.id)}"`)}</article>`}).join(''):'No measured sample.'}
 ${failed?`<article class="grade"><h3>Original extractor · glassware classified as flavored</h3>${traceBlock('Original extractor recheck',failed.trace,failed.receipt)}${badge('error','Score '+failed.evaluation.score+' / 1')}<p>${esc(failed.evaluation.reason)}</p>${btn('glass','Compare corrected claim','right','link')}</article>`:''}
 <p>Hosted evaluation is sampled. Only the listed results were requested for this run.</p></div>`)}
 ${recorded()?panel('Regression review',`<div class="pad smallpad">${pair('Lost correct ranker fields',String(fields.filter(c=>c.regression).length))}${pair('Final fills on absent labels',String(fields.filter(c=>c.status==='unsupported').length))}
 ${btn('losses','Inspect lost fields','next','link')}${job!=='retrospective'?btn('failure','Open historical grounding failure','next','link'):''}</div>`):''}`
}
function grid(head,rows){
 return `<div class="scroll" tabindex="0"><table><thead><tr>${head.map(t=>'<th>'+esc(t)+'</th>').join('')}</tr></thead><tbody>${rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
}
function matchedSummary(){
 const {natural:n,challenge:s,titles:t,retrospective:w}=trial.matched;
 const a=n.methods,b=s.methods,d=t.methods;
 const pct2=v=>Number.isFinite(v)?v.toFixed(2)+'%':'—';
 const avoided=b.qwen.absent_fills-b.checked.absent_fills;
 const reduction=b.qwen.absent_fills?100*avoided/b.qwen.absent_fills:null;
 const tile=(caption,value,detail)=>`<div><span>${caption}</span><strong>${value}</strong><p>${detail}</p></div>`;
 const row=(name,set)=>[name,num(set.products),pct2(set.methods.guarded.f1),pct2(set.methods.consensus.f1),pct2(set.methods.suggestions.f1),pct2(set.methods.checked.f1),num(set.methods.checked.absent_fills)];
 return `<section class="replay" aria-label="Matched replays">
 <h2>What changed under the same checks?</h2>
 <div class="evidenceRow">
 ${tile('Natural listings · field F1',pct2(a.checked.f1),num(n.products)+' Best Buy listings, five fields each. Guarded rules scored '+pct2(a.guarded.f1)+'.')}
 ${tile('Stress test · fewer absent fills',pct2(reduction),num(b.qwen.absent_fills)+' from raw Qwen fell to '+num(b.checked.absent_fills)+' after checks on '+num(s.products)+' altered listings.')}
 ${tile('Title-only suggestions · F1',pct2(d.suggestions.f1),num(t.products)+' previously scored titles. Checked fields reached '+pct2(d.checked.f1)+' F1 at '+pct2(d.checked.coverage)+' coverage.')}
 </div>
 <p>Historical replay on separate datasets. An absent fill is a claim for a field marked absent. Missing labels in the title study remain unknown.</p>
 ${grid(['Same-input replay','Products','Guarded F1','Recorded hybrid F1','Suggestions F1','Checked F1','Absent fills after checks'],[row('Natural',n),row('Stress',s),row('WDC-PAVE',w)])}
 <p>On WDC-PAVE the original extractor reached ${pct2(w.methods.specproof.f1)} F1 with ${num(w.methods.specproof.absent_fills)} absent fills. Suggestions never authorize an export. Separate datasets cannot be pooled.</p>
 </section>`
}
function benchmarkSummary(){
 const r=trial,m=r.methods,fmt=v=>v==null?'—':v.toFixed(2)+'%';
 const names={proposal:'SpecProof · proposed',specproof:'SpecProof · source checks',draft:'Guarded draft',ensemble:'Typed / title / dictionary',prefix:'First word + color',segment:'Title segment + color',dictionary:'Dictionary',typed:'Typed evidence',ranker:'Learned ranker',sequence:'Sequence tags'};
 return panel('Frozen title study',`<div class="pad smallpad">
 <p>${num(r.products)} held-out US titles · ${num(r.fields)} requested attributes · structured catalog references. Missing labels stay unknown. Proposals include unverified title hints. Source checks trade coverage for higher precision. No extraction advantage was established.</p>
 ${grid(['Method','Precision','Recall','F1','Wrong','Unlabeled fills'],Object.keys(names).map(k=>[names[k],fmt(m[k].precision),fmt(m[k].recall),fmt(m[k].f1),num(m[k].wrong),num(m[k].unknown_fills)]))}
 <p>Source-checked output · paired 95% interval versus the best rules, in F1 points · ${esc(r.interval.join(' to '))}. The extraction check excludes hosted grading and workflow overhead.</p>
 ${file('/api/benchmark','Results JSON')}${file('/api/files/BENCHMARK_RESULTS.md','Study report')}</div>`)
}
function lab(){
 const b=bench,methods={...b.methods,guarded:b.guarded},ours=methods.consensus,x=methods[compare],ch=x.paired;
 const names=Object.keys(methodNames),base=names.filter(k=>!k.startsWith('no_')),abl=names.filter(k=>k.startsWith('no_'));
 const perf=keys=>grid(['Method','Absent fills','Wrong present','Precision','Recall','F1','Perfect products'],keys.map(k=>{
 const m=methods[k];return [k==='consensus'?'<b>Historical hybrid</b>':methodNames[k],num(m.unsupported),num(m.different),pct(m.precision),pct(m.recall),'<b>'+(m.f1*100).toFixed(2)+'%'+'</b>',num(m.perfect)+' / '+num(b.n)]}));
 const chart=(title,values,cls)=>`<div class="barChart"><b>${title}</b>${[compare,'consensus'].map((key,i)=>`<div class="barLine"><span>${methodNames[key]}</span><meter class="${i?cls:''}" value="${values[i]}" max="${Math.max(...values,1)}"></meter><strong>${num(values[i])}</strong></div>`).join('')}</div>`;
 return header('Research lab','Field scores measure extraction. Only complete records can qualify for export.')+matchedSummary()+benchmarkSummary()+'<h2>Historical evidence</h2>'+
 `<div class="filters">${picker()}<label class="inline">Compare with <select id="method">${opt(Object.fromEntries(base.filter(k=>k!=='consensus').map(k=>[k,methodNames[k]])),compare)}</select></label></div>
 ${msg((job==='natural'?'Historical Best Buy sample · 5 scored fields per product.':job==='challenge'?'Separate controlled stress test · 12 products per perturbation, 5 scored fields.':'Previously evaluated WDC-PAVE products · historical diagnostic, no blind-test claim.')+' '+num(b.n)+' products · '+num(b.fields)+' field decisions.')}
 <div class="two">
 ${panel('Matched comparison',`<div class="pad smallpad">${chart('Unsupported claims · lower is better',[x.unsupported,ours.unsupported],'barGood')}${chart('Correct values',[x.correct,ours.correct],'barGood')}</div>`)}
 ${panel('What changed?',`<div class="pad smallpad">${pair('Previously correct values kept',num(ch.retained))}${pair('Lost correct values',num(ch.lost))}${pair('Gained correct values',num(ch.gained))}${pair('New absent fills',num(ch.new_unsupported))}${pair('Paired F1 change · 95% CI',ch.ci95.f1.map(pct).join(' to '))}</div>`,btn('claims','Inspect fields','next','link'))}</div>
 ${panel('Quality and product performance',perf(base)+'<div class="caption">* Guarded rules were added after testing. Perfect products match every annotated field, including blanks.</div>')}
 ${panel('Ablations',perf(['consensus',...abl])+`<div class="caption">Conditional replays reuse eligible model responses. Qwen advice changed ${b.edited_by_llm} scored fields.</div>`)}
 <div class="two">${panel('Accuracy vs coverage',grid(['Threshold','Kept','Coverage','Accuracy'],b.coverage_curve.map(r=>[r.threshold,num(r.n),pct(r.coverage),pct(r.accuracy)])))}
 ${panel('Usage and latency',grid(['Method','Calls','Tokens','Time'],base.map(k=>{const r=k==='guarded'?b.guarded:b.resources[k];return [methodNames[k],r.calls,num(r.tokens),sec(r.summed_ms/1000)]}))+`<div class="caption">Summed computation times can overlap. Local model API fees were $0. Hardware, power and hosted charges are unknown.</div>`)}</div>
 ${panel('Historical transfer study · OA-Mine',`<div class="pad smallpad"><p>${external.products} titles, ${Object.keys(external.category_maps).length} categories. The native schema accepted ${external.native_accepted}. Manual mapping retained ${external.methods.specproof.annotated} of ${external.original_positive_fields} positive labels. The adapted dictionary used ${external.training_count} training titles. SpecProof used its existing models.</p></div>`+
   grid(['Method','Correct','Wrong','Missed','Unlabeled fills','F1'],Object.entries(external.methods).map(([name,r])=>[nice(name),r.match,r.wrong,r.miss,r.extra,(r.f1*100).toFixed(2)+'%']))+
   `<div class="caption">Unlabeled fills count against precision here. They may be valid. Qwen changed ${external.advice_changed} field(s) across ${external.selective_calls} calls and gained ${external.methods.no_advice.gained_by_specproof} correct values. Omega verified ${external.verified} after interruption with ${external.duplicate_rows} duplicate rows. This is workflow integrity, not extraction accuracy.</div>`,file('/api/transfer','Download scores'))}
   ${panel('Protocol and data sources',`<div class="pad smallpad"><p>Frozen selection thresholds · 5,000 paired product bootstrap samples. Accuracy here is exactness among retained values. A wrong present value counts against both precision and recall.</p>
 <p><a href="https://github.com/BestBuyAPIs/open-data-set" target="_blank" rel="noreferrer">Best Buy CC0 catalog ↗</a> · <a href="https://webdatacommons.org/structureddata/wdc-pave/" target="_blank" rel="noreferrer">WDC-PAVE ↗</a></p>
 <p>New references used supplier metadata and source annotations without human adjudication. The two new cohorts each omit one singular page-yield label. Sensitivity results are separate. The narrow catalog template favors structural rules. See the separate transfer study for other product categories.</p>
 <div class="row">${['EVIDENCE_INDEX.md','BENCHMARK_RESULTS.md','sensitivity.json',job+'.scores.json',job+'.predictions.jsonl',job+'.fi.jsonl'].map(n=>file('/api/files/'+n,n)).join('')}</div></div>`)}`
}
function developer(){
 const host=cfg.api_origin,example={name:'API check',rows:[{id:'part-01',input_title:'Ridge - Toner 2-Pack - Cyan',input_description:'Rated for 450 pages.',fields:defaultFields,claims:{'Color(s)':'Black'}}]};
 const snippet=`import os, time, requests, uuid
s = requests.Session()
s.headers['Authorization'] = 'Bearer ' + os.environ['SPECPROOF_API_KEY']
api = '${host}/api/runs'
payload = ${JSON.stringify(example,null,2)}
start = s.post(api, json=payload, headers={'Idempotency-Key': str(uuid.uuid4())}, timeout=30)
start.raise_for_status()
url = api + '/' + start.json()['id']
for _ in range(480):
    status = s.get(url, timeout=15)
    status.raise_for_status()
    state = status.json()['state']
    if state == 'done':
        break
    if state == 'error':
        raise RuntimeError(status.json()['failure'])
    time.sleep(2)
else:
    raise TimeoutError(url)
for resource in ['outputs', 'audit']:
    data = s.get(url + '/' + resource, timeout=45)
    data.raise_for_status()
    print(data.json())`;
 saved.snippet=snippet;
 return header('Developer API','Connect a catalog pipeline to the verification engine.',file('/api/openapi.json','OpenAPI 3.1'))+
 panel('Authentication',`<div class="pad smallpad"><p>Send an Authorization header with a Bearer key. The server reads SPECPROOF_API_KEY. Local desktop startup creates a private <code>api.key</code> in the state directory if no key was configured. Keys are never shown here.</p><p>POST requests to create a run require a fresh Idempotency-Key. Reusing the same key and body returns the original run.</p>${pair('Base URL','<code>'+esc(host)+'/api</code>')}</div>`)+
 panel('Create a run and export results',code(snippet),btn('snippet','Copy Python','copy'))+
 panel('Endpoints',grid(['Method','Path','Operation'],[['POST','/baseline','Preview the span ranker'],['POST','/runs','Submit claims, fields and source evidence'],['GET','/runs/{run}','Read events and checkpoints'],['GET','/runs/{run}/products/{sku}','Inspect a decision and its journal'],['GET','/runs/{run}/outputs','Read active verified outputs'],['GET','/runs/{run}/audit','Export full histories'],['POST','/runs/{run}/interrupt','Stop the Omega worker'],['POST','/runs/{run}/retry','Resume a failed job'],['POST','/runs/{run}/products/{sku}/withdraw','Withdraw a revision']].map(([m,p,d])=>[m,'<code>'+p+'</code>',d])))+
 panel('Supported field schemas',`<div class="pad smallpad">${Object.entries(cfg.schemas).map(([k,v])=>`<details><summary>${esc(k)} · ${v.length}</summary><p>${esc(v.join(' · '))}</p></details>`).join('')}</div>`)
}

function render(){
 const m=$('#main');if(!m)return;
 if(page==='playground'){m.innerHTML=playground();return}
 if(page==='api'){m.innerHTML=developer();return}
 if(!run){m.innerHTML=emptyWorkspace();return}
 if(run.state!=='done'&&!['recovery','monitor'].includes(page)){m.innerHTML=monitor();return}
 m.innerHTML=({overview,claims:claimPage,monitor,evaluations,lab,recovery})[page]()
}
async function load(){
 const n=++ticket;clearTimeout(poll);$('#notice').textContent='';drawer.close();document.body.classList.remove('navOpen');
 const dest=location.hash.slice(1);page=Object.hasOwn(pages,dest)?dest:'overview';
 if(page==='playground'){mode='live';if(Object.hasOwn(groups,job))job='';filter={};offset=0;search=''}
 if(page==='lab'){mode='recorded';if(!Object.hasOwn(groups,job))job=labSet}
 if(mode==='recorded'&&!job)job='natural';
 shell();window.scrollTo(0,0);
 try{
  if(page==='impact'){impact($('#main'));return}
  if(page==='guide'){
   await mountGuide($('#main'),{api,esc,code,highlight,file,sec,active:()=>ticket===n,
     openJob:id=>{job=id;mode='live';search='';filter={};offset=0;go('claims')}});
   return
  }
  const r=await api('/api/runs');if(n!==ticket)return;
  runs=r.runs;
  if(!current()||current().mode!==mode)job=runs.find(r=>r.mode===mode)?.id||'';
  products=[];fields=[];run=null;
  if(!job||['api','playground'].includes(page)){render();return}
  if(recorded())labSet=job;
  const liveUpdate=async()=>{
    const data=await api(route());if(n!==ticket)return;
    if(run&&run.state===data.state&&run.events.length===data.events.length&&run.verified_items===data.verified_items&&run.completed.length===data.completed.length&&['queued','running'].includes(data.state)){poll=setTimeout(()=>liveUpdate().catch(err=>fail(err,n)),1000);return}
    const opened=$$('.timeline details[open]').map(x=>Array.from(x.parentNode.children).indexOf(x));
    run=data;
    if(run.state==='done'){
      if(page==='lab')[bench,external,trial]=await Promise.all([api('/api/research/'+job),api('/api/transfer'),api('/api/benchmark')]);
      else {
       const results=await api(route('/claims'));if(n!==ticket)return;
       products=results.products;fields=expand(products);
       if(page==='evaluations'&&job==='retrospective')bench={old:await api('/api/files/original-recheck.json')}
      }
    }
    if(n!==ticket)return;
    render();opened.forEach(i=>{const a=$$('.timeline details')[i];if(a)a.open=true});
    if(['queued','running'].includes(run.state)){
      poll=setTimeout(()=>liveUpdate().catch(err=>fail(err,n)),1000)
    }
  };
  await liveUpdate()
 }catch(e){fail(e,n)}
}
function fail(e,n){if(n===ticket&&$('#main'))$('#main').innerHTML=no('Unable to load this view',e.message,btn('reload','Retry','refresh')+newRun())}
async function boot(){
 try{cfg=await api('/api/config');await load()}
 catch(e){if(!$('#signin'))$('#root').innerHTML=no('Service unavailable',e.message,btn('reload','Retry','refresh'))}
}
async function action(el){
 const a=el.dataset.act;
 if(Object.hasOwn(pages,a)){if(a==='claims'){offset=0;search=''}go(a);return}
 switch(a){
  case 'menu':document.body.classList.toggle('navOpen');break;
  case 'logout':await api('/api/logout',{});login();break;
  case 'theme':setTheme(document.documentElement.dataset.theme==='dark'?'light':'dark');$('#theme').innerHTML=themeButton();break;
  case 'new':go('playground');break;
  case 'live':case 'recorded':capture();chooseMode(a);break;
  case 'filters':showFilters();break;
  case 'close':drawer.close();break;
  case 'reset':filter={};search='';offset=0;drawer.close();render();break;
  case 'next':case 'prev':offset+=a==='next'?14:-14;$('#claimTable').innerHTML=table(applyFilter(),true);$('#search').focus();break;
  case 'inspect':await inspect(el.dataset.key);break;
  case 'product':await inspect(null,el.dataset.sku);break;
  case 'readyFeed':{
    const target=route('/feed'),status=$('#feedStatus');
    try{
      const out=await api(target);
      if(!out.products?.length)throw Error('No complete rows are eligible.');
      const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));
      const link=document.createElement('a');link.href=u;link.download='SpecProof-catalog.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(u),1500);status.textContent=out.products.length+' product(s) exported';
    }catch(e){status.textContent=e.message}
    break
  }
  case 'locate':{const c=selected.c,t=el.dataset.ref;moveEvidence(t==='draft'?c.original_quote:t==='final'?c.detail.evidence:c.detail.candidates[+t].evidence);break}
  case 'definitions':modal('Metric definitions',`<p>Each requested, scored field counts once, including an appropriate blank. Matched values agree with the frozen reference. Live values pass source checks only. The denominator includes absent fields.</p>
  <p>A recorded unsupported draft fills an absent reference. An unlabeled draft is counted as unsupported if it lacks a trusted quote. An exact quotation can still describe the wrong property.</p>
  <p>Recorded corrections are changes from a wrong draft to a correct value or correct blank. Live changes with evidence have passed source gates only. Rejected replacements are attempts to override a protected ranker claim.</p>
  <p>Elapsed time is for the full job. Model calls and tokens include all usage for products matching the filters. Energy and hosted costs are unknown.</p>`);break;
  case 'example':capture();example(+el.dataset.index);break;
  case 'clearBatch':capture();batch=null;preview=null;render();break;
  case 'sampleFile':{
   const rows=[{id:'example-01',category:'Office Products',input_title:scenarios[0][1],input_description:scenarios[0][2],fields:defaultFields}];
   const u=URL.createObjectURL(new Blob([JSON.stringify(rows,null,2)],{type:'application/json'}));const l=document.createElement('a');l.href=u;l.download='specproof-input.json';l.click();setTimeout(()=>URL.revokeObjectURL(u),1000);break}
  case 'allFields':case 'clearFields':$$('[name=field]').forEach(x=>x.checked=a==='allFields');capture();$('#fieldCount').textContent='· '+form.fields.length+' selected';break;
  case 'preview':await sendForm(true);break;
  case 'interrupt':case 'retry':el.disabled=true;await api(route('/'+a),{});await load();break;
  case 'withdraw':{
    const id=selected.product.id;
    modal('Withdraw product revision',`<p>This appends a permanent withdrawal to the journal. All fields for ${esc(id)} will be excluded from active outputs.</p><form id="revoke"><label>Reason<input name="reason" maxlength="250" required></label><button class="redbtn">Confirm withdrawal</button></form>`);
    $('#revoke').onsubmit=async e=>{e.preventDefault();try{await api(route('/products/'+encodeURIComponent(id)+'/withdraw'),{reason:e.target.elements.reason.value});drawer.close();await load();notify('Product revision withdrawn.')}catch(error){notify(error.message,true)}};break}
  case 'receipt':{el.disabled=true;try{const r=await api(route('/trace'),{});$('#traceResult').textContent='Current readback · '+r.receipt}finally{el.disabled=false}break}
  case 'copy':case 'snippet':await navigator.clipboard.writeText(a==='snippet'?saved.snippet:el.dataset.text);notify('Copied to clipboard');break;
  case 'regression':case 'failure':case 'glass':{
    const isReg=a==='regression';
    if(a!=='glass'){capture();job='retrospective';mode='recorded';filter={};offset=0;search='';history.pushState(null,'','#'+(isReg?'claims':'evaluations'));await load()}
    if(a!=='failure')await inspect(null,isReg?'15624966':'10576019',isReg?'Interface':'Flavor');break}
  case 'losses':case 'rejects':filter={status:a==='losses'?'regression':'reject'};offset=0;search='';go('claims');break;
  case 'reload':await boot();break;
 }
}
document.addEventListener('click',e=>{
 if(e.target.closest('.skip')){e.preventDefault();$('#main')?.focus();return}
 const el=e.target.closest('[data-act]');
 if(el){action(el).catch(err=>{el.disabled=false;notify(err.message,true)});return}
 if(e.target.closest('.nav')){capture();if(!['#overview','#claims'].includes(e.target.closest('.nav').hash)){offset=0;filter={};search=''}document.body.classList.remove('navOpen');if(e.target.closest('.nav').hash===location.hash)load()}
 if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close()
});
document.addEventListener('change',e=>{
 const t=e.target;
 if(t.id==='chooseRun'){job=t.value;filter={};search='';offset=0;load()}
 if(t.id==='method'){compare=t.value;render()}
 if(t.id==='f_category'){capture();form.fields=cfg.schemas[form.category];preview=null;render()}

 if(t.name==='field'){capture();$('#fieldCount').textContent='· '+form.fields.length+' selected'}
 if(t.id==='upload')upload(t.files[0]).catch(err=>{notify(err.message,true);t.value=''})
});
document.addEventListener('input',e=>{
 if(e.target.id==='search'){search=e.target.value;offset=0;$('#claimTable').innerHTML=table(applyFilter(),true)}
 if(e.target.closest('#verifyForm')){preview=null;$('#preview').replaceChildren()}
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')document.body.classList.remove('navOpen')
});
document.addEventListener('submit',e=>{if(e.target.id==='verifyForm'){e.preventDefault();sendForm(false)}});
window.addEventListener('hashchange',()=>{if(cfg)load()});
boot();
