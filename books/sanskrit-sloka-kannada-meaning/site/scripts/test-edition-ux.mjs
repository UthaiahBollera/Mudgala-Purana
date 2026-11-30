import assert from 'node:assert/strict';
import fs from 'node:fs';
import puppeteer from 'puppeteer-core';
const origin=process.env.READER_TEST_ORIGIN;
assert.ok(origin);
const executablePath=process.env.CHROME_EXECUTABLE||[
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium',
].find(fs.existsSync);
const browser=await puppeteer.launch({executablePath,headless:true});
const key='mudgala.reading-position.v1';
try{
  const page=await browser.newPage();
  for(const width of [320,390,1280]){
    await page.setViewport({width,height:width<600?844:950,hasTouch:width<600});
    await page.goto(origin+'/kn/mudgala-purana/',{waitUntil:'load'});
    await page.evaluate(()=>document.fonts.ready);
    const plain=await page.evaluate(()=>{
      const room=document.querySelector('.edition-read-slot'),primary=room.querySelector('[data-edition-primary]');
      const links=[...document.querySelectorAll('.edition-file-links a')];
      const art=document.querySelector('.edition-art');
      return {primary:primary.getBoundingClientRect().height,primaryBottom:primary.getBoundingClientRect().bottom,
        stats:document.querySelectorAll('.edition-stats').length,
        competing:document.querySelectorAll('.mast-nav .mast-read,.edition-formats .button').length,
        files:links.map(a=>[a.pathname,a.hasAttribute('download'),getComputedStyle(a).textDecorationLine,a.getBoundingClientRect().height]),
        artHeight:art.getBoundingClientRect().height,overflow:document.documentElement.scrollWidth>innerWidth};
    });
    assert.equal(plain.overflow,false);
    assert.equal(plain.stats,1);
    assert.equal(plain.competing,0);
    assert.ok(plain.primary>=44&&plain.primaryBottom<510);
    assert.ok(plain.artHeight<=(width<600?215:350));
    assert.equal(plain.files.length,3);
    assert.ok(plain.files.every(([path,,style,height])=>path.startsWith('/book/')&&style.includes('underline')&&height>=44));
    assert.deepEqual(plain.files.map(x=>x[1]),[false,true,true]);
    if(width===390&&process.env.EDITION_SCREENSHOT)await page.screenshot({path:process.env.EDITION_SCREENSHOT});
  }
  await page.setViewport({width:390,height:844,hasTouch:true});
  await page.evaluate(key=>localStorage.setItem(key,JSON.stringify({lang:'kn',k:1,c:1,v:25})),key);
  await page.reload({waitUntil:'load'});
  await page.waitForSelector('[data-edition-primary][hidden]');
  await page.waitForSelector('[data-resume-prompt]:not([hidden])');
  const href=await page.$eval('[data-resume-link]',a=>a.getAttribute('href'));
  assert.ok(href.endsWith('/khanda-1/1/#verse-25'));
  await page.click('[data-resume-later]');
  await page.waitForSelector('[data-edition-primary]:not([hidden])');
  console.log('PASS: a single reading CTA, downloadable text links, compact artwork, no overflow, and exact resume replacing Read.');
}finally{await browser.close();}
