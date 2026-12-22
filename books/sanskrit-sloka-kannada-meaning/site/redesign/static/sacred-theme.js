(() => {
 const button=document.querySelector('#menu-button'),menu=document.querySelector('#mobile-menu');
 if(button&&menu){
   function close(){menu.hidden=true;button.setAttribute('aria-expanded','false')}
   button.addEventListener('click',()=>{if(menu.hidden){menu.hidden=false;button.setAttribute('aria-expanded','true')}else close()});
   menu.querySelectorAll('a').forEach(a=>a.addEventListener('click',close));
   document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){close();button.focus()}});
 }
})();
