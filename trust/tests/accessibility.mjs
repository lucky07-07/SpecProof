import {chromium} from 'playwright-core';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(import.meta.url);
const axe=await readFile(require.resolve('axe-core/axe.min.js'),'utf8');
const url=process.env.SP_URL||'http://127.0.0.1:8814';
const browser=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
const p=await browser.newPage({viewport:{width:1280,height:920},bypassCSP:true});
const results=[];
const errors=[];
try{
 await p.addInitScript({content:axe});
 await p.goto(url);
 await p.waitForSelector('.kpis');
 await p.keyboard.press('Tab');
 assert.equal(await p.evaluate(()=>document.activeElement.textContent),'Skip to content');
 await p.keyboard.press('Enter');
 await p.locator('[data-act=filters]').focus();await p.keyboard.press('Enter');await p.waitForSelector('dialog[open]');
 await p.keyboard.press('Escape');assert.equal(await p.locator('dialog[open]').count(),0);
 const targets={overview:'.kpis',claims:'#search',monitor:'.timeline',recovery:'.timeline',evaluations:'.grade',lab:'#method',api:'pre',guide:'.guide blockquote',impact:'#estimate',playground:'#verifyForm'};
 for(const theme of ['light','dark']){
  if(theme==='dark'){
    await p.click('[data-act=recorded]');await p.waitForSelector('.kpis');
    await p.click('[data-act=theme]');
  }
  for(const [route,selector] of Object.entries(targets)){
   await p.click('nav [href="#'+route+'"]');await p.waitForSelector(selector);
   const r=await p.evaluate(async()=>{
    const r=await window.axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
    return {passed:r.passes.length,manual:r.incomplete.length,violations:r.violations.map(x=>({id:x.id,count:x.nodes.length,example:x.nodes[0].target,reason:x.nodes[0].failureSummary.slice(0,200)}))};
   });
   if(r.violations.length)console.log(theme,route,JSON.stringify(r.violations));
   results.push({theme,route,...r});
  }
 }
 await writeFile('trust/docs/accessibility.json',JSON.stringify({at:new Date(),keyboard:'skip, open, dismiss',results},null,2));
 console.log('Audited',results.length,'views, violations',results.reduce((s,r)=>s+r.violations.length,0));
 assert.ok(results.every(r=>!r.violations.length));
}finally{await browser.close()}
