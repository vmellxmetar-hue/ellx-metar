function visibility(tokens){for(let i=0;i<tokens.length;i++){let t=tokens[i];if(t==='CAVOK')return 10000;if(/^\d{4}$/.test(t))return +t;if(/^(?:P|M)?(?:\d+|\d+\/\d+)SM$/.test(t)){let s=t.replace(/SM$/,'').replace(/^[PM]/,'');let a=s.split('/').map(Number);let v=a.length===2?a[0]/a[1]:a[0];if(a.length===2&&i&&/^\d+$/.test(tokens[i-1]))v+=+tokens[i-1];return Math.round(v*1609.344)}}return null}
function groups(x,now=Date.now()){
 const start=Date.parse(x.start),end=Date.parse(x.end);if(!Number.isFinite(start)||!Number.isFinite(end)||end<=now)return [];
 function time(day,hour,min=0){let d=new Date(start);let c=[-1,0,1].map(k=>Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+k,+day,+hour,+min));return c.sort((a,b)=>Math.abs(a-start)-Math.abs(b-start))[0]}
 let raw=x.raw.trim().replace(/=\s*$/,'');let parts=raw.split(/\s+(?=(?:FM\d{6}|BECMG\b|TEMPO\b|PROB\d{2}\b))/).reduce((a,g)=>{if(a.length&&/^PROB\d{2}$/.test(a.at(-1)))a[a.length-1]+=' '+g;else a.push(g);return a},[]);
 let prevailing={fz:false,vis:null,from:start,raw:''},out=[];
 function emit(g,to){if(g.fz&&Math.min(to,end)>Math.max(now,g.from,start))out.push({...g,to:Math.min(to,end),sev:g.vis!==null&&g.vis<=100?2:1})}
 function conditions(tokens,base){let v=visibility(tokens),weather=tokens.some(t=>/^(?:NSW|CAVOK|(?:[+-])?(?:VC)?(?:MI|PR|BC|DR|BL|SH|TS|FZ)?(?:DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS)+)$/.test(t));return {fz:weather?tokens.includes('FZFG'):base.fz,vis:v}}
 for(let i=0;i<parts.length;i++){let g=parts[i],t=g.split(/\s+/),fm=g.match(/^FM(\d{2})(\d{2})(\d{2})\b/),range=g.match(/^(?:BECMG|TEMPO|PROB\d{2}(?: TEMPO)?)\s+(\d{2})(\d{2})\/(\d{2})(\d{2})\b/);
 if(i===0){let k=t.findIndex(z=>/^\d{4}\/\d{4}$/.test(z));prevailing={...conditions(t.slice(k+1),{fz:false,vis:null}),from:start,raw:g};continue}
 if(fm||range&&g.startsWith('BECMG')){let a=fm?time(fm[1],fm[2],fm[3]):time(range[1],range[2]),b=fm?a:time(range[3],range[4]);emit(prevailing,a);let next=conditions(t.slice(fm?1:2),fm?{fz:false,vis:null}:prevailing);if(!fm){emit({...prevailing,from:a,raw:g+' (previous conditions possible)',kind:'BECMG transition'},b);emit({...next,from:a,raw:g,kind:'BECMG transition'},b)}prevailing={...next,from:b,raw:g,kind:'Prevailing'};continue}
 if(range){let a=time(range[1],range[2]),b=time(range[3],range[4]);let k=t.findIndex(z=>/^\d{4}\/\d{4}$/.test(z));let body=t.slice(k+1);if(body.includes('FZFG'))emit({fz:true,vis:visibility(body),from:a,raw:g},b)}
 }emit(prevailing,end);return out;
}


const fs=require('fs');const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(input.map(x=>groups(x,Date.parse(x.start)-1))));
