/* Busca no relatório, incluindo o acervo de Reels e transcrições locais. */
(() => {
  const $=id=>document.getElementById(id), root=document.documentElement;
  const paths={
    sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/>',
    moon:'<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.461.402.804a6.5 6.5 0 0 0 8.275 8.28c.344-.215.817-.02.796.388z"/>',
    hide:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16m6-12-3 4 3 4"/>',
    show:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16m3-12 3 4-3 4"/>',
    search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>'
  };
  const icon=name=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+paths[name]+'</svg>';
  const hide=$('sidebarHide'),show=$('sidebarShow'),menu=$('menuBtn'),sidebar=$('sidebar'),overlay=$('menuOverlay'),theme=$('themeBtn');
  function syncTheme(){const light=root.dataset.theme==='light';theme.innerHTML=icon(light?'moon':'sun');theme.title=light?'Ativar tema escuro':'Ativar tema claro';theme.setAttribute('aria-label',theme.title);theme.setAttribute('aria-pressed',String(light))}
  syncTheme();theme.addEventListener('click',syncTheme);
  hide.innerHTML=icon('hide');show.innerHTML=icon('show');menu.innerHTML=icon('show');
  const desktop=matchMedia('(min-width: 851px)');let collapsed=false;
  try{collapsed=localStorage.getItem('doxa-sidebar-collapsed')==='true'}catch{}
  function setSidebar(){const hidden=desktop.matches&&collapsed;document.body.classList.toggle('sidebar-collapsed',collapsed);sidebar.inert=hidden;hide.setAttribute('aria-expanded',String(!hidden));show.setAttribute('aria-expanded',String(!hidden))}
  function mobile(open){sidebar.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open));overlay.hidden=!open}
  function save(){try{localStorage.setItem('doxa-sidebar-collapsed',String(collapsed))}catch{}}
  hide.onclick=()=>{if(!desktop.matches){mobile(false);menu.focus();return}collapsed=true;save();setSidebar();show.focus()};
  show.onclick=()=>{collapsed=false;save();setSidebar();hide.focus()};
  menu.onclick=()=>mobile(!sidebar.classList.contains('open'));overlay.onclick=()=>mobile(false);
  desktop.addEventListener('change',()=>{mobile(false);setSidebar()});setSidebar();
  document.querySelectorAll('.nav a[href^="#"]').forEach(a=>a.addEventListener('click',()=>mobile(false)));
  window.addEventListener('hashchange',()=>mobile(false));
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&sidebar.classList.contains('open')){mobile(false);menu.focus()}});
  const wrap=$('globalSearchWrap'),input=$('globalSearch'),results=$('globalResults');
  wrap.querySelector('.doxa-search-mark').innerHTML=icon('search');
  wrap.querySelector('kbd').textContent=/Mac|iPhone|iPad/.test(navigator.platform)?'⌘ K':'Ctrl K';
  const norm=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/\s+/g,' ').trim();
  let entries;
  function index(){
    if(entries)return;
    entries=[...document.querySelectorAll('.nav a[href^="#"]')].map(a=>{
      const id=a.hash.slice(1),section=$(id),title=a.textContent.replace(/^[^\p{L}]+/u,'').trim(),key=norm(title+' '+id);
      return {kind:'Seção',id,title,detail:'Seção da pesquisa',key,hay:norm(key+' '+(section?.textContent||''))};
    });
    const data=JSON.parse($('payload').textContent);
    entries.push(...data.rows.map(r=>{
      const phrase=(r.hook||r.caption||'').trim(),title=phrase||'Reel '+r.code,detail='@'+r.profile+' · '+(r.label||'')+' views · '+r.code,key=norm(title+' '+r.profile+' '+r.code+' '+r.type);
      return {kind:'Reel',id:r.code,title,detail,key,hay:norm(key+' '+r.caption+' '+r.transcript+' '+r.type)};
    }));
  }
  function close(){results.hidden=true;input.setAttribute('aria-expanded','false')}
  function activate(e){close();input.blur();if(e.kind==='Reel'){navigate('reels');openReel(e.id)}else navigate(e.id)}
  function render(){
    const q=norm(input.value);if(!q){close();return}
    index();const words=q.split(' '),matches=entries.filter(e=>words.every(w=>e.hay.includes(w))).map(e=>[e,norm(e.title)===q?100:norm(e.title).startsWith(q)?85:e.key.includes(q)?65:words.every(w=>e.key.includes(w))?40:8]).sort((a,b)=>b[1]-a[1]).slice(0,15);
    results.replaceChildren();
    for(const [e] of matches){const b=document.createElement('button');b.type='button';b.className='doxa-global-result';const kind=document.createElement('span');kind.className='result-kind';kind.textContent=e.kind;const meta=document.createElement('span');meta.className='result-meta';const strong=document.createElement('strong');strong.textContent=e.title;const small=document.createElement('small');small.textContent=e.detail;meta.append(strong,small);b.append(kind,meta);b.onclick=()=>activate(e);results.append(b)}
    if(!matches.length){const p=document.createElement('p');p.className='doxa-global-empty';p.textContent='Nenhum resultado encontrado.';results.append(p)}
    results.hidden=false;input.setAttribute('aria-expanded','true');
  }
  input.addEventListener('input',render);input.addEventListener('focus',render);
  wrap.addEventListener('keydown',e=>{
    if(e.key==='Escape'){e.preventDefault();input.focus();close();return}
    if(results.hidden)return;const buttons=[...results.querySelectorAll('button')],i=buttons.indexOf(document.activeElement);
    if(e.key==='Enter'&&document.activeElement===input&&buttons.length){e.preventDefault();buttons[0].click()}
    if(e.key==='ArrowDown'&&buttons.length){e.preventDefault();buttons[(i+1)%buttons.length].focus()}
    if(e.key==='ArrowUp'&&buttons.length){e.preventDefault();if(i<=0)input.focus();else buttons[i-1].focus()}
  });
  document.addEventListener('click',e=>{if(!wrap.contains(e.target))close()});
  document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();input.focus();input.select()}});
  window.addEventListener('hashchange',close);
})();
