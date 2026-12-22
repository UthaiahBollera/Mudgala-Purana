(() => {
  const options=document.currentScript?.dataset, path=options?.api;
  const audioLabel=options?.audioLabel||'ಶ್ಲೋಕ {verse} ಧ್ವನಿ (ಪ್ಲೇ ಅಥವಾ ವಿರಾಮ)';
  const audioError=options?.audioError||'ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.';
  const article=document.querySelector('#chapter-content');
  if(!path||!article)return;
  const player=new Audio();player.preload='none';player.hidden=true;
  let activeAnchor=null,objectUrl=null,continuous=false,following=true,playing=false,clips=[],readingAnchor='';
  const locale=document.documentElement.lang;
  const labels={
    en:['Listen to chapter','Playback speed','Previous recorded verse','Next recorded verse','Seek within verse','Follow text','Player controls'],
    kn:['ಅಧ್ಯಾಯವನ್ನು ಆಲಿಸಿ','ಧ್ವನಿಯ ವೇಗ','ಹಿಂದಿನ ಧ್ವನಿ ಶ್ಲೋಕ','ಮುಂದಿನ ಧ್ವನಿ ಶ್ಲೋಕ','ಶ್ಲೋಕದ ಧ್ವನಿ ಸ್ಥಾನ','ಪಾಠ ಅನುಸರಿಸಿ','ಧ್ವನಿ ನಿಯಂತ್ರಣಗಳು'],
    hi:['अध्याय सुनें','प्लेबैक गति','पिछला रिकॉर्ड किया गया श्लोक','अगला रिकॉर्ड किया गया श्लोक','श्लोक में आगे-पीछे करें','पाठ का अनुसरण','प्लेयर नियंत्रण'],
    sa:['अध्यायं शृणोतु','श्रवणवेगः','पूर्वः श्रव्यश्लोकः','अग्रिमः श्रव्यश्लोकः','श्रवणस्थानम्','पाठम् अनुसरतु','श्रवणनियन्त्रणम्'],
    fr:['Écouter le chapitre','Vitesse de lecture','Verset audio précédent','Verset audio suivant','Position dans le verset','Suivre le texte','Commandes audio'],
    ta:['அத்தியாயத்தைக் கேளுங்கள்','ஒலி வேகம்','முந்தைய ஒலிச் செய்யுள்','அடுத்த ஒலிச் செய்யுள்','செய்யுளின் ஒலி நிலை','உரையைப் பின்தொடர்','ஒலி கட்டுப்பாடுகள்'],
    te:['అధ్యాయాన్ని వినండి','ఆడియో వేగం','మునుపటి ఆడియో శ్లోకం','తదుపరి ఆడియో శ్లోకం','శ్లోక ఆడియో స్థానం','పాఠాన్ని అనుసరించు','ఆడియో నియంత్రణలు'],
    ru:['Слушать главу','Скорость воспроизведения','Предыдущая запись стиха','Следующая запись стиха','Позиция в стихе','Следить за текстом','Управление плеером'],
    zh:['聆听本章','播放速度','上一段偈颂录音','下一段偈颂录音','偈颂播放位置','跟随经文','播放控制'],
    ar:['استمع إلى الفصل','سرعة التشغيل','البيت المسجل السابق','البيت المسجل التالي','موضع التشغيل في البيت','تابع النص','أدوات المشغل'],
    ml:['അധ്യായം കേൾക്കുക','ശബ്ദ വേഗത','മുമ്പത്തെ ശ്ലോക ശബ്ദം','അടുത്ത ശ്ലോക ശബ്ദം','ശ്ലോകത്തിലെ സ്ഥാനം','പാഠം പിന്തുടരുക','ശബ്ദ നിയന്ത്രണങ്ങൾ'],
    as:['অধ্যায় শুনক','অডিঅ’ৰ গতি','আগৰ শ্লোকৰ অডিঅ’','পিছৰ শ্লোকৰ অডিঅ’','শ্লোকৰ অডিঅ’ স্থান','পাঠ অনুসৰণ','অডিঅ’ নিয়ন্ত্ৰণ'],
    or:['ଅଧ୍ୟାୟ ଶୁଣନ୍ତୁ','ପ୍ଲେବ୍ୟାକ୍ ଗତି','ପୂର୍ବ ଶ୍ଲୋକ ଧ୍ୱନି','ପରବର୍ତ୍ତୀ ଶ୍ଲୋକ ଧ୍ୱନି','ଶ୍ଲୋକ ଧ୍ୱନି ସ୍ଥାନ','ପାଠ ଅନୁସରଣ','ଧ୍ୱନି ନିୟନ୍ତ୍ରଣ'],
    es:['Escuchar el capítulo','Velocidad de reproducción','Verso grabado anterior','Verso grabado siguiente','Posición dentro del verso','Seguir texto','Controles de audio'],
    de:['Kapitel anhören','Wiedergabegeschwindigkeit','Vorheriger aufgenommener Vers','Nächster aufgenommener Vers','Position im Vers','Text folgen','Audio-Steuerung'],
    pt:['Ouvir o capítulo','Velocidade de reprodução','Verso gravado anterior','Verso gravado seguinte','Posição dentro do verso','Seguir texto','Controles de áudio'],
    ja:['章を聴く','再生速度','前の録音済み詩節','次の録音済み詩節','詩節の再生位置','本文を追う','再生コントロール'],
    mr:['अध्याय ऐका','ध्वनीचा वेग','मागील ध्वनिमुद्रित श्लोक','पुढील ध्वनिमुद्रित श्लोक','श्लोकातील ध्वनीस्थान','पाठ अनुसरा','ध्वनी नियंत्रणे'],
    gu:['અધ્યાય સાંભળો','ઑડિયો ગતિ','પાછલો રેકોર્ડ કરેલો શ્લોક','આગલો રેકોર્ડ કરેલો શ્લોક','શ્લોકમાં ઑડિયો સ્થાન','પાઠ અનુસરો','ઑડિયો નિયંત્રણો']
  };
  const [listenLabel,speedLabel,previousLabel,nextLabel,seekLabel,followLabel,controlsLabel]=labels[locale]||labels.en;
  const verseLabel=document.body.dataset.verseLabel||'ಶ್ಲೋಕ';
  const number=n=>locale==='kn'?String(n).replace(/\d/g,d=>'೦೧೨೩೪೫೬೭೮೯'[+d]):String(n);
  const make=(tag,cls,text='')=>{const e=document.createElement(tag);if(cls)e.className=cls;e.textContent=text;return e;};
  const control=(cls,label,text)=>{const b=make('button',cls,text);b.type='button';b.setAttribute('aria-label',label);b.title=label;return b;};
  const dock=make('section','chapter-audio-dock');
  dock.hidden=true;dock.setAttribute('aria-label',listenLabel);
  const top=make('div','chapter-audio-heading'),context=make('div','chapter-audio-context');
  const chapterTitle=article.querySelector('h1')?.textContent||'';
  const chapterLabel=make('span','chapter-audio-chapter',chapterTitle);
  const playingLabel=make('strong','chapter-audio-verse',listenLabel);playingLabel.setAttribute('aria-live','polite');
  context.append(chapterLabel,playingLabel);
  const follow=control('chapter-audio-follow',followLabel,'');follow.setAttribute('aria-pressed','true');
  // A visible, compact following icon; the localized label is announced and shown as a tooltip.
  follow.append(make('span','audio-follow-icon','↧'),make('span','audio-follow-label',followLabel));follow.firstChild.setAttribute('aria-hidden','true');
  const minimize=control('chapter-audio-minimize',controlsLabel,'⌄');minimize.setAttribute('aria-expanded','true');
  top.append(context,follow,minimize);
  const row=make('div','chapter-audio-row'),transport=make('div','chapter-audio-transport');
  row.id='chapter-audio-controls';minimize.setAttribute('aria-controls',row.id);
  const prev=control('chapter-audio-prev',previousLabel,'‹'),next=control('chapter-audio-next',nextLabel,'›');
  const dockButton=control('chapter-audio-toggle',listenLabel,'▶');dockButton.setAttribute('aria-pressed','false');
  transport.append(prev,dockButton,next);
  const seekGroup=make('div','chapter-audio-seek-group');
  const seek=make('input','chapter-audio-seek');seek.type='range';seek.min='0';seek.max='1';seek.step='0.1';seek.value='0';seek.disabled=true;seek.setAttribute('aria-label',seekLabel);
  const time=make('span','chapter-audio-time','0:00 / 0:00');time.dir='ltr';time.setAttribute('aria-hidden','true');
  seekGroup.append(seek,time);
  const speed=make('select','chapter-audio-speed');speed.setAttribute('aria-label',speedLabel);
  for(const rate of [.75,1,1.25,1.5,2]){const o=make('option','',rate+'×');o.value=String(rate);speed.append(o);}
  try{speed.value=localStorage.getItem('mudgala.audio-speed.v1')||'1';}catch{speed.value='1';}
  if(!speed.value)speed.value='1';player.playbackRate=Number(speed.value);
  speed.addEventListener('change',()=>{player.playbackRate=Number(speed.value);try{localStorage.setItem('mudgala.audio-speed.v1',speed.value);}catch{}});
  row.append(transport,seekGroup,speed);dock.append(top,row,player);document.body.append(dock);
  function measureDock(){document.body.style.setProperty('--audio-dock-height',dock.offsetHeight+'px');}
  if(typeof ResizeObserver==='function')new ResizeObserver(measureDock).observe(dock);
  minimize.addEventListener('click',()=>{
    const compact=dock.classList.toggle('is-compact');
    minimize.setAttribute('aria-expanded',String(!compact));minimize.textContent=compact?'⌃':'⌄';measureDock();
  });
  function setFollowing(on){
    following=on;follow.setAttribute('aria-pressed',String(on));
    if(on&&continuous&&playing&&activeAnchor)document.dispatchEvent(new CustomEvent('mp-audio-follow',{detail:activeAnchor}));
  }
  follow.addEventListener('click',()=>setFollowing(!following));
  document.addEventListener('mp-audio-follow-off',()=>{if(continuous&&playing)setFollowing(false);});
  const cached=new Map(),cache=window.mudgalaAudioCache;
  const releaseObjectUrl=()=>{if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null;}};
  const metric=detail=>document.dispatchEvent(new CustomEvent('mp-audio-state',{detail}));
  const announce=make('div','verse-audio-message');announce.setAttribute('role','status');
  function selected(){
    if(activeAnchor)return clips.findIndex(v=>v.anchor===activeAnchor);
    const id=readingAnchor||document.querySelector('#sacred-jump')?.value;
    const exact=clips.findIndex(v=>v.anchor===id);
    if(exact>=0)return exact;
    const n=Number(id?.match(/v(\d+)$/)?.[1]);
    return clips.findIndex(v=>v.number>=n)>=0?clips.findIndex(v=>v.number>=n):0;
  }
  function meaningOf(id){
    const el=document.getElementById(id);
    return el?.querySelector('.meaning')||article.querySelector('[data-meaning-for="'+id+'"]');
  }
  function paintVerse(id,on){
    if(!id)return;
    const target=document.getElementById(id),button=target?.querySelector('.verse-audio-play');
    if(button){button.setAttribute('aria-pressed',String(on));button.textContent=on?'Ⅱ':'▶';}
    target?.toggleAttribute('data-verse-playing',on);
    meaningOf(id)?.toggleAttribute('data-audio-meaning',on);
  }
  function updateDock(){
    const index=selected(),verse=clips[index];
    prev.disabled=index<=0;next.disabled=index<0||index>=clips.length-1;
    dockButton.textContent=playing?'Ⅱ':'▶';dockButton.setAttribute('aria-pressed',String(playing));
    dockButton.setAttribute('aria-label',activeAnchor&&verse?audioLabel.replace('{verse}',number(verse.number)):listenLabel);
    chapterLabel.textContent=chapterTitle+(!activeAnchor&&verse?' · '+verseLabel+' '+number(verse.number):'');
    playingLabel.textContent=activeAnchor&&verse?verseLabel+' '+number(verse.number):listenLabel;
    dock.dataset.currentVerse=activeAnchor||'';
    dock.classList.toggle('is-playing',playing);
  }
  document.addEventListener('mp-reader-position',event=>{readingAnchor=event.detail;if(!activeAnchor)updateDock();});
  function reset(message=''){
    playing=false;paintVerse(activeAnchor,false);updateDock();
    announce.textContent=message;if(message)playingLabel.textContent=message;
  }
  const durationText=n=>Number.isFinite(n)?Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0'):'0:00';
  function updateTime(){
    const valid=Number.isFinite(player.duration)&&player.duration>0;
    seek.disabled=!valid;seek.max=valid?String(player.duration):'1';seek.value=valid?String(player.currentTime):'0';
    seek.style.setProperty('--seek-percent',valid?(100*player.currentTime/player.duration)+'%':'0%');
    time.textContent=durationText(player.currentTime)+' / '+durationText(player.duration);
  }
  seek.addEventListener('input',()=>{if(Number.isFinite(player.duration)){player.currentTime=Math.min(player.duration,Math.max(0,Number(seek.value)));updateTime();}});
  player.addEventListener('timeupdate',updateTime);player.addEventListener('loadedmetadata',updateTime);player.addEventListener('durationchange',updateTime);
  player.addEventListener('pause',()=>{if(player.paused)reset();});
  player.addEventListener('ended',()=>{
    metric('finished');reset();
    if(continuous){const next=clips[selected()+1];if(next)void play(next);else continuous=false;}
  });
  player.addEventListener('error',()=>{continuous=false;reset(audioError);});
  window.addEventListener('pagehide',()=>player.pause());
  dockButton.addEventListener('click',()=>{
    if(!player.paused){metric('paused');player.pause();return;}
    continuous=true;const verse=clips[selected()];if(verse)void play(verse);
  });
  prev.addEventListener('click',()=>{const verse=clips[selected()-1];if(verse){continuous=true;void play(verse);}});
  next.addEventListener('click',()=>{const verse=clips[selected()+1];if(verse){continuous=true;void play(verse);}});
  async function play(verse){
    const clip=verse.audio,target=document.getElementById(verse.anchor);
    if(!clip||!target?.querySelector('.verse-audio-play'))return;
    const url=new URL(clip.url,location.origin);
    if(url.origin!==location.origin||!url.pathname.startsWith('/redesign-assets/audio/'))return;
    metric('requested');const blob=cached.get(clip.sha256);
    if(activeAnchor!==verse.anchor||player.error||(blob&&!objectUrl&&player.ended)){
      player.pause();paintVerse(activeAnchor,false);playing=false;activeAnchor=verse.anchor;
      releaseObjectUrl();if(blob)objectUrl=URL.createObjectURL(blob);
      player.src=objectUrl||url.href;player.playbackRate=Number(speed.value);updateTime();
    }
    updateDock();
    try{
      await player.play();
      if(activeAnchor===verse.anchor&&!player.paused){
        metric('started');playing=true;announce.textContent='';
        if(!blob&&cache)void cache.remember(clip).then(data=>{if(data)cached.set(clip.sha256,data);});
        paintVerse(activeAnchor,true);updateDock();
        if(continuous&&following)document.dispatchEvent(new CustomEvent('mp-audio-follow',{detail:activeAnchor}));
      }
    }catch(error){
      if(activeAnchor===verse.anchor&&error.name!=='AbortError'){metric('error');continuous=false;reset(audioError);}
    }
  }
  function mount(verses){
    let count=0;
    for(const verse of verses){
      const clip=verse.audio;
      if(verse.status!=='text'||clip?.mediaType!=='audio/mpeg')continue;
      const target=document.getElementById(verse.anchor);
      if(!target||!article.contains(target)||target.querySelector('.verse-audio-play'))continue;
      const url=new URL(clip.url,location.origin);
      if(url.origin!==location.origin||!url.pathname.startsWith('/redesign-assets/audio/'))continue;
      const button=control('verse-audio-play',audioLabel.replace('{verse}',number(verse.number)),'▶');
      button.dataset.verseAudio=verse.id;button.setAttribute('aria-pressed','false');
      target.prepend(button);
      button.addEventListener('click',()=>{
        if(activeAnchor===verse.anchor&&!player.paused){metric('paused');player.pause();return;}
        continuous=false;void play(verse);
      });
      count++;
    }
    if(count){
      article.querySelector('h1')?.after(announce);
      dock.hidden=false;document.body.classList.add('has-chapter-audio');measureDock();
      if(activeAnchor)paintVerse(activeAnchor,playing&&!player.paused&&!player.ended);
      updateDock();
      // When opened while a reading-options modal is active, keep its background inert.
      dock.inert=document.body.classList.contains('reader-options-open');
    }
  }
  fetch(path).then(r=>r.ok?r.json():null).then(data=>{
    if(!data?.verses)return;
    clips=data.verses.filter(v=>v.status==='text'&&v.audio?.mediaType==='audio/mpeg'&&
      document.getElementById(v.anchor)&&new URL(v.audio.url,location.origin).origin===location.origin&&
      new URL(v.audio.url,location.origin).pathname.startsWith('/redesign-assets/audio/'));
    if(cache)void cache.read(data.verses.map(v=>v.audio).filter(Boolean)).then(items=>{for(const [sha,blob] of items)cached.set(sha,blob);});
    mount(data.verses);
    new MutationObserver(()=>mount(data.verses)).observe(article,{childList:true});
  }).catch(()=>{});
})();
