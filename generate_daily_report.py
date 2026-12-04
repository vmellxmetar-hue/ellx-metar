import argparse,json,re,subprocess
from pathlib import Path
from datetime import datetime,timedelta,timezone,date
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
ROOT=Path(__file__).resolve().parent
UTC=timezone.utc
AIR=json.loads((ROOT/'report_airports.json').read_text())
COL=['E3E6EA','D8EEDC','FFD9A6','F5B7B7']
NOTE='AWC METAR | Ogimet TAF | UTC | Personal non-commercial analysis only. Not for operational aviation use, flight planning or navigation. Data may be incomplete or inaccurate. Provider terms apply; redistribution permission unverified. Hosting is public.'
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def load(p):
 if not p.exists():return []
 x=json.loads(p.read_text());assert isinstance(x,list),p;return x
def vis(raw):
 t=raw.split(); t=t[next((i+1 for i,v in enumerate(t) if re.fullmatch(r'\d{6}Z',v)),0):]
 for i,v in enumerate(t):
  if v=='CAVOK':return 10000
  if re.fullmatch(r'\d{4}',v):return int(v)
  if re.fullmatch(r'[PM]?(?:\d+|\d+/\d+)SM',v):
   z=v[:-2].lstrip('PM'); n=float(z) if '/' not in z else int(z.split('/')[0])/int(z.split('/')[1])+(int(t[i-1]) if i and t[i-1].isdigit() else 0);return round(n*1609.344)
 return None
def sev(v):return 3 if v is not None and v<=100 else 2
def paint(c,k):c.fill=PatternFill('solid',fgColor=COL[k]);c.alignment=Alignment(horizontal='center')
def header(s,row):
 for c in s[row]:c.fill=PatternFill('solid',fgColor='183A59');c.font=Font(color='FFFFFF',bold=True);c.alignment=Alignment(wrap_text=True)
def setup(s,title,n):
 s.append([title]);s.merge_cells(start_row=1,start_column=1,end_row=1,end_column=n);header(s,1);s.append([NOTE]);s.merge_cells(start_row=2,start_column=1,end_row=2,end_column=n);s['A2'].alignment=Alignment(wrap_text=True);s.row_dimensions[2].height=45;s.freeze_panes='C4'
