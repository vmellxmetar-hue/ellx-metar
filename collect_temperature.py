import datetime as dt
import json, pathlib, urllib.request, urllib.parse, urllib.error, math, time
from email.utils import parsedate_to_datetime
UTC = dt.timezone.utc
root = pathlib.Path('docs/test-v22')
root.mkdir(parents=True, exist_ok=True)
coords = json.loads((root/'temperature_airports.json').read_text())
now = dt.datetime.now(UTC)
stamp = now.isoformat()
result, failures = {}, {}
blocked_until = 0.0

def collect(icao):
    lat, lon = coords[icao]
    params = dict(latitude=lat, longitude=lon, hourly='temperature_2m', timezone='GMT', forecast_hours=72, models='best_match')
    url = 'https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    h = d['hourly']
    if d['utc_offset_seconds'] != 0 or d['hourly_units']['temperature_2m'] != '°C':
        raise ValueError('Unexpected timezone or temperature units')
    if len(h['time']) != len(h['temperature_2m']):
        raise ValueError('Hourly arrays differ in length')
    values = {t+'Z': v for t,v in zip(h['time'],h['temperature_2m']) if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)}
    if not values:
        raise ValueError('No valid temperatures')
    return {'retrieved_utc':dt.datetime.now(UTC).isoformat(),'source':'Open-Meteo','model':'best_match','requested_coordinates':[lat,lon],'grid_coordinates':[d['latitude'],d['longitude']],'hourly':values}

def retry_delay(exc):
    value = exc.headers.get('Retry-After') if exc.headers else None
    if value:
        try: return max(0, int(value))
        except ValueError:
            try: return max(0, (parsedate_to_datetime(value)-dt.datetime.now(UTC)).total_seconds())
            except (ValueError, TypeError, OverflowError): pass
    return 60

pending = list(coords)
for attempt, delay in enumerate((0,15,30),1):
    if not pending: break
    if delay: time.sleep(delay)
    retry = []
    for i, icao in enumerate(pending):
        wait = max(0, blocked_until-time.monotonic())
        if wait > 300:
            for station in pending[i:]:
                failures[station] = {'icao':station,'error':'Deferred: server rate-limit cooldown exceeds five minutes'}
            retry.extend(pending[i:])
            break
        if wait: time.sleep(wait)
        try:
            result[icao] = collect(icao)
            failures.pop(icao,None)
            print(f'{icao} OK (attempt {attempt})',flush=True)
        except Exception as e:
            error = {'icao':icao,'error':f'{type(e).__name__}: {e}'}
            if isinstance(e,urllib.error.HTTPError):
                error['http_status'] = e.code
                if e.code == 429 or (e.code == 503 and e.headers and e.headers.get('Retry-After')):
                    blocked_until = max(blocked_until,time.monotonic()+retry_delay(e))
                if e.code in (408,429) or 500 <= e.code < 600: retry.append(icao)
            else: retry.append(icao)
            failures[icao] = error
            print(f'{icao} FAILED (attempt {attempt}): {error["error"]}',flush=True)
    pending = retry
errors = list(failures.values())
def write(p,obj):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,separators=(',',':'))+'\n');tmp.replace(p)
archive=root/'temperature_history';archive.mkdir(exist_ok=True)
write(archive/(now.strftime('%Y%m%dT%H%M%SZ')+'.json'),{'attempted_utc':stamp,'stations':result,'errors':errors})
latest=root/'temperature_latest.json';old=json.loads(latest.read_text()).get('stations',{}) if latest.exists() else {}
old.update(result);write(latest,{'attempted_utc':stamp,'stations':old,'covered':len(result),'expected':len(coords),'errors':errors})
print(f'Coverage {len(result)}/{len(coords)}',flush=True)
raise SystemExit(0 if len(result)==len(coords) else 1)
