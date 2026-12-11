function oat(x){let m=String(x?.metar||'').split(/\b(?:RMK|TEMPO|BECMG|NOSIG)\b/)[0].match(/(?:^|\s)(M?\d{2})\/(?:M?\d{2}|\/\/|\/)?(?=\s|=|$)/);return m?Number(m[1].replace('M','-')):null}
function tafTemp(x){let raw=String(x?.raw||'');let get=k=>[...raw.matchAll(new RegExp('(?:^|\\s)T'+k+'(M?\\d{2})/(\\d{2})(\\d{2})Z(?=\\s|=|$)','g'))].map(m=>({v:Number(m[1].replace('M','-')),time:m[2]+' '+m[3]+':00Z'}));let lo=get('N'),hi=get('X');return {min:lo.length?Math.min(...lo.map(z=>z.v)):null,max:hi.length?Math.max(...hi.map(z=>z.v)):null,detail:[...lo.map(z=>'TN '+fmtTemp(z.v)+' at day '+z.time),...hi.map(z=>'TX '+fmtTemp(z.v)+' at day '+z.time)].join('; ')}}
function fmtTemp(v){return v===null?'—':(v>0?'+':'')+v+'°C'}
function tempLabel(t){return t.min===null&&t.max===null?'Not published · fallback pending':(t.min!==null?'TN '+fmtTemp(t.min):'TN unavailable')+' / '+(t.max!==null?'TX '+fmtTemp(t.max):'TX unavailable')+' · TAF'}
function tempMark(el,v){el.classList.add(v===null?'temp-missing':v<=3?'temp-cold':'temp-normal');return el}
function tempSpan(text,v){let el=document.createElement('span');el.textContent=text;return tempMark(el,v)}
