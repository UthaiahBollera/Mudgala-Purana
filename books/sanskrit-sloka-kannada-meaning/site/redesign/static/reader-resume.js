(() => {
  const prompt = document.querySelector('[data-resume-prompt]');
  const tools = window.readingEdition;
  if (!prompt || !tools) return;
  const context = document.querySelector('[data-reader-context]');
  const editionPrimary = document.querySelector('[data-edition-primary]');
  const locationLabel = prompt.querySelector('[data-resume-location]');
  const link = prompt.querySelector('[data-resume-link]');
  const kn = document.documentElement.lang === 'kn';

  function show() {
    const saved=tools.progress();
    const href=tools.resumeUrl(saved);
    if (!href || tools.dismissed(saved) || (context && (
      location.hash || +context.dataset.khanda!==saved.k || +context.dataset.chapter!==saved.c ||
      !document.getElementById('verse-'+saved.v)))) {
      prompt.hidden=true;
      if(editionPrimary)editionPrimary.hidden=false;
      return;
    }
    locationLabel.textContent=kn
      ? `ಕನ್ನಡ · ಖಂಡ ${saved.k} · ಅಧ್ಯಾಯ ${saved.c} · ಶ್ಲೋಕ ${saved.v}`
      : `Kannada · Khanda ${saved.k} · Chapter ${saved.c} · Verse ${saved.v}`;
    link.href=href;
    prompt.hidden=false;
    if(editionPrimary)editionPrimary.hidden=true;
  }

  function close(clear,restoreFocus) {
    const saved=tools.progress();
    if(clear) tools.forgetProgress();
    else if(saved) tools.dismissProgress(saved);
    prompt.hidden=true;
    if(editionPrimary)editionPrimary.hidden=false;
    if(restoreFocus) (editionPrimary||document.querySelector(context?'#reader-scroll':'#main h1'))?.focus({preventScroll:true});
  }

  if (!context) {
    const target=document.querySelector('#main h1');
    if(target&&!target.hasAttribute('tabindex')) target.tabIndex=-1;
  }
  prompt.querySelector('[data-resume-later]').addEventListener('click',()=>close(false,true));
  prompt.querySelector('[data-resume-clear]').addEventListener('click',()=>close(true,true));
  link.addEventListener('click',()=>close(false,false));
  window.addEventListener('pageshow',show);
  window.addEventListener('storage',e=>{if(e.key==='mudgala.reading-position.v1'||!e.key)show();});
  show();
})();
