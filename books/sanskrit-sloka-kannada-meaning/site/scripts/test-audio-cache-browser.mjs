import assert from 'node:assert/strict';
import puppeteer from 'puppeteer-core';

const root=process.env.MUDGALA_AUDIO_TEST_ORIGIN || 'http://127.0.0.1:4192';
const chapter=root+'/kn/mudgala-purana/khanda-1/1/';
const selector='#kh01-ch001-v004 button.verse-audio-play';
const browser=await puppeteer.launch({executablePath:process.env.CHROME_BIN||
 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,
 args:['--disable-background-networking','--autoplay-policy=user-gesture-required']});
try {
  const page=await browser.newPage();
  await page.setCacheEnabled(false);
  await page.goto(chapter,{waitUntil:'domcontentloaded'});
  await page.waitForSelector(selector);
  const empty=await page.evaluate(()=>indexedDB.databases().then(xs=>xs.find(x=>x.name==='mudgala-verse-audio')?.version));
  assert.ok(empty===undefined||empty===1); // Opening the cache doesn't warm it from the network.
  let requests=0;
  page.on('request',r=>{if(r.url().includes('/redesign-assets/audio/')) requests++;});
  await page.click(selector);
  await page.waitForFunction(sel=>document.querySelector(sel)?.getAttribute('aria-pressed')==='true',{},selector);
  await page.waitForFunction(()=>new Promise(resolve=>{
    const req=indexedDB.open('mudgala-verse-audio',1);
    req.onsuccess=()=>{
      const db=req.result;
      const get=db.transaction('index').objectStore('index').count();
      get.onsuccess=()=>{db.close();resolve(get.result===1);};
      get.onerror=()=>{db.close();resolve(false);};
    };
    req.onerror=()=>resolve(false);
  }),{timeout:8000});
  assert.ok(requests>0);

  // Same origin and storage, fresh tab, cold HTTP cache, audio network denied.
  const replay=await browser.newPage();
  await replay.setCacheEnabled(false);
  await replay.setRequestInterception(true);
  let blocked=0;
  replay.on('request',r=>{
    if(r.url().includes('/redesign-assets/audio/')){blocked++;return r.abort();}
    return r.continue();
  });
  await replay.goto(chapter,{waitUntil:'networkidle0'});
  await replay.waitForSelector(selector);
  await replay.click(selector);
  await replay.waitForFunction(sel=>document.querySelector(sel)?.getAttribute('aria-pressed')==='true',{timeout:8000},selector);
  assert.equal(blocked,0);
  await replay.click(selector);
  await replay.waitForFunction(sel=>document.querySelector(sel)?.getAttribute('aria-pressed')==='false',{},selector);

  // A blocked storage API should not block ordinary streaming.
  const fallback=await browser.newPage();
  await fallback.evaluateOnNewDocument(()=>Object.defineProperty(window,'indexedDB',{get(){throw new Error('Storage blocked');}}));
  await fallback.goto(chapter,{waitUntil:'domcontentloaded'});
  await fallback.waitForSelector(selector);
  await fallback.click(selector);
  await fallback.waitForFunction(sel=>document.querySelector(sel)?.getAttribute('aria-pressed')==='true',{timeout:8000},selector);
  console.log('PASS: audio stored after play, replayed from IndexedDB in a fresh tab with MP3 network blocked, and streamed when IndexedDB was blocked.');
} finally {
  await browser.close();
}
