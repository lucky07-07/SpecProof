import {chromium} from 'playwright-core';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const browser = await chromium.launch({channel:process.env.CHANNEL||'chrome',headless:true});
try{
  const page = await browser.newPage({viewport:{width:1340,height:880},acceptDownloads:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(process.env.SPECPROOF_URL||'http://127.0.0.1:8796/');
  await page.waitForSelector('#category option',{state:'attached'});
  await page.click('#bench');
  await page.waitForSelector('#scores p');
  await page.click('#work');
  if(process.argv.includes('--resume')){
    const job=await page.locator('#history option').filter({hasText:'error'}).first().getAttribute('value');
    await page.selectOption('#history',job);
    await page.click('#resume');
    await page.waitForFunction(()=>document.querySelector('#status').textContent!=='Review stopped');
  }else{
  await page.click('#sample');
  assert.ok(await page.inputValue('#title'));
  if(await page.isVisible('#consent')){
    assert.ok(process.argv.includes('--share-public'),'Hosted test requires --share-public');
    await page.check('#share');
  }
  await page.click('.primary');
  await page.waitForFunction(()=>document.querySelector('#events').textContent.includes('Started extract'),null,{timeout:100000});
  if(process.argv.includes('--kill'))await page.click('#stop');
  }
  await page.waitForFunction(()=>['Staging verified','Review stopped'].includes(document.querySelector('#status').textContent),null,{timeout:410000});
  assert.equal(await page.textContent('#status'),'Staging verified');
  if(process.argv.includes('--kill'))assert.match(await page.textContent('#events'),/Reloading last durable checkpoint/);
  assert.ok(await page.locator('#fields details').count()>0);
  await page.locator('#fields summary').first().click();
  for(const filter of ['changes','published','withheld',''])await page.selectOption('#filter',filter);
  const [download]=await Promise.all([page.waitForEvent('download'),page.click('#export')]);
  const data=JSON.parse(await readFile(await download.path(),'utf8'));
  assert.equal(data.length,1);
  assert.equal(data[0].assessment.readback.score,1);
  const id=await page.inputValue('#history');
  const saved=await (await page.request.get(new URL('/api/jobs/'+id,page.url()).href)).json();
  assert.deepEqual(data[0].fields,saved.items[0].decision.predictions.specproof);
  await page.setViewportSize({width:380,height:820});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({trace:await page.textContent('#trace'),assessment:data[0].assessment,exported:data.length,
     events:await page.locator('#events li').count(),fields:data[0].audit.length,exceptions:errors.length}));
}finally{await browser.close()}
