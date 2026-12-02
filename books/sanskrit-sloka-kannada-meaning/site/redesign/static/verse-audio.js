(() => {
  const options = document.currentScript?.dataset;
  const path = options?.api;
  const audioLabel = options?.audioLabel || 'ಶ್ಲೋಕ {verse} ಧ್ವನಿ (ಪ್ಲೇ ಅಥವಾ ವಿರಾಮ)';
  const audioError = options?.audioError || 'ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.';
  const article = document.querySelector('#chapter-content');
  if (!path || !article) return;
  const player = new Audio();
  player.preload = 'none';
  let active = null, objectUrl = null;
  const cached = new Map();
  const cache = window.mudgalaAudioCache;
  const releaseObjectUrl = () => {
    if (objectUrl) { URL.revokeObjectURL(objectUrl); objectUrl = null; }
  };
  const metric = detail => document.dispatchEvent(new CustomEvent('mp-audio-state',{detail}));
  const announce = document.createElement('div');
  announce.className = 'verse-audio-message';
  announce.setAttribute('role', 'status');
  const reset = (message = '') => {
    if (active) {
      active.setAttribute('aria-pressed', 'false');
      active.textContent = '▶';
    }
    announce.textContent = message;
  };
  player.addEventListener('pause', () => reset());
  player.addEventListener('ended', () => { metric('finished'); reset(); });
  player.addEventListener('error', () => reset(audioError));
  window.addEventListener('pagehide', () => player.pause());
  function mount(verses) {
    if (active && !article.contains(active)) { player.pause(); reset(); active = null; }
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
      button.setAttribute('aria-pressed', 'false');
      button.textContent = '▶';
      button.dataset.verseAudio = verse.id;
      button.addEventListener('click', async () => {
        if (active === button && !player.paused) { metric('paused'); player.pause(); return; }
        metric('requested');
        const blob = cached.get(clip.sha256);
        if (active !== button || player.error || (blob && !objectUrl && player.ended)) {
          player.pause();
          reset();
          active = button;
          releaseObjectUrl();
          if (blob) objectUrl = URL.createObjectURL(blob);
          player.src = objectUrl || url.href;
        }
        try {
          await player.play();
          if (active === button && !player.paused) {
            metric('started');
            if (!blob && cache) void cache.remember(clip).then(data => {
              if (data) cached.set(clip.sha256,data);
            });
            button.setAttribute('aria-pressed', 'true');
            button.textContent = '⏸';
          }
        } catch (error) {
          if (active === button && error.name !== 'AbortError') { metric('error'); reset(audioError); }
        }
      });
      target.prepend(button);
      count++;
    }
    if (count) article.querySelector('h1')?.after(announce);
  }
  fetch(path).then(response => response.ok ? response.json() : null).then(data => {
    if (!data?.verses) return;
    if (cache) void cache.read(data.verses.map(v=>v.audio).filter(Boolean)).then(items=>{
      for (const [sha,blob] of items) cached.set(sha,blob);
    });
    mount(data.verses);
    // The chapter layout switch replaces only the chapter section. Reapply the
    // controls without touching the reader's unchanged Sanskrit or translations.
    new MutationObserver(() => mount(data.verses)).observe(article, {childList:true});
  }).catch(() => {});
})();
