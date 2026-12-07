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
  let scale=1,mode='grouped',anchors=[],saveTimer;
  function anchor(){
    const hash=location.hash.slice(1), old=/^v-(\d+)\.(\d+)\.(\d+)$/.exec(hash);
    return old?'kh'+old[1].padStart(2,'0')+'-ch'+old[2].padStart(3,'0')+'-v'+old[3].padStart(3,'0'):hash;
  }
  function locate(id){const x=document.getElementById(id);return x&&content.contains(x)?x:null;}
  const pageScroll=()=>getComputedStyle(pane).overflowY==='visible';
  const scrollPosition=()=>pageScroll()?window.scrollY:pane.scrollTop;
  function setScroll(y){if(pageScroll())window.scrollTo(0,y);else pane.scrollTop=y;}
  function readingTop(){return pageScroll()?(position?.offsetHeight||0):pane.getBoundingClientRect().top;}
  function updateStickyOffset(){
    document.documentElement.style.setProperty('--reader-sticky-offset', (position?.offsetHeight||0)+'px');
  }
  function align(id,focus=false){
    const x=locate(id);if(!x)return;
    setScroll(scrollPosition()+x.getBoundingClientRect().top-readingTop()-12);
    if(focus&&x.hasAttribute('tabindex'))x.focus({preventScroll:true});
  }
  function visibleVerse(){
    const top=readingTop()+12;
    let lo=0,hi=anchors.length;
    while(lo<hi){
      const mid=(lo+hi)>>1;
      if(anchors[mid].getBoundingClientRect().bottom>top)hi=mid;else lo=mid+1;
    }
    return (anchors[lo]||anchors.at(-1))?.id||'';
  }
  function savePosition(){
    const verse=visibleVerse();
    if(verse){
      if(!listening)readingEdition.save(code,location.pathname,verse);
      const n=Number(verse.match(/v(\d+)$/)?.[1]);
      if(versePosition && n)versePosition.textContent=verseLabel+' '+number(n);
    }
  }
  function queueSave(){
    if(saveTimer)return;
    saveTimer=setTimeout(()=>{saveTimer=undefined;savePosition();},250);
  }
  function languagePath(){
    const url=new URL('/',location.href);url.hash='languages';url.searchParams.set('k',k);url.searchParams.set('c',c);
    // Retain a linked verse, or the first verse currently in the reading pane.
    let verse=anchor();
    if(!readingEdition.versePattern.test(verse)){
      const top=readingTop();
      verse=[...content.querySelectorAll('[id]')].find(el=>readingEdition.versePattern.test(el.id)&&el.getBoundingClientRect().bottom>top+10)?.id||'';
    }
    if(verse)url.searchParams.set('verse',verse);return url.href;
  }
  function render(){
    const frame=document.createElement('template');frame.innerHTML=initial;
    const chapter=frame.content.querySelector('section[id^="ch"]');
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
        for(const item of pending){const v=item.querySelector('.verse'),m=item.querySelector('.meaning');item.replaceChildren(v);vs.append(item);ms.append(m);}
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
  K.addEventListener('change',()=>location.assign(K.selectedOptions[0]?.dataset.url||readingEdition.chapter(+K.value,1)));
  C.addEventListener('change',()=>location.assign(C.selectedOptions[0]?.dataset.url||readingEdition.chapter(k,+C.value)));
  L.addEventListener('change',()=>{const choice=L.value;const target=L.selectedOptions[0]?.dataset.url;L.value=code;if(choice==='browse')location.assign(languagePath());else if(target&&choice!==code){const verse=visibleVerse()||anchor();location.assign(target+(verse?'#'+verse:''));}else readingEdition.remember(choice);});
  languageLink.addEventListener('click',()=>{languageLink.href=languagePath();});
  content.addEventListener('click',e=>{
    const link=e.target.closest('a[href^="#"]');
    if(!link||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    const hash=link.getAttribute('href');
    if(!locate(hash.slice(1)))return;
    e.preventDefault();history.pushState(null,'',hash);align(hash.slice(1),e.detail===0);
  });
  window.addEventListener('hashchange',()=>align(anchor()));
  modeButtons.forEach(button=>button.addEventListener('click',()=>{
    if(button.dataset.mode===mode)return;
    const top=scrollPosition();mode=button.dataset.mode;
    for(const x of modeButtons)x.setAttribute('aria-pressed',String(x===button));
    render();setScroll(top);align(anchor());status.textContent=button.textContent;
  }));
  function resize(delta){scale=Math.min(1.4,Math.max(.9,Math.round((scale+delta)*100)/100));pane.style.setProperty('--reading-scale',String(scale));status.textContent=sizeLabel+' '+Math.round(scale*100)+'%';}
  document.querySelector('#smaller').addEventListener('click',()=>resize(-.1));
  document.querySelector('#larger').addEventListener('click',()=>resize(.1));
  if(!listening)readingEdition.remember(code);
  document.body.classList.remove('no-enhancements');
  render();
  if(position && chapterPosition){
    chapterPosition.textContent=content.querySelector('.chapter-title')?.textContent||'';
    position.hidden=false;
    updateStickyOffset();
    if(typeof ResizeObserver==='function')new ResizeObserver(updateStickyOffset).observe(position);
  }
  pane.addEventListener('scroll',queueSave,{passive:true});
  window.addEventListener('scroll',()=>{if(pageScroll())queueSave();},{passive:true});
  window.addEventListener('pagehide',savePosition);
  requestAnimationFrame(()=>{if(anchor())align(anchor());queueSave();});
})();
