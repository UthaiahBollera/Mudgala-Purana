import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {existsSync} from 'node:fs';
import {createRequire} from 'node:module';
import puppeteer from 'puppeteer-core';
import {buildPayload} from '../lib/analytics-collection.mjs';

const root = path.resolve('out');
const require=createRequire(import.meta.url);
const axePath=require.resolve('axe-core/axe.min.js');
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
  let exe=process.env.CHROME_EXECUTABLE || (process.env.USE_BUNDLED_CHROMIUM==='1'?undefined:['/usr/bin/google-chrome','/usr/bin/chromium',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(existsSync));
  if (!exe) {
    const {default:chromium}=await import('@sparticuz/chromium');
    chromium.setGraphicsMode=false;
    exe=await chromium.executablePath();
  }
  browser=await puppeteer.launch({executablePath:exe,headless:true,args:['--disable-background-networking',
    '--disable-dev-shm-usage','--no-sandbox']});
  const page=await browser.newPage();
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  const catalog=JSON.parse(await fs.readFile(path.join(root,'api/v1/catalog.json'),'utf8'));
  const routes=['/','/downloads/','/about-the-purana/','/our-mission/','/buy/']
    .map(url=>({url,selector:'main',lang:'en'}));
  const allTranslations=process.env.CHECK_ALL_TRANSLATED_CHAPTERS==='1';
  const additionalRoutes=[];
  const aboutCodes=['en','kn','sa','hi','fr','ta','te','ru','zh','ar','ml','as','or','es','de','pt','ja','mr','gu','bn','pa','ur'];
  const aboutPath=code=>code==='en'?'/about-the-purana/':'/'+code+'/about-the-purana/';
  const artwork=JSON.parse(await fs.readFile(path.join('redesign','content','watercolor.json'),'utf8'));
  const missingArtCaptions=new Set();
  const firstChapterByEdition={};
  const readApi=async url=>JSON.parse(await fs.readFile(path.join(root,url),'utf8'));
  async function readerProbe(entry, lang) {
    const chapter=await readApi(entry.apiUrl);
    const verse=chapter.verses.find(v=>v.status==='text');
    assert.ok(verse?.anchor,entry.webUrl+' no published verse anchor');
    return {url:entry.webUrl,selector:'#'+verse.anchor,lang,script:chapter.languages.sanskrit[0]};
  }
  for(const edition of catalog.editions) {
    const info=await readApi(edition.apiUrl);
    assert.ok(info.khandas.length, edition.code);
    const firstVolume=await readApi(info.khandas[0].apiUrl);
    const first=firstVolume.chapters[0];
    firstChapterByEdition[edition.code]=first.webUrl;
    routes.push({url:edition.webUrl,selector:'main',lang:edition.code});
    routes.push(await readerProbe(first,edition.code));
    if(!allTranslations||edition.code==='kn') continue;
    for(const khanda of info.khandas) {
      const vol=khanda===info.khandas[0]?firstVolume:await readApi(khanda.apiUrl);
      for(const entry of vol.chapters) {
        if(entry.webUrl===first.webUrl) continue;
        additionalRoutes.push(await readerProbe(entry,edition.code));
      }
    }
  }
  // Language selection should open a readable chapter even without JavaScript.
  await page.setJavaScriptEnabled(false);
  await page.goto(origin+'/',{waitUntil:'load'});
  assert.deepEqual(await page.$$eval('#language-list a[data-edition]',links=>Object.fromEntries(links.map(a=>[a.dataset.edition,a.pathname]))),firstChapterByEdition);
  assert.equal(await page.$('#language-unavailable,#unavailable-language-list,#language-list [data-available="false"]'),null);
  await page.setJavaScriptEnabled(true);
  // Real phone screenshots are optional CI artifacts, not public site routes.
  const screenshotDir=process.env.READER_SCREENSHOTS_DIR;
  async function capture(p,name){
    if(!screenshotDir)return;
    await fs.mkdir(screenshotDir,{recursive:true});
    await p.evaluate(async()=>{await document.fonts.ready;});
    await p.screenshot({path:path.join(screenshotDir,name+'.png')});
  }
  // A mixed-script volume label must be one flex item, not three squeezed
  // text/bdi/text items. Check all actual published Khanda links and the label
  // structure at phone and desktop widths before exercising reader controls.
  const directory=await browser.newPage();
  try {
    for(const width of [320,390,1440]){
      await directory.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
      for(const code of ['kn','en','ja','ar']){
        const edition=catalog.editions.find(e=>e.code===code);
        assert.ok(edition,code+' is missing from the published catalog');
        const editionInfo=await readApi(edition.apiUrl);
        await directory.goto(origin+'/'+code+'/mudgala-purana/chapters/',{waitUntil:'load'});
        await directory.evaluate(()=>document.fonts.ready);
        const labels=await directory.$$eval('.crawlable-list a',anchors=>anchors.map(a=>{
          const spans=a.querySelectorAll(':scope > .volume-link-label');
          const label=spans[0];
          return {href:a.pathname,spans:spans.length,
            strayText:[...a.childNodes].some(n=>n.nodeType===Node.TEXT_NODE&&n.textContent.trim()),
            bidi:!!label&&label.querySelectorAll('bdi').length===1,
            complete:!!label&&a.textContent===label.textContent,
            wrap:label?getComputedStyle(label).overflowWrap:'',
            wordBreak:label?getComputedStyle(label).wordBreak:'',
            contained:!!label&&label.getBoundingClientRect().width<=a.getBoundingClientRect().width+1};
        }));
        assert.ok(labels.length,code+' has no Khanda links');
        assert.deepEqual(labels.map(x=>x.href),editionInfo.khandas.map(k=>k.webUrl),code+' Khanda links changed');
        for(const x of labels){
          assert.equal(x.spans,1,x.href+' must have one label wrapper');
          assert.ok(!x.strayText&&x.bidi&&x.complete&&x.contained,x.href+' fragmented/broken label');
          assert.equal(x.wrap,'break-word',x.href+' should only break long words as a fallback');
          assert.equal(x.wordBreak,'normal',x.href+' should preserve normal word boundaries');
        }
        assert.equal(await directory.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
        if(code==='kn'&&(width===390||width===1440))await capture(directory,'khanda-labels-'+code+'-'+width);
      }
    }
  }finally{await directory.close();}
  // The reported Android failure was specific to legacy Kannada delimiters in
  // Khanda 9 Chapter 1. Exercise actual source and rendered glyphs plus fresh
  // navigation at narrow phone/desktop widths; the API remains authoritative.
  const kannadaPunctuation=await browser.newPage();
  try {
    const doc=await readApi('/api/v1/editions/kn/khandas/9/chapters/1.json');
    assert.equal(doc.verses.length,57);
    const convert=s=>s.replaceAll('\u0ce4','।').replaceAll('\u0ce5','॥');
    assert.ok(doc.verses.slice(0,2).every(v=>/[\u0ce4\u0ce5]/.test(v.sanskrit['sa-Knda'])));
    for(const width of [320,390,1440]){
      await kannadaPunctuation.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
      await kannadaPunctuation.goto('about:blank');
      await kannadaPunctuation.goto(origin+doc.webUrl,{waitUntil:'load'});
      await kannadaPunctuation.waitForSelector('.reader-position:not([hidden])');
      const result=await kannadaPunctuation.evaluate(async ids=>{
        const faces=await document.fonts.load('24px "Tiro Kannada"','ಶ್ಲೋಕ । ॥');
        await document.fonts.ready;
        const box=s=>document.querySelector(s).getBoundingClientRect();
        const title=document.querySelector('.chapter-title');
        const verses=[...document.querySelectorAll('#chapter-content p[lang="sa-Knda"]')];
        return {text:ids.map(id=>document.querySelector('#'+id+' p[lang="sa-Knda"]').textContent.trim()),
          invalid:verses.some(v=>/[\u0ce4\u0ce5\ufffd]/.test(v.textContent)),
          font:getComputedStyle(verses[0]).fontFamily,
          loaded:faces.some(face=>face.family.includes('Tiro Kannada')&&face.status==='loaded'),
          title:box('.chapter-title').toJSON(),headerBottom:box('.sacred-masthead').bottom,
          barBottom:box('.reader-position').bottom,titleLine:parseFloat(getComputedStyle(title).lineHeight),
          titleSize:parseFloat(getComputedStyle(title).fontSize),overflow:document.documentElement.scrollWidth>innerWidth+1};
      },doc.verses.slice(0,2).map(v=>v.anchor));
      assert.deepEqual(result.text,doc.verses.slice(0,2).map(v=>convert(v.sanskrit['sa-Knda'])));
      assert.ok(!result.invalid&&!result.overflow&&result.loaded&&result.font.startsWith('"Tiro Kannada"'),JSON.stringify(result));
      assert.ok(result.title.height>0&&result.title.top>=Math.max(result.headerBottom,result.barBottom)-1&&result.title.bottom<844&&result.titleLine>=result.titleSize*1.4,JSON.stringify(result));
      if(width===390)await capture(kannadaPunctuation,'kn-390-kh9-ch1-danda');
      const anchor=doc.verses[1].anchor;
      await kannadaPunctuation.goto(origin+doc.webUrl+'#'+anchor,{waitUntil:'load'});
      await kannadaPunctuation.waitForFunction(id=>{
        const v=document.getElementById(id), bar=document.querySelector('.reader-position');
        return v&&bar&&v.getBoundingClientRect().top>=bar.getBoundingClientRect().bottom-1&&v.getBoundingClientRect().top<innerHeight-70;
      },{timeout:5000},anchor);
      assert.equal(new URL(kannadaPunctuation.url()).hash,'#'+anchor);
      assert.equal(await kannadaPunctuation.$eval('#'+anchor+' p[lang="sa-Knda"]',v=>v.textContent.trim()),convert(doc.verses[1].sanskrit['sa-Knda']));
    }
  } finally {await kannadaPunctuation.close();}
  // Targeted tests for the new reader features, before the broader release walk.
  const feature=await browser.newPage();
  try {
    // The shared vector icon vocabulary is available without external fonts or JS.
    const icon=async (selector,pseudo='::before')=>feature.$eval(selector,(el,p)=>{
      const style=getComputedStyle(el,p);
      return {mask:style.maskImage||style.webkitMaskImage,visible:style.display!=='none'&&parseFloat(style.width)>10};
    },pseudo);
    const hasIcon=async (selector,pseudo)=>{
      const value=await icon(selector,pseudo);
      assert.ok(value.visible&&value.mask.includes('data:image/svg+xml'),selector+' missing icon');
      return value.mask;
    };
    for(const width of [320,390,1440]){
      await feature.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
      await feature.goto(origin+'/',{waitUntil:'load'});
      for(const selector of ['.hero-primary','.library-listen','.hero-secondary[href="/downloads/"]','.language-search'])await hasIcon(selector);
      await hasIcon('a[data-edition="en"] [data-language-action]','::after');
      assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
      if(width===390||width===1440)await capture(feature,'icons-'+width+'-home');
      if(width<500){
        await feature.click('#menu-button');
        assert.equal(await feature.$$eval('#mobile-menu a[data-ui-icon]',els=>els.filter(e=>{
          const css=getComputedStyle(e,'::before');return css.display!=='none'&&css.maskImage.includes('data:image/svg+xml');
        }).length),7);
        assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
        if(width===390)await capture(feature,'icons-390-menu');
        await feature.keyboard.press('Escape');
      }else{
        await hasIcon('.home-nav [data-ui-icon="list"]');
        await hasIcon('.home-nav [data-ui-icon="book"]');
      }
      await feature.goto(origin+'/downloads/',{waitUntil:'load'});
      const pdfView=await hasIcon('#khanda-downloads a[href$=".pdf"]:not([download])');
      const pdfDownload=await hasIcon('#khanda-downloads a[href$=".pdf"][download]');
      assert.notEqual(pdfView,pdfDownload,'view and download icons must be distinguishable');
      assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
      if(width===390)await capture(feature,'icons-390-downloads');
    }
    for(const width of [320,1280]){
      await feature.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
      for(const [code,query] of [['en','1.1'],['kn','೧.೧'],['ar','١.١']]){
        const base='/'+code+'/mudgala-purana/';
        await feature.goto(origin+base+'chapters/',{waitUntil:'load'});
        await feature.waitForSelector('#chapter-search-input',{visible:true});
        await hasIcon('.chapter-search-field');
        await hasIcon('.crawlable-list a');
        const search='#chapter-search-input';
        await feature.type(search,query);
        assert.deepEqual(await feature.$$eval('.chapter-search-results a',as=>as.map(a=>a.pathname)),[base+'khanda-1/1/']);
        assert.equal(await feature.$eval('.crawlable-list',el=>el.hidden),true);
        await feature.$eval(search,el=>{el.value='zzz_no_match';el.dispatchEvent(new Event('input'));});
        assert.equal(await feature.$$eval('.chapter-search-results a',as=>as.length),0);
        await feature.$eval(search,el=>{el.value='';el.dispatchEvent(new Event('input'));});
        assert.equal(await feature.$eval('.crawlable-list',el=>el.hidden),false);
        assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
        await feature.goto(origin+base+'khanda-1/1/?listen=1#kh01-ch001-v004',{waitUntil:'load'});
        await feature.waitForSelector('.reader-focus-toggle',{visible:true});
        await feature.waitForSelector('.reader-position-verse');
        const anchorBefore=await feature.$eval('#sacred-jump',e=>e.value);
        await feature.click('.reader-focus-toggle');
        assert.equal(await feature.$eval('.reader-focus-toggle',e=>e.getAttribute('aria-pressed')),'true');
        assert.equal(await feature.$eval('.sacred-masthead',e=>getComputedStyle(e).display),'none');
        assert.equal(await feature.$eval('.reader-toolbar',e=>getComputedStyle(e).display),'none');
        await feature.click('.reader-options-toggle');
        assert.notEqual(await feature.$eval('.reader-toolbar',e=>getComputedStyle(e).display),'none');
        await feature.keyboard.press('Escape');
        await feature.keyboard.press('Escape');
        assert.equal(await feature.$eval('.reader-focus-toggle',e=>e.getAttribute('aria-pressed')),'false');
        assert.notEqual(await feature.$eval('.sacred-masthead',e=>getComputedStyle(e).display),'none');
        assert.ok(anchorBefore);
        assert.equal(new URL(feature.url()).hash,'#kh01-ch001-v004');
        assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
      }
    }
    // Inspect actual mobile reading chrome, sheet, focus and player geometry.
    for(const width of [320,360,390]){
      await feature.setViewport({width,height:844,isMobile:true,hasTouch:true});
      for(const code of ['en','kn','ar']){
        const url=origin+'/'+code+'/mudgala-purana/khanda-1/1/?listen=1';
        await feature.goto(url,{waitUntil:'load'});
        await feature.waitForSelector('.chapter-audio-dock:not([hidden])',{visible:true});
        await feature.waitForSelector('.reader-position:not([hidden])',{visible:true});
        assert.ok(await feature.$eval('.reader-position-verse',e=>e.textContent.trim().length>0));
        assert.ok(await feature.$eval('.reader-focus-icon',e=>e.getBoundingClientRect().width>16&&getComputedStyle(e).backgroundImage.includes('linear-gradient')));
        assert.ok(await feature.$eval('.reader-language-glyph',e=>e.getBoundingClientRect().width>16&&getComputedStyle(e).borderRadius==='50%'));
        for(const selector of ['.chapter-audio-prev','.chapter-audio-next','.chapter-audio-toggle','.chapter-audio-minimize','.audio-follow-icon','.verse-audio-play','.reader-pagination .chapter-index'])await hasIcon(selector);
        assert.notEqual(await hasIcon('.chapter-audio-prev'),await hasIcon('.chapter-audio-next'));
        const sizes=await feature.evaluate(()=>{
          const r=s=>document.querySelector(s).getBoundingClientRect();
          const controls=['.reader-contents-link','.reader-options-toggle','.reader-focus-toggle','.chapter-audio-prev','.chapter-audio-toggle','.chapter-audio-next','.chapter-audio-minimize','.chapter-audio-speed'];
          const header=r('.sacred-masthead'),bar=r('.reader-position'),dock=r('.chapter-audio-dock'),verse=r('#kh01-ch001-v001');
          return {overflow:document.documentElement.scrollWidth>innerWidth+1,header:header.height,bar:bar.height,dock:dock.height,verseTop:verse.top,playerTop:dock.top,controls:controls.map(s=>({s,w:r(s).width,h:r(s).height})),hidden:getComputedStyle(document.querySelector('.reader-toolbar')).display};
        });
        assert.equal(sizes.overflow,false,code+' '+width+' overflow');
        assert.ok(sizes.header<=60&&sizes.bar<=70&&sizes.dock<=132,JSON.stringify(sizes));
        assert.ok(sizes.verseTop<sizes.playerTop-100,code+' '+width+' '+JSON.stringify(sizes)+' scripture starts too late');
        assert.equal(sizes.hidden,'none');
        for(const b of sizes.controls)assert.ok(b.w>=43.5&&b.h>=43.5,JSON.stringify(b)+' undersized '+code+' '+width);
        await capture(feature,code+'-'+width+'-reader');
        await feature.click('.reader-options-toggle');
        assert.equal(await feature.$eval('#reader-options',e=>e.getAttribute('aria-modal')),'true');
        assert.equal(await feature.$eval('#reader-options .reader-options-close',e=>e===document.activeElement),true);
        await hasIcon('.reader-options-close');
        await hasIcon('.sacred-picker label[for="reading-language"]');
        assert.equal(await feature.$eval('.reader-scroller',e=>e.inert),true);
        assert.ok(await feature.$eval('#reader-options',e=>{const b=e.getBoundingClientRect();return b.bottom<=innerHeight+1&&b.top>=0&&b.width<=innerWidth+1;}));
        if(width===390)await capture(feature,code+'-390-options');
        await feature.keyboard.press('Escape');
        assert.equal(await feature.$eval('.reader-options-toggle',e=>e.getAttribute('aria-expanded')),'false');
        assert.equal(await feature.$eval('.reader-scroller',e=>e.inert),false);
        await feature.click('.reader-focus-toggle');
        assert.equal(await feature.$eval('.sacred-masthead',e=>getComputedStyle(e).display),'none');
        if(width===390)await capture(feature,code+'-390-focus');
        await feature.keyboard.press('Escape');
        await feature.click('.chapter-audio-minimize');
        assert.ok(await feature.$eval('.chapter-audio-dock',e=>e.getBoundingClientRect().height<80));
        assert.equal(await feature.$eval('.chapter-audio-minimize',e=>e.getAttribute('aria-expanded')),'false');
        await feature.click('.chapter-audio-minimize');
      }
    }
    // A width transition must preserve the selected verse rather than keep
    // the old physical scroll offset. This also covers the next language switch.
    await feature.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
    await feature.goto(origin+'/ar/mudgala-purana/khanda-1/1/#kh01-ch001-v024',{waitUntil:'load'});
    await feature.waitForFunction(()=>document.querySelector('#sacred-jump')?.value==='kh01-ch001-v024');
    await feature.setViewport({width:320,height:844,isMobile:true,hasTouch:true});
    await feature.waitForFunction(()=>{
      const verse=document.querySelector('#kh01-ch001-v024'),bar=document.querySelector('.reader-position'),player=document.querySelector('.chapter-audio-dock');
      if(!verse||!bar||!player)return false;
      const r=verse.getBoundingClientRect();
      return document.querySelector('#sacred-jump')?.value==='kh01-ch001-v024'&&r.top>=bar.getBoundingClientRect().bottom-2&&r.top<player.getBoundingClientRect().top;
    },{timeout:5000});
    assert.equal(new URL(feature.url()).hash,'#kh01-ch001-v024');
    await feature.reload({waitUntil:'load'});
    await feature.waitForFunction(()=>document.querySelector('#sacred-jump')?.value==='kh01-ch001-v024');
    await feature.click('.reader-options-toggle');
    await Promise.all([feature.waitForNavigation({waitUntil:'load'}),feature.select('#reading-language','kn')]);
    assert.equal(new URL(feature.url()).pathname,'/kn/mudgala-purana/khanda-1/1/');
    assert.equal(new URL(feature.url()).hash,'#kh01-ch001-v024');
    // A true single-verse view uses the same canonical source nodes in every script.
    for (const [width,code] of [[320,'ar'],[390,'kn'],[1440,'en']]){
      await feature.evaluate(()=>localStorage.removeItem('mudgala.reader-settings.v1'));
      await feature.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
      await feature.goto(origin+'/'+code+'/mudgala-purana/khanda-1/1/#kh01-ch001-v004',{waitUntil:'load'});
      const snapshot=()=>feature.evaluate(()=>{
        const all=[...document.querySelectorAll('#chapter-content [id]')].filter(e=>/^kh\d{2}-ch\d{3}-[a-z]?v\d+$/.test(e.id));
        return {all:all.map(e=>e.id),visible:all.filter(e=>e.getClientRects().length).map(e=>e.id),
          text:all.map(e=>[e.id,[...e.querySelectorAll('p')].map(p=>p.textContent)]),
          meanings:[...document.querySelectorAll('#chapter-content .meaning,#chapter-content [data-meaning-for]')].map(e=>e.textContent),
          uncertainty:[...document.querySelectorAll('#chapter-content .reading-uncertain,#chapter-content article[id] p small')].map(e=>e.textContent),
          art:[...document.querySelectorAll('#chapter-content .story-art img')].map(e=>[e.src,e.alt,e.closest('figure').querySelector('figcaption')?.textContent])};
      });
      await feature.waitForSelector('.reader-mode-strip:not([hidden])',{visible:true});
      assert.equal(await feature.$eval('.reader-main-mode [data-mode="individual"]',e=>e.getAttribute('aria-pressed')),'true');
      const source=await snapshot();
      assert.ok(source.all.length>4);
      assert.deepEqual(source.visible,source.all,'default chapter mode retains every source verse');
      assert.equal(await feature.$('#chapter-content .packed-group'),null,'default chapter mode is paired, not grouped');
      assert.equal((await feature.$$('.sacred-jump select')).length,1);
      if(width<1024)await feature.click('.reader-options-toggle');
      await feature.click('#reader-options [data-mode="study"]');
      if(width<1024)await feature.keyboard.press('Escape');
      await feature.waitForFunction(()=>document.body.classList.contains('reader-study'));
      let studied=await snapshot();
      assert.deepEqual(studied.all,source.all,'study must retain all canonical anchors');
      assert.deepEqual(studied.text,source.text,'study must retain every source shloka');
      assert.deepEqual(studied.meanings,source.meanings,'study must retain all meanings');
      assert.deepEqual(studied.uncertainty,source.uncertainty);
      assert.deepEqual(studied.art,source.art,'art and localized captions must be retained');
      assert.deepEqual(studied.visible,['kh01-ch001-v004']);
      await feature.click('[data-study-move="1"]');
      assert.equal(new URL(feature.url()).hash,'#kh01-ch001-v005');
      assert.deepEqual((await snapshot()).visible,['kh01-ch001-v005']);
      await feature.reload({waitUntil:'load'});
      await feature.waitForFunction(()=>document.body.classList.contains('reader-study'));
      assert.deepEqual((await snapshot()).visible,['kh01-ch001-v005'],'reload restores mode and deep anchor');
      await feature.click('[data-reader-text="meaning"]');
      assert.equal(await feature.$eval('body',e=>e.dataset.readerText),'meaning');
      assert.equal(await feature.$eval('#kh01-ch001-v005',e=>e.querySelector('p[lang^=sa]')?.getClientRects().length),0);
      await feature.click('[data-reader-text="both"]');
      // Source uncertainty remains visible in study and unchanged after switching.
      if(code==='en'){
        await feature.select('#sacred-jump','kh01-ch001-v040');
        const uncertain=await snapshot();
        assert.deepEqual(uncertain.visible,['kh01-ch001-v040']);
        assert.deepEqual(uncertain.uncertainty,source.uncertainty);
        assert.ok(await feature.$eval('#kh01-ch001-v040 small',e=>e.getClientRects().length>0));
      }
      if(code==='ar'){
        assert.equal(await feature.$eval('html',e=>e.dir),'rtl');
        assert.equal(await feature.$eval('#kh01-ch001-v005 .verse',e=>getComputedStyle(e).direction),'ltr');
      }
      assert.equal(await feature.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
      if(width<500)assert.equal(await feature.$eval('.reader-mode-strip',e=>getComputedStyle(e).borderRadius),'0px');
      if(width<500)assert.ok(await feature.evaluate(id=>{
        const verse=document.getElementById(id)?.querySelector('.verse,p[lang^=sa]'),
          dock=document.querySelector('.chapter-audio-dock'),bar=document.querySelector('.reader-position');
        if(!verse||!dock||!bar)return false;
        const r=verse.getBoundingClientRect(),line=parseFloat(getComputedStyle(verse).lineHeight)||20;
        return r.top>=bar.getBoundingClientRect().bottom-2&&r.top+line<=dock.getBoundingClientRect().top;
      },(await snapshot()).visible[0]),code+' '+width+' at least one scripture line must be visible above the audio dock');
      await capture(feature,code+'-'+width+'-study');
      const readMode='.reader-main-mode [data-mode="individual"]';
      assert.ok(await feature.$eval(readMode,e=>{
        const r=e.getBoundingClientRect();
        const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
        return r.width>0&&r.height>=44&&hit&&(hit===e||e.contains(hit));
      }),code+' '+width+' Read chapter must not be obscured by sticky navigation');
      await feature.click(readMode);
      assert.equal(new URL(feature.url()).pathname,'/'+code+'/mudgala-purana/khanda-1/1/','mode selection must not leave the chapter');
      assert.equal(await feature.$eval(readMode,e=>e.getAttribute('aria-pressed')),'true');
      assert.equal(await feature.$eval('body',e=>e.classList.contains('reader-study')),false);
      const restored=await snapshot();
      assert.deepEqual(restored.all,source.all,'chapter mode must retain canonical anchors');
      assert.deepEqual(restored.visible,source.all);
      await feature.evaluate(()=>localStorage.removeItem('mudgala.reader-settings.v1'));
    }
    await feature.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
    // Real media playback rather than merely testing a button or mocked ended event.
    await feature.goto(origin+'/en/mudgala-purana/khanda-1/1/?listen=1#kh01-ch001-v001',{waitUntil:'load'});
    await feature.waitForSelector('.chapter-audio-dock:not([hidden])',{visible:true});
    await feature.waitForFunction(()=>document.querySelector('#sacred-jump')?.value==='kh01-ch001-v001');
    await feature.click('.reader-options-toggle');
    await feature.click('#reader-options [data-mode="study"]');
    await feature.keyboard.press('Escape');
    await feature.waitForSelector('.study-navigation:not([hidden])',{visible:true});
    const playIcon=await hasIcon('.chapter-audio-toggle');
    await feature.click('.chapter-audio-toggle');
    await feature.waitForFunction(()=>{
      const a=document.querySelector('.chapter-audio-dock audio');
      return a&&!a.paused&&Number.isFinite(a.duration)&&a.currentTime>0;
    },{timeout:15000});
    assert.equal(await feature.$eval('.chapter-audio-dock',e=>e.dataset.currentVerse),'kh01-ch001-v001');
    await feature.waitForSelector('.chapter-audio-toggle[aria-pressed="true"]');
    assert.notEqual(await hasIcon('.chapter-audio-toggle'),playIcon,'playing state must show pause icon');
    await feature.select('.chapter-audio-dock select','1.5');
    assert.equal(await feature.$eval('.chapter-audio-dock audio',a=>a.playbackRate),1.5);
    await feature.$eval('.chapter-audio-dock audio',a=>{a.currentTime=Math.max(0,a.duration-.15);});
    await feature.waitForFunction(()=>{
      const d=document.querySelector('.chapter-audio-dock'),a=d.querySelector('audio');
      return d.dataset.currentVerse==='kh01-ch001-v002'&&!a.paused&&a.currentTime>0&&d.querySelector('.chapter-audio-toggle').getAttribute('aria-pressed')==='true';
    },{timeout:15000});
    assert.equal(await feature.$eval('.chapter-audio-dock audio',a=>a.playbackRate),1.5);
    assert.equal(await feature.$eval('#kh01-ch001-v002',e=>e.hasAttribute('data-verse-playing')),true);
    assert.ok(await feature.$eval('#chapter-content',e=>!!e.querySelector('[data-audio-meaning]')));
    assert.equal(await feature.$eval('#sacred-jump',e=>e.value),'kh01-ch001-v002');
    assert.deepEqual(await feature.$$eval('#chapter-content [id]',els=>els.filter(e=>/^kh\d{2}-ch\d{3}-[a-z]?v\d+$/.test(e.id)&&e.getClientRects().length).map(e=>e.id)),['kh01-ch001-v002'],'real continuous audio advances the study view');
    await capture(feature,'en-390-playing');
    await feature.click('.chapter-audio-prev');
    await feature.waitForFunction(()=>document.querySelector('.chapter-audio-dock').dataset.currentVerse==='kh01-ch001-v001'&&document.querySelector('.chapter-audio-toggle').getAttribute('aria-pressed')==='true');
    await feature.click('.chapter-audio-next');
    await feature.waitForFunction(()=>document.querySelector('.chapter-audio-dock').dataset.currentVerse==='kh01-ch001-v002'&&document.querySelector('.chapter-audio-toggle').getAttribute('aria-pressed')==='true');
    await feature.waitForFunction(()=>!document.querySelector('.chapter-audio-seek').disabled);
    await feature.$eval('.chapter-audio-seek',e=>{e.value=String(Number(e.max)/2);e.dispatchEvent(new Event('input'));});
    assert.ok(await feature.$eval('.chapter-audio-dock audio',a=>a.currentTime>=a.duration*.45));
    await feature.click('.chapter-audio-follow');
    assert.equal(await feature.$eval('.chapter-audio-follow',e=>e.getAttribute('aria-pressed')),'false');
    await feature.click('.chapter-audio-toggle');
    await feature.waitForSelector('.chapter-audio-toggle[aria-pressed="false"]');
    assert.equal(await feature.$eval('.chapter-audio-dock audio',a=>a.paused),true);
    await feature.click('.reader-main-mode [data-mode="individual"]');
    await feature.evaluate(()=>localStorage.removeItem('mudgala.reader-settings.v1'));
    console.log('PASS: mobile reading chrome (320/360/390), reading sheet, focus, chapter finder, real continuous audio, previous/next, seek, speed, and text following.');
  } finally {await feature.close();}
  const probeUrls=[...routes,...additionalRoutes].map(({url})=>url);
  assert.equal(new Set(probeUrls).size,probeUrls.length,'duplicate catalog browser route');
  for(const width of [320, 390, 768, 1024, 1280]){
    await page.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
    const probes=width===320?[...routes,...additionalRoutes]:routes;
    for(const {url,selector,lang,script} of probes) {
      const rtl=lang==='ar'||lang==='ur';
      const r=await page.goto(origin+url,{waitUntil:'load'});
      assert.equal(r?.status(),200,url);
      const info=await page.evaluate(s=>({has:!!document.querySelector(s),lang:document.documentElement.lang,
        viewport:innerWidth,
        tinyNavLinks:[...document.querySelectorAll('.mast-nav > a')].filter(a=>{
          const r=a.getBoundingClientRect();
          return r.width>0 && r.height>0 && (r.width<24||r.height<24);
        }).map(a=>a.textContent.trim()),
        overflow:document.documentElement.scrollWidth>innerWidth+1,
        clipped:[...document.querySelectorAll('h1,.library-hero,header nav a,header summary,.reader-pickers select')]
          .filter(e=>!(e.closest('details:not([open])')&&!e.matches('summary'))&&e.getClientRects().length)
          .map(e=>[e.getBoundingClientRect(),e.textContent.trim().slice(0,40)])
          .filter(([r])=>r.left< -2||r.right>innerWidth+2).map(([,name])=>name),
        dir:document.documentElement.dir,
        verseDir:document.querySelector(s+' .verse')?.dir,
        verseLang:document.querySelector(s+' .verse')?.lang,
        meaningDirection:getComputedStyle(document.querySelector(s+' .meaning')||document.documentElement).direction,
        verseAnchor:document.querySelector(s+' .verse a.num')?.getAttribute('href'),
        headings:document.querySelectorAll('h1').length,
        missingLabels:[...document.querySelectorAll('.reader-toolbar select,.reader-toolbar button')]
          .filter(e=>!e.getAttribute('aria-label')&&!e.textContent.trim()).length}),selector);
      assert.ok(info.has,url+' verse missing');
      assert.equal(info.viewport,width,url+' viewport widened at '+width);
      assert.equal(info.overflow,false,url+' overflows at '+width);
      const radii=await page.evaluate(()=>{
        const selector=':is(.library-hero,.edition-hero,.language-tile,.book-panel,.edition-options,.editorial-copy,.crawlable-list a,.khanda-downloads-list li,.download-format,.chapter-search input,.chapter-search-results a,.reader-toolbar,.reader-scroller,.reader-mode-strip,.paired-verse,article[id],.reader-options-toggle,.reader-focus-toggle,.chapter-audio-dock,.chapter-audio-speed,.verse-audio-play,.study-navigation button,.story-art img,.cookie-banner,.cookie-actions button)';
        return [...document.querySelectorAll(selector)].filter(e=>e.getClientRects().length).flatMap(e=>{
          const c=getComputedStyle(e);
          return [c.borderTopLeftRadius,c.borderTopRightRadius,c.borderBottomRightRadius,c.borderBottomLeftRadius].some(v=>v.split(' ').some(n=>parseFloat(n)!==0))?[e.className||e.tagName]:[];
        });
      });
      assert.deepEqual(radii,[],url+' rounded rectangular surfaces at '+width);
      assert.ok(await page.$('link[href="/redesign-assets/square-corners.css"]'),url+' lacks shared square-corner policy');

      assert.deepEqual(info.clipped,[],url+' has clipped content at '+width);
      assert.deepEqual(info.tinyNavLinks,[],url+' has undersized navigation controls at '+width);
      assert.equal(info.headings,1,url+' must have one primary heading');
      assert.equal(info.missingLabels,0,url+' unnamed reader controls');
      if(lang) assert.equal(info.lang,lang,url);
      if (script && ['ml','as','or','mr','gu'].includes(lang)) {
        assert.equal(info.verseLang,script,url+' local Sanskrit script');
        assert.equal(info.verseAnchor,selector,url+' verse link target');
      }
      if(rtl) assert.equal(info.dir,'rtl',url+' RTL document');
      if(rtl && script) {
        assert.equal(info.verseDir,info.verseLang?.endsWith('-Arab')?'rtl':'ltr',url+' Sanskrit direction must match its script');
        assert.equal(info.meaningDirection,'rtl',url+' meaning must read RTL');
        assert.equal(info.verseAnchor,selector,url+' verse link target');
      }
      if(script){
        assert.ok(await page.$$eval('.home-nav a,.mobile-menu a',links=>links.some(a=>a.pathname===(a.ownerDocument.documentElement.lang==='en'?'/about-the-purana/':'/'+a.ownerDocument.documentElement.lang+'/about-the-purana/'))),url+' localized About navigation');
        const reference=url.match(/\/khanda-(\d+)\/(\d+)\/$/);
        assert.ok(reference,url+' missing chapter reference');
        const plates=artwork[reference[1]+'.'+reference[2]]||[];
        const captionPath=path.join('redesign','content','illustration-captions',lang,reference[1],reference[2]+'.json');
        const localized=existsSync(captionPath)?JSON.parse(await fs.readFile(captionPath,'utf8')):{};
        const art=await page.$$eval('.story-art',figures=>figures.map(f=>{
          const image=f.querySelector('img');
          return {file:image?.getAttribute('src')?.split('/').pop(),alt:image?.getAttribute('alt'),
            caption:f.querySelector('figcaption')?.textContent,lang:f.lang,dir:f.dir,
            status:f.getAttribute('data-caption-status'),after:Number(f.getAttribute('data-after-verse'))};
        }));
        assert.equal(art.length,plates.length,url+' artwork count');
        for(const p of plates){
          const f=art.find(i=>i.file===p.file);
          assert.ok(f,url+' missing '+p.file);
          assert.equal(f.lang,lang,url+' artwork language');
          assert.equal(f.dir,rtl?'rtl':'ltr',url+' artwork direction');
          assert.equal(f.after,p.end,url+' changed artwork placement');
          if(lang==='kn'){
            assert.equal(f.status,'original',url);
            assert.equal(f.alt,p.titleKn,url);
            assert.equal(f.caption,p.captionKn,url);
          }else{
            const translation=localized[p.file]??p.translations?.[lang];
            assert.ok(f.caption?.trim(),url+' empty caption');
            assert.doesNotMatch(f.caption+f.alt,/[\u0c80-\u0cff]/u,url+' Kannada artwork text in '+lang);
            if(translation){
              assert.equal(f.status,'translated',url);
              assert.equal(f.alt,translation.alt,url);
              assert.equal(f.caption,translation.caption,url);
            }else{
              missingArtCaptions.add(lang+':'+p.file);
              assert.equal(f.status,'fallback',url);
              assert.equal(f.alt,'',url+' fallback decorative alt');
              const ref=p.start===p.end?String(p.start):p.start+'–'+p.end;
              assert.ok(f.caption.endsWith(' '+ref),url+' incorrect localized verse range');
            }
          }
        }
      }
      if (width===320) {
        await page.addScriptTag({path:axePath});
        const failures=await page.evaluate(async()=>{
          const result=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
          return result.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}));
        });
        assert.deepEqual(failures,[],url+' automated accessibility checks');
      }
    }
  }
  // Each localized About page must render the four authored paragraphs and switch language with no JS.
  for (const width of [320,1280]) {
    await page.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
    for(const code of aboutCodes) {
      const url=aboutPath(code);
      assert.equal((await page.goto(origin+url,{waitUntil:'load'}))?.status(),200,url);
      const info=await page.evaluate(()=>({lang:document.documentElement.lang,dir:document.documentElement.dir,
        title:document.querySelector('.editorial-copy h1').textContent,paragraphs:[...document.querySelectorAll('.editorial-copy p')].map(p=>p.textContent),
        overflow:document.documentElement.scrollWidth>innerWidth+1,
        choices:[...document.querySelectorAll('.about-language-switcher a')].map(a=>({lang:a.lang,path:a.pathname,current:a.getAttribute('aria-current')})),
        nav:[...document.querySelectorAll('.home-nav a,.mobile-menu a')].filter(a=>a.getAttribute('aria-current')==='page').map(a=>a.pathname)}));
      assert.equal(info.lang,code,url);
      assert.equal(info.dir||'ltr',['ar','ur'].includes(code)?'rtl':'ltr',url);
      assert.equal(info.paragraphs.length,4,url);
      if(!['en','kn'].includes(code)){
        const data=JSON.parse(await fs.readFile(path.join('redesign','content','about',code+'.json'),'utf8'));
        assert.equal(info.title,data.title,url);assert.deepEqual(info.paragraphs,data.paragraphs,url);
      }
      assert.equal(info.overflow,false,url);
      assert.equal(info.choices.length,22,url);
      for(const choice of info.choices){assert.equal(choice.path,aboutPath(choice.lang),url);assert.equal(choice.current,choice.lang===code?'page':null,url);}
      assert.ok(info.nav.includes(url),url+' current nav');
      await page.click('.about-language-switcher summary');
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false,url+' expanded language selector overflow');
    }
  }
  const missionPath=code=>code==='en'?'/our-mission/':'/'+code+'/our-mission/';
  const missionData=JSON.parse(await fs.readFile(path.join('redesign','content','mission.json'),'utf8'));
  for(const width of [320,1280]){
    await page.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
    for(const code of aboutCodes){
      const url=missionPath(code);
      assert.equal((await page.goto(origin+url,{waitUntil:'load'}))?.status(),200,url);
      const data=await page.evaluate(()=>({lang:document.documentElement.lang,dir:document.documentElement.dir,
        title:document.querySelector('.editorial-copy h1').textContent,
        paragraphs:[...document.querySelectorAll('.editorial-copy p')].map(p=>p.textContent),
        current:[...document.querySelectorAll('.home-nav a[aria-current=page]')].map(a=>a.pathname),
        choices:[...document.querySelectorAll('.about-language-switcher a')].map(a=>({code:a.lang,path:a.pathname})),
        overflow:document.documentElement.scrollWidth>innerWidth+1}));
      assert.equal(data.lang,code,url);
      assert.equal(data.dir||'ltr',['ar','ur'].includes(code)?'rtl':'ltr',url);
      assert.equal(data.paragraphs.length,2,url);
      assert.ok(data.current.includes(url),url);
      assert.deepEqual(data.choices,Object.values(aboutCodes).map(code=>({code,path:missionPath(code)})),url);
      assert.equal(data.overflow,false,url);
      if(missionData[code]){assert.equal(data.title,missionData[code].title,url);assert.deepEqual(data.paragraphs,missionData[code].paragraphs,url);}
    }
  }
  // Art must load without clipping, including on a narrow RTL edition.
  const artProbes=[
    ['/', '.library-art img', 1],
    ['/kn/mudgala-purana/khanda-1/1/', '.story-art img', 2],
    ['/kn/mudgala-purana/khanda-2/11/', '.story-art img', 2],
    ['/ar/mudgala-purana/khanda-1/1/', '.story-art img', 2],
    ['/kn/mudgala-purana/khanda-3/1/', '.story-art img', 0],
  ];
  for(const width of [320,768,1280]){
    await page.setViewport({width,height:844,isMobile:width<500,hasTouch:width<500});
    for(const [url,selector,count] of artProbes){
      assert.equal((await page.goto(origin+url,{waitUntil:'load'}))?.status(),200,url);
      const details=await page.$$eval(selector,async pictures=>{
        const rows=[];
        for(const image of pictures){
          // Trigger each offscreen image in sequence after checking lazy markup
          // in the static test. A second scroll can cancel the first lazy load.
          image.loading='eager';
          image.scrollIntoView({block:'center'});
          await Promise.race([image.decode(),new Promise((_,reject)=>
            setTimeout(()=>reject(new Error('Artwork did not load: '+image.src)),10000))]);
          const r=image.getBoundingClientRect();
          rows.push(!!image.alt && image.naturalWidth>0 && r.width>0 && r.left>=-1 && r.right<=innerWidth+1);
        }
        return rows;
      });
      assert.equal(details.length,count,url+' artwork count');
      assert.ok(details.every(Boolean),url+' artwork should load within viewport');
    }
  }
  const openReadingOptions=async()=>{
    const state=await page.$eval('.reader-options-toggle',e=>({visible:!!e.getClientRects().length,open:e.getAttribute('aria-expanded')==='true'}));
    if(state.visible&&!state.open)await page.click('.reader-options-toggle');
  };
  // The first tab stop must be the skip link and keyboard must operate zoom.
  const read=routes.find(x=>x.lang==='hi'&&x.script)||routes.find(x=>x.lang==='kn'&&x.script);
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  const wanted='kh01-ch001-v004';
  await page.goto(origin+read.url,{waitUntil:'load'});
  await page.keyboard.press('Tab');
  assert.equal(await page.$eval(':focus',e=>e.getAttribute('href')),'#main');
  await openReadingOptions();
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
  // A returning reader keeps the exact saved location. The separate audio
  // link uses the selected language and never silently changes the bookmark.
  const french='/fr/mudgala-purana/khanda-1/';
  await page.goto(origin+'/',{waitUntil:'load'});
  await page.evaluate((french,wanted)=>{
    localStorage.setItem('mudgala.reading-language','fr');
    localStorage.setItem('mudgala.reading-position.v1',JSON.stringify({fr:{path:french+'1/',anchor:wanted}}));
  },french,wanted);
  await page.reload({waitUntil:'load'});
  assert.match(await page.$eval('[data-resume-place]',el=>el.textContent),/Chapter 1.*Verse 4/);
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('[data-hero-read]')]);
  assert.equal(new URL(page.url()).pathname,french+'1/');
  assert.equal(new URL(page.url()).hash,'#'+wanted);
  await page.waitForSelector('#'+wanted+' .verse-audio-play');
  assert.equal(await page.$('#kh01-ch001-v029 .verse-audio-play'),null);
  await page.goto(origin+'/',{waitUntil:'load'});
  await page.evaluate(french=>{
    localStorage.setItem('mudgala.reading-position.v1',JSON.stringify({
      fr:{path:french+'2/',anchor:'kh01-ch002-v004'}
    }));
  },french);
  await page.reload({waitUntil:'load'});
  assert.ok((await page.$eval('[data-hero-read]',el=>el.getAttribute('href'))).endsWith('2/#kh01-ch002-v004'));
  assert.match(await page.$eval('[data-resume-place]',el=>el.textContent),/Chapter 2.*Verse 4/);
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('[data-hero-listen]')]);
  assert.equal(new URL(page.url()).pathname,french+'1/');
  await page.waitForSelector('#kh01-ch001-v001 .verse-audio-play');
  await page.goto(origin+'/',{waitUntil:'load'});
  assert.ok((await page.$eval('[data-hero-read]',el=>el.getAttribute('href'))).endsWith('2/#kh01-ch002-v004'));

  // Exercise both language-switch paths, not just the generated href.
  const knFirst='/kn/mudgala-purana/khanda-1/1/';
  const frFirst=french+'1/';
  await page.goto(origin+knFirst+'#'+wanted,{waitUntil:'load'});
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('#reader-languages')]);
  await page.type('#find-language','francais');
  assert.deepEqual(await page.$$eval('#language-list li:not([hidden]) a',links=>links.map(a=>a.dataset.edition)),['fr']);
  const card='a[data-edition="fr"]';
  assert.match(await page.$eval(card,el=>el.textContent),/Read this passage/);
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click(card)]);
  assert.equal(new URL(page.url()).pathname,frFirst);
  assert.equal(new URL(page.url()).hash,'#'+wanted);
  await page.goto(origin+'/',{waitUntil:'load'});
  assert.equal(await page.$eval('a[data-chapters]',a=>a.getAttribute('href')),'/fr/mudgala-purana/chapters/');

  // Listening remains separate from bookmarks after switching editions.
  await page.goto(origin+knFirst+'?listen=1#'+wanted,{waitUntil:'load'});
  await page.waitForFunction(id=>document.querySelector('.reader-position-verse')?.textContent.trim().endsWith('೪'),{timeout:5000},wanted);
  await openReadingOptions();
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.select('#reading-language','fr')]);
  assert.equal(new URL(page.url()).pathname,frFirst);
  assert.equal(new URL(page.url()).search,'?listen=1');
  assert.equal(new URL(page.url()).hash,'#'+wanted);
  await page.waitForSelector('#'+wanted+' .verse-audio-play');
  const requested=page.waitForResponse(r=>r.url().includes('/redesign-assets/audio/1-1-4.'));
  await page.click('#'+wanted+' .verse-audio-play');
  assert.equal((await requested).ok(),true);
  await page.waitForSelector('#'+wanted+' .verse-audio-play[aria-pressed="true"]',{timeout:7500});
  await openReadingOptions();
  await page.click('[data-mode="individual"]');
  await page.waitForSelector('#'+wanted+' .verse-audio-play[aria-pressed="true"]',{timeout:5000});
  await page.keyboard.press('Escape');
  await page.click('#'+wanted+' .verse-audio-play');
  await page.waitForSelector('#'+wanted+' .verse-audio-play[aria-pressed="false"]');

  await page.goto(origin+'/?k=3&c=1&verse=kh03-ch001-v001#languages',{waitUntil:'load'});
  assert.match(await page.$eval(card,el=>el.textContent),/Chapter not available/);
  assert.equal(await page.$eval(card,el=>el.pathname),'/fr/mudgala-purana/chapters/');
  assert.equal(await page.$eval(card,el=>el.hash),'');
  // A known verse deep-link should not jump back after the reader changes layout.
  await page.setViewport({width:1280,height:840});
  await page.goto(origin+knFirst+'#'+wanted,{waitUntil:'load'});
  await page.waitForSelector('#kh01-ch001-v018');
  await page.$eval('#kh01-ch001-v018',el=>el.scrollIntoView({block:'start'}));
  await page.waitForFunction(()=>parseInt(document.querySelector('.reader-position-verse')?.textContent.replace(/[^೦-೯]/g,'').replace(/[೦-೯]/g,d=>'೦೧೨೩೪೫೬೭೮೯'.indexOf(d)))>=15);
  await openReadingOptions();
  await page.click('[data-mode="individual"]');
  await page.waitForFunction(()=>parseInt(document.querySelector('.reader-position-verse')?.textContent.replace(/[^೦-೯]/g,'').replace(/[೦-೯]/g,d=>'೦೧೨೩೪೫೬೭೮೯'.indexOf(d)))>=15);
  // Regression from a phone screenshot: a deep link into Kannada Chapter 2
  // should scroll the page, not trap the reader above a large blank region.
  await page.setViewport({width:390,height:760,isMobile:true,hasTouch:true});
  const mobileReader=origin+'/kn/mudgala-purana/khanda-1/2/';
  const firstVerse='kh01-ch002-v001';
  await page.goto(mobileReader+'#'+firstVerse,{waitUntil:'load'});
  await page.waitForFunction(id=>{
    const pane=document.querySelector('#reader-scroll'),bar=document.querySelector('.reader-position');
    const b=bar.getBoundingClientRect(),v=document.getElementById(id).getBoundingClientRect();
    return getComputedStyle(pane).overflowY==='visible' && getComputedStyle(bar).position==='sticky' &&
      Math.abs(b.top-(document.querySelector('.sacred-masthead')?.offsetHeight||0))<=2 && v.top>=b.bottom-2 && v.top<innerHeight &&
      b.height<90 && pane.scrollTop===0 && window.scrollY>0 && !!bar.querySelector('.reader-position-verse').textContent;
  },{timeout:6000},firstVerse);
  await page.evaluate(()=>window.scrollBy(0,500));
  await page.waitForFunction(()=>{
    const bar=document.querySelector('.reader-position').getBoundingClientRect();
    return Math.abs(bar.top-(document.querySelector('.sacred-masthead')?.offsetHeight||0))<2 && window.scrollY>500;
  });
  await page.setViewport({width:390,height:620,isMobile:true,hasTouch:true});
  assert.equal(await page.$eval('#reader-scroll',e=>getComputedStyle(e).overflowY),'visible');
  assert.ok(await page.$eval('.reader-position',e=>Math.abs(e.getBoundingClientRect().top-(document.querySelector('.sacred-masthead')?.offsetHeight||0))<2));
  // A short landscape or zoomed viewport still needs a readable chapter.
  await page.setViewport({width:390,height:250,isMobile:true,hasTouch:true});
  const readerURL=origin+read.url;
  await page.goto(readerURL,{waitUntil:'load'});
  await page.keyboard.press('Tab');
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(()=>document.activeElement.id),'main');
  await page.goto(readerURL+'#'+wanted,{waitUntil:'load'});
  await page.waitForFunction(id=>{
    const pane=document.querySelector('#reader-scroll'), verse=document.getElementById(id);
    const top=verse.getBoundingClientRect().top;
    return getComputedStyle(pane).overflowY==='visible' && pane.clientHeight>250 &&
      top>=0 && top<innerHeight && window.scrollY>0;
  },{timeout:5000},wanted);
  // Exercise the real production-origin consent script without contacting
  // production or GA. The network mock only serves our checked build output.
  const consent=await browser.newPage();
  await consent.setViewport({width:320,height:650,isMobile:true,hasTouch:true});
  const publicOrigin='https://mudgalapurana.com';
  await consent.setRequestInterception(true);
  const unexpected=[], analytics=[];
  let collecting=false;
  consent.on('request', async req=>{
    try {
      const url=new URL(req.url());
      if (collecting && url.origin===publicOrigin && url.pathname==='/api/reader-analytics/' && req.method()==='POST') {
        const data=buildPayload(JSON.parse(await req.fetchPostData()));
        analytics.push(data?.events[0]??null);
        return await req.respond({status:204});
      }
      if(url.origin!==publicOrigin || req.method()!=='GET') {
        if(req.method()!=='GET') unexpected.push(url.pathname);
        return await req.abort();
      }
      const res=await fetch(origin+url.pathname);
      await req.respond({status:res.status,contentType:res.headers.get('content-type'),
        body:Buffer.from(await res.arrayBuffer())});
    } catch { await req.abort().catch(()=>{}); }
  });
  for(const {url} of [routes[0],routes.find(r=>r.lang==='kn'&&r.script),routes.find(r=>r.lang==='ar'&&r.script)].filter(Boolean)){
    await consent.goto(publicOrigin+url,{waitUntil:'load'});
    const requiresConsent=process.env.VERCEL_ENV==='production' && !!process.env.MUDGALA_GA4_API_SECRET;
    const exists=await consent.$('#cookie-banner');
    if(!requiresConsent && !exists) continue;
    assert.ok(exists,url+' production consent markup');
    const layout=await consent.$eval('#cookie-banner',e=>({parent:e.parentElement.tagName,
      position:getComputedStyle(e).position,hidden:e.hidden}));
    if (url==='/') assert.deepEqual(layout,{parent:'BODY',position:'static',hidden:false},url);
    if (layout.hidden) {
      await consent.focus('[data-cookie-settings]');
      await consent.keyboard.press('Enter');
    }
    await consent.focus('[data-cookie-choice="0"]');
    await consent.keyboard.press('Enter');
    assert.equal(await consent.$eval('#cookie-banner',e=>e.hidden),true,url+' keyboard reject');
    assert.match(await consent.evaluate(()=>document.cookie),/__Host-mp-analytics-v3=0/);
    await consent.focus('[data-cookie-settings]');
    await consent.keyboard.press('Enter');
    assert.equal(await consent.evaluate(()=>document.activeElement.id),'cookie-heading');
    await consent.keyboard.press('Escape');
    assert.equal(await consent.evaluate(()=>document.activeElement.hasAttribute('data-cookie-settings')),true);
  }
  // Click actual generated download controls. Collect strictly within the browser
  // test; nothing reaches the hosted collector or Google.
  await consent.evaluateOnNewDocument(()=>{
    window.analyticsAttempts=0;
    const fetcher=window.fetch;
    window.fetch=(...args)=>{
      if(args[0]==='/api/reader-analytics/') window.analyticsAttempts++;
      return fetcher(...args);
    };
    document.addEventListener('click',e=>{
      if(e.target.closest?.('main a.download-link[href^="/book/"]')) e.preventDefault();
    });
  });
  await consent.goto(publicOrigin+'/downloads/',{waitUntil:'load'});
  const downloadConsent=await consent.$('#cookie-banner');
  const requiresDownloadConsent=process.env.VERCEL_ENV==='production' && !!process.env.MUDGALA_GA4_API_SECRET;
  if(requiresDownloadConsent) assert.ok(downloadConsent,'missing download consent markup');
  if(downloadConsent) {
    const chooseDownloadConsent=async value=>{
      if(await consent.$eval('#cookie-banner',e=>e.hidden)) await consent.click('[data-cookie-settings]');
      const button='[data-cookie-choice="'+value+'"]';
      await consent.waitForSelector(button,{visible:true});
      await consent.click(button);
    };
    assert.equal(await consent.evaluate(()=>window.analyticsAttempts),0,'no page event before opt-in');
    await chooseDownloadConsent('0');
    const selectors=['li:nth-child(1) a:nth-of-type(1)','li:nth-child(1) a:nth-of-type(2)','li:nth-child(1) a:nth-of-type(3)'];
    const clickDownload=sel=>consent.click('#khanda-downloads '+sel);
    for(const sel of selectors) await clickDownload(sel);
    assert.equal(await consent.evaluate(()=>window.analyticsAttempts),0,'declined file click emitted analytics');
    collecting=true;
    await chooseDownloadConsent('1');
    const waitForEvents=async expected=>{
      for(let i=0;i<100&&analytics.length<expected.length;i++) await new Promise(resolve=>setTimeout(resolve,50));
      // Transport may reorder independent page metrics. Require the exact event
      // multiset and also count attempts that never reach a validated payload.
      assert.deepEqual(analytics.map(event=>event?.name).sort(),[...expected].sort(),'unexpected analytics events');
      assert.equal(await consent.evaluate(()=>window.analyticsAttempts),expected.length,'unexpected analytics attempt count');
    };
    const expected=['page_view','page_load_timing'];
    await waitForEvents(expected);
    const timing=analytics.find(event=>event?.name==='page_load_timing');
    assert.match(timing.params.mp_metric,/^(under_1s|1_to_3s|3_to_10s|over_10s)$/);
    const waitFileEvent=async action=>{
      const name=action==='view'?'pdf_view':'file_download';
      const offset=expected.length;
      expected.push(name);
      await waitForEvents(expected);
      assert.equal(analytics[offset]?.name,name,'unexpected event for file action '+action);
      return analytics[offset];
    };
    for(let scope=1;scope<=9;scope++) {
      for(const [i,[format,action]] of [['pdf','view'],['pdf','download'],['epub','download']].entries()) {
        const sel='li:nth-child('+scope+') a:nth-of-type('+(i+1)+')';
        await clickDownload(sel);
        const event=await waitFileEvent(action);
        const filename='mudgala-purana-khanda-'+scope+'-illustrated.'+format;
        const {mp_action,mp_file_scope,file_extension,file_name,link_url}=event.params;
        assert.deepEqual([mp_action,mp_file_scope,file_extension,file_name,link_url],
          [action,String(scope),format,filename,publicOrigin+'/book/'+filename]);
      }
    }
    for(const [filename,format,action,selectorSuffix] of [
      ['mudgala-purana-nine-khandas-kannada.pdf','pdf','view',':not([download])'],
      ['mudgala-purana-nine-khandas-kannada.pdf','pdf','download','[download]'],
      ['mudgala-purana.epub','epub','download','']]) {
      await consent.click('main a.download-link[href="/book/'+filename+'"]'+selectorSuffix);
      const {params}=await waitFileEvent(action);
      assert.deepEqual([params.mp_action,params.mp_file_scope,params.file_extension,params.file_name,params.link_url],
        [action,'full',format,filename,publicOrigin+'/book/'+filename]);
    }
    await waitForEvents(expected);
    const beforeRevoke=await consent.evaluate(()=>window.analyticsAttempts);
    await chooseDownloadConsent('0');
    collecting=false;
    for(const sel of selectors) await clickDownload(sel);
    assert.equal(await consent.evaluate(()=>window.analyticsAttempts),beforeRevoke,'revoked file click emitted analytics');
    const counts=Object.fromEntries([...new Set(expected)].map(name=>
      [name,analytics.filter(event=>event?.name===name).length]));
    console.log('PASS: downloads consent event counts',counts);
  }
  assert.deepEqual(unexpected,[],'reject must not emit analytics');
  await consent.close();
  await page.goto(origin+'/downloads/',{waitUntil:'load'});
  const volumes=await page.$$eval('#khanda-downloads li',items=>items.map(li=>[...li.querySelectorAll('a')].map(a=>[a.getAttribute('href'),a.hasAttribute('download')])));
  assert.equal(volumes.length,9);
  for(const [i,files] of volumes.entries()){
    const stem='/book/mudgala-purana-khanda-'+(i+1)+'-illustrated';
    assert.deepEqual(files,[[stem+'.pdf',false],[stem+'.pdf',true],[stem+'.epub',true]]);
    for(const [suffix,magic] of [['.pdf','%PDF-'],['.epub','PK']]){
      const obj=await fs.open(path.join(root,stem+suffix),'r');
      try{const bytes=Buffer.alloc(magic.length);await obj.read(bytes,0,bytes.length,0);assert.equal(bytes.toString(),magic,stem);}
      finally{await obj.close();}
    }
  }
  // Detailed storefront UX acceptance from the live-site review.
  await page.goto(origin+'/downloads/',{waitUntil:'load'});
  const downloadFacts=await page.$$eval('.download-volume-meta',nodes=>nodes.map(e=>e.textContent));
  const printCatalog=JSON.parse(await fs.readFile(path.join('downloads','illustrated-edition.json'),'utf8'));
  assert.equal(downloadFacts.length,9);
  const sizeLabel=bytes=>bytes>=1_000_000?(bytes/1_000_000).toFixed(1)+' MB':Math.round(bytes/1000)+' KB';
  for(const [i,actual] of downloadFacts.entries()){
    const files=printCatalog.khandaDownloads[String(i+1)];
    const pdf=await fs.stat(path.join(root,'book',files.pdf.filename));
    const epub=await fs.stat(path.join(root,'book',files.epub.filename));
    assert.ok(actual.includes(files.pdf.physicalPages+' pages, '+sizeLabel(pdf.size)));
    assert.ok(actual.includes('EPUB: '+sizeLabel(epub.size)));
  }
  const english='/en/mudgala-purana/khanda-1/1/';
  for(const width of [320,360,390]){
    await page.setViewport({width,height:820,isMobile:true,hasTouch:true});
    await page.goto(origin+'/',{waitUntil:'load'});
    assert.equal(await page.$('#language-unavailable,#unavailable-language-list,#language-list [data-available="false"]'),null);
    assert.doesNotMatch(await page.$eval('#languages',el=>el.textContent),/Languages not yet available|Not yet available/);
    const counts=await page.$$eval('#language-list a[data-edition]',links=>links.map(a=>a.dataset.edition));
    assert.equal(counts.length,catalog.editions.length);
    const search='#find-language';
    await page.type(search,'English');
    const enCoverage=await page.$eval('a[data-edition="en"] .language-coverage',e=>e.textContent);
    const en=catalog.editions.find(e=>e.code==='en');
    assert.equal(enCoverage,en.chapterCount+' of '+catalog.editions.find(e=>e.code==='kn').chapterCount+' chapters');
    await page.$eval(search,e=>{e.value='';e.dispatchEvent(new Event('input',{bubbles:true}));});
    await page.type(search,'no-such-language-zzzz');
    assert.equal(await page.$$eval('#language-list li:not([hidden])',els=>els.length),0);
    assert.equal(await page.$eval('#empty',el=>el.hidden),false);
    assert.equal(await page.$eval('#result-count',el=>el.textContent),'0 languages');
    await page.$eval(search,e=>{e.value='';e.dispatchEvent(new Event('input',{bubbles:true}));});
    assert.equal(await page.$$eval('#language-list li:not([hidden])',els=>els.length),catalog.editions.length);
    assert.equal(await page.$eval('#empty',el=>el.hidden),true);
    if(width===360){
      await page.evaluate(()=>localStorage.removeItem('mudgala.reading-position.v1'));
      await page.type(search,'English');
      await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('a[data-edition="en"]')]);
      assert.equal(new URL(page.url()).pathname,english);
      await page.goto(origin+'/en/mudgala-purana/khanda-1/1/#kh01-ch001-v004',{waitUntil:'load'});
      await page.waitForFunction(()=>JSON.parse(localStorage.getItem('mudgala.reading-position.v1')||'{}').en?.anchor==='kh01-ch001-v004');
      await page.goto(origin+'/',{waitUntil:'load'});
      assert.match(await page.$eval('a[data-edition="en"]',e=>e.textContent),/Continue reading/);
      await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('a[data-edition="en"]')]);
      assert.equal(new URL(page.url()).pathname,english);
      assert.equal(new URL(page.url()).hash,'#kh01-ch001-v004');
    }
    for(const [url,language] of [[english,'en'],[knFirst,'kn']]){
      await page.goto(origin+url,{waitUntil:'load'});
      assert.equal(await page.$eval('.story-art figure,.story-art',e=>e.lang),language);
      assert.deepEqual(await page.$$eval('.sacred-picker label',labels=>labels.map(l=>l.htmlFor)),['reading-language','khanda-select','chapter-select']);
      assert.ok(await page.$eval('.sacred-chapter-banner',e=>e.getBoundingClientRect().height<250),'Compact mobile chapter opening');
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
      await openReadingOptions();
  await page.click('[data-mode="individual"]');
      assert.equal(await page.$eval('[data-mode="individual"]',e=>e.getAttribute('aria-pressed')),'true');
      const scaleBefore=await page.$eval('#reader-scroll',e=>Number(e.style.getPropertyValue('--reading-scale')));
      await page.click('#larger');
      assert.equal(await page.$eval('#reader-scroll',e=>Number(e.style.getPropertyValue('--reading-scale'))),Math.min(1.8,Math.round((scaleBefore+.1)*100)/100));
      await page.click('[data-mode="grouped"]');
      assert.equal(await page.$eval('[data-mode="grouped"]',e=>e.getAttribute('aria-pressed')),'true');
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
    }
  }
  // Gentle menu motion is optional; the reduced-motion preference keeps controls instant.
  await page.setViewport({width:390,height:844,isMobile:true,hasTouch:true});
  await page.goto(origin+'/',{waitUntil:'load'});
  await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
  await page.click('#menu-button');
  assert.equal(await page.$eval('#menu-button',e=>e.getAttribute('aria-expanded')),'true');
  assert.equal(await page.$eval('#mobile-menu',e=>getComputedStyle(e).animationName),'none');
  await page.keyboard.press('Escape');
  assert.equal(await page.$eval('#mobile-menu',e=>e.hidden),true);
  await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'no-preference'}]);
  await page.click('#menu-button');
  assert.equal(await page.$eval('#mobile-menu',e=>getComputedStyle(e).animationName),'sacred-menu-enter');
  await page.keyboard.press('Escape');
  await page.emulateMediaFeatures([]);
  // Actual playback on a regular reader, then home-to-resume with the same verse and controls.
  await page.goto(origin+english+'#'+wanted,{waitUntil:'load'});
  const audioButton='#'+wanted+' .verse-audio-play';
  await page.waitForSelector(audioButton);
  await page.click(audioButton);
  await page.waitForSelector(audioButton+'[aria-pressed="true"]',{timeout:7500});
  await page.click(audioButton);
  await page.waitForSelector(audioButton+'[aria-pressed="false"]');
  await page.goto(origin+'/',{waitUntil:'load'});
  assert.equal(await page.$eval('[data-hero-read]',el=>el.getAttribute('href')),english+'#'+wanted);
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.click('[data-hero-read]')]);
  assert.equal(new URL(page.url()).hash,'#'+wanted);
  await page.waitForSelector(audioButton);
  await Promise.all([page.waitForNavigation({waitUntil:'load'}),page.select('#reading-language','kn')]);
  assert.equal(new URL(page.url()).pathname,knFirst);
  assert.equal(new URL(page.url()).hash,'#'+wanted);
  // Download checks prove file signatures without copying the whole PDF.
  for(const [name,magic] of [['mudgala-purana-nine-khandas-kannada.pdf','%PDF-'],['mudgala-purana.epub','PK']]){
    const f=await fs.open(path.join(root,'book',name),'r');
    try {
      const b=Buffer.alloc(magic.length); await f.read(b,0,b.length,0);
      assert.equal(b.toString(),magic,name);
    } finally { await f.close(); }
  }
  console.log('Artwork caption coverage: '+missingArtCaptions.size+' untranslated plate/locale pairs use localized verse-only fallback.');
  if(missingArtCaptions.size) console.warn('Untranslated artwork captions: '+[...missingArtCaptions].sort().join(', '));
  if(allTranslations) assert.equal(missingArtCaptions.size,0,'Every published translated reader must have localized artwork captions: '+[...missingArtCaptions].sort().join(', '));
  if(allTranslations) console.log('Checked '+additionalRoutes.length+' additional translated chapters at 320 CSS px with axe.');
  console.log('Checked '+routes.length+' routes at five widths, automated accessibility, keyboard and consent controls, saved verse, and downloads.');
} finally {
  await browser?.close();
  await new Promise(resolve=>server.close(resolve));
}

