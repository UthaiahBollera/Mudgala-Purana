(() => {
  const pane=document.querySelector('#reader-scroll'), content=document.querySelector('#chapter-content');
  const K=document.querySelector('#khanda-select'), C=document.querySelector('#chapter-select'), L=document.querySelector('#reading-language');
  const languageLink=document.querySelector('#reader-languages'), status=document.querySelector('#reading-status');
  const k=+document.body.dataset.khanda,c=+document.body.dataset.chapter;
  const modeButtons=[...document.querySelectorAll('[data-mode]')], initial=content.innerHTML;
  const code=document.body.dataset.edition||'kn';
  const listening=new URLSearchParams(location.search).get('listen')==='1';
  const number=n=>code==='kn'?String(n).replace(/\d/g,d=>'೦೧೨೩೪೫೬೭೮೯'[+d]):String(n);
  const verseLabel=document.body.dataset.verseLabel||'ಶ್ಲೋಕ';
  const sizeLabel=document.body.dataset.sizeLabel||'ಅಕ್ಷರದ ಗಾತ್ರ';
  const position=document.querySelector('.reader-position');
  const chapterPosition=position?.querySelector('.reader-position-chapter');
  const versePosition=position?.querySelector('.reader-position-verse');
  const verseTotal=position?.querySelector('.reader-position-total'),positionFill=position?.querySelector('.reader-position-fill');
  const prefsKey='mudgala.reader-settings.v1';
  let prefs={};
  try{prefs=JSON.parse(localStorage.getItem(prefsKey)||'{}')||{};}catch{}
  let scale=Number.isFinite(prefs.scale)?Math.min(1.8,Math.max(.9,prefs.scale)):1;
  let mode=['individual','grouped'].includes(prefs.mode)?prefs.mode:matchMedia('(max-width:760px)').matches?'individual':'grouped',anchors=[],saveTimer;
  let preferredAnchor=anchor();
  const script=document.querySelector('#shloka-script');
  let scriptValue=prefs.script==='deva'?'deva':'latin';
  const toolbar=document.querySelector('#reader-options'), toggle=document.querySelector('.reader-options-toggle');
  const focusToggle=document.querySelector('.reader-focus-toggle');
  function rememberSettings(){try{localStorage.setItem(prefsKey,JSON.stringify({scale,mode,script:scriptValue}));}catch{}}
  const closeOptions=toolbar?.querySelector('.reader-options-close'),scrim=document.querySelector('.reader-options-scrim');
  let modalSiblings=[];
  function openOptions(open){
    if(!toolbar||!toggle)return;
    const wasOpen=toggle.getAttribute('aria-expanded')==='true';
    toolbar.classList.toggle('options-open',open);
    toggle.setAttribute('aria-expanded',String(open));
    if(scrim)scrim.hidden=!open;
    document.body.classList.toggle('reader-options-open',open);
    if(open){
      toolbar.setAttribute('role','dialog');
      toolbar.setAttribute('aria-modal','true');
      toolbar.setAttribute('aria-labelledby','reader-sheet-title');
      modalSiblings=[...document.querySelectorAll('.sacred-masthead,.reader-position,.reader-scroller,.reader-pagination,.chapter-audio-dock')].filter(e=>!e.inert);
      for(const e of modalSiblings)e.inert=true;
      closeOptions?.focus({preventScroll:true});
    }else{
      for(const e of modalSiblings)e.inert=false;
      modalSiblings=[];
      toolbar.removeAttribute('role');toolbar.removeAttribute('aria-modal');toolbar.removeAttribute('aria-labelledby');
      if(wasOpen)toggle.focus({preventScroll:true});
    }
  }
  closeOptions?.addEventListener('click',()=>openOptions(false));
  scrim?.addEventListener('click',()=>openOptions(false));
  window.addEventListener('resize',()=>{
    if(toggle?.getAttribute('aria-expanded')==='true'&&getComputedStyle(toggle).display==='none')openOptions(false);
  });
  function setFocus(on){
    const verse=visibleVerse(), scrolled=scrollPosition()>headerOffset()+100;
    openOptions(false);
    document.body.classList.toggle('reader-focus',on);
    focusToggle.setAttribute('aria-pressed',String(on));
    updateStickyOffset();
    if(scrolled&&verse)align(verse);
    queueSave();
  }
  focusToggle?.addEventListener('click',()=>setFocus(!document.body.classList.contains('reader-focus')));
  toggle?.addEventListener('click',()=>openOptions(toggle.getAttribute('aria-expanded')!=='true'));
  document.addEventListener('keydown',event=>{
    if(toggle?.getAttribute('aria-expanded')==='true'){
      if(event.key==='Escape'){event.preventDefault();openOptions(false);return;}
      if(event.key==='Tab'){
        const items=[...toolbar.querySelectorAll('button,select,a[href],input')].filter(e=>!e.disabled&&e.getClientRects().length);
        if(items.length&&event.shiftKey&&document.activeElement===items[0]){event.preventDefault();items.at(-1).focus();}
        else if(items.length&&!event.shiftKey&&document.activeElement===items.at(-1)){event.preventDefault();items[0].focus();}
      }
    }else if(event.key==='Escape'&&document.body.classList.contains('reader-focus')){setFocus(false);focusToggle.focus({preventScroll:true});}
  });
  const jump=document.querySelector('#sacred-jump'),grid=document.querySelector('.sacred-grid');
  const guide=document.querySelector('.sacred-progress'),fill=document.querySelector('.sacred-progress-fill');
  function anchor(){
    const hash=location.hash.slice(1), old=/^v-(\d+)\.(\d+)\.(\d+)$/.exec(hash);
    return old?'kh'+old[1].padStart(2,'0')+'-ch'+old[2].padStart(3,'0')+'-v'+old[3].padStart(3,'0'):hash;
  }
  function locate(id){const x=document.getElementById(id);return x&&content.contains(x)?x:null;}
  const pageScroll=()=>getComputedStyle(pane).overflowY==='visible';
  const scrollPosition=()=>pageScroll()?window.scrollY:pane.scrollTop;
  function setScroll(y){(pageScroll()?window:pane).scrollTo({top:y,behavior:"instant"});}
  const header=document.querySelector('.sacred-masthead');
  const headerOffset=()=>pageScroll()&&header&&getComputedStyle(header).position==='sticky'?header.offsetHeight:0;
  function readingTop(){return pageScroll()?headerOffset()+(position?.offsetHeight||0):pane.getBoundingClientRect().top;}
  function updateStickyOffset(){
    document.documentElement.style.setProperty('--reader-sticky-offset', (headerOffset()+(position?.offsetHeight||0))+'px');
    document.documentElement.style.setProperty('--sacred-header-offset',headerOffset()+'px');
  }
  function align(id,focus=false){
    const x=locate(id);if(!x)return;
    if(readingEdition.versePattern.test(id))preferredAnchor=id;
    setScroll(scrollPosition()+x.getBoundingClientRect().top-readingTop()-12);
    if(focus&&x.hasAttribute('tabindex'))x.focus({preventScroll:true});
  }
  function visibleVerse(){
    const top=readingTop()+12;
    // An intentional verse selection survives layout shifts and the browser
    // scrolling a verse's audio button into view. Actual reading scroll clears it.
    const linked=locate(preferredAnchor);
    if(linked && readingEdition.versePattern.test(linked.id)){
      const box=linked.getBoundingClientRect();
      const bottom=pageScroll()?innerHeight:pane.getBoundingClientRect().bottom;
      if(box.top<bottom-12&&box.bottom>top)return linked.id;
      preferredAnchor='';
    }
    let lo=0,hi=anchors.length;
    while(lo<hi){
      const mid=(lo+hi)>>1;
      if(anchors[mid].getBoundingClientRect().bottom>top)hi=mid;else lo=mid+1;
    }
    return (anchors[lo]||anchors.at(-1))?.id||'';
  }
  function savePosition(preferred){
    const verse=typeof preferred==='string'&&locate(preferred)&&readingEdition.versePattern.test(preferred)?preferred:visibleVerse();
    if(verse){
      if(!listening)readingEdition.save(code,location.pathname,verse);
      const n=Number(verse.match(/v(\d+)$/)?.[1]);
      if(versePosition && n)versePosition.textContent=verseLabel+' '+number(n);
      if(verseTotal)verseTotal.textContent=' / '+number(anchors.length);
      if(positionFill)positionFill.style.width=(100*(anchors.findIndex(a=>a.id===verse)+1)/Math.max(anchors.length,1))+'%';
      document.dispatchEvent(new CustomEvent('mp-reader-position',{detail:verse}));
      if(jump)jump.value=verse;
      if(guide){guide.textContent=number(n)+' / '+number(anchors.length);}
      if(fill)fill.style.width=(100*(anchors.findIndex(a=>a.id===verse)+1)/Math.max(anchors.length,1))+'%';
      if(grid){
        let current;
        for(const a of grid.children){
          const selected=a.hash==='#'+verse;
          if(selected)current=a;
          a.setAttribute('aria-current',String(selected));
        }
        if(current&&grid.clientHeight){
          const bounds=grid.getBoundingClientRect(), box=current.getBoundingClientRect();
          if(box.top<bounds.top)grid.scrollTop+=box.top-bounds.top;
          else if(box.bottom>bounds.bottom)grid.scrollTop+=box.bottom-bounds.bottom;
        }
      }
    }
  }
  function queueSave(){
    if(saveTimer)return;
    saveTimer=setTimeout(()=>{saveTimer=undefined;savePosition();},250);
  }
  function languagePath(){
    const url=new URL('/',location.href);url.hash='languages';url.searchParams.set('k',k);url.searchParams.set('c',c);
    if(listening)url.searchParams.set('listen','1');
    // Retain a linked verse, or the first verse currently in the reading pane.
    const verse=visibleVerse()||anchor();
    if(verse)url.searchParams.set('verse',verse);return url.href;
  }
  function render(){
    const frame=document.createElement('template');frame.innerHTML=initial;
    const chapter=frame.content.querySelector('section[id^="ch"]');
    if(script && scriptValue==='deva'){
      for(const v of chapter.querySelectorAll('.verse[data-devanagari]')){
        // Retain the canonical permalink and only swap the rendered Sanskrit.
        const num=v.querySelector('.num');
        if(num){v.replaceChildren(num,document.createTextNode(' '+v.dataset.devanagari));v.lang='sa-Deva';}
      }
    }
    for(const group of chapter.querySelectorAll('.review-group')){
      const verses=[...group.children].filter(e=>e.matches('.review-sloka'));
      if(mode==='individual'){
        const meanings=new Map([...group.querySelectorAll('[data-meaning-for]')].map(e=>[e.dataset.meaningFor,e.closest('.review-meaning')]));
        for(const v of verses){const m=meanings.get(v.id);if(m)v.after(m);}
      }else{
        const label=document.createElement('p');label.className='range-tag';label.textContent=group.getAttribute('aria-label')||'';group.prepend(label);
      }
    }
    if(mode==='grouped'){
      let pending=[];
      const flush=()=>{
        if(!pending.length)return;
        const box=document.createElement('section'),tag=document.createElement('p'),vs=document.createElement('div'),ms=document.createElement('div');
        box.className='packed-group';tag.className='range-tag';ms.className='packed-meanings';
        const start=+pending[0].id.match(/v(\d+)$/)[1],last=+pending.at(-1).id.match(/v(\d+)$/)[1];
        tag.textContent=verseLabel+' '+number(start)+(last===start?'':'–'+number(last));
        pending[0].before(box);box.append(tag,vs,ms);
        for(const item of pending){const v=item.querySelector('.verse'),m=item.querySelector('.meaning');
          const index=document.createElement('span');index.className='meaning-reference';
          index.textContent=verseLabel+' '+number(+item.id.match(/v(\d+)$/)[1]);
          m.dataset.meaningFor=item.id;
          m.prepend(index);item.replaceChildren(v);vs.append(item);ms.append(m);}
        pending=[];
      };
      for(const item of Array.from(chapter.children)){
        if(!item.matches('article[id]')||!/[a-z]?-v\d+$/.test(item.id)||!item.querySelector('.verse')||!item.querySelector('.meaning')||item.children.length!==2){flush();continue;}
        const n=+item.id.match(/v(\d+)$/)[1],p=pending.at(-1);
        if(p&&n!==+p.id.match(/v(\d+)$/)[1]+1)flush();
        pending.push(item);if(pending.length===4)flush();
      }
      flush();
    }
    content.replaceChildren(chapter);
    anchors=[...content.querySelectorAll('[id]')].filter(el=>readingEdition.versePattern.test(el.id));
  }
  function goToChapter(path,verse){
    const target=new URL(path,location.origin);
    if(listening)target.searchParams.set('listen','1');
    if(verse)target.hash=verse;
    location.assign(target);
  }
  K.addEventListener('change',()=>goToChapter(K.selectedOptions[0]?.dataset.url||readingEdition.chapter(+K.value,1)));
  C.addEventListener('change',()=>goToChapter(C.selectedOptions[0]?.dataset.url||readingEdition.chapter(k,+C.value)));
  L.addEventListener('change',()=>{
    const choice=L.value,target=L.selectedOptions[0]?.dataset.url;
    L.value=code;
    if(choice==='browse')location.assign(languagePath());
    else if(target&&choice!==code)goToChapter(target,visibleVerse()||anchor());
    else if(!listening)readingEdition.remember(choice);
  });
  languageLink.addEventListener('click',()=>{languageLink.href=languagePath();});
  document.querySelectorAll('[data-reader-languages]').forEach(link=>link.addEventListener('click',()=>{link.href=languagePath();}));
  content.addEventListener('click',e=>{
    const audio=e.target.closest('.verse-audio-play');
    if(audio){
      const id=audio.closest('[id]')?.id;
      if(id&&readingEdition.versePattern.test(id)){preferredAnchor=id;savePosition(id);}
      return;
    }
    const link=e.target.closest('a[href^="#"]');
    if(!link||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    const hash=link.getAttribute('href');
    if(!locate(hash.slice(1)))return;
    e.preventDefault();history.pushState(null,'',hash);align(hash.slice(1),e.detail===0);savePosition(hash.slice(1));
  });
  window.addEventListener('hashchange',()=>{align(anchor());savePosition(anchor());});
  modeButtons.forEach(button=>button.addEventListener('click',()=>{
    if(button.dataset.mode===mode)return;
    const top=scrollPosition(),verse=visibleVerse();mode=button.dataset.mode;rememberSettings();
    for(const x of modeButtons)x.setAttribute('aria-pressed',String(x===button));
    render();setScroll(top);if(verse)align(verse);status.textContent=button.textContent;
  }));
  function applyScale(){pane.style.setProperty('--reading-scale',String(scale));}
  function resize(delta){
    const verse=visibleVerse(), scrolled=scrollPosition()>headerOffset()+100;
    scale=Math.min(1.8,Math.max(.9,Math.round((scale+delta)*100)/100));applyScale();rememberSettings();
    if(verse&&scrolled)align(verse);status.textContent=sizeLabel+' '+Math.round(scale*100)+'%';savePosition();
  }
  if(script){
    script.value=scriptValue;
    script.addEventListener('change',()=>{
      const verse=visibleVerse();scriptValue=script.value;rememberSettings();render();
      if(verse&&scrollPosition()>headerOffset()+100)align(verse);
    });
  }
  modeButtons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.mode===mode)));
  applyScale();
  document.querySelector('#smaller').addEventListener('click',()=>resize(-.1));
  document.querySelector('#larger').addEventListener('click',()=>resize(.1));
  if(!listening)readingEdition.remember(code);
  document.body.classList.remove('no-enhancements');
  render();
  if(jump){
    for(const v of anchors){
      const n=+v.id.match(/v(\d+)$/)[1], option=document.createElement('option');
      option.value=v.id;option.textContent=verseLabel+' '+number(n);jump.append(option);
      if(grid){const a=document.createElement('a');a.href='#'+v.id;a.textContent=number(n);a.setAttribute('aria-label',verseLabel+' '+number(n));grid.append(a);}
    }
    const go=id=>{if(locate(id)){history.pushState(null,'','#'+id);openOptions(false);align(id);savePosition(id);if(toggle&&getComputedStyle(toggle).display!=='none')toggle.focus({preventScroll:true});}};
    jump.addEventListener('change',()=>go(jump.value));
    grid?.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(a&&!e.ctrlKey&&!e.metaKey){e.preventDefault();go(a.hash.slice(1));}});
  }
  if(position && chapterPosition){
    chapterPosition.textContent=content.querySelector('.chapter-title')?.textContent||'';
    position.hidden=false;
    updateStickyOffset();
    if(typeof ResizeObserver==='function'){const observer=new ResizeObserver(updateStickyOffset);observer.observe(position);if(header)observer.observe(header);}
  }
  document.addEventListener('mp-audio-follow',event=>{
    const id=event.detail;
    if(typeof id==='string'&&locate(id)&&readingEdition.versePattern.test(id)){
      align(id);savePosition(id);
    }
  });
  const forgetSelection=()=>{preferredAnchor='';document.dispatchEvent(new Event('mp-audio-follow-off'));};
  window.addEventListener('wheel',e=>{if(!e.target.closest?.('#reader-options,.chapter-audio-dock'))forgetSelection();},{passive:true});
  window.addEventListener('touchmove',e=>{if(!e.target.closest?.('#reader-options,.chapter-audio-dock'))forgetSelection();},{passive:true});
  document.addEventListener('keydown',e=>{
    if(['ArrowUp','ArrowDown','PageUp','PageDown','Home','End',' '].includes(e.key)&&!e.target.closest?.('button,input,select,textarea,a'))forgetSelection();
  });
  window.addEventListener('pointerdown',e=>{
    if(e.clientX>=document.documentElement.clientWidth)forgetSelection();
  });
  pane.addEventListener('scroll',queueSave,{passive:true});
  window.addEventListener('scroll',()=>{if(pageScroll())queueSave();},{passive:true});
  window.addEventListener('pagehide',savePosition);
  // Fill the position immediately, before the first paint or audio initialization.
  savePosition(anchor()||anchors[0]?.id);
  requestAnimationFrame(()=>{if(anchor()){align(anchor());savePosition(anchor());}else queueSave();});
})();
