// Real browser capture. All footage is tied to a saved operator run.
import { chromium } from 'playwright-core';
import { writeFile, mkdir,readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
const home=process.env.SP_URL || 'http://127.0.0.1:8815';
const dir='trust/state/build/video';
await mkdir(dir,{recursive:true});
const b=await chromium.launch({channel:'chrome',headless:true});
const p=await b.newPage({viewport:{width:1440,height:960}});
const shot=name=>p.screenshot({path:'trust/screens/'+name+'.png',animations:'disabled'});
const click=async a=>await p.locator('[data-act="'+a+'"]:visible').first().click();
const snap=async(name,selector)=>{await p.locator(selector).first().screenshot({path:'trust/screens/'+name+'.png',animations:'disabled'})};
try{
 await p.goto(home+'/#playground');
 await p.locator('[data-index="3"]').click();
 await p.fill('#f_id','review-'+Date.now());
 await p.fill('#f_name','Incoming supplier listing');
 await p.fill('#f_title','Alpine - Toner Cartridge 4-Pack - Magenta');
 await p.fill('#f_description','Yields up to 1,720 pages. Compatible with model RT-832.');
 if(!await p.isVisible('#f_claims'))await p.locator('details').filter({has:p.locator('#f_claims')}).locator('summary').click();
 await p.fill('#f_claims',JSON.stringify({'Color(s)':'Black','Page Yield':'832','Pack Quantity':'6-Pack'},null,2));
 await p.check('#f_kill');
 await p.evaluate(()=>scrollTo(0,190));await p.waitForTimeout(420);await shot('entry');
 const frames=[],t0=Date.now();
 await p.click('#verifyForm button.primary');
 for(let i=0;i<1800;i++){
   const finished=await p.locator('.timeline .complete').count();
   if(await p.locator('.timeline .error').count()) throw Error('Failed run');
   if(await p.locator('.timeline .interrupted').count())await p.locator('.timeline .interrupted').first().evaluate(e=>e.scrollIntoView({block:'center'}));
   const t=(Date.now()-t0)/1000;
   const file='f'+i+'.jpg';
   await p.screenshot({path:dir+'/'+file,type:'jpeg',quality:94});
   frames.push({file,t});
   if(finished)break;
   await p.waitForTimeout(175)
 }
 assert.ok(await p.locator('.timeline .complete').count());
 await writeFile(dir+'/timing.json',JSON.stringify(frames));
 await shot('resumed');
 const download=p.waitForEvent('download');
 await p.getByText('Full audit',{exact:true}).click();
 const audit=JSON.parse(await readFile(await (await download).path(),'utf8'));
 assert.equal(audit.run.duplicates,0);
 assert.equal(audit.products[0].journal.length,3);
 assert.equal(audit.run.receipt,'local_only');
 assert.ok(audit.run.events.some(e=>e.step==='resume'));
 await writeFile('submission/evidence/demo-run.json',JSON.stringify(audit,null,2));
 console.log(audit.run.id,frames.at(-1),audit.products[0].fields.map(x=>[x.field,x.original,x.value]));
 await p.click('nav [href="#recovery"]');await p.locator('.timeline .interrupted').waitFor();await shot('demo-recovery');
 await p.click('nav [href="#claims"]');await p.locator('#search').waitFor();await shot('demo-output');
 await p.locator('button.cell').filter({hasText:'Color(s)'}).first().click();
 await p.waitForSelector('#sourceText mark');await shot('demo-evidence');
 await p.keyboard.press('Escape');await click('recorded');await p.locator('#chooseRun').waitFor();
 await p.click('nav [href="#lab"]');await p.waitForSelector('#method');await p.selectOption('#method','typed_rules');await p.waitForTimeout(350);await shot('natural-lab');
 await p.click('nav [href="#evaluations"]');await p.waitForSelector('.grade');await click('failure');await p.waitForSelector('.b-error');
 await p.locator('article.grade').last().scrollIntoViewIfNeeded();await shot('hosted-failure');
 await click('glass');await p.waitForSelector('#sourceText');await snap('flavor-detail','#drawer');
 await p.keyboard.press('Escape');await p.click('nav [href="#playground"]');await click('regression');await p.waitForSelector('#sourceText');
 await p.locator('#drawer').evaluate(e=>{e.scrollTop=e.scrollHeight});await p.getByText('Protected',{exact:true}).last().scrollIntoViewIfNeeded();await shot('protected-detail');
}finally{await b.close()}
