(() => {
  const root=document.querySelector('.chapter-search'), input=document.querySelector('#chapter-search-input');
  const index=document.querySelector('#chapter-search-index'), list=document.querySelector('.crawlable-list');
  if(!root||!input||!index||!list)return;
  const results=root.querySelector('.chapter-search-results'), status=root.querySelector('[role=status]');
  const zeros=[0x660,0x6f0,0x966,0x9e6,0xa66,0xae6,0xb66,0xbe6,0xc66,0xce6,0xd66];
  const normalize=s=>s.normalize('NFKC').toLowerCase().replace(/[\u0660-\u0669\u06f0-\u06f9\u0966-\u096f\u09e6-\u09ef\u0a66-\u0a6f\u0ae6-\u0aef\u0b66-\u0b6f\u0be6-\u0bef\u0c66-\u0c6f\u0ce6-\u0cef\u0d66-\u0d6f]/g,d=>String(d.codePointAt(0)-zeros.find(z=>d.codePointAt(0)>=z&&d.codePointAt(0)<z+10))).trim();
  const entries=[...index.content.children].map(node=>({
    node,k:Number(node.dataset.khanda),c:Number(node.dataset.chapter),
    name:normalize(node.textContent+' khanda '+node.dataset.khanda+' chapter '+node.dataset.chapter)
  }));
  function match(entry,query){
    const localChapter=normalize(root.dataset.chapterLabel),localKhanda=normalize(root.dataset.khandaLabel);
    for(const [label,key] of [[localChapter,'c'],[localKhanda,'k']]){
      if(query.startsWith(label)){
        const tail=query.slice(label.length).trim();
        if(/^\d+$/.test(tail))return entry[key]===Number(tail);
      }
    }
    // Chinese and Japanese also use the native ordinal form 第10章 (NFKC handles full-width digits).
    if (/^(?:zh|ja)(?:-|$)/.test(document.documentElement.lang)) {
      const ordinal=/^(?:第\s*)?(\d+)\s*章$/.exec(query);
      if(ordinal)return entry.c===Number(ordinal[1]);
    }
    const reference=/^(\d+)\s*[.:/ ]\s*(\d+)$/.exec(query);
    if(reference)return entry.k===Number(reference[1])&&entry.c===Number(reference[2]);
    if(/^\d+$/.test(query))return entry.c===Number(query);
    const qualified=/^(?:k|khanda)\s*(\d+)(?:\s+(?:c|chapter)\s*(\d+))?$/.exec(query);
    if(qualified)return entry.k===Number(qualified[1])&&(!qualified[2]||entry.c===Number(qualified[2]));
    const chapter=/^(?:c|chapter)\s*(\d+)$/.exec(query);
    if(chapter)return entry.c===Number(chapter[1]);
    return query.split(/\s+/).every(term=>/^\d+$/.test(term)?entry.c===Number(term)||entry.k===Number(term):entry.name.includes(term));
  }
  function update(){
    const query=normalize(input.value);
    list.hidden=Boolean(query);results.hidden=!query;
    results.replaceChildren();
    if(!query){status.textContent='';return;}
    const matching=entries.filter(entry=>match(entry,query));
    const fragment=document.createDocumentFragment();
    for(const entry of matching)fragment.append(entry.node.cloneNode(true));
    results.append(fragment);
    status.textContent=matching.length?status.dataset.results+': '+new Intl.NumberFormat(document.documentElement.lang).format(matching.length):status.dataset.empty;
  }
  input.addEventListener('input',update);root.hidden=false;update();
})();