def report(day,archives,out):
 start=datetime.combine(day,datetime.min.time(),UTC);end=start+timedelta(days=1);w=Workbook();d=w.active;d.title='Daily Dashboard';m=w.create_sheet('Network Matrix');o=w.create_sheet('METAR');t=w.create_sheet('TAF');setup(d,'DAILY FZFG NETWORK REPORT | '+str(day),5);setup(m,'NETWORK MATRIX | '+str(day),26);setup(o,'METAR WITH FZFG | '+str(day),8);setup(t,'TAF WITH FZFG | '+str(day),9)
 o.append(['ICAO','Airport','UTC','Severity','Visibility m','Temp °C','Wind kt','Raw METAR']);t.append(['ICAO','Airport','Issue UTC','Window start UTC','Window end UTC','Group','Severity','Visibility m','Raw TAF']);header(o,3);header(t,3)
 stats=[]; matrices=[[],[]]; coverage=0
 for (icao,iata,name,country),(met,taf,status) in zip(AIR,archives):
  mh=[0]*24;th=[0]*24;mc=0;tc=set();ms=0;ts=0
  for x in {(x['utc'],x['metar']):x for x in met}.values():
   z=dt(x['utc']);raw=x['metar'];
   if not start<=z<end:continue
   # Preserve any FZFG mention; trend-only mentions do not inherit prevailing visibility.
   body=re.split(r'\s+(?:TEMPO|BECMG|NOSIG|RMK)\b',raw)[0]; f='FZFG' in raw.split();v=vis(body) if 'FZFG' in body.split() else None;k=sev(v) if f else 1;mh[z.hour]=max(mh[z.hour],k);ms=max(ms,k)
   if f:mc+=1;o.append([icao,name,z.isoformat(),'≤100 m' if k==3 else 'FZFG',v,x.get('temperature_c'),x.get('wind_kt'),raw]);paint(o.cell(o.max_row,4),k)
  candidates=[x for x in {(x['issue'],x['raw']):x for x in taf}.values() if dt(x['start'])<end and dt(x['end'])>start and dt(x['issue'])<end]
  groups=json.loads(subprocess.check_output(['node',str(ROOT/'report_groups.js')],input=json.dumps(candidates).encode())) if candidates else []
  for h in range(24):
   a=start+timedelta(hours=h);b=a+timedelta(hours=1)
   if any(dt(x['start'])<b and dt(x['end'])>a for x in candidates):th[h]=1
  for x,gg in zip(candidates,groups):
   for g in gg:
    a=max(start,datetime.fromtimestamp(g['from']/1000,UTC));b=min(end,datetime.fromtimestamp(g['to']/1000,UTC));
    if a>=b:continue
    k=g['sev']+1;tc.add((x['issue'],x['raw']));ts=max(ts,k);t.append([icao,name,x['issue'],a.isoformat(),b.isoformat(),g['raw'],'≤100 m' if k==3 else 'FZFG',g['vis'],x['raw']]);paint(t.cell(t.max_row,7),k)
    for h in range(24):
     z=start+timedelta(hours=h)
     if a<z+timedelta(hours=1) and b>z:th[h]=max(th[h],k)
  coverage+=sum(v>0 for v in mh);stats.append((icao,iata,name,mc,len(tc),ms,max(th)));matrices[0].append((icao,name,mh));matrices[1].append((icao,name,th))
 d.append([None]);d.append(['METAR with FZFG','METAR with FZFG ≤100 m','TAF with FZFG','TAF with FZFG ≤100 m']);header(d,4);d.append([sum(x[3]>0 for x in stats),sum(x[5]==3 for x in stats),sum(x[4]>0 for x in stats),sum(x[6]==3 for x in stats)]);
 for i,k in enumerate([2,3,2,3],1):paint(d.cell(5,i),k);d.cell(5,i).font=Font(size=22,bold=True)
 d.append([None]);d.append(['AIRPORTS AFFECTED BY FZFG']);d.append(['ICAO','IATA','Airport','METAR with FZFG','TAF with FZFG']);header(d,8)
 for icao,iata,name,mc,tc,ms,ts in stats:
  if not(mc or tc):continue
  d.append([icao,iata,name,mc,tc]);r=d.max_row;c=d.cell(r,1);c.hyperlink='https://vmellxmetar-hue.github.io/ellx-metar/metar.html?airport='+icao;c.font=Font(color='145C85',underline='single');paint(d.cell(r,4),ms);paint(d.cell(r,5),ts)
 d.auto_filter.ref=f'A8:E{d.max_row}';d.append(['Counters count airports; table counts distinct reports. TAF includes superseded forecasts.']);d.append([f'METAR hourly coverage: {coverage}/{79*24}. Grey = unavailable; green = available without recorded FZFG.']);d.append(['TAF matrix represents archived forecast mentions, not latest forecast availability.']);
 for r in range(d.max_row-2,d.max_row+1):d.merge_cells(start_row=r,start_column=1,end_row=r,end_column=5);d.cell(r,1).alignment=Alignment(wrap_text=True);d.row_dimensions[r].height=30
 for label,rows in zip(['METAR — worst report per hour','TAF — all archived forecast windows'],matrices):
  m.append([label]);m.append(['ICAO','Airport']+[f'{h:02}' for h in range(24)]);header(m,m.max_row)
  for icao,name,hh in rows:
   m.append([icao,name]+[['—','No','FZFG','≤100'][k] for k in hh]);
   for j,k in enumerate(hh,3):paint(m.cell(m.max_row,j),k)
 for s,widths in [(d,[27,29,30,27,25]),(m,[10,28]+[8]*24),(o,[10,26,29,15,14,12,12,110]),(t,[10,26,29,29,29,55,15,14,110])]:
  for j,width in enumerate(widths,1):s.column_dimensions[get_column_letter(j)].width=width
  s.sheet_view.showGridLines=False
 for s in [o,t]:s.auto_filter.ref=f'A3:{get_column_letter(s.max_column)}{s.max_row}'
 out.mkdir(parents=True,exist_ok=True);p=out/f'FZFG_Network_Report_{day}.xlsx';w.save(p);return {'date':str(day),'file':p.name,'coverage_hours':coverage,'expected_hours':79*24,'status':'Complete' if coverage==79*24 and day<datetime.now(UTC).date() else 'Partial'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--outstations',required=True,type=Path);p.add_argument('--date');p.add_argument('--output',type=Path,default=ROOT/'docs/test-v21/reports');a=p.parse_args();archives=[]
 for icao,*_ in AIR:
  base=ROOT/'docs' if icao=='ELLX' else a.outstations/'docs/outstations'/icao
  archives.append(tuple(load(base/f) for f in ['archive.json','taf_archive.json','taf_status_archive.json']))
 today=datetime.now(UTC).date();index=a.output/'index.json';old={x['date']:x for x in json.loads(index.read_text())} if index.exists() else {};days=[date.fromisoformat(a.date)] if a.date else [today-timedelta(days=1)];
 if not a.date:
  first=date(2026,12,3);days=sorted(set(days+[first+timedelta(days=i) for i in range(max(0,(today-first).days)) if str(first+timedelta(days=i)) not in old]))
 for day in days:
  if day>today:raise ValueError('Future date')
  old[str(day)]=report(day,archives,a.output)
 index.write_text(json.dumps(sorted(old.values(),key=lambda x:x['date'],reverse=True),indent=2))
if __name__=='__main__':main()
