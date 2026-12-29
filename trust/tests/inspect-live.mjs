import {chromium} from 'playwright-core';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const receipt=JSON.parse(await readFile('trust/docs/production-smoke.json','utf8'));
const browser=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
try{
 const p=await browser.newPage({viewport:{width:1440,height:960}});
 await p.goto((process.env.SP_URL||'http://127.0.0.1:8812')+'/#claims');
 await p.waitForSelector('#search');
 await p.click('button[data-act=live]');
 await p.waitForFunction(()=>document.querySelector('#chooseRun')?.value?.length===24);
 await p.selectOption('#chooseRun',{value:receipt.run.id});
 await p.waitForSelector('text=S3500015');
 await p.fill('#search','Manufacturer Stock Number');
 await p.locator('button.cell').first().click();
 await p.waitForSelector('#sourceText mark');
 assert.equal(await p.locator('mark').textContent(),'S3500015');
 assert.match(await p.locator('.compare').innerText(),/S350015/);
 await p.screenshot({path:'trust/screens/live-correction.png',animations:'disabled'});
 await p.keyboard.press('Escape');
 await p.click('nav [href="#evaluations"]');
 await p.waitForSelector('.grade');
 assert.match(await p.locator('.grade').innerText(),/Score 1/);
 await p.screenshot({path:'trust/screens/live-evaluation.png',animations:'disabled'});
 console.log('Live source quote, correction and hosted assessment verified.');
}finally{await browser.close()}
