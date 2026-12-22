(() => {
  const options = document.currentScript?.dataset;
  const path = options?.api;
  const audioLabel = options?.audioLabel || 'ಶ್ಲೋಕ {verse} ಧ್ವನಿ (ಪ್ಲೇ ಅಥವಾ ವಿರಾಮ)';
  const audioError = options?.audioError || 'ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.';
  const article = document.querySelector('#chapter-content');
  if (!path || !article) return;
  const player = new Audio();
  player.preload = 'none';
  let active = null, activeAnchor = null, objectUrl = null, continuous = false;
  let clips = [];
  const locale=document.documentElement.lang;
  const labels={
    en:['Listen to chapter','Playback speed'],kn:['ಅಧ್ಯಾಯವನ್ನು ಆಲಿಸಿ','ಧ್ವನಿಯ ವೇಗ'],
    hi:['अध्याय सुनें','प्लेबैक गति'],sa:['अध्यायं शृणोतु','श्रवणवेगः'],
    fr:['Écouter le chapitre','Vitesse de lecture'],ta:['அத்தியாயத்தைக் கேளுங்கள்','ஒலி வேகம்'],
    te:['అధ్యాయాన్ని వినండి','ఆడియో వేగం'],ru:['Слушать главу','Скорость воспроизведения'],
    zh:['聆听本章','播放速度'],ar:['استمع إلى الفصل','سرعة التشغيل'],
    ml:['അധ്യായം കേൾക്കുക','ശബ്ദ വേഗത'],as:['অধ্যায় শুনক','অডিঅ’ৰ গতি'],
    or:['ଅଧ୍ୟାୟ ଶୁଣନ୍ତୁ','ପ୍ଲେବ୍ୟାକ୍ ଗତି'],es:['Escuchar el capítulo','Velocidad de reproducción'],
    de:['Kapitel anhören','Wiedergabegeschwindigkeit'],pt:['Ouvir o capítulo','Velocidade de reprodução'],
    ja:['章を聴く','再生速度'],mr:['अध्याय ऐका','ध्वनीचा वेग'],gu:['અધ્યાય સાંભળો','ઑડિયો ગતિ']
  };
  const [listenLabel,speedLabel]=labels[locale]||labels.en;
  const dock=document.createElement('section');
  dock.className='chapter-audio-dock';dock.hidden=true;dock.setAttribute('aria-label',listenLabel);
  const dockButton=document.createElement('button');dockButton.type='button';dockButton.className='chapter-audio-toggle';dockButton.setAttribute('aria-label',listenLabel);
  const details=document.createElement('div');details.className='chapter-audio-details';
  const playingLabel=document.createElement('span');playingLabel.textContent=listenLabel;
  const time=document.createElement('span');time.className='chapter-audio-time';time.setAttribute('aria-hidden','true');
  const progress=document.createElement('progress');progress.max=1;progress.value=0;progress.setAttribute('aria-label',listenLabel);
  const speed=document.createElement('select');speed.setAttribute('aria-label',speedLabel);
  for(const rate of [.75,1,1.25,1.5,2]){
    const option=document.createElement('option');option.value=String(rate);option.textContent=rate+'×';speed.append(option);
  }
  speed.value='1';speed.addEventListener('change',()=>{player.playbackRate=Number(speed.value);});
  details.append(playingLabel,time,progress);player.hidden=true;dock.append(dockButton,details,speed,player);
  document.body.append(dock);
  dockButton.addEventListener('click',()=>{
    if(!player.paused){metric('paused');player.pause();return;}
    continuous=true;
    const clip=clips.find(v=>v.anchor===activeAnchor)||clips.find(v=>v.anchor===document.querySelector('#sacred-jump')?.value)||clips[0];
    if(clip)void play(clip);
  });
  const cached = new Map();
  const cache = window.mudgalaAudioCache;
  const releaseObjectUrl = () => {
    if (objectUrl) { URL.revokeObjectURL(objectUrl); objectUrl = null; }
  };
  const metric = detail => document.dispatchEvent(new CustomEvent('mp-audio-state',{detail}));
  const announce = document.createElement('div');
  announce.className = 'verse-audio-message';
  announce.setAttribute('role', 'status');
  function paint(button, playing) {
    if (button) {
    button.setAttribute('aria-pressed', String(playing));
    button.textContent = playing ? '⏸' : '▶';
    button.closest('[id]')?.toggleAttribute('data-verse-playing',playing);
    }
    if(button && active && button!==active)return;
    dockButton.textContent=playing?'⏸':'▶';
    dockButton.setAttribute('aria-pressed',String(playing));
    const verse=clips.find(v=>v.anchor===activeAnchor);
    dock.dataset.currentVerse=activeAnchor||'';
    dockButton.setAttribute('aria-label',verse?audioLabel.replace('{verse}',String(verse.number)):listenLabel);
    playingLabel.textContent=verse?audioLabel.replace('{verse}',String(verse.number)):listenLabel;
  }
  const reset = (message = '') => {
    paint(active, false);
    announce.textContent = message;
    if(message)playingLabel.textContent=message;
  };
  player.addEventListener('pause', () => {if(player.paused)reset();});
  player.addEventListener('ended', () => {
    metric('finished');reset();
    if(continuous){
      const next=clips[clips.findIndex(v=>v.anchor===activeAnchor)+1];
      if(next)void play(next);else continuous=false;
    }
  });
  const durationText=n=>Number.isFinite(n)?Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0'):'0:00';
  function updateTime(){
    progress.value=Number.isFinite(player.duration)&&player.duration>0?player.currentTime/player.duration:0;
    time.textContent=durationText(player.currentTime)+' / '+durationText(player.duration);
  }
  player.addEventListener('timeupdate',updateTime);player.addEventListener('loadedmetadata',updateTime);
  player.addEventListener('error', () => {continuous=false;reset(audioError);});
  window.addEventListener('pagehide', () => player.pause());
  async function play(verse){
    const clip=verse.audio, target=document.getElementById(verse.anchor),button=target?.querySelector('.verse-audio-play');
    if(!clip||!button)return;
    const url=new URL(clip.url,location.origin);
    if(url.origin!==location.origin||!url.pathname.startsWith('/redesign-assets/audio/'))return;
    metric('requested');
    const blob=cached.get(clip.sha256);
    if(activeAnchor!==verse.anchor||player.error||(blob&&!objectUrl&&player.ended)){
      player.pause();reset();active=button;activeAnchor=verse.anchor;
      releaseObjectUrl();if(blob)objectUrl=URL.createObjectURL(blob);
      player.src=objectUrl||url.href;player.playbackRate=Number(speed.value);updateTime();
    }
    active=button;
    try{
      await player.play();
      if(activeAnchor===verse.anchor&&!player.paused){
        metric('started');
        if(!blob&&cache)void cache.remember(clip).then(data=>{if(data)cached.set(clip.sha256,data);});
        paint(active,true);
      }
    }catch(error){
      if(activeAnchor===verse.anchor&&error.name!=='AbortError'){metric('error');continuous=false;reset(audioError);}
    }
  }
  function mount(verses) {
    if (active && !article.contains(active)) active = null;
    let count = 0;
    for (const verse of verses) {
      const clip = verse.audio;
      if (verse.status !== 'text' || clip?.mediaType !== 'audio/mpeg') continue;
      const target = document.getElementById(verse.anchor);
      if (!target || !article.contains(target) || target.querySelector('.verse-audio-play')) continue;
      const url = new URL(clip.url, location.origin);
      if (url.origin !== location.origin || !url.pathname.startsWith('/redesign-assets/audio/')) continue;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'verse-audio-play';
      button.setAttribute('aria-label', audioLabel.replace('{verse}', String(verse.number)));
      if (activeAnchor === verse.anchor) active = button;
      target.prepend(button);
      paint(button, active === button && !player.paused && !player.ended);
      button.dataset.verseAudio = verse.id;
      button.addEventListener('click', () => {
        if (activeAnchor === verse.anchor && !player.paused) { metric('paused'); player.pause(); return; }
        continuous=false;void play(verse);
      });
      count++;
    }
    if(count){
      article.querySelector('h1')?.after(announce);
      dock.hidden=false;document.body.classList.add('has-chapter-audio');
      if(!activeAnchor){dockButton.textContent='▶';dockButton.setAttribute('aria-pressed','false');}
    }
  }
  fetch(path).then(response => response.ok ? response.json() : null).then(data => {
    if (!data?.verses) return;
    clips=data.verses.filter(v=>v.status==='text'&&v.audio?.mediaType==='audio/mpeg'&&
      document.getElementById(v.anchor)&&new URL(v.audio.url,location.origin).origin===location.origin&&
      new URL(v.audio.url,location.origin).pathname.startsWith('/redesign-assets/audio/'));
    if (cache) void cache.read(data.verses.map(v=>v.audio).filter(Boolean)).then(items=>{
      for (const [sha,blob] of items) cached.set(sha,blob);
    });
    mount(data.verses);
    // The chapter layout switch replaces only the chapter section. Reapply the
    // controls without touching the reader's unchanged Sanskrit or translations.
    new MutationObserver(() => mount(data.verses)).observe(article, {childList:true});
  }).catch(() => {});
})();
