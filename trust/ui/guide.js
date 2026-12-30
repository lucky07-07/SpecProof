// No timed transitions. Stored findings use archived evidence. Live progress is read from the job.
const stages=['The claim','Two decisions','Future AGI','Live catalog'];
const example={title:'Alpine - Toner Cartridge 4-Pack - Magenta',description:'Yields up to 1,720 pages. Compatible with printer RT-832.',claims:'{"Color(s)":"Black","Page Yield":"832"}'};
const issues={contradiction:'Conflicting evidence',association:'Check field association',unsupported:'Unsupported draft',missing:'Missing evidence',recovered:'Filled missing field',withdrawn:'Withdrawn',supported:'Source matched'};
let form={...example,stop:true,checks:true};
let lastJob=sessionStorage.getItem('specproof-demo-job');
if(!/^[a-f0-9]{24}$/.test(lastJob||''))lastJob='';
let pending=null;
export async function mountGuide(root,ui){
 const {api,esc,code,file,sec,active,openJob}=ui;
 const saved=await api('/api/guide');
 if(!active())return;
 let step=0,version=0,working=false;
 const action=(id,title,primary=false)=>`<button type="button" class="${primary?'primary':''}" data-demo="${id}">${title}</button>`;
 const quote=(text,ev)=>{
   const chars=Array.from(text);
   if(!ev||chars.slice(ev.start,ev.end).join('')!==ev.quote)return esc(text);
   return esc(chars.slice(0,ev.start).join(''))+'<mark>'+esc(ev.quote)+'</mark>'+esc(chars.slice(ev.end).join(''))
 };
 const shift=(a,b)=>`<div class="gshift"><s>${esc(a||'Blank')}</s><span aria-hidden="true">→</span><strong>${esc(b||'Withheld')}</strong></div>`;
 const detail=(title,text)=>`<details class="gdeta"><summary>${title}</summary>${text}</details>`;
 const record=()=>`<span class="glabel">Recorded evidence</span>`;
 const line=(k,v)=>`<div class="pair"><span>${esc(k)}</span><b>${esc(v)}</b></div>`;
 function story(){
   const f=saved.flavor,ev=f.detail.candidates.find(q=>q.value===f.previous_version)?.evidence;
   return `${record()}<h1>What flavor is a rocks glass?</h1>
    <p class="gintro">The quotation was real. The relationship was wrong.</p>
    <section class="gsheet"><small>Supplier title · ${esc(saved.id)}</small>
      <blockquote>${quote(saved.title,ev)}</blockquote>
      <div class="gsplit"><div><small>Original extractor · Flavor</small><h2 class="gbad">${esc(f.previous_version)}</h2><p>The title contains the phrase. A literal search passes it.</p></div>
      <div><small>Source check · Flavor</small><h2 class="ggood">${esc(f.value||'Withheld')}</h2><p>The words describe the glass style. The agent found no flavor evidence.</p></div></div>
      ${detail('See the original decision',line('Raw Qwen draft',f.original||'Blank')+line('Original extraction',f.previous_result)+line('Current decision',f.reason))}
    </section>`
 }
 function decisions(){
  const stock=saved.stock,q=stock.detail.evidence,p=saved.protected,h=p.detail.history[0];
  return `${record()}<h1>When should a correction go through?</h1><p class="gintro">Two real decisions, with different risks for the catalog.</p>
  <section class="gsheet"><small>Corrected · Stock number · Separate Qwen run</small>
  ${shift(stock.original,stock.value)}
  <p class="gsrc">${quote(saved.source[q.source],q)}</p><p>The draft dropped a zero. The title supports the complete code at characters [${q.start}, ${q.end}).</p>
  </section><section class="gsheet"><small>Protected · Drive interface · Historical replay</small>
  ${shift(h.proposed,h.after)}<p class="gsrc">${esc(saved.drive)}</p>
  <p>${esc(h.reason)} The longer form may mean the same thing, but it fails the exact reference.</p>
  ${detail('Compare the proposed change',line('Earlier supported value',h.before)+line('Proposed replacement',h.proposed)+line('Decision',h.outcome)+line('Accepted reference',p.reference))}</section>`
 }
 function grades(){
  const tr=saved.trace;
  const control=saved.control;
  const role={correction:'First check','hosted-recheck':'Presentation','hosted-final':'Submission'};
  const traceList=saved.receipts.map(r=>`<li>
    <a target="_blank" rel="noreferrer noopener" href="https://github.com/lucky07-07/SpecProof/blob/main/submission/evidence/${encodeURIComponent(r.name)}.json">${esc(role[r.name])} ↗</a>
    <code>${esc(r.trace)}</code><strong>${esc(r.before)} → ${esc(r.after)}</strong>
    <span>${esc(r.receipt)}</span></li>`).join('');
  const fixes=control.catalog.review[0].checks.map(c=>`<div><small>${esc(c.field)}</small>${c.draft===c.selected?`<strong>${esc(c.selected)} kept</strong>`:shift(c.draft,c.selected)}</div>`).join('');
  return `${record()}<h1>Did the revised output pass?</h1>
  <p class="gintro">Future AGI graded the two saved glassware outputs. This checks the claims made. It does not measure missing specifications.</p>
  <section class="gsheet"><small>Turing Flash · Grounding recheck</small>
  <div class="gsplit">${Object.entries(saved.grades).map(([k,g])=>`<div><small>${k==='v1'?'Original extraction':'After evidence checks'}</small><h2 class="${g.score===1?'ggood':'gbad'}">${g.status==='measured'?esc(g.score)+' / 1':esc(g.status)}</h2><p>${esc(g.reason||g.error)}</p></div>`).join('')}</div>
  ${line('Recheck · '+saved.receipt,saved.recheck)}</section>
  <section class="gsheet"><small>Constructed cartridge · Separate hosted evaluation</small>
  <h2>Grounding score <span class="gbad">${esc(control.review.before_grounding.score)} / 1</span> → <span class="ggood">${esc(control.after.grounding.score)} / 1</span></h2>
  <div class="gchanges">${fixes}</div>
  ${detail('Read both evaluator explanations',`<p><b>Before</b> · ${esc(control.review.before_grounding.reason)}</p><p><b>After</b> · ${esc(control.after.grounding.reason)}</p>`)}
  ${detail('Inspect the correction and recovery',line('Provider receipt',control.receipt)+line('Trace ID',control.trace)+control.events.map(s=>line(s.step,s.detail)).join(''))}
  ${detail('Compare hosted receipts',`<p>These are separate runs on the same supplier record. The scores above come from the submission run. Each link opens a saved evaluator response and restart log.</p><ul class="greceipts">${traceList}</ul>`)}</section>
  <section class="gsheet"><small>Separate Omega trace · ${esc(tr.service)}</small>
  <p>${tr.spans.length} saved spans, including ${tr.spans.filter(x=>x.name==='specproof.stage').length} staging attempts. The next step runs locally on your own input.</p>
  ${detail('Inspect the hosted spans',line('Trace ID',tr.trace)+tr.spans.map(s=>line(s.name,s.start_time)).join(''))}</section>`
 }
 function setup(){
  return `<span class="glabel">Live · Evidence first</span><h1>Challenge the catalog agent</h1>
    <p class="gintro">Change the supplier text or the draft. A record needs a supported color, pack quantity and page yield to enter the feed.</p>
    <form class="gsheet" id="demoForm"><label>Supplier title<input name="title" required maxlength="400" value="${esc(form.title)}"></label>
    <label>Supplier description<textarea name="description" maxlength="1600" rows="2">${esc(form.description)}</textarea></label>
    <label>Existing claims · JSON<textarea name="claims" rows="2" maxlength="2100">${esc(form.claims)}</textarea></label>
    <label class="toggle"><input type="checkbox" name="checks" ${form.checks?'checked':''}>Include two editable test cases for conflicts and missing evidence</label>
    <details class="gdeta"><summary>Inspect the two extra inputs</summary>
      <label>Conflicting count<input name="conflict" maxlength="400" value="${esc(form.conflict??'Elm - Ink Cartridge 2-Pack - Cyan')}"></label>
      <label>Other quantity in the description<input name="other" maxlength="500" value="${esc(form.other??'Retail quantity: 8 units. Yields 2,100 pages.')}"></label>
      <label>Incomplete listing<input name="missing" maxlength="400" value="${esc(form.missing??'Oak - Ink Cartridge - Yellow')}"></label></details>
    <label class="toggle"><input type="checkbox" name="stop" ${form.stop?'checked':''}>Stop Omega after the write and test recovery</label>
    <p class="muted">The local workflow uses trained extraction, evidence rules and Future AGI SDK checks. It sends nothing to a storefront or a hosted judge.</p>
    <p role="alert" id="demofail" class="gbad"></p>
    <div class="row"><button type="submit" class="primary" ${pending?'disabled':''}>Run verification</button>${lastJob?action('latest','Open last run'):''}</div></form>`
 }
 function capture(){
    const f=root.querySelector('#demoForm');
    if(f)form={...Object.fromEntries(new FormData(f)),stop:f.elements.stop.checked,checks:f.elements.checks.checked}
 }
 function show(index){
  capture();step=index;version++;
  root.innerHTML=`<div class="guide"><div class="gsteps" role="group" aria-label="Demo steps">${stages.map((s,i)=>`<button data-demo="${i}" type="button" ${step===i?'aria-current="step"':''}>${i+1} · ${s}</button>`).join('')}</div>
  <div id="gcontent">${[story,decisions,grades,setup][step]()}</div>
  <div class="gfoot">${step?action(step-1,'Back'):''}${step<3?action(step+1,stages[step+1]+' →',true):''}</div></div>`;
  window.scrollTo(0,0);
 }
 function result(run,cat){
  const url='/api/runs/'+run.id;
  const restarted=run.events.filter(x=>x.step==='resume'||x.step==='start');
  const stops=run.events.filter(x=>x.step==='interrupted').length;
  const events=run.events.filter(e=>['start','stage','interrupted','retry','resume','verify','readback','complete'].includes(e.step));
  return `<span class="glabel">Live job · Completed · ${esc(run.id.slice(0,8))}</span>
   <h1>${cat.ready.length} ready for export · ${cat.held.length} held</h1><p class="gintro">Only complete, source-checked items enter the download. Nothing has been published.</p>
   <div class="row">${cat.ready.length?file(url+'/feed','Download ready catalog'):''}${file(url+'/audit','Full audit')                            }${action('inspect','Inspect fields')}${action('again','New task')}</div>
   <section class="gsheet"><small>Omega execution · ${sec(run.finished-run.created)}</small>
   <p>${run.verified_items} checked · ${stops} ${stops===1?'interruption':'interruptions'} · ${run.duplicates} duplicates · ${run.receipt==='local_only'?'Local checks only':esc(run.receipt)}</p>
   <div class="gpath">${restarted.map(e=>esc(e.detail)).join(' → ')}</div>
   ${detail('Check staging attempts and final readback',events.map(e=>line(new Date(e.at*1000).toISOString().slice(11,23),e.detail)).join(''))}</section>
   ${cat.review.map(r=>`<section class="gsheet"><div class="line"><b>${esc(r.id)}</b><strong class="${r.reasons.length?'gbad':'ggood'}">${r.reasons.length?'Hold for review':'Ready for export'}</strong></div>
   ${r.checks.map(c=>`<details class="gdeta"><summary><span>${esc(c.field)} · ${esc(issues[c.issue])}</span> <b>${esc(c.draft||'Blank')} → ${esc(c.selected||'Withheld')}</b></summary>
     <p>${esc(c.reason)}</p>${c.quote?line(c.quote.source+' ['+c.quote.start+', '+c.quote.end+')',c.quote.quote):''}</details>`).join('')}
   ${r.reasons.map(x=>`<p class="gbad">${esc(x)}</p>`).join('')}</section>`).join('')}
   ${cat.ready.length?detail('Preview the publication feed',code(cat.ready)):''}
   <div class="row"><button data-act="impact">Estimate review time</button><button data-act="lab">Compare baselines</button></div>`
 }
 async function follow(id){
  const n=++version;
  const target=root.querySelector('#gcontent');
  const current=()=>active()&&version===n;
  const url='/api/runs/'+id;
  target.innerHTML=`<span class="glabel">Live · Evidence first</span><h1>Checking supplier evidence</h1><div role="status" id="jobSummary">Reading job…</div><div id="jobControls"></div><div id="jobEvents"></div>`;
  window.scrollTo(0,0);
  const update=async()=>{
   if(!current())return;
   try{
    const run=await api(url);
    if(!current())return;
    if(run.state==='done'){
      const cat=await api(url+'/catalog');
      if(current())target.innerHTML=result(run,cat);
      return
    }
    root.querySelector('#jobSummary').textContent=run.state+' · '+run.verified_items+' of '+run.total+' checked';
    const controls=root.querySelector('#jobControls');
    if(run.state==='error')controls.innerHTML=`<p role="alert">${esc(run.failure||'Run failed')}</p>${action('retry','Retry checkpoint')}`;
    else if(run.state==='running'&&!controls.firstChild)controls.innerHTML=action('stop','Interrupt worker');
    root.querySelector('#jobEvents').innerHTML=`<section class="gsheet"><small>Latest event first · UTC</small>${run.events.slice(-10).reverse().map(e=>line(new Date(e.at*1000).toISOString().slice(11,23),e.detail)).join('')}</section>`;
    if(run.state!=='error')setTimeout(update,600)
   }catch(err){if(current())target.innerHTML=`<p role="alert">${esc(err.message)}</p>${action('latest','Reload job')}${action('again','New task')}`}
  };
  await update()
 }
 root.onclick=async e=>{
   const el=e.target.closest('[data-demo]');
   if(!el)return;
   const a=el.dataset.demo;
   if(/^[0-3]$/.test(a))return show(Number(a));
   if(a==='again')return show(3);
   if(a==='inspect')return openJob(lastJob);
   if(a==='latest'){capture();return follow(lastJob)}
   if(a==='stop'||a==='retry'){
    el.disabled=true;
    try{await api('/api/runs/'+lastJob+'/'+(a==='stop'?'interrupt':'retry'),{});if(active()&&el.isConnected)await follow(lastJob)}
    catch(error){el.disabled=false;el.textContent=error.message}
   }
 };
 root.onsubmit=async e=>{
   if(e.target.id!=='demoForm')return;
   e.preventDefault();if(pending)return;
   const f=e.target;capture();const n=version;
   try{
    const claims=JSON.parse(form.claims.trim()||'{}');
    const fields=['Color(s)','Pack Quantity','Page Yield'];
    const rows=[{id:'supplier-item',input_title:form.title,input_description:form.description,claims,fields}];
    if(form.checks)rows.push({id:'count-check',input_title:form.conflict,input_description:form.other,fields},{id:'completeness-check',input_title:form.missing,fields});
    const data={name:'Guided catalog review',rows,model:'local',hosted:false,interrupt_after_stage:form.stop};
    const fingerprint=JSON.stringify(data);
    if(lastAttempt?.fingerprint!==fingerprint)lastAttempt={fingerprint,key:crypto.randomUUID()};
    pending=lastAttempt.key;f.querySelector('button[type=submit]').disabled=true;
    const res=await api('/api/runs',data,pending);
    lastAttempt=null;lastJob=res.id;sessionStorage.setItem('specproof-demo-job',lastJob);
    if(active()&&version===n)await follow(lastJob)
   }catch(error){if(f.isConnected)f.querySelector('#demofail').textContent=error instanceof SyntaxError?'Enter a valid JSON object for the draft.':error.message}
   finally{pending=null;const b=root.querySelector('#demoForm button[type=submit]');if(b)b.disabled=false}
 };
 show(0)
}
let lastAttempt=null;

