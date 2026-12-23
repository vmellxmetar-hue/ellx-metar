function oat(x){let m=String(x?.metar||'').split(/\b(?:RMK|TEMPO|BECMG|NOSIG)\b/)[0].match(/(?:^|\s)(M?\d{2})\/(?:M?\d{2}|\/\/|\/)?(?=\s|=|$)/);return m?Number(m[1].replace('M','-')):null}

function tafTemp(x){let raw=String(x?.raw||'');let get=k=>[...raw.matchAll(new RegExp('(?:^|\\s)T'+k+'(M?\\d{2})/(\\d{2})(\\d{2})Z(?=\\s|=|$)','g'))].map(m=>({v:Number(m[1].replace('M','-')),time:m[2]+' '+m[3]+':00Z'}));let lo=get('N'),hi=get('X');return {min:lo.length?Math.min(...lo.map(z=>z.v)):null,max:hi.length?Math.max(...hi.map(z=>z.v)):null,detail:[...lo.map(z=>'TN '+fmtTemp(z.v)+' at day '+z.time),...hi.map(z=>'TX '+fmtTemp(z.v)+' at day '+z.time)].join('; ')}}

function fmtTemp(v){return v===null?'—':(v>0?'+':'')+v+'°C'}

function tempLabel(t){return t.min===null&&t.max===null?'Not published · fallback pending':(t.min!==null?'TN '+fmtTemp(t.min):'TN unavailable')+' / '+(t.max!==null?'TX '+fmtTemp(t.max):'TX unavailable')+' · TAF'}

function tempMark(el,v){el.classList.add(v===null?'temp-missing':v<=3?'temp-cold':'temp-normal');return el}

function tempSpan(text,v){let el=document.createElement('span');el.textContent=text;return tempMark(el,v)}

let modelData=null;

async function loadModel(){try{let r=await fetch('../test-v22/temperature_latest.json',{cache:'no-cache'});if(!r.ok)throw Error(r.status);modelData=await r.json()}catch(e){console.warn('Temperature snapshot unavailable',e)}}

function combinedTemp(x,icao){let t=tafTemp(x);if(!x||t.min!==null&&t.max!==null)return t;let s=modelData?.stations?.[icao];if(!s||Date.now()-Date.parse(s.retrieved_utc)>4*3600000)return t;let start=Date.parse(x.start),end=Date.parse(x.end),retrieved=Date.parse(s.retrieved_utc);let from=Math.max(start,Math.ceil(retrieved/3600000)*3600000);let vals=[];let expected=0;for(let h=from;h<end;h+=3600000){expected++;let v=s.hourly[new Date(h).toISOString().slice(0,16)+'Z'];if(typeof v==='number')vals.push(v)}if(!vals.length)return t;return {min:Math.min(...vals),max:Math.max(...vals),model:true,partial:from>start||vals.length!==expected,detail:'Open-Meteo best_match · retrieved '+s.retrieved_utc+' · '+vals.length+'/'+expected+' future hourly samples · '+(t.detail?'Published TAF: '+t.detail:'TX/TN not published')};}

const nativeLabel=tempLabel;

tempLabel=function(t){return t.model?fmtTemp(t.min)+' / '+fmtTemp(t.max)+' · Open-Meteo'+(t.partial?' (partial validity)':'')+' · '+t.detail.split(' · ')[1]:nativeLabel(t)};

// Historical display only; never substitute the live model snapshot.

let historicalTemperatures = {};

function temperatureIdentity(x){return JSON.stringify([x.issue,x.start,x.end,String(x.raw).trim().replace(/\s+/g,' ').replace(/=+$/,'')])}

async function loadHistoricalTemperatures(icao){
  try {
    const r=await fetch('../test-v22/temperature_associations/'+encodeURIComponent(icao)+'.json',{cache:'no-cache'});
    if(!r.ok)throw Error(r.status);
    const a=await r.json();
    if(!a||typeof a!=='object'||Array.isArray(a))throw Error('Invalid associations');
    historicalTemperatures=a;
    return true;
  }catch(e){
    console.warn('Historical temperatures unavailable',e);
    return false;
  }
}

function historicalTemperature(x){
  const native=tafTemp(x), a=historicalTemperatures[temperatureIdentity(x)];
  const model=native.min!==null&&native.max!==null?null:a&&Number.isFinite(a.min)&&Number.isFinite(a.max)&&a.min<=a.max?a:null;
  return {native,model};
}

