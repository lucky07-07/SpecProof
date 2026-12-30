'use strict';
const $=id=>document.getElementById(id);
function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
const office='Office Products';
const core=['Color(s)','Pack Quantity','Page Yield'];
const examples=[
 ['Printer model','Summit - Ink Cartridge 2-Pack - Cyan','Yields up to 1,885 pages. Compatible with printer RT-832.',office,core,['Black','2-Pack','832']],
 ['Conflicting counts','Elm - Ink Cartridge 2-Pack - Cyan','Retail quantity: 8 units. Yields 2,100 pages.',office,core,['Cyan','2-Pack','2,100']],
 ['Missing details','Oak - Ink Cartridge - Yellow','',office,core,['Yellow','','']],
 ['Rocks glass','Harbor - Old Fashioned Rocks Glass 2-Pack','Glassware for the table.','Grocery And Gourmet Food',['Flavor'],['Old Fashioned']]
];
const labels={'Color(s)':'Color','Pack Quantity':'Pack quantity','Page Yield':'Page yield'};
const name=k=>labels[k]||k;
let schemas,selected=0,fields=[],worker,count=0,current=null,timer;
const claimValues=()=>Object.fromEntries([...$('claims').querySelectorAll('input')].map(n=>[n.dataset.field,n.value.trim()||null]));
function drawClaims(values){
  $('claims').replaceChildren();
  for(const k of fields){
    const label=el('label',name(k)),box=el('input');
    box.maxLength=250;box.value=values[k]||'';box.dataset.field=k;box.placeholder='Missing';
    label.append(box);$('claims').append(label);
  }
}
function drawFields(){
  $('fields').replaceChildren();
  for(const f of schemas[$('category').value]){
    const label=el('label'),box=el('input');
    box.type='checkbox';box.checked=fields.includes(f);
    box.addEventListener('change',()=>{
      const vals=claimValues();
      fields=box.checked?[...fields,f]:fields.filter(k=>k!==f);
      drawClaims(vals);dirty();
    });
    label.append(box,document.createTextNode(name(f)));$('fields').append(label);
  }
}
function dirty(){
  count++;clearTimeout(timer);current=null;
  $('results').replaceChildren();$('elapsed').textContent='';$('export').hidden=true;
  $('go').disabled=!fields.length;
  $('status').className='neutral';
  $('status').textContent=fields.length?'Run the check to review your edits.':'Select at least one field to check.';
}
function setupExample(i){
  selected=i;
  const [,title,description,cat,keys,vals]=examples[i];
  for(const [n,b] of [...$('presets').children].entries())b.setAttribute('aria-pressed',n===i);
  $('category').value=cat;$('title').value=title;$('description').value=description;
  fields=[...keys];drawFields();drawClaims(Object.fromEntries(fields.map((k,j)=>[k,vals[j]])));
  $('options').hidden=true;$('toggle').setAttribute('aria-expanded','false');
  dirty();check();
}
function fail(message){
  clearTimeout(timer);if(worker)worker.terminate();worker=null;
  $('go').disabled=false;$('status').className='hold';
  $('status').textContent=message;
}
function check(){
  if(!fields.length)return;
  const input={title:$('title').value.trim(),description:$('description').value.trim(),category:$('category').value,fields,claims:claimValues()};
  dirty();
  if(!input.title){$('status').textContent='Enter a supplier title.';$('title').focus();return}
  $('go').disabled=true;
  $('status').textContent='Opening the local verification engine…';
  if(!window.Worker||!window.WebAssembly||!window.DecompressionStream){fail('Use a current browser with WebAssembly, or watch the recorded demo above.');return}
  if(!worker){
    worker=new Worker('./worker.js');
    worker.onerror=()=>fail('The browser could not start the local model. Check the connection and try again.');
    worker.onmessage=({data})=>{
      if(count!==data.id)return;
      if(data.stage){$('status').textContent=data.stage;return}
      clearTimeout(timer);
      if(data.error){fail(({control:'Remove control characters from the listing and try again.',check:'Source validation stopped this check. Review the listing or try again.',load:'The model did not load. Check your connection and retry.'})[data.kind]);return}
      $('go').disabled=false;current=data.result;
      $('elapsed').textContent=Math.max(1,Math.round(data.ms)).toLocaleString()+' ms · local check';
      render(current);
    };
  }
  timer=setTimeout(()=>fail('The check timed out. Retry or use the demo video.'),90000);
  worker.postMessage({id:count,input});
}
function showQuote(parent,source,q){
  const chars=Array.from(source[q.source]);
  const quote=el('blockquote');
  quote.append(document.createTextNode(chars.slice(0,q.start).join('')),el('mark',q.quote),document.createTextNode(chars.slice(q.end).join('')));
  parent.append(quote,el('small',(q.source==='input_title'?'Title':'Description')+' · characters '+q.start+'–'+q.end+' (end excluded)'));
}
function render(o){
  const rows=o.decision.records;
  const supported=rows.filter(r=>r.value&&o.after[r.field].verdict==='supported').length;
  const status=$('status');
  status.className=o.complete?'pass':'hold';
  status.replaceChildren(el('b',o.complete?'Source checks passed':'Needs review'),el('span',supported+' of '+rows.length+(rows.length===1?' field':' fields')+' supported'));
  for(const r of rows){
    const k=r.field,c=o.checks[k],changed=c.draft!==r.value;
    const conflict=r.status==='escalated',held=!r.value||o.after[k].verdict!=='supported';
    const state=held?(conflict?'Conflict':'Withheld'):!c.draft?'Recovered':changed?'Corrected':'Kept';
    const section=el('details',null,'finding');
    const summary=el('summary');
    const top=el('div',null,'line');
    top.append(el('strong',name(k)),el('small',state,held?'amber':changed?'green':''));
    const change=el('div',null,'change');
    if(changed)change.append(el(c.draft?'s':'span',c.draft||'Missing'),el('span','→'));
    change.append(el('b',r.value||'No verified value'));
    summary.append(top,change);section.append(summary);
    const reason=el('p');
    if(conflict)reason.textContent='Multiple explicit values disagree. A reviewer must resolve the conflict.';
    else if(!r.value){
      const found=r.candidates.find(x=>x.check!=='supported');
      const explanation={non_food_context:'The wording describes an object and does not establish flavor.',different_item_time_or_negation:'The surrounding text indicates another item, an earlier value or a negation.',untrusted_context:'The text comes from an excluded part of the listing.',negated:'The text rules out this value.'};
      reason.textContent=explanation[found?.check]||'The source did not provide enough reliable evidence for this field.';
    }else if(changed&&c.draft){
      const quoted=[o.source.input_title,o.source.input_description].some(s=>s.toLowerCase().includes(c.draft.toLowerCase()));
      reason.textContent=quoted?'The draft appears in the listing, but the evidence for this field points to a different value.':'The draft lacks matching evidence. The source supports the highlighted value.';
    }else reason.textContent=changed?'The draft was blank. A supported value was found.':'The draft matches the supplier evidence.';
    section.append(reason);
    if(r.evidence)showQuote(section,o.source,r.evidence);
    if(conflict)for(const a of r.candidates.filter(x=>x.typed>=.9&&x.check==='supported'&&x.evidence))showQuote(section,o.source,a.evidence);
    const details=el('div',null,'method');
    for(const [label,v] of [['Explicit rule',c.rule],['Learned proposal',c.learned],['Draft check',c.verdict],['Selection score',r.confidence==null?'—':(r.confidence*100).toFixed(1)+'%']]){
      const line=el('div',null,'line');line.append(el('span',label),el('b',v||'—'));details.append(line);
    }
    section.append(details);
    if(conflict||k==='Page Yield'&&changed||rows.length===1)section.open=true;
    $('results').append(section);
  }
  $('results').append(el('p',(o.rechecked?'Draft rechecked against the source. ':'')+'Preview only. Nothing was published.','hint'));
  $('export').hidden=false;
}
$('form').addEventListener('submit',e=>{e.preventDefault();check()});
$('form').addEventListener('input',dirty);
$('category').onchange=()=>{fields=schemas[$('category').value].slice(0,3);drawFields();drawClaims({});dirty()};
$('reset').onclick=()=>{if(schemas)setupExample(selected)};
$('toggle').onclick=()=>{$('options').hidden=!$('options').hidden;$('toggle').setAttribute('aria-expanded',!$('options').hidden)};
$('export').onclick=()=>{
  if(!current)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}));
  const a=el('a');a.href=url;a.download='SpecProof-audit.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
};
async function load(path){
  const res=await fetch(path,{credentials:'omit'});if(!res.ok)throw Error('Asset');return res.json();
}
load('fields.json').then(data=>{
  schemas=data;
  for(const k of Object.keys(data))$('category').append(el('option',k));
  examples.forEach(([label],i)=>{const b=el('button',label);b.onclick=()=>setupExample(i);$('presets').append(b)});
  setupExample(0);
}).catch(()=>{$('status').textContent='The fields could not load. Reload this page to retry.'});
load('film.json').then(({run,ready})=>{
  const msgs=run.events.filter(e=>['interrupted','resume','readback'].includes(e.step)).map(e=>el('li',e.detail));
  const list=el('ol');list.append(...msgs);
  $('omega').replaceChildren(el('strong',run.duplicates+' duplicate records'),el('p',ready.length+' of '+run.total+' listings qualified for export after the worker restarted.'),list);
}).catch(()=>$('omega').textContent='Open the job audit for the recorded restart.');
load('hosted.json').then(r=>{
  const a=r.review.before_grounding,b=r.after.grounding;
  if(r.receipt!=='confirmed'||a.status!=='measured'||b.status!=='measured')throw Error('Receipt');
  const d=el('details');d.append(el('summary','Read the evaluator feedback'),el('p',a.reason),el('p',b.reason));
  $('hosted').replaceChildren(el('strong',a.score+'/1 → '+b.score+'/1'),el('p','A hosted check caught a printer number used as page yield and an unsupported color. These grades cover one cartridge.'),d);
}).catch(()=>$('hosted').textContent='Open the hosted evaluation for the recorded grades.');
