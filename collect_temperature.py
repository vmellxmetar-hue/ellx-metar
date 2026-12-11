import datetime as dt, json, pathlib, urllib.request, urllib.parse, math
UTC=dt.timezone.utc
root=pathlib.Path('docs/test-v22'); root.mkdir(parents=True,exist_ok=True)
coords=json.loads((root/'temperature_airports.json').read_text())
now=dt.datetime.now(UTC); stamp=now.isoformat(); result={}; errors=[]
for icao,(lat,lon) in coords.items():
    try:
        params=dict(latitude=lat,longitude=lon,hourly='temperature_2m',timezone='GMT',forecast_hours=72,models='best_match')
        url='https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(params)
        with urllib.request.urlopen(url,timeout=20) as r: d=json.load(r)
        h=d['hourly']; assert d['utc_offset_seconds']==0 and d['hourly_units']['temperature_2m']=='°C'
        assert len(h['time'])==len(h['temperature_2m'])
        values={t+'Z':v for t,v in zip(h['time'],h['temperature_2m']) if isinstance(v,(int,float)) and math.isfinite(v)}
        if not values: raise ValueError('No valid temperatures')
        result[icao]={'retrieved_utc':dt.datetime.now(UTC).isoformat(),'source':'Open-Meteo','model':'best_match','requested_coordinates':[lat,lon],'grid_coordinates':[d['latitude'],d['longitude']],'hourly':values}
    except Exception as e: errors.append({'icao':icao,'error':str(e)})
    print(icao, 'OK' if icao in result else 'FAILED',flush=True)
def write(p,obj):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,separators=(',',':'))+'\n');tmp.replace(p)
archive=root/'temperature_history';archive.mkdir(exist_ok=True)
write(archive/(now.strftime('%Y%m%dT%H%M%SZ')+'.json'),{'attempted_utc':stamp,'stations':result,'errors':errors})
latest=root/'temperature_latest.json'; old=json.loads(latest.read_text()).get('stations',{}) if latest.exists() else {}
old.update(result);write(latest,{'attempted_utc':stamp,'stations':old,'covered':len(result),'expected':len(coords),'errors':errors})
print(f'Coverage {len(result)}/{len(coords)}');raise SystemExit(0 if len(result)==len(coords) else 1)
