import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const expected=JSON.parse(await readFile('results/summary.json','utf8'));
const b=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
try{
 const page=await b.newPage();
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(process.env.SPECPROOF_URL||'http://127.0.0.1:8796/');
 await page.click('#bench');await page.waitForSelector('tbody tr');
 assert.equal(await page.locator('tbody tr').count(),Object.keys(expected.methods).length);
 for(const row of expected.grounding)assert.ok((await page.textContent('#scores')).includes(row.id+' = '+(row.score??row.status)));
 const last=await page.locator('tbody tr').last().locator('td').allTextContents();
 assert.equal(Number(last[1]),expected.methods.specproof.unsupported);
 assert.equal(Number(last[2]),expected.methods.specproof.match);
 await page.setViewportSize({width:390,height:840});
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));
 await page.click('#work');
 await page.locator('#history option').filter({hasText:'done'}).first().waitFor({state:'attached'});
 await page.selectOption('#history',await page.locator('#history option').filter({hasText:'done'}).first().getAttribute('value'));
 await page.waitForSelector('#fields details');
 assert.deepEqual(errors,[]);console.log('PASS · measured benchmark, hosted samples, responsive layout, saved job history');
}finally{await b.close()}
