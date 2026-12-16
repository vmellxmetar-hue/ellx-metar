"""Associate archived model snapshots with TAFs; no network requests."""
import argparse, bisect, datetime as dt, json, math, pathlib, re
UTC = dt.timezone.utc

def timestamp(s):
    d = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    if d.tzinfo is None: raise ValueError('Missing timezone')
    return d.timestamp()

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def write(p, data):
    text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n'
    if p.exists() and p.read_text(encoding='utf-8') == text: return
    tmp = p.with_suffix('.tmp'); tmp.write_text(text, encoding='utf-8'); tmp.replace(p)

def identity(x):
    return json.dumps([x['issue'], x['start'], x['end'], ' '.join(x['raw'].split()).rstrip('=')], ensure_ascii=False, separators=(',', ':'))

def associate(x, snapshots, times):
    issue, start, end = (timestamp(x[k]) for k in ('issue','start','end'))
    if end <= start or end-start > 72*3600: raise ValueError('Invalid TAF validity')
    raw = x['raw']
    if all(re.search(r'(?<!\S)T'+k+r'M?\d{2}/\d{4}Z(?=\s|=|$)', raw) for k in ('N','X')): return None
    first = math.ceil(start/3600)*3600
    expected = len(range(first, math.ceil(end), 3600))
    for retrieved, filename, s in snapshots[bisect.bisect_left(times,max(issue,start)):bisect.bisect_left(times,end)]:
        samples = {}
        for h in range(max(first,math.ceil(retrieved/3600)*3600),math.ceil(end),3600):
            key = dt.datetime.fromtimestamp(h,UTC).strftime('%Y-%m-%dT%H:%MZ')
            v = s['hourly'].get(key)
            if type(v) in (float,int) and math.isfinite(v): samples[key]=v
        if samples:
            return {'taf':{k:x[k] for k in ('issue','start','end','raw')},'source':'Open-Meteo','model':s.get('model'),'retrieved_utc':s['retrieved_utc'],'snapshot':filename,'min':min(samples.values()),'max':max(samples.values()),'samples':len(samples),'expected_samples':expected,'partial':retrieved>start or len(samples)!=expected,'first_sample_utc':min(samples),'last_sample_utc':max(samples)}
    return None

def main():
    p=argparse.ArgumentParser();p.add_argument('--outstations',required=True,type=pathlib.Path);p.add_argument('--docs',default=pathlib.Path('docs'),type=pathlib.Path);args=p.parse_args()
    root=args.docs/'test-v22'; coords=read(root/'temperature_airports.json'); out=root/'temperature_associations';out.mkdir(exist_ok=True)
    snapshots={icao:[] for icao in coords}
    for f in sorted((root/'temperature_history').glob('*.json')):
        for icao,s in read(f)['stations'].items():
            if icao in snapshots: snapshots[icao].append((timestamp(s['retrieved_utc']),f.name,s))
    if not any(snapshots.values()): raise RuntimeError('No archived temperature snapshots')
    total=added=0; errors=[]
    for icao, ss in snapshots.items():
        try:
            ss.sort(key=lambda s:(s[0],s[1])); times=[s[0] for s in ss]
            source=args.docs if icao=='ELLX' else args.outstations/'docs/outstations'/icao
            rows=read(source/'taf_archive.json'); dest=out/(icao+'.json'); old=read(dest) if dest.exists() else {}; n=0
            for x in rows:
                key=identity(x)
                if key in old: continue
                a=associate(x,ss,times)
                if a is not None: old[key]=a;n+=1
            write(dest,old);total+=len(old);added+=n
            print(f'{icao}: {n} new, {len(old)} retained associations',flush=True)
        except Exception as e:
            errors.append(icao);print(f'{icao} FAILED: {e}',flush=True)
    print(f'Associations: {added} new / {total} total; airport coverage {len(coords)-len(errors)}/{len(coords)}',flush=True)
    return int(bool(errors))
if __name__=='__main__': raise SystemExit(main())