export function impact(root){
 const inputs=[
  ['count','Listings per month',1,1e9,1],
  ['before','Manual minutes per listing',0,1440],
  ['after','Minutes after QA, including exceptions',0,1440],
  ['rate','Hourly labor cost',0,1e7],
  ['cost','Monthly operating cost, including inference',0,1e10]
 ];
 root.innerHTML=`<div class="guide"><span class="glabel">What-if estimate · Your assumptions</span>
 <h1>How much review time could you save?</h1>
 <p class="gintro">Use average hands-on time across all listings, including work on held items. This estimate stays in your browser. No sales, savings or customer usage have been measured.</p>
 <form class="gsheet" id="impactForm"><div class="gsplit">
 ${inputs.map(([name,label,min,max,step])=>`<label>${label}<input type="number" name="${name}" min="${min}" max="${max}" step="${step||'any'}" required></label>`).join('')}
 <label>Currency · No conversion<select name="currency"><option>USD</option><option>INR</option><option>EUR</option><option>GBP</option></select></label>
 </div><output id="estimate" aria-live="polite"></output><button type="reset">Reset assumptions</button></form>
 <details class="gdeta"><summary>How this is calculated</summary>
 <p>Hours freed = monthly listings × (manual minutes − minutes after QA) ÷ 60. Net monthly capacity value = hours freed × hourly cost − operating cost. Negative values mean extra work or cost. Time freed may not translate to cash savings. This excludes setup costs and any effect on returns.</p></details></div>`;
 const f=root.querySelector('form'),out=f.querySelector('output');
 function update(){
   if(!f.checkValidity()){out.textContent='Enter all five assumptions within the allowed ranges. Use zero for costs that do not apply.';return}
   const [count,before,after,rate,cost]=inputs.map(([key])=>Number(f.elements[key].value));
   const hours=count*(before-after)/60;
   const amount=new Intl.NumberFormat('en-US',{style:'currency',currency:f.elements.currency.value});
   const money=n=>amount.format(n);
   const line=(k,v)=>`<div class="pair"><span>${k}</span><b>${v}</b></div>`;
   out.innerHTML=line('Monthly hours freed',hours.toFixed(2))+line('Current monthly labor',money(count*before/60*rate))+line('With QA, including operating cost',money(count*after/60*rate+cost))+line('Estimated net monthly capacity value',money(hours*rate-cost))
 }
 f.oninput=update;f.onreset=()=>setTimeout(update);f.onsubmit=e=>e.preventDefault();update()
}
