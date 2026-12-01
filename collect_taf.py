import json, pathlib, urllib.request, datetime
p=pathlib.Path('docs/taf_archive.json')
old=json.loads(p.read_text()) if p.exists() else []
rows={(x['issue'],x['raw']):x for x in old}
def iso(v):
    if isinstance(v,(int,float)): return datetime.datetime.fromtimestamp(v,datetime.timezone.utc).isoformat()
    return datetime.datetime.fromisoformat(v.replace('Z','+00:00')).astimezone(datetime.timezone.utc).isoformat()
url='https://aviationweather.gov/api/data/taf?ids=ELLX&format=json'
# Query current and recent forecasts; historical coverage depends on provider.
for suffix in ['&hours=24','']:
    req=urllib.request.Request(url+suffix,headers={'User-Agent':'ELLX-weather-archive/8.0'})
    with urllib.request.urlopen(req,timeout=60) as r:
        incoming=json.load(r) if r.status!=204 else []
    for x in incoming:
        if x.get('icaoId')!='ELLX' or not x.get('rawTAF'): continue
        row={'issue':iso(x['issueTime']),'start':iso(x['validTimeFrom']),'end':iso(x['validTimeTo']),'raw':x['rawTAF']}
        rows[row['issue'],row['raw']]=row
if not rows: raise RuntimeError('No TAF reports available')
p.write_text(json.dumps(sorted(rows.values(),key=lambda x:(x['issue'],x['raw'])),indent=2)+'\n')
