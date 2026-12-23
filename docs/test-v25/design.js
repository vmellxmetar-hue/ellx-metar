(()=>{
'use strict';
const q=s=>document.querySelector(s), nav=q('.mainnav'),view=nav.dataset.view;
document.body.dataset.view=view;
nav.setAttribute('role','navigation');nav.setAttribute('aria-label','Main');
const brand=document.createElement('header');
const paths=[
'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
'M2 6l7-3 6 3 7-3v15l-7 3-6-3-7 3Z M9 3v15m6-12v15',
'M4 4v16H22 M8 7h7m-5 5h10M7 17h5',
'M6 16a4 4 0 1 1 1-8 6 6 0 0 1 11 2 3 3 0 1 1 0 6Z M5 20h14',
'M3 8h12a3 3 0 1 0-3-3M2 12h17a2 2 0 1 0-2-2M4 16h10a3 3 0 1 1-3 3',
'M3 6h13m-4-4 4 4-4 4M21 18H8m4-4-4 4 4 4',
'M5 2h10l4 4v16H5z M14 2v6h5M9 12h6m-6 4h6',
'M2 12h5l3-9 4 18 3-9h5',
'M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z',
'M12 2l3 6.5 7 .9-5.2 5 1.4 7L12 18l-6.2 3.4 1.4-7-5.2-5 7-.9Z',
'M4 6h16M4 12h16M4 18h16',
'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
'M3 11a9 9 0 1 1 2 7M3 4v7h7'
];
const icon=i=>'<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[i]+'"/></svg>';
const btn=(label,action,cls='')=>{let b=document.createElement('button');b.type='button';b.className=cls;b.textContent=label;b.onclick=action;return b};
const getPref=k=>{try{return localStorage.getItem('ellx25.'+k)}catch{return null}};
const putPref=(k,v)=>{try{localStorage.setItem('ellx25.'+k,v)}catch{}};
const labels=['Overview','Map','FZFG timeline','METAR','TAF','Comparison','Reports','Health'];
[...nav.children].forEach((a,i)=>{a.innerHTML=icon(i)+'<span>'+labels[i]+'</span>';a.title=labels[i]});
nav.id='navigation24';
brand.className='mast';
brand.innerHTML='<div><svg width="38" height="38" viewBox="0 0 40 40" fill="none" stroke="#62e6c6" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M4 16a17 17 0 0 1 32 0M3 22h34M7 28h26M13 34h14"/><path fill="#62e6c6" stroke="none" d="M12 18 20 7 28 18 20 15Z"/></svg><strong>ELLX<span>Weather Network</span></strong></div>';
nav.prepend(brand);
const bar24=document.createElement('div');bar24.className='top24';
bar24.innerHTML='<span class="test24">V25 TEST</span><span class="info24">Personal use only · All times UTC</span><time></time>';
nav.before(bar24);
const narrow=window.matchMedia('(max-width: 1050px)');
const menu=btn('Menu',()=>setNavigation(nav.hidden),'menu24');
menu.setAttribute('aria-controls',nav.id);bar24.prepend(menu);
function setNavigation(expanded){
 nav.hidden=!expanded;
 document.body.classList.toggle('railClosed',!expanded);
 menu.setAttribute('aria-expanded',String(expanded));
 menu.innerHTML=icon(10)+(narrow.matches&&expanded?'Close':'Menu');
 menu.title=expanded?'Hide navigation':'Show navigation';
}
function resetNavigation(){setNavigation(!narrow.matches)}
resetNavigation();
narrow.addEventListener('change',resetNavigation);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!nav.hidden&&(narrow.matches||nav.contains(document.activeElement)||document.activeElement===menu)){setNavigation(false);menu.focus()}});
const night=btn('',()=>setTheme(document.body.dataset.theme!=='dark'),'theme24');
function setTheme(dark){document.body.dataset.theme=dark?'dark':'light';night.innerHTML=icon(8)+(dark?'Light':'Dark');night.title='Switch colour theme';putPref('theme',document.body.dataset.theme)}
setTheme(getPref('theme')==='dark');bar24.append(night);
const clock=bar24.querySelector('time');
function tick(){clock.textContent=new Date().toISOString().slice(11,16)+' UTC'}
tick();setInterval(tick,15000);
const foot=document.createElement('div');foot.className='railFoot';foot.innerHTML='Freezing fog monitor<br><small>For information only<br>Not for flight operations</small>';nav.append(foot);
document.title='V25 TEST · '+document.title;
const h=q('h1'), stamp=q('#stamp'), refresh=q('#refresh');
if(refresh){refresh.innerHTML=icon(12)+'Refresh';refresh.title='Automatic refresh every 20 minutes'}
if(view==='index'){h.textContent='Freezing fog overview';q('#dailyExcel').innerHTML=icon(11)+'Daily Excel'}
if(view==='timeline')h.textContent='FZFG timeline';
if(view==='map')h.textContent='Network map';
if(view==='reports')h.textContent='Report centre';
if(view==='health')h.textContent='Collection health';
if(stamp){
 const bar=document.createElement('div');bar.className='pageBar';h.before(bar);bar.append(h,stamp);
 stamp.title='Automatic refresh every 20 minutes';if(refresh)bar.append(refresh);
 if(view==='index')bar.append(q('#dailyExcel'));
 for(const p of document.querySelectorAll('body>p'))if(p.textContent.startsWith('UTC · V22.6 · Automatic'))p.remove();
}
if(view==='metar'){
 const old=[...document.querySelectorAll('body>p')].find(p=>p.textContent.includes('Version 8'));
 if(old)old.remove();
}
const note=q('.temp-note');
if(note && note.textContent.includes('°C')){
 const box=document.createElement('details');box.className='tempInfo';box.innerHTML='<summary>Temperature key · blue ≤ +3°C</summary>';
 note.before(box);box.append(note);
 note.innerHTML=note.innerHTML.replace('Hover over temperature','Tap a temperature or hover').replace('Model fallback not enabled in this test.','');
}
if(view==='index'){
 const stats=q('#stats'), network=q('#network'), filter=q('#filter'), search=q('#search'),country=q('#country'),sort=q('#sort');
 const tools=search.closest('section');tools.classList.add('controls');
 const count=document.createElement('output'),clear=document.createElement('button');
 clear.textContent='Reset';clear.type='button';clear.onclick=()=>{pinned=false;fogOnly=false;search.value='';country.value='all';sort.value='icao';apply('all')};
 tools.querySelector('details').before(clear,count);
 const info=q('.tempInfo');if(info)tools.append(info);
 network.closest('table').parentElement.classList.add('sheet');
 const empty=document.createElement('p');empty.className='empty';empty.textContent='No matching airports. Reset the filters to see the network.';empty.hidden=true; q('.sheet').after(empty);
  const watch=new Set((getPref('watch')||'').split(',').filter(Boolean));
 let pinned=false;
 const shelf=document.createElement('div');shelf.className='shelf';
 const toggle=btn('Watchlist',()=>{pinned=!pinned;updateList()});
 const dense=btn('Compact',()=>{putPref('dense',document.body.classList.toggle('dense')?'yes':'no');dense.setAttribute('aria-pressed',document.body.classList.contains('dense'))});
 document.body.classList.toggle('dense',getPref('dense')==='yes');dense.setAttribute('aria-pressed',document.body.classList.contains('dense'));
 shelf.append(toggle,dense,count);tools.after(shelf);
  const sheet=q('.sheet');
 const node=(tag,cls,text)=>{const n=document.createElement(tag);n.className=cls;if(text!==undefined)n.textContent=text;return n};
 const board=node('div','board25');board.id='board25';board.setAttribute('aria-label','Airport board');
 const legend=node('div','key25');
 for(const [i,t] of ['No FZFG','FZFG','FZFG ≤100 m','Stale / unavailable'].entries())legend.append(node('span','state'+i,t));
 sheet.before(legend,board);
 const modes=node('div','modes25');modes.id='views25';
 let layout=getPref('layout')==='table'?'table':'board',fogOnly=false;
 const boardButton=btn('Board',()=>switchView('board')),tableButton=btn('Table',()=>switchView('table'));
 boardButton.innerHTML=icon(0)+'Board';tableButton.innerHTML=icon(2)+'Table';
 modes.append(boardButton,tableButton);shelf.prepend(modes);
 const fog=btn('FZFG only',()=>{fogOnly=!fogOnly;updateList()});
 fog.title='Keep airports with observed or forecast FZFG within the current selection';
 fog.setAttribute('aria-pressed','false');toggle.before(fog);
 function switchView(mode){
  layout=mode;putPref('layout',mode);
  board.hidden=mode!=='board';sheet.hidden=mode!=='table';
  boardButton.setAttribute('aria-pressed',String(!board.hidden));tableButton.setAttribute('aria-pressed',String(!sheet.hidden));
 }
 switchView(layout);
 const drawer=node('dialog','drawer25');
 drawer.setAttribute('aria-label','Airport details');document.body.append(drawer);
 const closeDetail=btn('Close ×',()=>drawer.close(),'close25');
 const previous=btn('← Previous',()=>step(-1)),next=btn('Next →',()=>step(1));
 const stepper=node('div','step25'),position=node('span','');
 stepper.append(previous,position,next);
 const detailsBody=node('div','details25');drawer.append(closeDetail,detailsBody,stepper);
 let active='',visibleCodes=[],rowsByCode=new Map();
 function step(delta){const code=visibleCodes[visibleCodes.indexOf(active)+delta];if(code)inspect(code)}
 drawer.addEventListener('keydown',e=>{if(e.key==='ArrowRight')step(1);if(e.key==='ArrowLeft')step(-1)});
 drawer.addEventListener('click',e=>{if(e.target===drawer&&e.clientX<drawer.getBoundingClientRect().left)drawer.close()});
 const conditions=['No FZFG','FZFG','FZFG ≤100 m','Unavailable'];
 function inspect(code){
  const r=rowsByCode.get(code);if(!r)return;
  active=code;const idx=visibleCodes.indexOf(code);
  const mark=btn(watch.has(code)?'★ On watchlist':'☆ Add to watchlist',()=>{r.pin.onclick();if(drawer.open)closeDetail.focus()},'save25');
  detailsBody.replaceChildren(node('span','eyebrow25','AIRPORT  /  UTC'),node('h2','',r.codes),node('p','',r.location),mark);
  for(const [title,level,raw,temp,source] of [['METAR · Observed',r.os,r.ot,r.obsTemp,r.obsSource],['TAF · Forecast',r.ts,r.tt,r.fcTemp,r.fcSource]]){
   const block=node('section','detail25');
   block.append(node('h3','',title),node('span','indicator25 state'+level,conditions[level]),node('p','raw25',raw));
   if(title.startsWith('TAF'))block.append(node('p','valid25','Validity UTC · '+r.valid));
   const extra=node('details','');extra.append(node('summary','','Temperature (°C) · '+temp),node('p','',source));block.append(extra);
   detailsBody.append(block);
  }
  const links=node('div','jump25');
  for(const [file,label] of [['metar','METAR archive'],['taf','TAF archive'],['comparison','Compare forecasts']]){
   const link=node('a','',label+' ↗');link.href=file+'.html?airport='+code;links.append(link)
  }
  detailsBody.append(links,node('p','caption25','Network summary · Times in UTC · For personal information only. Not for flight operations.'));
  previous.disabled=idx<=0;next.disabled=idx>=visibleCodes.length-1;position.textContent=(idx+1)+' / '+visibleCodes.length;
  if(!drawer.open)drawer.showModal();drawer.scrollTop=0;
 }
 function makeTile(r){
  const tile=node('article','tile25');r.tile=tile;
  const open=btn('',()=>inspect(r.code),'open25');
  open.setAttribute('aria-label',r.codes+' '+r.location+' · METAR '+conditions[r.os]+' · TAF '+conditions[r.ts]+'. Open details');
  const label=node('span','codes25',r.code);label.append(node('small','',r.codes.split(' / ')[1]||''));
  const airport=node('span','place25',r.location);airport.title=r.location;
  open.append(label,airport);
  for(const [name,level] of [['METAR',r.os],['TAF',r.ts]]){
   const signal=node('span','signal25 state'+level);signal.append(node('span','',name),node('b','',conditions[level]));open.append(signal);
  }
  const star=btn('',()=>r.pin.onclick(),'star25');star.innerHTML=icon(9);r.star=star;
  tile.append(open,star);return tile;
 }
 document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!drawer.open&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)){e.preventDefault();search.focus();search.select()}
 });
 search.placeholder='ICAO, IATA or airport  /';

 const expandFilters=btn('Filters',()=>{
   tools.classList.toggle('more25');syncFilters()
 });
 expandFilters.id='filters25';search.closest('label').after(expandFilters);
 function syncFilters(){
  const expanded=tools.classList.contains('more25');
  const changes=Number(country.value!=='all')+Number(filter.value!=='all')+Number(sort.value!=='icao');
  expandFilters.setAttribute('aria-expanded',String(expanded));
  expandFilters.textContent=expanded?'Hide filters':changes?'Filters ('+changes+')':'Filters';
 }
 syncFilters();

 const guide=tools.querySelector('details');guide.querySelector('summary').textContent='Reading the table';shelf.append(guide);if(info)shelf.append(info);
 function updateList(){
  syncFilters();let shown=0;visibleCodes=[];
  fog.setAttribute('aria-pressed',String(fogOnly));
  for(const row of network.rows){
   const code=row.dataset.icao,star=row.querySelector('button.pin24'),saved=watch.has(code);
   if(star){star.setAttribute('aria-pressed',saved);star.title=(saved?'Unpin ':'Pin ')+code;star.setAttribute('aria-label',star.title)}
   const r=rowsByCode.get(code);if(!r)continue;
   const flagged=[r.os,r.ts].some(k=>k===1||k===2);
   row.hidden=(pinned&&!saved)||(fogOnly&&!flagged);r.tile.hidden=row.hidden;
   r.star.setAttribute('aria-pressed',String(saved));r.star.title=(saved?'Unpin ':'Pin ')+code;r.star.setAttribute('aria-label',r.star.title);
   if(!row.hidden){shown++;visibleCodes.push(code)}
  }
  if(drawer.open){if(visibleCodes.includes(active))inspect(active);else drawer.close()}
  toggle.innerHTML=icon(9)+'Watchlist ('+watch.size+')';toggle.setAttribute('aria-pressed',pinned);
  count.textContent=shown+' shown';empty.hidden=shown!==0;
  empty.textContent=pinned&&!watch.size?'Select Watchlist again, then use the star beside an airport to save it.':'No matching airports. Reset the filters to see the network.';
 }
 const totalLabel=document.createElement('div');totalLabel.className='scope24';
 totalLabel.textContent='NETWORK TOTALS   /   Select a count to filter';stats.before(totalLabel);
 const keys=['all','cold','coldtaf','obs','taf','red','stale'];
 function apply(value){filter.value=value;filter.dispatchEvent(new Event('change',{bubbles:true}))}
 function decorate(){
  [...stats.children].forEach((el,i)=>{
   const key=keys[i];if(!key)return;
   el.dataset.key=key;el.tabIndex=0;el.setAttribute('role','button');el.setAttribute('aria-pressed',key===filter.value);
   el.setAttribute('aria-label',el.firstChild.textContent+' '+el.lastChild.textContent+' across the network. Filter airports');
   el.onclick=()=>{apply(filter.value===key?'all':key);stats.children[i]?.focus({preventScroll:true});q('.sheet').scrollTop=0};
   el.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();el.click()}};
  });
  count.textContent=network.rows.length+' shown';empty.hidden=network.rows.length!==0;
  board.replaceChildren();rowsByCode.clear();
  for(const row of network.rows){
   const cells=row.cells, name=cells[0],parts=name.textContent.split(' – ');
   if(parts.length===2){const strong=document.createElement('strong');strong.textContent=parts[0];name.replaceChildren(strong,parts[1])}
   const code=parts[0].slice(0,4);row.dataset.icao=code;
   const star=btn('',()=>{watch.has(code)?watch.delete(code):watch.add(code);putPref('watch',[...watch].join(','));updateList()},'pin24');star.innerHTML=icon(9);name.prepend(star);
   const level=i=>['s0','s1','s2','s3'].indexOf(cells[i].className);
   const item={code,pin:star,codes:parts[0],location:parts.slice(1).join(' – '),os:level(1),ts:level(3),ot:cells[1].textContent,tt:cells[3].textContent,valid:cells[5].textContent,obsTemp:cells[2].textContent,fcTemp:cells[4].textContent.replace(/(OM|TAF)$/,' · $1'),obsSource:cells[2].title,fcSource:cells[4].title};
   rowsByCode.set(code,item);board.append(makeTile(item));
   name.replaceChildren(star,btn(item.codes,()=>inspect(code),'inspect25'),node('small','',item.location));
   for(const i of [1,3]){
    const cell=cells[i],parts=cell.textContent.split(' · '),mark=document.createElement('span');mark.className='wx';
    mark.textContent=parts.shift();cell.replaceChildren(mark);
    if(parts.length){const meta=document.createElement('small');meta.textContent=parts.join(' · ');cell.append(meta)}
   }
  }
  updateList();
 }
 new MutationObserver(decorate).observe(network,{childList:true});
 new MutationObserver(()=>{if(!network.rows.length)decorate()}).observe(stats,{childList:true});
 if(stats.children.length)decorate();
}
if(view==='timeline'){
 const body=q('.tablewrap tbody');
 if(body){const labels=['Airport','Forecast window UTC','Timeline','Visibility','Group','Issued UTC','TAF temperature'];
 const update=()=>{for(const r of body.rows){
 if(r.cells.length!==7)continue;
 [...r.cells].forEach((c,i)=>c.dataset.label=labels[i]);
 const axis=q('#axis')?.cloneNode(true);
 if(axis){axis.removeAttribute('id');axis.classList.add('mobileAxis');r.cells[2].prepend(axis)}
}};
 new MutationObserver(update).observe(body,{childList:true});update()}
}
const selector='.compact-temp[title],.historical-temp span[title],span.temp-cold[title],span.temp-normal[title]';
const hint=document.createElement('div');hint.className='hint';hint.hidden=true;hint.setAttribute('role','status');document.body.append(hint);
function enhance(node){if(node.nodeType!==1)return;for(const e of [node,...node.querySelectorAll(selector)])if(e.matches(selector))e.tabIndex=0}
enhance(document.body);
new MutationObserver(records=>records.forEach(r=>r.addedNodes.forEach(enhance))).observe(document.body,{childList:true,subtree:true});
function show(e){const t=e.target.closest(selector);hint.hidden=!t;if(t){hint.textContent=t.title;hint.hidden=false}}
document.addEventListener('click',show);document.addEventListener('focusin',show);
document.addEventListener('keydown',e=>{if(e.key==='Escape')hint.hidden=true});
document.addEventListener('scroll',()=>hint.hidden=true,true);
if(view==='health'){
 const panels=q('#panels');
 function flag(){for(const card of panels.children){
 const late=[...card.querySelectorAll('.badge')].find(b=>/overdue/i.test(b.textContent));
 if(late){card.classList.add('late');late.textContent='Overdue · check last attempt';late.title='The collection result describes the previous run. A newer attempt is overdue.'}
 }}
 new MutationObserver(flag).observe(panels,{childList:true});flag();
}
if(view==='map'){
 const mapLabel=document.createElement('span');mapLabel.className='mapLabel24';
 const syncMapLabel=()=>{mapLabel.textContent=q('.map-modes [aria-pressed="true"]')?.textContent||'Weather source'};
 syncMapLabel();q('.map-modes').addEventListener('click',syncMapLabel);

 const mapArea=q('#map').closest('section'), mode=q('.map-modes').closest('section'),filters=q('.timeline-filters');
 const frame=document.createElement('div'),side=document.createElement('div');
 frame.className='mapFrame';side.className='mapSide';mode.before(frame);frame.append(side,mapArea);side.append(mode,filters);
 const legend=q('.maplegend');side.append(legend);
 const reset=btn('Clear filters',()=>{q('#search').value='';q('#country').value='all';q('#filter').value='all';q('#filter').dispatchEvent(new Event('change'));q('#fit').click()});filters.append(reset);
 const big=btn('Expand map',()=>{frame.classList.toggle('wide');big.textContent=frame.classList.contains('wide')?'Show controls':'Expand map';window.dispatchEvent(new Event('resize'))});
 mapArea.prepend(big,mapLabel);big.classList.add('expand24');
 const note=mapArea.querySelector(':scope > p:not([id])');if(note)side.append(note);
 window.dispatchEvent(new Event('resize'));
}
if(view==='timeline'){
 const legend=q('.timeline-filters + p');
 if(legend)legend.classList.add('legend24');
 const reset=btn('Clear filters',()=>{q('#search').value='';q('#country').value='all';q('#severe').checked=false;q('#country').dispatchEvent(new Event('input'))});
 q('.timeline-filters').append(reset);
}
if(q('#airport')){
 const picker=q('.airport-picker');if(refresh)picker.append(refresh);
 const jump=btn('Go to selected day',()=>q('#day').scrollIntoView({block:'start'}));picker.append(jump);
 const cal=q('#calendar'),group=document.createElement('div');group.className='calFrame';const controls=q('nav');controls.before(group);
 const month=document.createElement('div');month.className='calMonth';group.append(month);month.append(controls,cal);
 const settings=document.createElement('div');settings.className='calSettings';group.prepend(settings);
 if(view==='comparison'){
  settings.append(q('body>section'));const stats=q('#stats').closest('section');group.before(stats);
 }else{
  const filters=[...document.querySelectorAll('body>.filters')];settings.append(filters[0]);
  const fold=document.createElement('details');fold.className='exports24';fold.innerHTML='<summary>Export FZFG reports</summary>';fold.append(filters[1]);settings.append(fold);
  for(const a of document.querySelectorAll('body>a[download]'))fold.append(a);
 }
 const anchor=q('#day');
 const up=btn('Back to calendar',()=>group.scrollIntoView({block:'start'}),'return24');anchor.before(up);
}
if(view==='reports'){
 const cards=[...document.querySelectorAll('body>section')];
 const grid=document.createElement('div');grid.className='reportGrid';cards[0].before(grid);
 for(const card of cards){grid.append(card);const title=card.querySelector('h2');title.innerHTML=icon(6)+title.textContent;
 const manual=card.querySelector('a[href*="github.com"]')?.closest('p');
 if(manual){const more=document.createElement('details');more.innerHTML='<summary>Generate another report</summary>';more.append(manual);card.append(more)}
 }
}
if(q('#airport')){
 const code=q('#airport').value, tabs=document.createElement('div');tabs.className='switch25';
 for(const [page,label] of [['metar','METAR'],['taf','TAF'],['comparison','Comparison']]){
  const a=document.createElement('a');a.textContent=label;a.href=page+'.html?airport='+encodeURIComponent(code);
  if(page===view)a.setAttribute('aria-current','page');tabs.append(a)
 }
 h.after(tabs)
}
if(view==='timeline'){
 const container=q('.tablewrap');
 const focus=btn('Widen timeline',()=>{const wide=container.classList.toggle('zoom25');focus.textContent=wide?'Fit timeline':'Widen timeline'});
 q('.timeline-filters').append(focus)
}
if(view==='health'){
 const panels=q('#panels'),only=btn('Show exceptions',()=>{panels.classList.toggle('exceptions25');sync()});
 const status=document.createElement('span');status.className='status25';status.setAttribute('role','status');
 function sync(){
  const issue=[...panels.children].filter(c=>c.classList.contains('late')||!c.querySelector('.badge.success'));
  const enabled=panels.classList.contains('exceptions25');
  only.textContent=enabled?'Show all sources':'Show exceptions';
  for(const c of panels.children)c.hidden=enabled&&!issue.includes(c);
  status.textContent=panels.children.length?issue.length+' of '+panels.children.length+' sources need review':'Checking sources…'
 }
 panels.before(only,status);new MutationObserver(sync).observe(panels,{childList:true});sync()
}

if(view==='comparison'){
 const table=q('#rows').closest('table');table.parentElement.classList.add('compare24');
}

})();
