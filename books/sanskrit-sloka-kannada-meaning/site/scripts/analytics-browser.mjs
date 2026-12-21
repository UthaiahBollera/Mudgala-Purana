import assert from 'node:assert/strict';
import {readFile,mkdtemp,rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:https';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import puppeteer from 'puppeteer-core';
import {collect,origin} from '../lib/analytics-collection.mjs';

const code=await readFile(new URL('../redesign/static/reader-analytics.js',import.meta.url),'utf8');
const seen=[],network=[],quality=[];
const path='/downloads/';
const chapterPath='/en/mudgala-purana/khanda-1/1/';
const css=await readFile(new URL('../redesign/static/reader-analytics.css',import.meta.url),'utf8');
const html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>${css}</style>
  <main id="main"><h1>Downloads</h1></main><footer></footer><aside data-analytics-preference="${path}" hidden>
  <section id="cookie-banner" class="cookie-banner" hidden><div><h2 id="cookie-heading" tabindex="-1">Cookies</h2><p>Optional analytics cookies.</p><details><summary>Cookie details</summary><p>Google Analytics measures reading and downloads if accepted.</p></details></div>
  <div class="cookie-actions"><button data-cookie-choice="1">Accept</button><button data-cookie-choice="0">Reject</button></div></section>
  <button data-cookie-settings aria-controls="cookie-banner" aria-expanded="false">Cookie settings</button></aside>
  <a id="pdf" href="/book/mudgala-purana-nine-khandas-kannada.pdf" target="_blank">PDF</a>
  <a id="epub" href="/book/mudgala-purana.epub" target="_blank">EPUB</a>
  <a id="other" href="#search">Other</a><script src="/reader-analytics.js"></script>
  <script>document.addEventListener("click",e=>{if(e.target.closest("a[target]"))e.preventDefault()})</script>`;
const dir=await mkdtemp(join(tmpdir(),'mp-ga4-browser-'));
const key=join(dir,'key.pem'),cert=join(dir,'cert.pem');
execFileSync('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-keyout',key,'-out',cert,'-subj','/CN=mudgalapurana.com','-days','1'],{stdio:'ignore'});
const server=createServer({key:await readFile(key),cert:await readFile(cert)},async(req,res)=>{
  const host=req.headers.host;
  const url=new URL(req.url,'https://'+host);
  if (url.pathname==='/reader-analytics.js') {res.writeHead(200,{'Content-Type':'text/javascript'});return res.end(code);}
  if (url.pathname==='/api/reader-analytics/') {
    const chunks=[];
    for await (const chunk of req)chunks.push(chunk);
    const body=Buffer.concat(chunks);
    const decoded=JSON.parse(body);
    const metric=['page_load_timing','client_error'].includes(decoded.event);
    if(!metric) network.push({headers:req.headers,body:decoded});
    const response=await collect(new Request(url,{method:req.method,headers:{...req.headers,'x-vercel-ip-country':'IN','x-vercel-ip-city':'hidden'},body}),{VERCEL_ENV:'production',MUDGALA_GA4_API_SECRET:'synthetic-test-only'},async(u,init)=>{
      (metric?quality:seen).push(JSON.parse(init.body));
      return new Response(null,{status:204});
    });
    res.writeHead(response.status);return res.end();
  }
  if (url.pathname==='/favicon.ico') {res.writeHead(204);return res.end();}
  if (url.pathname.startsWith('/book/')) {res.writeHead(200);return res.end('Synthetic file');}
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});
  if(url.pathname===chapterPath) return res.end(html.replace(path,chapterPath).replace('</main>',
    '<section id="reader-scroll" style="overflow:auto;height:100px" tabindex="0"><article id="chapter-content" style="height:1200px">Chapter</article></section><button data-mode="individual">Single verse</button><button id="audio-demo">Sample play</button></main>')
    + '<script>document.querySelector("#audio-demo").onclick=()=>document.dispatchEvent(new CustomEvent("mp-audio-state",{detail:"started"}));</script>');
  res.end(html);
});
await new Promise((resolve,reject)=>server.once('error',reject).listen(0,'127.0.0.1',resolve));
const port=server.address().port;
server.requestTimeout=8000;
let client;
try {
  client=await puppeteer.launch({executablePath:process.env.CHROME_BIN||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,protocolTimeout:8000,acceptInsecureCerts:true,
    args:[...(process.env.CI==='1'?['--no-sandbox']:[]),'--disable-background-networking','--no-proxy-server',`--host-resolver-rules=MAP mudgalapurana.com 127.0.0.1:${port}, MAP preview.vercel.app 127.0.0.1:${port}, MAP * ~NOTFOUND`]});
    const page=await client.newPage();
  page.setDefaultTimeout(6000);
  await page.evaluateOnNewDocument(()=>{window.replies=[];window.errorPosts=0;const fetcher=window.fetch;window.fetch=async(...args)=>{const r=await fetcher(...args);if(JSON.parse(args[1].body).event==='client_error'&&r.status===204)window.errorPosts++;if(!['page_load_timing','client_error'].includes(JSON.parse(args[1].body).event))window.replies.push(r.status);return r;};});
  await page.setCookie({name:'__Host-mp-analytics-v3',value:'1',url:origin+'/',secure:true,sameSite:'Strict'});
  await page.goto(origin+path+'?search=must-not-leave#private-token',{waitUntil:'domcontentloaded',timeout:8000});
  await page.waitForSelector('#cookie-banner',{visible:true});
  assert.equal(network.length,0);
  // The old opt-in is not consent to the new data. The old reject remains respected.
  await page.setCookie({name:'__Host-mp-analytics',value:'0',url:origin+'/',secure:true,sameSite:'Strict'});
  await page.reload();
  await page.waitForSelector('aside:not([hidden])');
  assert.equal(await page.$eval('#cookie-banner',b=>b.hidden),true);
  assert.equal(network.length,0);
  await page.deleteCookie({name:'__Host-mp-analytics',url:origin+'/'});
  await page.reload();
  await page.setViewport({width:320,height:568,isMobile:true});
  await page.waitForSelector('#cookie-banner',{visible:true});
  assert.equal(network.length,0);
  assert.equal(await page.evaluate(()=>localStorage.length),0);
  assert.equal(await page.$eval('#cookie-banner',b=>b.getBoundingClientRect().right<=innerWidth),true);
  assert.equal(quality.length,0);
  const settings='[data-cookie-settings]', accept='[data-cookie-choice="1"]', reject='[data-cookie-choice="0"]';
  await page.click(reject);
  await page.waitForSelector('#cookie-banner',{hidden:true});
  await page.reload();
  assert.equal(await page.$eval('#cookie-banner',b=>b.hidden),true);
  assert.equal(network.length,0);
  await page.click(settings);
  assert.equal(await page.$eval('#cookie-heading',h=>document.activeElement===h),true);
  await page.keyboard.press('Escape');
  assert.equal(await page.$eval('#cookie-banner',b=>b.hidden),true);
  await page.click(settings);
  await page.click(accept);
  await page.waitForFunction(()=>window.replies.length===1,{timeout:4000});
  assert.deepEqual(await page.evaluate(()=>window.replies),[204],JSON.stringify(network));
  await page.click('#pdf');   await page.click('#epub');   await page.waitForFunction(()=>window.replies.length===3,{timeout:4000});
  assert.deepEqual(await page.evaluate(()=>window.replies),[204,204,204]);
  assert.deepEqual(seen.map(p=>p.events[0].name),['page_view','pdf_view','file_download']);
  assert.deepEqual(seen.slice(1).map(p=>p.events[0].params.file_extension),['pdf','epub']);
  assert.deepEqual(seen.slice(1).map(p=>p.events[0].params.mp_action),['view','download']);
  const firstId=seen[0].client_id;
  assert.equal(seen[0].events[0].params.mp_browser_type,'new');
  const firstSession=seen[0].events[0].params.session_id;
  await page.reload();
  await page.waitForFunction(()=>window.replies.length===1);
  assert.equal(seen.at(-1).client_id,firstId);
  assert.equal(seen.at(-1).events[0].params.session_id,firstSession);
  assert.equal(seen.at(-1).events[0].params.mp_browser_type,'returning');
  for(const {headers,body} of network) {
    assert.equal(headers.referer,undefined);
    assert.equal(body.path,path);
    assert.equal(body.source,'no_referrer');
    assert.ok(!JSON.stringify(body).includes('private'));
  }
  await page.click(settings);
  await page.click(reject);
  await page.click('#pdf');
  const beforeDeclinedError=quality.length;
  await page.evaluate(()=>window.dispatchEvent(new ErrorEvent('error',{message:'must not send'})));
  assert.equal(quality.length,beforeDeclinedError);
  assert.equal(await page.evaluate(()=>localStorage.length),0);
  await page.reload();
  assert.equal(await page.$eval('#cookie-banner',b=>b.hidden),true);
  assert.equal(network.length,4);
  await page.goto(origin+path, {referer:'https://www.google.co.in/search?q=private-search'});
  await page.click(settings);
  await page.click(accept);
  await page.waitForFunction(()=>window.replies.length===1);
  assert.equal(network.length,5);
  assert.notEqual(seen.at(-1).client_id,firstId);
  assert.equal(network.at(-1).headers.referer,undefined);
  assert.equal(network.at(-1).body.source,'search');
  assert.equal(seen.at(-1).events[0].params.mp_arrival_source,'search');
  assert.deepEqual(seen.at(-1).user_location,{country_id:'IN'});
  for(const value of ['private-search','google.co.in','hidden']) assert.ok(!JSON.stringify(seen).includes(value));
  await page.goto('https://preview.vercel.app'+path);
  assert.equal(await page.$eval('aside',a=>a.hidden),true);
  assert.equal(network.length,5);
  await page.goto(origin+chapterPath);
  await page.waitForFunction(()=>window.replies.length===2);
  assert.deepEqual(seen.slice(-2).map(x=>x.events[0].name).sort(),['chapter_open','page_view']);
  assert.equal(seen.findLast(x=>x.events[0].name==='chapter_open').events[0].params.mp_edition,'en');
  assert.ok(seen.findLast(x=>x.events[0].name==='page_view').events[0].params.mp_viewport);
  await page.evaluate(()=>{for(let i=0;i<2;i++) window.dispatchEvent(new ErrorEvent('error',{message:'private error detail'}));});
  await page.waitForFunction(()=>window.errorPosts===1);
  assert.equal(quality.filter(x=>x.events[0].name==='client_error').length,1);
  assert.ok(quality.some(x=>x.events[0].name==='page_load_timing'));
  assert.ok(!JSON.stringify(quality).includes('private error detail'));
  await page.click('[data-mode="individual"]');
  await page.click('#audio-demo');
  await page.waitForFunction(()=>window.replies.length===4);
  assert.ok(seen.some(x=>x.events[0].name==='reader_control'&&x.events[0].params.mp_action==='individual'));
  assert.ok(seen.some(x=>x.events[0].name==='audio_playback'&&x.events[0].params.mp_action==='started'));
  await page.focus('#reader-scroll');
  await page.keyboard.press('End');
  await page.waitForFunction(()=>window.replies.length>=8);
  assert.deepEqual(seen.filter(x=>x.events[0].name==='chapter_progress').map(x=>x.events[0].params.mp_action).sort(),['end','p25','p50','p75']);
  assert.ok(seen.every(x=>x.events.every(e=>!('verseId' in e.params))));
  console.log('PASS: prior rejection, fresh consent, stable returning ID, reset on reject, two file actions, chapter depth, reader control, audio event and no preview events.');
} finally {await client?.close();server.closeAllConnections();server.close();await rm(dir,{recursive:true,force:true});}
