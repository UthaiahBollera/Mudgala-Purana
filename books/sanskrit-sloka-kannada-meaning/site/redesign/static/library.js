const field=document.querySelector('#find-language');
const entries=[...document.querySelectorAll('#language-list li,#unavailable-language-list li')];
const unpublished=document.querySelector('#language-unavailable');
let searching=false,unpublishedWasOpen=false;
const fold=(s)=>s.normalize('NFD').replace(/(\p{Script=Latin})\p{Mark}+/gu,'$1').normalize('NFC').toLocaleLowerCase().trim();
function render(){
  const q=fold(field.value); let count=0,unavailable=0;
  if(q&&!searching)unpublishedWasOpen=!!unpublished?.open;
  entries.forEach(el=>{
    const ok=fold(el.dataset.lang).includes(q);
    el.hidden=!ok;
    if(ok){count++;if(el.dataset.available==='false')unavailable++;}
  });
  if(unpublished){
    unpublished.hidden=!!q&&!unavailable;
    if(q)unpublished.open=!!unavailable;
    else if(searching)unpublished.open=unpublishedWasOpen;
  }
  searching=!!q;
  document.querySelector('#result-count').textContent=count+' '+(count===1?'language':'languages');
  document.querySelector('#empty').hidden=count>0;
}
field.addEventListener('input',render);
field.form.addEventListener('submit',e=>{e.preventDefault();render();});
render();

// Open the exact passage, saved position, or first available chapter directly.
const context=new URL(location.href).searchParams;
const chosen=readingEdition.choose(context.get('lang'));
const passage=context.has('k')&&context.has('c')?context:null;
document.querySelectorAll('[data-edition]').forEach(link=>{
  const edition=readingEdition.choose(link.dataset.edition);
  if(!edition || edition.code!==link.dataset.edition)return;
  const exact=passage&&readingEdition.passage(edition,passage);
  const saved=passage?null:readingEdition.resume(edition.code);
  link.href=exact||saved||readingEdition.url(edition,passage);
  const hint=link.querySelector('[data-language-action]');
  if(hint)hint.textContent=passage?(exact?'Read this passage':'Chapter not available'):(saved?'Continue reading':'Read online');
  if(passage&&!exact&&hint)hint.title='Browse available chapters';
  link.addEventListener('click',()=>{
    if(passage?.get('listen')!=='1')readingEdition.remember(edition.code);
  });
});
document.querySelectorAll('[data-chapters]').forEach(link=>{
  if(chosen)link.href='/'+chosen.code+'/mudgala-purana/chapters/';
});
if(chosen)document.querySelectorAll('.mast-read,[data-hero-read]').forEach(link=>{
  const resume=passage?null:readingEdition.resume(chosen.code);
  link.href=resume||readingEdition.url(chosen,passage);
  if(resume&&link.hasAttribute('data-hero-read'))link.textContent='Continue reading';
});

// Keep Continue Reading attached to the saved place. Listening is a separate
// route because approved recordings are currently available only in 1.1.
const saved=chosen&&!passage&&readingEdition.resume(chosen.code);
const place=document.querySelector('[data-resume-place]');
const listen=document.querySelector('[data-hero-listen]');
if(saved&&place){
  const parts=/\/khanda-(\d+)\/(\d+)\/#kh\d+-ch\d+-[a-z]?v(\d+)$/.exec(saved);
  if(parts){
    const [,khanda,chapter,verse]=parts;
    const language=typeof Intl.DisplayNames==='function'
      ? new Intl.DisplayNames(['en'],{type:'language'}).of(chosen.code) : chosen.code;
    place.textContent=language+' · Khanda '+khanda+' · Chapter '+chapter+' · Verse '+Number(verse);
    place.hidden=false;
  }
}
if(chosen&&listen&&listen.dataset.audioEditions.split(' ').includes(chosen.code)){
  listen.href='/'+chosen.code+'/mudgala-purana/khanda-1/1/?listen=1#kh01-ch001-v001';
}