function historicalTemperatureLine(x){
  const {native:t,model:m}=historicalTemperature(x),d=document.createElement('div');
  d.className='historical-temp';

  if(t.min!==null||t.max!==null){
    const label=[t.min!==null?'TN '+fmtTemp(t.min):'',t.max!==null?'TX '+fmtTemp(t.max):''].filter(Boolean).join(' / ');
    const s=tempSpan(label+' · TAF',t.min??t.max);
    s.title=t.detail;
    d.append(s);
  }

  if(m){
    if(d.childNodes.length)d.append(document.createTextNode(' · '));
    const num=v=>(v>0?'+':'')+v;
    const s=tempSpan(num(m.min)+' / '+num(m.max)+'°C'+(m.partial?'*':''),m.min);
    s.title='Open-Meteo '+m.model+'; retrieved '+m.retrieved_utc+'; '+m.samples+'/'+m.expected_samples+' hourly samples; '+m.first_sample_utc+' to '+m.last_sample_utc;
    d.append(s,document.createTextNode(' OM · '+m.samples+'/'+m.expected_samples+' h · retrieved '+m.retrieved_utc.slice(0,16).replace('T',' ')+' UTC'));
  }

  if(!d.childNodes.length)d.append(tempSpan('Temperature unavailable',null));
  return d;
}

// V22.4.5: retrospective daily fallback, separate from forecasts.

let historicalDailyData = {};

const loadForecastAssociations = loadHistoricalTemperatures;

loadHistoricalTemperatures = async function(icao) {
  historicalTemperatures = {};
  historicalDailyData = {};

  const forecastLoaded = await loadForecastAssociations(icao);

  try {
    const r = await fetch(
      '../test-v22/temperature_historical/'+encodeURIComponent(icao)+'.json',
      {cache:'no-cache'}
    );

    if (!r.ok) throw Error(r.status);

    const data = await r.json();

    if (
      data.type !== 'historical_daily_estimate' ||
      data.timezone !== 'UTC' ||
      data.unit !== '°C' ||
      !data.daily ||
      typeof data.daily !== 'object' ||
      Array.isArray(data.daily)
    ) throw Error('Invalid historical daily data');

    historicalDailyData = data.daily;

  } catch(e) {
    console.warn('Historical daily data unavailable',e);
  }

  return forecastLoaded ||
    Object.keys(historicalDailyData).length > 0;
};

function historicalDailyRange(x) {
  if (!x) return null;

  const start=Date.parse(x.start);
  const end=Date.parse(x.end);
  const dayMs=86400000;

  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    end<=start ||
    end>Date.now() ||
    end-start>72*3600000
  ) return null;

  const dates=[],lows=[],highs=[];

  for(let h=Math.floor(start/dayMs)*dayMs;h<end;h+=dayMs){

    const date=new Date(h).toISOString().slice(0,10);
    const v=historicalDailyData[date];

    if(
      !v ||
      !Number.isFinite(v.min) ||
      !Number.isFinite(v.max) ||
      v.min>v.max
    ) return null;

    dates.push(date);
    lows.push(v.min);
    highs.push(v.max);
  }

  if(!lows.length)return null;

  return {
    min:Math.min(...lows),
    max:Math.max(...highs),
    source:'OM Historical',
    type:'historical_daily_estimate',
    dates,
    detail:'Open-Meteo ECMWF IFS historical daily estimates; '+dates.join(', ')+' UTC. Full-day temperatures, not original TAF forecasts.'
  };
}

const originalHistoricalTemperature=historicalTemperature;

historicalTemperature=function(x){
  const result=originalHistoricalTemperature(x);

  result.daily=(
    result.native.min!==null &&
    result.native.max!==null
  ) || result.model
    ? null
    : historicalDailyRange(x);

  return result;
};

const originalHistoricalTemperatureLine=historicalTemperatureLine;

historicalTemperatureLine=function(x){

  const {native:t,daily:h}=historicalTemperature(x);

  if(!h)return originalHistoricalTemperatureLine(x);

  const d=document.createElement('div');
  d.className='historical-temp';

  if(t.min!==null||t.max!==null){

    const label=[
      t.min!==null?'TN '+fmtTemp(t.min):'',
      t.max!==null?'TX '+fmtTemp(t.max):''
    ].filter(Boolean).join(' / ');

    const s=tempSpan(label+' · TAF',t.min??t.max);

    s.title=t.detail;

    d.append(s,document.createTextNode(' · '));
  }

  const num=v=>(v>0?'+':'')+v;

  const range=tempSpan(
    num(h.min)+' / '+num(h.max)+'°C',
    h.min
  );

  range.title=h.detail;

  d.append(
    range,
    document.createTextNode(' · OM Historical')
  );

  return d;
};
