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
    routes.push({url:first.webUrl,selector:'#'+chapter.verses.find(v=>v.status==='text').anchor,lang:edition.code});
  }
  for(const {url,selector,lang} of routes) {
    const r=await page.goto(origin+url,{waitUntil:'load'});
    assert.equal(r?.status(),200,url);
    const info=await page.evaluate(s=>({has:!!document.querySelector(s),lang:document.documentElement.lang,
      overflow:document.documentElement.scrollWidth>innerWidth+1}),selector);
    assert.ok(info.has,url+' verse missing');
    assert.equal(info.overflow,false,url+' overflows the mobile viewport');
    if(lang) assert.equal(info.lang,lang,url);
  }
  console.log('Checked '+routes.length+' public reading routes on mobile.');
} finally {
  await browser?.close();
  await new Promise(resolve=>server.close(resolve));
}
