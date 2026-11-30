import assert from 'node:assert/strict';
import fs from 'node:fs';
import puppeteer from 'puppeteer-core';

const origin = process.env.READER_TEST_ORIGIN;
assert.ok(origin, 'Set READER_TEST_ORIGIN to a served local build');
const executablePath = process.env.CHROME_EXECUTABLE || [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find(fs.existsSync);
const base = '/kn/mudgala-purana/';
const browser = await puppeteer.launch({executablePath, headless: true});
const page = await browser.newPage();
const failures = [];
page.on('pageerror', error => failures.push(error.message));
const go = path => page.goto(origin + base + path, {waitUntil: 'load'});
const verse = n => page.waitForFunction(n => document.querySelector('#reader-current-verse')?.textContent === 'ಶ್ಲೋಕ '+n, {timeout: 5000}, n);

try {
  for (const [width,height] of [[320,568],[390,844],[1280,900]]) {
    await page.setViewport({width,height,hasTouch:width<600});
    await go('khanda-1/1/#verse-12');
    await verse(12);
    const roles=()=>page.evaluate(()=>{
      const verse=document.querySelector('.review-sloka>p[lang="sa-Knda"]');
      const wrap=document.querySelector('.review-meaning');
      const meaning=wrap.querySelector('p');
      const v=getComputedStyle(verse), m=getComputedStyle(meaning), w=getComputedStyle(wrap);
      return {differentInk:v.color!==m.color,readableType:parseFloat(v.fontSize)>parseFloat(m.fontSize)&&parseFloat(m.fontSize)>=16,
        translationBackground:w.backgroundColor,label:getComputedStyle(wrap.querySelector('h3')).display,edge:w.borderInlineStartWidth};
    });
    const expectedRoles={differentInk:true,readableType:true,translationBackground:'rgb(238, 243, 248)',label:'block',edge:'3px'};
    assert.deepEqual(await roles(),expectedRoles);
    await page.click('#reader-focus-toggle');
    await verse(12);
    assert.deepEqual(await roles(),expectedRoles,'translation also needs clear visual distinction in grouped Focus mode');
    if(width===390&&process.env.READER_MEANING_SCREENSHOT){
      await page.$eval('.review-meaning [data-meaning-for="kh01-ch001-v011"]',el=>{
        const pane=document.querySelector('#reader-scroll');
        pane.scrollTop+=el.getBoundingClientRect().top-pane.getBoundingClientRect().top-180;
      });
      await page.evaluate(()=>document.fonts.ready);
      await page.screenshot({path:process.env.READER_MEANING_SCREENSHOT});
      await page.$eval('#verse-12',el=>el.scrollIntoView({block:'start'}));
      await verse(12);
    }
    await page.click('#reader-focus-toggle');
    await verse(12);
    await page.evaluate(() => document.fonts.ready);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),true);
    const line = () => page.$eval('[data-reader-context]', el => el.getBoundingClientRect().top);
    const row = await line();
    await page.$eval('#verse-24', el => el.scrollIntoView({block:'start'}));
    await verse(24);
    assert.equal(await line(), row, 'location row moved when reading pane scrolled');
    await page.click('[data-mode="individual"]');
    await verse(24);
    await page.$eval('#verse-25 a', el => el.click());
    await verse(25);
    assert.equal(new URL(page.url()).hash,'#verse-25');
    const measurements=await page.evaluate(()=>{
      const a=document.querySelector('#kh01-ch001-v025').closest('.single-verse-pair');
      const b=document.querySelector('#kh01-ch001-v026').closest('.single-verse-pair');
      const verse=a.querySelector('.review-sloka').getBoundingClientRect();
      const meaning=a.querySelector('.review-meaning').getBoundingClientRect();
      return {inside:meaning.top-verse.bottom,between:b.getBoundingClientRect().top-a.getBoundingClientRect().bottom,
        overflow:document.documentElement.scrollWidth>innerWidth,oldButtons:!!document.querySelector('#smaller,#larger')};
    });
    assert.ok(measurements.inside>=15 && measurements.between>=28, JSON.stringify(measurements));
    assert.equal(measurements.overflow,false);
    assert.equal(measurements.oldButtons,false);
    await page.select('#reader-type-size','1.2');
    await verse(25);
    assert.equal(await page.$eval('#reader-scroll',el=>el.style.getPropertyValue('--reading-scale')),'1.2');
    await page.select('#reader-type-size','1');
    const before=await page.$eval('#reader-scroll',el=>[el.clientHeight,el.clientWidth]);
    await page.click('#reader-focus-toggle');
    await verse(25);
    const opened=await page.evaluate(()=>{
      const pane=document.querySelector('#reader-scroll');
      const pair=document.querySelector('#kh01-ch001-v025').closest('.single-verse-pair');
      return {height:pane.clientHeight,width:pane.clientWidth,border:getComputedStyle(pair).borderLeftWidth,
        pressed:document.querySelector('#reader-focus-toggle').getAttribute('aria-pressed'),
        visible:document.querySelector('[data-reader-context]').getBoundingClientRect().bottom<=pane.getBoundingClientRect().top,
        overflow:document.documentElement.scrollWidth>innerWidth};
    });
    assert.ok(opened.height>=before[0]+90,JSON.stringify({before,opened}));
    assert.ok(opened.width>=before[1]);
    assert.deepEqual([opened.border,opened.pressed,opened.visible,opened.overflow],['0px','true',true,false]);
    if (width===390 && process.env.READER_FOCUS_SCREENSHOT) {
      await page.screenshot({path:process.env.READER_FOCUS_SCREENSHOT});
      console.log('390 px reading pane (height x width):',before,'→',[opened.height,opened.width]);
    }
    await page.keyboard.press('Escape');
    await verse(25);
    assert.equal(await page.$eval('#reader-focus-toggle',el=>el.getAttribute('aria-pressed')),'false');
    if (width===390 && process.env.READER_TEST_SCREENSHOT) {
      await page.screenshot({path:process.env.READER_TEST_SCREENSHOT});
    }
  }

  await go('khanda-4/4/#kh04-ch004-v012');
  await verse(12);
  assert.ok(await page.$('.packed-group .verse-label'));
  await page.click('[data-mode="individual"]');
  await verse(12);
  assert.ok(await page.$('article#kh04-ch004-v012.single-verse-pair > .meaning'));
  await page.click('[data-mode="grouped"]');
  await verse(12);
  await page.$eval('.packed-meanings [data-meaning-for="kh04-ch004-v010"]', el => el.scrollIntoView({block:'start'}));
  await verse(10);
  await page.click('#copy-verse-link');
  await page.waitForFunction(() => location.hash === '#verse-10' ||
    document.querySelector('#reading-status').textContent.includes('ನಕಲಿಸಲಾಗಿದೆ'));
  await go('khanda-5/41/#kh05-ch041-v035');
  assert.ok((await page.$eval('#chapter-content', el => el.textContent)).includes('೩೪ರಿಂದ ನೇರವಾಗಿ ೩೬ಕ್ಕೆ'));
  await page.setJavaScriptEnabled(false);
  await go('khanda-9/1/#verse-12');
  const fallback=await page.evaluate(()=>{
    const pane=document.querySelector('#reader-scroll').getBoundingClientRect(), target=document.querySelector('#verse-12').getBoundingClientRect();
    return !!document.querySelector('#verse-12 a[href="#verse-12"]') && target.top>=pane.top && target.top<pane.bottom;
  });
  assert.ok(fallback,'static fragment must land inside the reading pane');
  assert.deepEqual(failures,[]);
  console.log('PASS reader context stays visible, tracks verse and Kannada meaning, preserves old and friendly links, supports copy and no-JS navigation at mobile and desktop sizes.');
} finally {
  await browser.close();
}
