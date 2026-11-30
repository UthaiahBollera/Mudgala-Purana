import assert from 'node:assert/strict';
import fs from 'node:fs';
import puppeteer from 'puppeteer-core';
const origin = process.env.READER_TEST_ORIGIN;
assert.ok(origin,'Set READER_TEST_ORIGIN to a served local build');
const executablePath = process.env.CHROME_EXECUTABLE || [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find(fs.existsSync);
const base='/kn/mudgala-purana/', chapter=base+'khanda-1/1/';
const browser=await puppeteer.launch({executablePath,headless:true});
const prompt='[data-resume-prompt]';
const key='mudgala.reading-position.v1';
try{
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const navigate=path=>page.goto(origin+path,{waitUntil:'load'});
  const visible=()=>page.waitForSelector(prompt+':not([hidden])');
  const hidden=()=>page.waitForSelector(prompt+'[hidden]');
  const match=async(fragment)=>assert.ok((await page.$eval('[data-resume-link]',el=>el.getAttribute('href'))).endsWith(fragment));
  await page.setViewport({width:390,height:844,hasTouch:true});
  await navigate('/');
  await hidden(); // no prompt or invented position on first visit
  await navigate(chapter+'#verse-25');
  await page.waitForFunction(()=>document.querySelector('#reader-current-verse')?.textContent==='ಶ್ಲೋಕ 25');
  await hidden(); // explicit verse URL takes precedence
  assert.equal(await page.evaluate(key=>localStorage.getItem(key),key),null);
  const requests=[];
  const log=r=>requests.push(r.url());page.on('request',log);
  await page.$eval('#reader-scroll',el=>el.dispatchEvent(new WheelEvent('wheel',{bubbles:true})));
  await page.waitForFunction(key=>JSON.parse(localStorage.getItem(key))?.v===25,{},key);
  assert.deepEqual(JSON.parse(await page.evaluate(key=>localStorage.getItem(key),key)),{lang:'kn',k:1,c:1,v:25});
  assert.equal(await page.evaluate(()=>localStorage.getItem('mudgala.reading-language')),'kn');
  assert.deepEqual(requests,[],'saving a position should not make network requests');
  page.off('request',log);

  await navigate('/');
  await visible();await match('#verse-25');
  if(process.env.READER_TEST_SCREENSHOT)await page.screenshot({path:process.env.READER_TEST_SCREENSHOT});
  await page.click('[data-resume-link]');
  await page.waitForFunction(()=>location.hash==='#verse-25'&&document.querySelector('#reader-current-verse')?.textContent==='ಶ್ಲೋಕ 25');
  await hidden();
  await navigate('/');
  await hidden(); // not repeated for the same position in the same tab
  const second=await browser.newPage();
  await second.goto(origin+base,{waitUntil:'load'});
  await second.waitForSelector(prompt+':not([hidden])');
  assert.ok((await second.$eval('[data-resume-location]',el=>el.textContent)).includes('ಶ್ಲೋಕ 25'));
  await second.goto(origin+chapter,{waitUntil:'load'});
  await second.waitForSelector(prompt+':not([hidden])');
  await second.click('[data-resume-clear]');
  await second.waitForSelector(prompt+'[hidden]');
  await second.goto(origin+'/',{waitUntil:'load'});
  await second.waitForSelector(prompt+'[hidden]');
  assert.equal(await second.evaluate(key=>localStorage.getItem(key),key),null);
  assert.deepEqual(errors,[]);
  console.log('PASS: first visit, exact resume, browser-only storage, language, direct-link priority, dismissal and clearing.');
}finally{await browser.close();}
