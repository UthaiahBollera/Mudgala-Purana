import assert from 'node:assert/strict';
import {readFile,mkdtemp,rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:https';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import puppeteer from 'puppeteer-core';
import {collect,origin} from '../lib/analytics-collection.mjs';

const code=await readFile(new URL('../redesign/static/reader-analytics.js',import.meta.url),'utf8');
const seen=[],network=[];
const path='/downloads/';
const html=`<!doctype html><meta charset="utf-8"><aside data-analytics-preference="${path}" hidden>
  <details><summary>Analytics settings</summary><button aria-pressed="false">Optional analytics</button></details></aside>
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
    network.push({headers:req.headers,body:JSON.parse(body)});
    const response=await collect(new Request(url,{method:req.method,headers:req.headers,body}),{VERCEL_ENV:'production',MUDGALA_GA4_API_SECRET:'synthetic-test-only'},async(u,init)=>{
      seen.push(JSON.parse(init.body));
      return new Response(null,{status:204});
    });
    res.writeHead(response.status);return res.end();
  }
  if (url.pathname==='/favicon.ico') {res.writeHead(204);return res.end();}
  if (url.pathname.startsWith('/book/')) {res.writeHead(200);return res.end('Synthetic file');}
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html);
});
await new Promise((resolve,reject)=>server.once('error',reject).listen(0,'127.0.0.1',resolve));
const port=server.address().port;
server.requestTimeout=8000;
let client;
try {
  client=await puppeteer.launch({executablePath:process.env.CHROME_BIN||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,protocolTimeout:8000,acceptInsecureCerts:true,
    args:['--disable-background-networking','--no-proxy-server',`--host-resolver-rules=MAP mudgalapurana.com 127.0.0.1:${port}, MAP preview.vercel.app 127.0.0.1:${port}, MAP * ~NOTFOUND`]});
    const page=await client.newPage();
  page.setDefaultTimeout(6000);
  await page.evaluateOnNewDocument(()=>{window.replies=[];const fetcher=window.fetch;window.fetch=async(...args)=>{const r=await fetcher(...args);window.replies.push(r.status);return r;};});
  await page.goto(origin+path+'?search=must-not-leave#private-token',{waitUntil:'domcontentloaded',timeout:8000});
  await page.waitForSelector('summary');
    assert.equal(network.length,0);
  assert.equal(await page.evaluate(()=>localStorage.length),0);
  await page.click('#other');   const pressed=()=>page.$eval('button',b=>b.getAttribute('aria-pressed'));
  assert.equal(await pressed(),'false');
  await page.click('summary');   await page.click('button');   await page.waitForFunction(()=>window.replies.length===1,{timeout:4000}).catch(error=>{console.error(network);throw error;});
  assert.equal(await pressed(),'true');
  assert.deepEqual(await page.evaluate(()=>window.replies),[204],JSON.stringify(network));
  await page.click('#pdf');   await page.click('#epub');   await page.waitForFunction(()=>window.replies.length===3,{timeout:4000});
  assert.deepEqual(await page.evaluate(()=>window.replies),[204,204,204]);
  assert.deepEqual(seen.map(p=>p.events[0].name),['page_view','file_download','file_download']);
  assert.deepEqual(seen.slice(1).map(p=>p.events[0].params.file_extension),['pdf','epub']);
  for(const {headers,body} of network) {
    assert.equal(headers.referer,undefined);
    assert.equal(body.path,path);
    assert.ok(!JSON.stringify(body).includes('private'));
  }
  await page.click('button');
  assert.equal(await pressed(),'false');
  await page.click('#pdf');
  assert.equal(await page.evaluate(()=>localStorage.length),0);
  await page.reload();
  assert.equal(network.length,3);
  await page.goto('https://preview.vercel.app'+path);
  assert.equal(await page.$eval('aside',a=>a.hidden),true);
  assert.equal(network.length,3);
  console.log('PASS: browser opt-in, canonical page, both file formats, revocation, no referrer and no preview events.');
} finally {await client?.close();server.closeAllConnections();server.close();await rm(dir,{recursive:true,force:true});}
