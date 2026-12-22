(()=>{
'use strict';
const q=s=>document.querySelector(s), nav=q('.mainnav'),view=nav.dataset.view;
document.body.dataset.view=view;
nav.setAttribute('role','navigation');nav.setAttribute('aria-label','Main');
const brand=document.createElement('header');
brand.className='mast';
brand.innerHTML='<div><svg width="37" height="32" viewBox="0 0 37 32" fill="none" stroke="#61ded0" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M4 15h29M8 21h21M12 27h13M10 10a9 9 0 0 1 17 0"/></svg><strong>ELLX <span>Weather Network</span></strong><b>V23 TEST</b><time></time></div>';
nav.before(brand);
function tick(){brand.querySelector('time').textContent=new Date().toISOString().slice(11,16)+' UTC'}
tick();setInterval(tick,15000);
[...nav.children].forEach((a,i)=>a.textContent=['Overview','Map','FZFG timeline','METAR','TAF','Comparison','Reports','Health'][i]||a.textContent);
const h=q('h1'), stamp=q('#stamp'), refresh=q('#refresh');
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
 clear.textContent='Reset';clear.type='button';clear.onclick=()=>{search.value='';country.value='all';sort.value='icao';apply('all')};
 tools.querySelector('details').before(clear,count);
 const info=q('.tempInfo');if(info)tools.append(info);
 network.closest('table').parentElement.classList.add('sheet');
 const empty=document.createElement('p');empty.className='empty';empty.textContent='No matching airports. Reset the filters to see the network.';empty.hidden=true; q('.sheet').after(empty);
 const keys=['all','cold','coldtaf','obs','taf','red','stale'];
 function apply(value){filter.value=value;filter.dispatchEvent(new Event('change',{bubbles:true}))}
 function decorate(){
  [...stats.children].forEach((el,i)=>{
   const key=keys[i];if(!key)return;
   el.dataset.key=key;el.tabIndex=0;el.setAttribute('role','button');el.setAttribute('aria-pressed',key===filter.value);
   el.setAttribute('aria-label',el.firstChild.textContent+' '+el.lastChild.textContent+' across the network. Filter airports');
   el.onclick=()=>{apply(filter.value===key?'all':key);stats.children[i]?.focus({preventScroll:true})};
   el.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();el.click()}};
  });
  count.textContent=network.rows.length+' shown';empty.hidden=network.rows.length!==0;
  for(const row of network.rows){
   const cells=row.cells, name=cells[0],parts=name.textContent.split(' – ');
   if(parts.length===2){const strong=document.createElement('strong');strong.textContent=parts[0];name.replaceChildren(strong,parts[1])}
   for(const i of [1,3]){
    const cell=cells[i],parts=cell.textContent.split(' · '),mark=document.createElement('span');mark.className='wx';
    mark.textContent=parts.shift();cell.replaceChildren(mark);
    if(parts.length){const meta=document.createElement('small');meta.textContent=parts.join(' · ');cell.append(meta)}
   }
  }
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
if(view==='map')window.dispatchEvent(new Event('resize'));
})();
