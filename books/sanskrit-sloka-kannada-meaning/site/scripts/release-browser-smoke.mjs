import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {existsSync} from 'node:fs';
import puppeteer from 'puppeteer-core';

const root = path.resolve('out');
const types = {'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript',
  '.json':'application/json','.svg':'image/svg+xml','.webp':'image/webp','.woff2':'font/woff2','.mp3':'audio/mpeg'};
const server = http.createServer(async (req,res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    let target = path.resolve(root,'.'+decodeURIComponent(url.pathname));
    if (target !== root && !target.startsWith(root+path.sep)) throw Error('outside export');
    if ((await fs.stat(target)).isDirectory()) target=path.join(target,'index.html');
    const data = await fs.readFile(target);
    res.writeHead(200,{'Content-Type':types[path.extname(target)]||'application/octet-stream'});
    res.end(data);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+server.address().port;
let browser;
try {
  const exe=process.env.CHROME_EXECUTABLE || ['/usr/bin/google-chrome','/usr/bin/chromium',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(existsSync);
  assert.ok(exe,'Chrome is required for the release smoke test');
  browser=await puppeteer.launch({executablePath:exe,headless:true,args:['--disable-background-networking',
    ...(process.env.GITHUB_ACTIONS==='true'?['--no-sandbox']:[])]});
  const page=await browser.newPage();
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  const catalog=JSON.parse(await fs.readFile(path.join(root,'api/v1/catalog.json'),'utf8'));
  const routes=[{url:'/',selector:'main'}];
  for(const edition of catalog.editions) {
    const info=JSON.parse(await fs.readFile(path.join(root,edition.apiUrl),'utf8'));
    assert.ok(info.khandas.length, edition.code);
    const first=JSON.parse(await fs.readFile(path.join(root,info.khandas[0].apiUrl),'utf8')).chapters[0];
    const chapter=JSON.parse(await fs.readFile(path.join(root,first.apiUrl),'utf8'));
    routes.push({url:first.webUrl,selector:'#'+chapter.verses.find(v=>v.status==='text').anchor,lang:edition.code,script:chapter.languages.sanskrit[0]});
  }
  for(const width of [320, 390, 1280]){
    await page.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
    for(const {url,selector,lang,script} of routes) {
      const rtl=lang==='ar'||lang==='ur';
      const r=await page.goto(origin+url,{waitUntil:'load'});
      assert.equal(r?.status(),200,url);
      const info=await page.evaluate(s=>({has:!!document.querySelector(s),lang:document.documentElement.lang,
        overflow:document.documentElement.scrollWidth>innerWidth+1,
        dir:document.documentElement.dir,
        verseDir:document.querySelector(s+' .verse')?.dir,
        verseLang:document.querySelector(s+' .verse')?.lang,
        meaningDirection:getComputedStyle(document.querySelector(s+' .meaning')||document.documentElement).direction,
        verseAnchor:document.querySelector(s+' .verse a.num')?.getAttribute('href'),
        headings:document.querySelectorAll('h1').length,
        missingLabels:[...document.querySelectorAll('.reader-toolbar select,.reader-toolbar button')]
          .filter(e=>!e.getAttribute('aria-label')&&!e.textContent.trim()).length}),selector);
      assert.ok(info.has,url+' verse missing');
      assert.equal(info.overflow,false,url+' overflows at '+width);
      assert.equal(info.headings,1,url+' must have one primary heading');
      assert.equal(info.missingLabels,0,url+' unnamed reader controls');
      if(lang) assert.equal(info.lang,lang,url);
      if (['ml','as','or','mr','gu'].includes(lang)) {
        assert.equal(info.verseLang,script,url+' local Sanskrit script');
        assert.equal(info.verseAnchor,selector,url+' verse link target');
      }
      if(rtl) {
        assert.equal(info.dir,'rtl',url+' RTL document');
        assert.equal(info.verseDir,info.verseLang?.endsWith('-Arab')?'rtl':'ltr',url+' Sanskrit direction must match its script');
        assert.equal(info.meaningDirection,'rtl',url+' meaning must read RTL');
        assert.equal(info.verseAnchor,selector,url+' verse link target');
      }
    }
  }
  // The first tab stop must be the skip link and keyboard must operate zoom.
  const read=routes.find(x=>x.lang==='hi')||routes.find(x=>x.lang==='kn');
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  const wanted='kh01-ch001-v004';
  await page.goto(origin+read.url,{waitUntil:'load'});
  await page.keyboard.press('Tab');
  assert.equal(await page.$eval(':focus',e=>e.getAttribute('href')),'#main');
  await page.focus('#larger');
  await page.keyboard.press('Enter');
  await page.waitForFunction(()=>document.querySelector('#reader-scroll').style.getPropertyValue('--reading-scale')==='1.1');
  await page.goto(origin+read.url+'#'+wanted,{waitUntil:'load'});
  await page.waitForFunction((code,hash)=>{
    const row=JSON.parse(localStorage.getItem('mudgala.reading-position.v1')||'{}')[code];
    return row?.anchor===hash;
  },{timeout:4000},read.lang,wanted);
  await page.goto(origin+'/'+read.lang+'/mudgala-purana/',{waitUntil:'load'});
  assert.ok((await page.$eval('[data-resume-edition]',el=>el.getAttribute('href'))).endsWith('#'+wanted));
  await page.goto(origin+'/',{waitUntil:'load'});
  assert.ok((await page.$eval('[data-hero-read]',el=>el.getAttribute('href'))).endsWith('#'+wanted));
  // Download checks prove file signatures without copying the whole PDF.
  for(const [name,magic] of [['mudgala-purana-nine-khandas-kannada.pdf','%PDF-'],['mudgala-purana.epub','PK']]){
    const f=await fs.open(path.join(root,'book',name),'r');
    try {
      const b=Buffer.alloc(magic.length); await f.read(b,0,b.length,0);
      assert.equal(b.toString(),magic,name);
    } finally { await f.close(); }
  }
  console.log('Checked '+routes.length+' reading routes at three widths, keyboard controls, saved verse, and download signatures.');
} finally {
  await browser?.close();
  await new Promise(resolve=>server.close(resolve));
}
