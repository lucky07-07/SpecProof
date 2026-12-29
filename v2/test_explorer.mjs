import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
const browser=await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
try {
 const page=await browser.newPage();
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(new URL('./reports/explorer.html',import.meta.url).href);
 const total=()=>page.locator('#total').textContent();
 assert.equal(await total(),'1 of 15 fields');
 await page.click('#next');
 assert.equal(await total(),'2 of 15 fields');
 await page.click('#prev');
 await page.selectOption('#kind','unsupported');
 assert.equal(await total(),'1 of 3 fields');
 assert.equal(await page.locator('mark').textContent(),'620');
 await page.selectOption('#cohort','challenge');
 await page.selectOption('#kind','escalate');
 assert.equal(await total(),'1 of 12 fields');
 await page.selectOption('#cohort','retrospective');
 await page.selectOption('#kind','lost');
 assert.equal(await total(),'1 of 69 fields');
 await page.selectOption('#kind','all');
 await page.fill('#find','10576019');
 await page.click('#next');
 assert.match(await page.locator('#review').textContent(),/non_food_context/);
 await page.click('summary');
 for(const width of [1366,375]) {
   await page.setViewportSize({width,height:850});
   assert.equal(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),true);
 }
 await page.fill('#find','<script>');
 assert.equal(await total(),'0 fields');
 assert.deepEqual(errors,[]);
 console.log('Explorer passed navigation, filters, quote, original grounding failure, empty state and two viewports.');
}finally{await browser.close()}
