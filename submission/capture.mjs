// Capture real UI states, preserving the audit of the run in private state.
import {createRequire} from 'node:module';
const {chromium}=createRequire(new URL('../trust/tests/package.json',import.meta.url))('playwright-core');
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const path='trust/state/film/',url=process.env.SP_URL||'http://127.0.0.1:8817';
await mkdir(path,{recursive:true});
const browser=await chromium.launch({channel:'chrome',headless:true});
const p=await browser.newPage({acceptDownloads:true,viewport:{width:1440,height:960},reducedMotion:'reduce'});
p.setDefaultTimeout(50000);
const shot=async name=>{await p.screenshot({animations:'disabled',path:path+name+'.png'});console.log(name)};
const act=n=>p.locator('[data-demo="'+n+'"]').first().click();
const center=(loc,offset=100)=>loc.evaluate((el,off)=>window.scrollTo(0,el.getBoundingClientRect().top+window.scrollY-off),offset);
async function research(){
 await p.goto(url+'/#lab');await p.waitForSelector('#method');await p.getByText(/450 held-out/).first().waitFor();
 await p.locator('.replay').waitFor();await shot('matched');
 await center(p.getByText('Frozen title study',{exact:true}),80);await shot('benchmark');
 const view=await p.innerText('.replay');
 for(const text of ['97.39%','97.37%','43.62%','85.31%']) assert.ok(view.includes(text),text);
}
try {
 if(process.argv.includes('--research-only'))await research();
 else if(process.argv.includes('--receipts-only')){
  await p.goto(url+'/#guide');await p.waitForSelector('.guide mark');await act(2);
  const summary=p.getByText('Compare hosted receipts');
  await summary.click();await center(p.locator('.gchanges'),130);
  assert.equal(await p.locator('.greceipts a').count(),3);
  await shot('receipts');
  await p.setViewportSize({width:375,height:812});await center(p.locator('.gchanges'),110);
  await shot('receipts-mobile');
 }
 else {
 await p.goto(url+'/#guide');await p.waitForSelector('.guide mark');
 await shot('glass');
 await p.getByText('See the original decision').click();await shot('quote');
 await act(1);await p.getByText('Compare the proposed change').click();await shot('repair');
 await act(2);await shot('grade');
 const receipt=p.getByText('Inspect the correction and recovery');await receipt.click();await center(receipt,295);await shot('hosted');
 await receipt.click();await p.getByText('Compare hosted receipts').click();await center(p.locator('.gchanges'),130);await shot('receipts');
 await act(3);await shot('form');
 await p.fill('[name=title]','Summit - Ink Cartridge 2-Pack - Cyan');
 await p.fill('[name=description]','Yields up to 1,885 pages. Compatible with printer RT-832.');
 await p.fill('[name=claims]','{"Color(s)":"Black","Pack Quantity":"2-Pack","Page Yield":"832"}');
 await p.getByText('Inspect the two extra inputs').click();await center(p.locator('#demoForm'),95);await shot('edit');
 await p.getByText('Inspect the two extra inputs').click();await center(p.locator('#demoForm'),180);
 await shot('input');
 await p.click('#demoForm button.primary');await p.waitForSelector('#jobSummary');
 for(let i=0;i<600;i++){
   if(await p.locator('[data-demo="again"]').count())break;
   if(i===0||i===4||i===9||i===16||i===28)await shot('running'+i);
   if(await p.locator('#jobControls [role=alert]').count())throw Error(await p.innerText('#jobControls'));
   await p.waitForTimeout(900);
 }
 await p.waitForSelector('[data-demo="again"]');await shot('result');
 const receiptText=await p.innerText('#gcontent');console.log(receiptText.slice(0,600));
 assert.match(receiptText,/1 ready for export · 2 held/);
 const pending=p.waitForEvent('download');await p.getByText('Download ready catalog',{exact:true}).click();
 const feed=JSON.parse(await readFile(await (await pending).path(),'utf8'));
 assert.equal(feed.products[0].attributes['Page Yield'],'1,885');
 const audit=await (await p.request.get(url+'/api/runs/'+feed.job+'/audit')).json();
 await writeFile(path+'audit.json',JSON.stringify(audit,null,2));
 assert.equal(audit.run.duplicates,0);assert.equal(feed.published,false);
 assert.ok(['resume','interrupted','complete'].every(s=>audit.run.events.some(e=>e.step===s)));
 const first=p.locator('#gcontent details').first();await first.locator('summary').click();await center(first,178);await shot('restart');await first.locator('summary').click();
 await center(p.locator('#gcontent section').nth(1),85);await shot('queue');
 const out=p.getByText('Preview the publication feed');await out.click();await center(out,96);await shot('feed');
 await act('inspect');await p.waitForSelector('button.cell');
 await p.locator('button.cell',{hasText:'Page Yield'}).first().click();await p.waitForSelector('#sourceText');await shot('inspection');await p.keyboard.press('Escape');
 await research();
 await p.goto(url+'/#guide');await act(3);await act('latest');await p.waitForSelector('[data-demo="again"]');await shot('end');
 }
}finally{await browser.close()}
