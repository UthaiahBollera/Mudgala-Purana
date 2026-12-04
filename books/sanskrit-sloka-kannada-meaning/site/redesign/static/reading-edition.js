// Reading preferences and progress stay in this browser, separate from analytics.
window.readingEdition=(()=>{
  const book='/kn/mudgala-purana/',key='mudgala.reading-language',progress='mudgala.reading-position.v1';
  const versePattern=/^kh\d{2}-ch\d{3}-[a-z]?v\d+$/;
  const chapterPath=/^\/([a-z]{2,3})\/mudgala-purana\/khanda-([1-9])\/([1-9]\d?)\/$/;
  const labels={kn:'ಓದುವುದನ್ನು ಮುಂದುವರಿಸಿ',en:'Continue reading',hi:'पढ़ना जारी रखें',sa:'पठनम् अनुवर्तयतु',es:'Seguir leyendo',de:'Weiterlesen',pt:'Continuar a leitura',ja:'続きを読む',mr:'वाचन सुरू ठेवा',gu:'વાંચન ચાલુ રાખો'};
  function read(k){try{return localStorage.getItem(k);}catch{return null;}}
  function write(k,v){try{localStorage.setItem(k,v);}catch{}}
  function validPosition(code,value){
    const route=chapterPath.exec(value?.path||'');
    const verse=/^kh(\d{2})-ch(\d{3})-[a-z]?v\d+$/.exec(value?.anchor||'');
    return !!route&&!!verse&&route[1]===code&&+route[2]===+verse[1]&&+route[3]===+verse[2];
  }
  function positions(){
    try {const data=JSON.parse(read(progress)||'{}');
      return data&&typeof data==='object'&&!Array.isArray(data)?data:{};
    } catch {return {};}
  }
  function resume(code){const v=positions()[code];return validPosition(code,v)?v.path+'#'+v.anchor:null;}
  function save(code,path,anchor){
    const v={path,anchor};if(!validPosition(code,v)||resume(code)===path+'#'+anchor)return;
    const existing=positions();
    const next=Object.fromEntries(Object.entries(existing).filter(([l,p])=>validPosition(l,p)).slice(-24));
    write(progress,JSON.stringify({...next,[code]:v}));
  }
  const editions=new Map([['kn',{code:'kn',path:book+'khanda-1/1/'}]]);
  document.querySelectorAll('a[data-edition][data-edition-page]').forEach(a=>{
    const code=a.dataset.edition;
    if(code!=='kn'&&/^[a-z]{2,3}$/.test(code)&&a.dataset.editionPage==='/'+code+'/mudgala-purana/')
      editions.set(code,{code,path:a.dataset.editionPage});
  });
  function choose(code){return editions.get(code)||editions.get(read(key))||null;}
  function remember(code){if(/^[a-z]{2,3}$/.test(code))write(key,code);}
  function chapter(k,c){return book+'khanda-'+k+'/'+c+'/';}
  function url(edition,context){
    const k=context?.get('k'),c=context?.get('c');
    const exact=/^[1-9]$/.test(k||'')&&/^[1-9]\d?$/.test(c||'');
    const path=edition.code==='kn'&&exact?chapter(k,c):edition.path;
    const out=new URL(path,document.baseURI),verse=context?.get('verse');
    if(edition.code==='kn'&&exact&&versePattern.test(verse||''))out.hash=verse;
    return out.href;
  }
  document.querySelectorAll('[data-resume-edition]').forEach(a=>{
    const code=a.dataset.resumeEdition,target=resume(code);
    if(!target)return;
    a.href=target;
    a.textContent=labels[code]||labels.en;
  });
  return {choose,remember,url,resume,save,versePattern,chapter};
})();
