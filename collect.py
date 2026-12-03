import json,csv,urllib.request,datetime,pathlib
from openpyxl import Workbook
from collection_status import monitored

def main():
    p=pathlib.Path('docs'); f=p/'archive.json'
    old=json.loads(f.read_text()) if f.exists() else []
    url='https://aviationweather.gov/api/data/metar?ids=ELLX&format=json&hours='+('120' if not old else '24')
    req=urllib.request.Request(url,headers={'User-Agent':'ELLX-METAR-archive/1.0'})
    with urllib.request.urlopen(req,timeout=60) as r:
        if r.status==204: raise RuntimeError('No reports returned')
        incoming=json.load(r)
    rows={(x['utc'],x['metar']):x for x in old}
    received = 0
    for x in incoming:
        if x.get('icaoId')!='ELLX' or not x.get('rawOb') or x.get('obsTime') is None: continue
        t=datetime.datetime.fromtimestamp(x['obsTime'],datetime.timezone.utc).isoformat() if isinstance(x['obsTime'],(int,float)) else datetime.datetime.fromisoformat(x['obsTime'].replace('Z','+00:00')).astimezone(datetime.timezone.utc).isoformat()
        row={'utc':t,'metar':x['rawOb'],'temperature_c':x.get('temp'),'wind_kt':x.get('wspd'),'visibility':x.get('visib'),'qnh_hpa':x.get('altim')}
        received += 1
        rows[t,row['metar']]=row
    if not received: raise RuntimeError('No valid reports')
    records=sorted(rows.values(),key=lambda x:(x['utc'],x['metar']))
    if records==old and (p/'archive.xlsx').exists(): return received
    f.write_text(json.dumps(records,indent=2)+'\n')
    fields=list(records[0]); w=Workbook(); s=w.active;s.title='ELLX METAR';s.append(fields)
    with (p/'archive.csv').open('w',newline='',encoding='utf-8-sig') as out:
        c=csv.DictWriter(out,fieldnames=fields);c.writeheader();c.writerows(records)
        for row in records:s.append([row[k] for k in fields])
    s.freeze_panes='A2';s.auto_filter.ref=s.dimensions;s.column_dimensions['A'].width=30;s.column_dimensions['B'].width=110
    w.save(p/'archive.xlsx')

    return received

if __name__ == '__main__':
    monitored('metar', main)
