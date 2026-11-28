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
  return {choose,remember,url,versePattern,chapter};
})();
