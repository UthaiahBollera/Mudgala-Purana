// Reading preferences and progress stay in this browser, separate from analytics.
window.readingEdition=(()=>{
  const book='/kn/mudgala-purana/',key='mudgala.reading-language',progress='mudgala.reading-position.v1';
  const versePattern=/^kh\d{2}-ch\d{3}-[a-z]?v\d+(?:-r(?:[2-9]|[1-9]\d+))?$/;
  const chapterPath=/^\/([a-z]{2,3})\/mudgala-purana\/khanda-([1-9])\/([1-9]\d?)\/$/;
  const labels={kn:'ಓದುವುದನ್ನು ಮುಂದುವರಿಸಿ',en:'Continue reading',hi:'पढ़ना जारी रखें',sa:'पठनम् अनुवर्तयतु',es:'Seguir leyendo',de:'Weiterlesen',pt:'Continuar a leitura',ja:'続きを読む',mr:'वाचन सुरू ठेवा',gu:'વાંચન ચાલુ રાખો',fr:'Continuer la lecture',ta:'தொடர்ந்து படிக்கவும்',te:'చదవడం కొనసాగించండి',ru:'Продолжить чтение',zh:'继续阅读',ar:'متابعة القراءة',ml:'വായന തുടരുക',as:'পঢ়া অব্যাহত ৰাখক',or:'ପଢ଼ିବା ଜାରି ରଖନ୍ତୁ'};
  function read(k){try{return localStorage.getItem(k);}catch{return null;}}
  function write(k,v){try{localStorage.setItem(k,v);}catch{}}
  function validPosition(code,value){
    const route=chapterPath.exec(value?.path||'');
    const verse=/^kh(\d{2})-ch(\d{3})-[a-z]?v\d+(?:-r(?:[2-9]|[1-9]\d+))?$/.exec(value?.anchor||'');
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
      editions.set(code,{code,path:a.getAttribute('href'),chapters:new Set((a.dataset.publishedChapters||'').split(' '))});
  });
  function choose(code){return editions.get(code)||editions.get(read(key))||null;}
  function remember(code){if(/^[a-z]{2,3}$/.test(code))write(key,code);}
  function chapter(k,c){return book+'khanda-'+k+'/'+c+'/';}
  function passage(edition,context){
    const rawK=context?.get('k'),rawC=context?.get('c');
    if(!/^[1-9]$/.test(rawK||'')||!/^[1-9]\d?$/.test(rawC||''))return null;
    const k=Number(rawK),c=Number(rawC);
    const counts=(document.querySelector('#language-list')?.dataset.khandaCounts||'').split(' ').map(Number);
    const available=edition.code==='kn'?c<=counts[k-1]:edition.chapters?.has(k+'.'+c);
    if(!available)return null;
    const verse=context?.get('verse');
    const prefix='kh'+String(k).padStart(2,'0')+'-ch'+String(c).padStart(3,'0')+'-';
    const out=new URL('/'+edition.code+'/mudgala-purana/khanda-'+k+'/'+c+'/',document.baseURI);
    if(context?.get('listen')==='1')out.searchParams.set('listen','1');
    if(versePattern.test(verse||'')&&verse.startsWith(prefix)&&(!/-r\d+$/.test(verse)||edition.code==='sa'))out.hash=verse;
    return out.href;
  }
  function url(edition,context){
    return passage(edition,context)||new URL(context?'/'+edition.code+'/mudgala-purana/chapters/':edition.path,document.baseURI).href;
  }
  document.querySelectorAll('[data-resume-edition]').forEach(a=>{
    const code=a.dataset.resumeEdition,target=resume(code);
    if(!target)return;
    a.href=target;
    a.textContent=labels[code]||labels.en;
  });
  return {choose,remember,url,passage,resume,save,versePattern,chapter};
})();
