import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {createReadStream,statSync,existsSync} from 'node:fs';
import {resolve,extname,relative,isAbsolute} from 'node:path';
import puppeteer from 'puppeteer-core';

const out=resolve('out');
const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript','.json':'application/json','.svg':'image/svg+xml','.webp':'image/webp','.woff2':'font/woff2','.mp3':'audio/mpeg'};
const srv=createServer((req,res)=>{
  try{
    let p=resolve(out,'.'+decodeURIComponent(new URL(req.url,'http://local').pathname));
    const rel=relative(out,p);if(rel.startsWith('..')||isAbsolute(rel))throw Error('Invalid path');
    if(statSync(p).isDirectory())p=resolve(p,'index.html');
    res.setHeader('content-type',mime[extname(p)]||'application/octet-stream');
    createReadStream(p).pipe(res);
  }catch{res.writeHead(404);res.end();}
});
await new Promise(r=>srv.listen(0,'127.0.0.1',r));
let browser;
try{
  const fallback=process.env.CHROME_EXECUTABLE||['/usr/bin/chromium','/usr/bin/google-chrome'].find(existsSync);
  const bundled=process.env.USE_BUNDLED_CHROMIUM==='1'?(await import('@sparticuz/chromium')).default:null;
  assert.ok(bundled||fallback,'Set CHROME_EXECUTABLE or USE_BUNDLED_CHROMIUM=1');
  browser=await puppeteer.launch({executablePath:bundled?await bundled.executablePath():fallback,headless:true,args:bundled?bundled.args:['--no-sandbox','--disable-dev-shm-usage']});
  const page=await browser.newPage();
  const base='http://127.0.0.1:'+srv.address().port;
  const routes=['kn','en','ar','zh','hi'].map(l=>'/'+l+'/mudgala-purana/khanda-1/1/');
  for(const width of [320,390,768,1024,1440]) {
    await page.setViewport({width,height:850,hasTouch:width<=760,isMobile:width<=760});
    for(const route of routes){
      const response=await page.goto(base+route,{waitUntil:'domcontentloaded'});
      assert.equal(response.status(),200,route);
      await page.waitForFunction(()=>!document.body.classList.contains('no-enhancements'));
      const s=await page.evaluate(async()=>{
        await document.fonts.ready;
        const $=s=>document.querySelector(s);
        const main=$('.reader-shell'), scroller=$('.reader-scroller'), bar=$('.reader-toolbar'), a=$('.story-art img');
        if(a){a.loading='eager';await a.decode();}
        const style=(e,k)=>getComputedStyle(e)[k];
        const mr=main.getBoundingClientRect(), br=bar.getBoundingClientRect(), sr=scroller.getBoundingClientRect();
        const overlap=br.right>sr.left+1&&br.left<sr.right-1&&br.bottom>sr.top+1&&br.top<sr.bottom-1;
        const ar=a?.getBoundingClientRect();
        return {docW:document.documentElement.scrollWidth, innerW:innerWidth, dir:document.dir, overlap,
          groupRadius:$('.packed-group,.review-group')?style($('.packed-group,.review-group'),'borderTopLeftRadius'):null,
          readColor:style($('.mast-read'),'color'),pos:style(main,'display'), overflow:style(scroller,'overflowY'), radius:style(scroller,'borderTopLeftRadius'),
          barWidth:br.width,scrollerWidth:sr.width,mainWidth:mr.width,
          ratio:ar?ar.width/ar.height:null, expected:a?a.naturalWidth/a.naturalHeight:null,
          logo:$('.mast-icon img').naturalWidth,
          focusable:[...bar.querySelectorAll('button,select')].filter(x=>x.getClientRects().length).length,
          toggle:$('.reader-options-toggle').getClientRects().length};
      });
      const msg=route+' at '+width;
      assert.ok(s.docW<=s.innerW+1,msg+' document overflow');
      assert.ok(!s.overlap,msg+' overlapping toolbar');
      assert.ok(s.logo&&(s.focusable>=5||s.toggle),msg+' navigation controls');
      if(width<=760){assert.deepEqual([s.overflow,s.radius],['visible','0px'],msg);if(s.groupRadius)assert.equal(s.groupRadius,'0px',msg);}
      if(width>=1024){assert.equal(s.overflow,'visible',msg+' document scroll');assert.equal(s.pos,'grid',msg);assert.equal(s.readColor,'rgb(255, 255, 255)',msg);}
      if(route.startsWith('/ar/'))assert.equal(s.dir,'rtl',msg);
      if(s.ratio)assert.ok(Math.abs(s.ratio-s.expected)<.02,msg+' artwork shape');
    }
  }
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  const en=routes[1], anchor='#kh01-ch001-v025';
  await page.goto(base+en+anchor,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>!document.body.classList.contains('no-enhancements'));
  await page.click('.reader-options-toggle');
  const meaningSelector='p.meaning';
  const before=await page.$eval(meaningSelector,e=>parseFloat(getComputedStyle(e).fontSize));
  await page.click('#larger');
  const after=await page.$eval(meaningSelector,e=>parseFloat(getComputedStyle(e).fontSize));
  assert.ok(after>before,'Meaning text increases with shloka text');
  await page.click('[data-mode="individual"]');
  assert.ok(await page.$(anchor),'Verse anchor preserved when switching layout');
  assert.equal(await page.$eval('[data-mode="individual"]',x=>x.getAttribute('aria-pressed')),'true');
  await page.setJavaScriptEnabled(false);
  await page.goto(base+en,{waitUntil:'domcontentloaded'});
  assert.ok(await page.$(anchor),'Verse exists with JavaScript disabled');
  await page.goto(base+'/',{waitUntil:'domcontentloaded'});
  assert.equal(await page.$('link[href*="sacred-reader.css"]'),null,'Landing uses separate theme');
  console.log('25 browser layout checks; image ratio, mobile/desktop layout, RTL, logo, controls, verse anchor and separate landing passed');
}finally{
  await browser?.close();
  await new Promise(r=>srv.close(r));
}
