(() => {
  const path = document.currentScript?.dataset.api;
  const article = document.querySelector('#chapter-content');
  if (!path || !article) return;
  const player = new Audio();
  player.preload = 'none';
  let active = null;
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
  player.addEventListener('ended', () => reset());
  player.addEventListener('error', () => reset('ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.'));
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
      button.setAttribute('aria-label', `ಶ್ಲೋಕ ${verse.number} ಧ್ವನಿ (ಪ್ಲೇ ಅಥವಾ ವಿರಾಮ)`);
      button.setAttribute('aria-pressed', 'false');
      button.textContent = '▶';
      button.dataset.verseAudio = verse.id;
      button.addEventListener('click', async () => {
        if (active === button && !player.paused) { player.pause(); return; }
        if (active !== button || player.error) {
          player.pause();
          reset();
          active = button;
          player.src = url.href;
        }
        try {
          await player.play();
          if (active === button && !player.paused) {
            button.setAttribute('aria-pressed', 'true');
            button.textContent = '⏸';
          }
        } catch (error) {
          if (active === button && error.name !== 'AbortError') reset('ಧ್ವನಿಯನ್ನು ಪ್ಲೇ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.');
        }
      });
      target.prepend(button);
      count++;
    }
    if (count) {
      const credit = document.createElement('p');
      credit.className = 'verse-audio-credit';
      credit.append('ಸಂಸ್ಕೃತ ಶ್ಲೋಕ ಪಠಣ: ', Object.assign(document.createElement('a'), {href:'https://prathosh.in/vagdhenu/', textContent:'Vāgdhenu'}), ' ಬಳಸಿ ರಚಿಸಿದ ಧ್ವನಿ.');
      article.querySelector('h1')?.after(credit, announce);
    }
  }
  fetch(path).then(response => response.ok ? response.json() : null).then(data => {
    if (!data?.verses) return;
    mount(data.verses);
    // The chapter layout switch replaces only the chapter section. Reapply the
    // controls without touching the reader's unchanged Sanskrit or translations.
    new MutationObserver(() => mount(data.verses)).observe(article, {childList:true});
  }).catch(() => {});
})();
