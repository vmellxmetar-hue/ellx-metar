"""Weekly archive-only reporting; reuse daily classification without changing daily files."""
import argparse, json, tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from generate_daily_report import ROOT, UTC, AIR, COL, setup, header, paint, load, report

def weekly(monday, archives, output):
    days=[monday+timedelta(days=i) for i in range(7)]
    iso=monday.isocalendar(); week=f'{iso.year}-W{iso.week:02d}'
    data={a[0]:{'met':[0]*7,'taf':[0]*7,'obs':set(),'fc':set(),'vis':[]} for a in AIR}
    coverage=0
    with tempfile.TemporaryDirectory() as tmp:
        for i,day in enumerate(days):
            info=report(day,archives,Path(tmp)); coverage+=info['coverage_hours']
            book=load_workbook(Path(tmp)/info['file'],data_only=True)
            mode=None
            for row in book['Network Matrix'].iter_rows():
                label=row[0].value
                if isinstance(label,str) and label.startswith('METAR —'): mode='met'
                elif isinstance(label,str) and label.startswith('TAF —'): mode='taf'
                elif mode and label in data:
                    data[label][mode][i]=max(({'—':0,'No':1,'FZFG':2,'≤100':3}.get(c.value,0) for c in row[2:26]),default=0)
            for r in book['METAR'].iter_rows(min_row=4,values_only=True):
                if r[0] not in data: continue
                a=data[r[0]];a['obs'].add((r[2],r[7]));
                if isinstance(r[4],(int,float)):a['vis'].append(r[4])
            for r in book['TAF'].iter_rows(min_row=4,values_only=True):
                if r[0] in data:data[r[0]]['fc'].add((r[2],r[8]))
            book.close()
    w=Workbook();d=w.active;d.title='Weekly Dashboard';m=w.create_sheet('Network Matrix');s=w.create_sheet('Airport Summary')
    setup(d,f'WEEKLY FZFG NETWORK REPORT | {week} | {days[0]} to {days[-1]}',5)
    setup(m,f'NETWORK MATRIX | {week}',9);setup(s,f'AIRPORT SUMMARY | {week}',9)
    def counts(i=None):
        def k(a,mode):return max(a[mode]) if i is None else a[mode][i]
        return [sum(k(a,mode)>=threshold for a in data.values()) for mode in ('met','taf') for threshold in (2,3)]
    d.append([]);d.append(['METAR with FZFG','METAR with FZFG ≤100 m','TAF with FZFG','TAF with FZFG ≤100 m']);header(d,4);d.append(counts())
    for j,k in enumerate([2,3,2,3],1):paint(d.cell(5,j),k);d.cell(5,j).font=Font(size=22,bold=True)
    d.append(['Distinct airports; severe counts are subsets.']);d.append(['Date UTC','METAR FZFG','METAR ≤100 m','TAF FZFG','TAF ≤100 m']);header(d,7)
    for i,day in enumerate(days):
        vals=counts(i);d.append([str(day)]+[v if any(a[mode][i] for a in data.values()) else None for v,mode in zip(vals,['met','met','taf','taf'])])
    expected=len(AIR)*168;status='Complete' if coverage==expected and all(all(a['taf']) for a in data.values()) else 'Partial'
    d.append([f'{status} | METAR hourly coverage {coverage}/{expected}; not a guarantee of complete data.']);d.merge_cells('A15:E15');d.append(['TAF includes superseded forecasts. Grey means no archived data; green means no recorded FZFG.']);d.merge_cells('A16:E16')
    chart=BarChart()
    chart.title='Daily FZFG — Affected Airports'
    chart.add_data(Reference(d,min_col=2,max_col=5,min_row=7,max_row=14),titles_from_data=True)
    chart.set_categories(Reference(d,min_col=1,min_row=8,max_row=14))
    chart.x_axis.title='Date (UTC)'
    chart.y_axis.title='Number of airports'
    for axis in (chart.x_axis,chart.y_axis):
        axis.delete=False
        axis.tickLblPos='nextTo'
    chart.x_axis.tickLblSkip=1
    chart.y_axis.scaling.min=0
    chart.y_axis.numFmt='0'
    peak=max((d.cell(r,c).value or 0 for r in range(8,15) for c in range(2,6)),default=0)
    step=1 if peak<=10 else 2 if peak<=20 else 5 if peak<=40 else 10
    chart.y_axis.majorUnit=step
    chart.y_axis.scaling.max=max(step*4,((peak//step)+1)*step)
    chart.legend.position='b'
    chart.legend.overlay=False
    chart.y_axis.majorGridlines.spPr=GraphicalProperties(ln=LineProperties(solidFill='D9E1E8',w=9525))
    chart.height=13
    chart.width=29
    d.add_chart(chart,'A18')
    for mode,label in [('met','METAR'),('taf','TAF')]:
        m.append([label]);m.append(['ICAO','Airport']+[x.strftime('%a %d %b') for x in days]);header(m,m.max_row)
        for icao,iata,name,country in AIR:
            vals=data[icao][mode];m.append([icao,name]+[['—','No','FZFG','≤100'][k] for k in vals]);
            for j,k in enumerate(vals,3):paint(m.cell(m.max_row,j),k)
    s.append(['ICAO','IATA','Airport','METAR reports','TAF reports','METAR days','TAF days','Min FZFG METAR vis m','Country']);header(s,3)
    for icao,iata,name,country in AIR:
        a=data[icao];s.append([icao,iata,name,len(a['obs']),len(a['fc']),sum(k>=2 for k in a['met']),sum(k>=2 for k in a['taf']),min(a['vis'],default=None),country]);r=s.max_row
        for j,mode in [(4,'met'),(5,'taf'),(6,'met'),(7,'taf')]:paint(s.cell(r,j),max(a[mode]))
        s.cell(r,1).hyperlink='https://vmellxmetar-hue.github.io/ellx-metar/metar.html?airport='+icao;s.cell(r,1).font=Font(color='145C85',underline='single')
    s.auto_filter.ref=f'A3:I{s.max_row}'
    for sheet,widths in [(d,[28,29,29,29,29]),(m,[10,30]+[15]*7),(s,[10,10,30,17,17,17,17,24,24])]:
        sheet.sheet_view.showGridLines=False
        for j,width in enumerate(widths,1):sheet.column_dimensions[get_column_letter(j)].width=width
    output.mkdir(parents=True,exist_ok=True);p=output/f'FZFG_Weekly_Report_{week}.xlsx';w.save(p)
    return dict(week=week,start=str(days[0]),end=str(days[-1]),file=p.name,status=status,coverage_hours=coverage,expected_hours=expected)

def main():
    p=argparse.ArgumentParser();p.add_argument('--outstations',type=Path,required=True);p.add_argument('--week');p.add_argument('--output',type=Path,default=ROOT/'docs/test-v21/weekly');a=p.parse_args()
    archives=[]
    for icao,*_ in AIR:
        base=ROOT/'docs' if icao=='ELLX' else a.outstations/'docs/outstations'/icao
        archives.append(tuple(load(base/f) for f in ['archive.json','taf_archive.json','taf_status_archive.json']))
    today=datetime.now(UTC).date();current=today-timedelta(days=today.weekday());index=a.output/'index.json';old={r['week']:r for r in json.loads(index.read_text())} if index.exists() else {}
    if a.week:
        year,week=a.week.split('-W');weeks=[date.fromisocalendar(int(year),int(week),1)]
    else:
        weeks=[current-timedelta(days=7)];first=date(2026,11,30)
        while first<current:
            iso=first.isocalendar();key=f'{iso.year}-W{iso.week:02d}'
            if key not in old or not (a.output/old[key]['file']).exists():weeks.append(first)
            first+=timedelta(days=7)
    for monday in sorted(set(weeks)):
        if monday>=current:raise ValueError('Only completed UTC weeks are supported')
        row=weekly(monday,archives,a.output);old[row['week']]=row
    index.write_text(json.dumps(sorted(old.values(),key=lambda r:r['week'],reverse=True),indent=2))
if __name__=='__main__':main()
