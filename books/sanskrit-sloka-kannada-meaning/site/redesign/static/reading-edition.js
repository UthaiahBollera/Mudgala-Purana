// The selection is only a local preference; it is not sent to analytics.
window.readingEdition=(()=>{
  const book='/kn/mudgala-purana/',key='mudgala.reading-language';
  const editions=new Map([['kn',{code:'kn',path:book+'khanda-1/1/'}]]);
  const versePattern=/^kh\d{2}-ch\d{3}-[a-z]?v\d+$/;
  function stored(){try{return localStorage.getItem(key);}catch{return null;}}
  function choose(code){return editions.get(code)||editions.get(stored())||null;}
  function remember(code){if(!editions.has(code))return;try{localStorage.setItem(key,code);}catch{}}
  function chapter(k,c){return book+'khanda-'+k+'/'+c+'/';}
  function url(edition,context){
    const k=context?.get('k'),c=context?.get('c');
    const path=edition.code==='kn'&&/^[1-9]$/.test(k||'')&&/^[1-9]\d?$/.test(c||'')?chapter(k,c):edition.path;
    const out=new URL(path,document.baseURI),verse=context?.get('verse');
    if(versePattern.test(verse||''))out.hash=verse;
    return out.href;
  }
  // Keep one small bookmark per browser. No cookies, network calls or identifiers.
  const progressKey='mudgala.reading-position.v1', dismissKey='mudgala.reading-position.dismissed';
  const chapterCounts=[54,74,51,52,45,45,16,50,41];
  function valid(p){
    return p && editions.has(p.lang) && Number.isInteger(p.k) && Number.isInteger(p.c) &&
      Number.isInteger(p.v) && p.k>=1 && p.k<=chapterCounts.length &&
      p.c>=1 && p.c<=chapterCounts[p.k-1] && p.v>=1 && p.v<=999;
  }
  function progress(){
    try{const p=JSON.parse(localStorage.getItem(progressKey)||'null');return valid(p)?p:null;}
    catch{return null;}
  }
  function saveProgress(lang,k,c,v){
    const p={lang,k,c,v};
    if(!valid(p))return;
    try{
      const next=JSON.stringify(p);
      if(localStorage.getItem(progressKey)!==next)localStorage.setItem(progressKey,next);
    }catch{}
  }
  function forgetProgress(){try{localStorage.removeItem(progressKey);}catch{}}
  function dismissProgress(p){try{sessionStorage.setItem(dismissKey,JSON.stringify(p));}catch{}}
  function dismissed(p){try{return sessionStorage.getItem(dismissKey)===JSON.stringify(p);}catch{return false;}}
  function resumeUrl(p){return valid(p)?chapter(p.k,p.c)+'#verse-'+p.v:null;}
  return {choose,remember,url,versePattern,chapter,progress,saveProgress,
    forgetProgress,dismissProgress,dismissed,resumeUrl};
})();
