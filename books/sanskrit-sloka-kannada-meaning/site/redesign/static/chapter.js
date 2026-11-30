(() => {
  const pane=document.querySelector('#reader-scroll'), content=document.querySelector('#chapter-content');
  const K=document.querySelector('#khanda-select'), C=document.querySelector('#chapter-select'), L=document.querySelector('#reading-language');
  const languageLink=document.querySelector('#reader-languages'), status=document.querySelector('#reading-status');
  const k=+document.body.dataset.khanda,c=+document.body.dataset.chapter;
  const modeButtons=[...document.querySelectorAll('[data-mode]')], initial=content.innerHTML;
  const decimal=s=>s.replace(/[೦-೯]/g,d=>String('೦೧೨೩೪೫೬೭೮೯'.indexOf(d)));
  const current=document.querySelector('#reader-current-verse'), copy=document.querySelector('#copy-verse-link');
  const focusToggle=document.querySelector('#reader-focus-toggle');
  const verseId=n=>'kh'+String(k).padStart(2,'0')+'-ch'+String(c).padStart(3,'0')+'-v'+String(n).padStart(3,'0');
  const numberOf=id=>{const match=/^kh\d+-ch\d+-v(\d+)$/.exec(id||'');return match?Number(match[1]):0;};
  let scale=1,mode='grouped',active=0,positions=[],scheduled=false,reading=false,saveTimer;
  function refreshPositions(){
    positions=[...content.querySelectorAll('.verse-label,[data-meaning-for]')].map(el=>{
      const ref=el.dataset.meaningFor||el.closest('[id^="kh"]').id;
      return {el,ref,n:numberOf(ref)};
    }).filter(x=>x.n);
  }
  function updatePosition(){
    scheduled=false;
    if(!positions.length)return;
    const baseline=pane.getBoundingClientRect().top+Math.min(48,pane.clientHeight*.2);
    let low=0,high=positions.length;
    while(low<high){
      const mid=(low+high)>>>1;
      if(positions[mid].el.getBoundingClientRect().top<=baseline)low=mid+1;else high=mid;
    }
    const next=positions[low-1]?.n||0;
    if(next===active)return;
    active=next;
    current.textContent=active?'ಶ್ಲೋಕ '+active:'ಅಧ್ಯಾಯ ಆರಂಭ';
    copy.hidden=!active;
    if(reading){clearTimeout(saveTimer);saveTimer=setTimeout(savePosition,200);}
  }
  function schedulePosition(){
    if(!scheduled){scheduled=true;requestAnimationFrame(updatePosition);}
  }
  function savePosition(){
    if(reading && active)readingEdition.saveProgress('kn',k,c,active);
  }
  function startReading(){
    if(reading)return;
    reading=true;
    clearTimeout(saveTimer);
    saveTimer=setTimeout(savePosition,200);
  }
  for(const action of ['wheel','touchmove','pointerdown'])pane.addEventListener(action,startReading,{passive:true});
  pane.addEventListener('keydown',e=>{
    if(['ArrowUp','ArrowDown','PageUp','PageDown','Home','End',' '].includes(e.key))startReading();
  });
  pane.addEventListener('scroll',schedulePosition,{passive:true});
  window.addEventListener('pagehide',savePosition);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)savePosition();});
  if('ResizeObserver' in window)new ResizeObserver(schedulePosition).observe(content);
  window.addEventListener('resize',schedulePosition,{passive:true});
  copy.addEventListener('click',async()=>{
    if(!active)return;
    const url=new URL(location.pathname,location.origin);url.hash='verse-'+active;
    try{
      await navigator.clipboard.writeText(url.href);
      status.textContent='ಶ್ಲೋಕ '+active+'ರ ಕೊಂಡಿ ನಕಲಿಸಲಾಗಿದೆ';
      copy.classList.add('copied');clearTimeout(copy.feedback);
      copy.feedback=setTimeout(()=>copy.classList.remove('copied'),1800);
    }catch{
      // Keep a usable share URL when browser clipboard access is not available.
      history.replaceState(null,'',url.hash);
      status.textContent='ಶ್ಲೋಕದ ಕೊಂಡಿ ವಿಳಾಸ ಪಟ್ಟಿಯಲ್ಲಿದೆ';
    }
  });
  function anchor(){
    const hash=location.hash.slice(1), friendly=/^verse-([1-9]\d*)$/.exec(hash), old=/^v-(\d+)\.(\d+)\.(\d+)$/.exec(hash);
    if(friendly)return verseId(+friendly[1]);
    return old?'kh'+old[1].padStart(2,'0')+'-ch'+old[2].padStart(3,'0')+'-v'+old[3].padStart(3,'0'):hash;
  }
  function locate(id){const x=document.getElementById(id);return x&&content.contains(x)?x:null;}
  function align(id,focus=false){
    const x=locate(id);if(!x)return;
    pane.scrollTop+=x.getBoundingClientRect().top-pane.getBoundingClientRect().top-12;
    if(focus&&x.hasAttribute('tabindex'))x.focus({preventScroll:true});
    schedulePosition();
  }
  function languagePath(){
    const url=new URL('/',location.href);url.hash='languages';url.searchParams.set('k',k);url.searchParams.set('c',c);
    // Retain a linked verse, or the first verse currently in the reading pane.
    const verse=active?verseId(active):anchor();
    if(verse)url.searchParams.set('verse',verse);return url.href;
  }
  function render(){
    const frame=document.createElement('template');frame.innerHTML=initial;
    const chapter=frame.content.querySelector('section[id^="ch"]');
    for(const group of chapter.querySelectorAll('.review-group')){
      const verses=[...group.children].filter(e=>e.matches('.review-sloka'));
      if(mode==='individual'){
        const meanings=new Map([...group.querySelectorAll('[data-meaning-for]')].map(e=>[e.dataset.meaningFor,e.closest('.review-meaning')]));
        for(const v of verses){
          const m=meanings.get(v.id);
          if(!m)continue;
          const pair=document.createElement('article');
          pair.className='single-verse-pair';
          v.before(pair);pair.append(v,m);
        }
        group.querySelectorAll(':scope > hr').forEach(rule=>rule.remove());
      }else{
        const label=document.createElement('p');label.className='range-tag';label.textContent=decimal(group.getAttribute('aria-label')||'');group.prepend(label);
      }
    }
    if(mode==='grouped'){
      let pending=[];
      const flush=()=>{
        if(!pending.length)return;
        const box=document.createElement('section'),tag=document.createElement('p'),vs=document.createElement('div'),ms=document.createElement('div');
        box.className='packed-group';tag.className='range-tag';ms.className='packed-meanings';
        const start=+pending[0].id.match(/v(\d+)$/)[1],last=+pending.at(-1).id.match(/v(\d+)$/)[1];
        tag.textContent='ಶ್ಲೋಕ '+start+(last===start?'':'–'+last);
        pending[0].before(box);box.append(tag,vs,ms);
        for(const item of pending){const v=item.querySelector('.verse'),m=item.querySelector('.meaning');const label=item.querySelector('.verse-label');if(label)item.replaceChildren(label,v);else item.replaceChildren(v);vs.append(item);m.dataset.meaningFor=item.id;ms.append(m);}
        pending=[];
      };
      for(const item of Array.from(chapter.children)){
        if(!item.matches('article[id]')||!/[a-z]?-v\d+$/.test(item.id)||!item.querySelector('.verse')||!item.querySelector('.meaning')||item.children.length!==3){flush();continue;}
        const n=+item.id.match(/v(\d+)$/)[1],p=pending.at(-1);
        if(p&&n!==+p.id.match(/v(\d+)$/)[1]+1)flush();
        pending.push(item);if(pending.length===4)flush();
      }
      flush();
    }
    for(const item of chapter.querySelectorAll('article[id]')){
      const m=item.querySelector('.meaning');
      if(m&&numberOf(item.id)){
        m.dataset.meaningFor=item.id;
        if(mode==='individual')item.classList.add('single-verse-pair');
      }
    }
    pane.classList.toggle('reader-individual',mode==='individual');
    content.replaceChildren(chapter);refreshPositions();schedulePosition();
  }
  K.addEventListener('change',()=>location.assign(readingEdition.chapter(+K.value,1)));
  C.addEventListener('change',()=>location.assign(readingEdition.chapter(k,+C.value)));
  L.addEventListener('change',()=>{const choice=L.value;L.value='kn';if(choice==='browse')location.assign(languagePath());else readingEdition.remember(choice);});
  languageLink.addEventListener('click',()=>{languageLink.href=languagePath();});
  content.addEventListener('click',e=>{
    const link=e.target.closest('a[href^="#"]');
    if(!link||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    const hash=link.getAttribute('href');
    const short=/^#verse-([1-9]\d*)$/.exec(hash), id=short?verseId(+short[1]):hash.slice(1);
    if(!locate(id))return;
    e.preventDefault();startReading();history.pushState(null,'',hash);align(id,true);
  });
  window.addEventListener('hashchange',()=>align(anchor()));
  modeButtons.forEach(button=>button.addEventListener('click',()=>{
    if(button.dataset.mode===mode)return;
    const top=pane.scrollTop,ref=active?verseId(active):anchor();mode=button.dataset.mode;
    for(const x of modeButtons)x.setAttribute('aria-pressed',String(x===button));
    render();pane.scrollTop=top;align(ref);status.textContent=button.textContent;
  }));
  function keepPosition(change){
    const top=pane.getBoundingClientRect().top;
    const activeEntry=positions.findLast(x=>x.n===active && x.el.getBoundingClientRect().top<=top+48);
    const offset=activeEntry&&activeEntry.el.getBoundingClientRect().top-top;
    change();
    if(activeEntry)pane.scrollTop+=activeEntry.el.getBoundingClientRect().top-pane.getBoundingClientRect().top-offset;
    schedulePosition();
  }
  function focusReading(on){
    keepPosition(()=>document.body.classList.toggle('reader-focus',on));
    focusToggle.setAttribute('aria-pressed',String(on));
    focusToggle.textContent=on?'ಸಾಮಾನ್ಯ ನೋಟ':'ವಿಸ್ತರಿಸಿ';
    status.textContent=on?'ವಿಸ್ತೃತ ಓದುವ ನೋಟ':'ಸಾಮಾನ್ಯ ಓದುವ ನೋಟ';
  }
  focusToggle.hidden=false;
  focusToggle.addEventListener('click',()=>focusReading(!document.body.classList.contains('reader-focus')));
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'&&document.body.classList.contains('reader-focus')){
      focusReading(false);focusToggle.focus({preventScroll:true});
    }
  });
  document.querySelector('#reader-type-size').addEventListener('change',event=>{
    scale=Number(event.currentTarget.value);
    if(![.9,1,1.2,1.4].includes(scale))return;
    keepPosition(()=>pane.style.setProperty('--reading-scale',String(scale)));
    status.textContent=event.currentTarget.selectedOptions[0].textContent;
    schedulePosition();
  });
  readingEdition.remember('kn');document.body.classList.remove('no-enhancements');
  render();if(anchor())requestAnimationFrame(()=>align(anchor()));
})();
