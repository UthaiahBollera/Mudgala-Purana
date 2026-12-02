const field=document.querySelector('#find-language');
const entries=[...document.querySelectorAll('#language-list li')];
const fold=(s)=>s.normalize('NFC').toLocaleLowerCase().trim();
function render(){
  const q=fold(field.value); let count=0;
  entries.forEach(el=>{const ok=fold(el.dataset.lang).includes(q);el.hidden=!ok;if(ok)count++;});
  document.querySelector('#result-count').textContent=count+' '+(count===1?'language':'languages');
  document.querySelector('#empty').hidden=count>0;
}
field.addEventListener('input',render);
field.form.addEventListener('submit',e=>{e.preventDefault();render();});
render();

// A language visit from the reader carries its passage back to the edition.
const context=new URL(location.href).searchParams;
const chosen=readingEdition.choose(context.get('lang'));
const fallback=readingEdition.choose('kn');
const passage=context.has('k')&&context.has('c')?context:null;
document.querySelectorAll('[data-edition]').forEach(link=>{
  const edition=readingEdition.choose(link.dataset.edition);
  if(!edition || edition.code!==link.dataset.edition)return;
  link.href=passage?readingEdition.url(edition,passage):new URL(link.dataset.editionPage,document.baseURI).href;
  link.addEventListener('click',()=>readingEdition.remember(edition.code));
});
document.querySelectorAll('[data-chapters]').forEach(link=>{
  if(passage&&(chosen||fallback))link.href=readingEdition.url(chosen||fallback,passage);
});
if(chosen)document.querySelectorAll('.mast-read,[data-hero-read]').forEach(link=>{
  const resume=passage?null:readingEdition.resume(chosen.code);
  link.href=resume||readingEdition.url(chosen,passage);
  if(resume&&link.hasAttribute('data-hero-read'))link.textContent='Continue reading';
});
