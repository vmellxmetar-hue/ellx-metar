"""One-time historical model backfill; existing associations are immutable."""
import argparse, datetime as dt, json, math, pathlib, time, urllib.request, urllib.parse, urllib.error
from collections import defaultdict
from generate_temperature_associations import identity, timestamp, read, write
import re
UTC=dt.timezone.utc
MODEL='ecmwf_ifs'
START=dt.datetime(2026,11,26,tzinfo=UTC).timestamp()
ENDPOINT='https://single-runs-api.open-meteo.com/v1/forecast'

def main():
    p=argparse.ArgumentParser(); p.add_argument('--outstations',required=True,type=pathlib.Path); p.add_argument('--budget',type=int,default=3000); args=p.parse_args()
    root=pathlib.Path('docs/test-v22'); coords=read(root/'temperature_airports.json'); out=root/'temperature_associations'; out.mkdir(exist_ok=True)
    cache=root/'temperature_backfill_runs'; cache.mkdir(exist_ok=True)
    jobs=defaultdict(list); stores={}; errors=0; added=0; calls=0
    for icao in coords:
        dest=out/(icao+'.json'); stores[icao]=read(dest) if dest.exists() else {}
        source=pathlib.Path('docs') if icao=='ELLX' else args.outstations/'docs/outstations'/icao
        for x in read(source/'taf_archive.json'):
            issue,start,end=(timestamp(x[k]) for k in ('issue','start','end'))
            if issue<START or issue>time.time() or not 0<end-start<=72*3600 or identity(x) in stores[icao]: continue
            if all(re.search(r'(?<!\S)T'+k+r'M?\d{2}/\d{4}Z(?=\s|=|$)',x['raw']) for k in ('N','X')): continue
            run=int((issue-12*3600)//21600)*21600
            jobs[(run,icao)].append(x)
    print(f'{len(jobs)} airport/run pairs pending',flush=True)
    for (run,icao), rows in sorted(jobs.items()):
        runstr=dt.datetime.fromtimestamp(run,UTC).strftime('%Y-%m-%dT%H:%M'); f=cache/(icao+'_'+runstr.replace(':','')+'.json')
        try:
            if f.exists(): s=read(f)
            else:
                if calls>=args.budget: print('Request budget reached; rerun on another UTC day.',flush=True); break
                lat,lon=coords[icao]; q=urllib.parse.urlencode(dict(latitude=lat,longitude=lon,hourly='temperature_2m',timezone='GMT',models=MODEL,run=runstr,forecast_days=5))
                calls+=1; time.sleep(1.0)
                with urllib.request.urlopen(ENDPOINT+'?'+q,timeout=45) as r: d=json.load(r)
                if d.get('utc_offset_seconds')!=0 or d['hourly_units']['temperature_2m']!='°C': raise ValueError('Unexpected units/timezone')
                ts=d['hourly']['time']; vs=d['hourly']['temperature_2m']; assert len(ts)==len(vs)
                hourly={t+'Z':v for t,v in zip(ts,vs) if type(v) in (int,float) and math.isfinite(v)}
                if not hourly: raise ValueError('No valid samples')
                s=dict(model=MODEL,model_run_utc=runstr+'Z',retrieved_utc=dt.datetime.now(UTC).isoformat(),hourly=hourly,requested_coordinates=[lat,lon],grid_coordinates=[d.get('latitude'),d.get('longitude')]); write(f,s)
            for x in rows:
                start,end=(timestamp(x[k]) for k in ('start','end')); keys=[dt.datetime.fromtimestamp(h,UTC).strftime('%Y-%m-%dT%H:%MZ') for h in range(math.ceil(start/3600)*3600,math.ceil(end),3600)]; vals={k:s['hourly'][k] for k in keys if k in s['hourly']}
                if not vals: errors+=1; continue
                stores[icao][identity(x)]=dict(taf={k:x[k] for k in ('issue','start','end','raw')},source='Open-Meteo',model=MODEL,model_run_utc=s['model_run_utc'],retrieved_utc=s['retrieved_utc'],snapshot=f.name,backfill=True,availability_assumption_hours=12,min=min(vals.values()),max=max(vals.values()),samples=len(vals),expected_samples=len(keys),partial=len(vals)!=len(keys),first_sample_utc=min(vals),last_sample_utc=max(vals)); added+=1
            write(out/(icao+'.json'),stores[icao]); print(icao,runstr,'saved',flush=True)
        except urllib.error.HTTPError as e:
            errors+=1; print(icao,runstr,e,flush=True)
            if e.code in (400,401,403,429,503): break
        except Exception as e: errors+=1; print(icao,runstr,e,flush=True)
    print(f'Added {added}; requests {calls}; errors {errors}; remaining {sum(len(v) for v in jobs.values())-added}',flush=True)
    return int(errors>0 or added<sum(len(v) for v in jobs.values()))
if __name__=='__main__': raise SystemExit(main())
