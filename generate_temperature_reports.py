"""V22.6 production: enrich existing archive-only FZFG reports; no network calls."""
import argparse
import json
import math
import re
import tempfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment, PatternFill
from openpyxl.utils import get_column_letter

UTC = timezone.utc
ROOT = Path(__file__).resolve().parent
TEST = ROOT / 'docs/test-v22'
BLUE = PatternFill('solid', fgColor='BDD7EE')
NOTE = ('Temperature is supplementary. METAR OAT is decoded from raw METAR. '
        'TAF TN/TX is published in TAF; OM Forecast is an archived model snapshot; '
        'OM Historical is a retrospective full-UTC-day estimate, not the original forecast. '
        'Temperatures are not specific to the FZFG window; blue = +3°C or below.')

def dt(value):
    z = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if z.tzinfo is None:
        raise ValueError('Missing timezone')
    return z.astimezone(UTC)

def number(v):
    return type(v) in (int, float) and math.isfinite(v)

def oat(raw):
    body = re.split(r'\b(?:RMK|TEMPO|BECMG|NOSIG)\b', str(raw), maxsplit=1)[0]
    m = re.search(r'(?:^|\s)(M?\d{2})/(?:M?\d{2}|//|/)?(?=\s|=|$)', body)
    return int(m[1].replace('M', '-')) if m else None

def native(raw):
    def values(k):
        return [int(v.replace('M', '-')) for v in re.findall(
            r'(?<!\S)T'+k+r'(M?\d{2})/\d{4}Z(?=\s|=|$)', raw)]
    lo, hi = values('N'), values('X')
    return min(lo, default=None), max(hi, default=None)

def identity(x):
    return json.dumps([x[k] for k in ('issue','start','end')] +
        [' '.join(x['raw'].split()).rstrip('=')], ensure_ascii=False, separators=(',',':'))

def read_object(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict): raise ValueError('Expected object')
        return data
    except (OSError, ValueError) as exc:
        print(f'WARNING: supplementary temperature unavailable: {path}: {exc}', flush=True)
        return {}

def valid_range(m):
    return isinstance(m,dict) and number(m.get('min')) and number(m.get('max')) and m['min'] <= m['max']

def model_range(x, associations):
    a = associations.get(identity(x))
    if not valid_range(a) or a.get('source') != 'Open-Meteo':
        return None
    if not all(a.get(k) for k in ('retrieved_utc','snapshot','model')):
        return None
    if a.get('backfill'):
        label = 'OM Forecast (historical run)'
        detail = f"{label}; {a['model']}; run {a.get('model_run_utc','unknown')}; availability assumed {a.get('availability_assumption_hours','unknown')}h"
    else:
        label = 'OM Forecast'
        detail = f"{label}; {a['model']}"
    if a.get('partial'): detail += '; partial validity'
    detail += f"; {a.get('samples','?')}/{a.get('expected_samples','?')} h; retrieved {a['retrieved_utc']}; snapshot {a['snapshot']}"
    return a['min'], a['max'], label + (' (partial)' if a.get('partial') else ''), detail

def daily_range(x, data, now):
    if (data.get('type') != 'historical_daily_estimate' or data.get('timezone') != 'UTC'
            or data.get('unit') != '°C' or not isinstance(data.get('daily'),dict)):
        return None
    start, end = dt(x['start']), dt(x['end'])
    if end > now or not timedelta(0) < end-start <= timedelta(hours=72):
        return None
    day = start.date(); last = (end-timedelta(microseconds=1)).date(); dates=[]; lows=[]; highs=[]
    while day <= last:
        key = day.isoformat(); v = data['daily'].get(key)
        if not valid_range(v): return None
        dates.append(key); lows.append(v['min']); highs.append(v['max']); day += timedelta(days=1)
    label = 'OM Historical'
    detail = f"{label}; {data.get('model','unknown model')}; full UTC days {', '.join(dates)}; retrieved {data.get('retrieved_utc','unknown')}; retrospective estimate"
    return min(lows), max(highs), label, detail

def temperature(x, associations, historical, now):
    lo, hi = native(x['raw'])
    if lo is not None and hi is not None:
        return lo, hi, 'TAF', 'TAF published TN/TX'
    fallback = model_range(x, associations) or daily_range(x, historical, now)
    if lo is not None or hi is not None:
        detail = 'TAF published ' + ('TN only' if lo is not None else 'TX only')
        if fallback:
            detail += f'; separate estimate {fallback[0]:g} / {fallback[1]:g}°C: {fallback[3]}'
        return lo, hi, 'TAF (partial)', detail
    return fallback or (None, None, 'Unavailable', 'Unavailable')

class Enricher:
    def __init__(self, base, archives, root=TEST):
        self.base = base; self.now = datetime.now(UTC); self.rows = {}; self.sources = {}; self.root = root
        for airport, (_, taf, _) in zip(base.AIR, archives):
            icao = airport[0]
            self.rows[icao] = {(x['issue'], x['raw']): x for x in taf}
        self.stats = defaultdict(lambda: {'oat': [], 'taf': []})

    def source(self, icao):
        if icao not in self.sources:
            self.sources[icao] = (read_object(self.root/'temperature_associations'/f'{icao}.json'),
                                  read_object(self.root/'temperature_historical'/f'{icao}.json'))
        return self.sources[icao]

    def expand(self, s, end, extra=True):
        for row in (1,2):
            for r in list(s.merged_cells.ranges):
                if r.min_row == row and r.max_row == row and r.min_col == 1:
                    s.unmerge_cells(str(r))
            s.merge_cells(start_row=row,start_column=1,end_row=row,end_column=end)
        if extra:
            s['A2'] = str(s['A2'].value or '') + ' | ' + NOTE
            s.row_dimensions[2].height = 70
        self.base.header(s,3)
        s.row_dimensions[3].height = 30
        s.auto_filter.ref = f'A3:{get_column_letter(end)}{s.max_row}'

    @staticmethod
    def temp_cell(cell, v):
        cell.value = v
        cell.number_format = '0.##'
        cell.alignment = Alignment(horizontal='center')
        if number(v) and v <= 3: cell.fill = BLUE

    def enrich_daily(self, w):
        o, t = w['METAR'], w['TAF']
        o.cell(3,6,'OAT °C'); self.expand(o,8); o.column_dimensions['F'].width=13
        for r in range(4,o.max_row+1):
            icao=o.cell(r,1).value; v=oat(o.cell(r,8).value)
            self.temp_cell(o.cell(r,6),v)
            if number(v): self.stats[icao]['oat'].append(v)
        for j,label in enumerate(('Min °C','Max °C','Temperature source / trace'),10): t.cell(3,j,label)
        self.expand(t,12)
        for c,width in [('J',13),('K',13),('L',75)]: t.column_dimensions[c].width=width
        for r in range(4,t.max_row+1):
            icao=t.cell(r,1).value; x=self.rows.get(icao,{}).get((t.cell(r,3).value,t.cell(r,9).value))
            if x is None: raise ValueError(f'TAF archive row not found: {icao} row {r}')
            lo,hi,label,detail=temperature(x,*self.source(icao),self.now)
            self.temp_cell(t.cell(r,10),lo); self.temp_cell(t.cell(r,11),hi)
            t.cell(r,12,detail).alignment=Alignment(wrap_text=True,vertical='center')
            t.row_dimensions[r].height=30 if len(detail)<100 else 60 if len(detail)<230 else 90
            if number(lo): self.stats[icao]['taf'].append((lo,label))
        self.remove_links(w)

    @staticmethod
    def remove_links(w):
        for s in w:
            for row in s:
                for c in row:
                    if c.hyperlink: c.hyperlink=None

    def enrich_weekly(self,w):
        s=w['Airport Summary']
        for j,label in enumerate(('Min FZFG METAR OAT °C','Min TAF assoc. °C','TAF temperature source'),10): s.cell(3,j,label)
        self.expand(s,12)
        for c,width in [('J',23),('K',23),('L',42)]: s.column_dimensions[c].width=width
        for r in range(4,s.max_row+1):
            icao=s.cell(r,1).value; a=self.stats[icao]
            lo=min((v for v,_ in a['taf']),default=None)
            labels=sorted({label for v,label in a['taf'] if v==lo})
            self.temp_cell(s.cell(r,10),min(a['oat'],default=None)); self.temp_cell(s.cell(r,11),lo)
            s.cell(r,12,' / '.join(labels) if labels else ('Unavailable' if s.cell(r,5).value else None)).alignment=Alignment(wrap_text=True)
        self.remove_links(w)

    def daily(self, day, archives, out):
        # Original generator builds workbook; save the enriched result to the selected report directory.
        with tempfile.TemporaryDirectory() as tmp:
            info=self.base.report(day,archives,Path(tmp)); path=Path(tmp)/info['file']
            w=load_workbook(path)
            try:
                self.enrich_daily(w); out.mkdir(parents=True,exist_ok=True); w.save(out/path.name)
            finally: w.close()
        return info

    def weekly(self,monday,archives,out):
        import generate_weekly_report as weekly
        self.stats.clear()
        original_report, original_workbook = weekly.report, weekly.Workbook
        enrich=self.enrich_weekly
        class TestWorkbook(original_workbook):
            def save(self,filename):
                enrich(self)
                return super().save(filename)
        # Keep the original chart and counts; enrich in memory before first save.
        weekly.report=self.daily; weekly.Workbook=TestWorkbook
        try: return weekly.weekly(monday,archives,out)
        finally: weekly.report=original_report; weekly.Workbook=original_workbook

def main():
    import generate_daily_report as base
    p=argparse.ArgumentParser(); p.add_argument('--outstations',type=Path,required=True)
    p.add_argument('--kind',choices=('daily','weekly'),required=True)
    p.add_argument('--date'); p.add_argument('--week')
    a=p.parse_args(); archives=[]
    if (a.kind=='daily' and a.week) or (a.kind=='weekly' and a.date):
        p.error('Use --date for daily, --week for weekly')
    for icao,*_ in base.AIR:
        path=ROOT/'docs' if icao=='ELLX' else a.outstations/'docs/outstations'/icao
        archives.append(tuple(base.load(path/f) for f in ('archive.json','taf_archive.json','taf_status_archive.json')))
    e=Enricher(base,archives); today=datetime.now(UTC).date()
    key='date' if a.kind=='daily' else 'week'
    # Retain the established production report paths and index history.
    out=ROOT/'docs/test-v21'/('reports' if a.kind=='daily' else 'weekly')
    out.mkdir(parents=True,exist_ok=True)
    index=out/'index.json'; old=json.loads(index.read_text()) if index.exists() else []
    rows={r[key]:r for r in old}
    if a.kind=='daily':
        if a.date:
            periods=[date.fromisoformat(a.date)]
        else:
            periods=[today-timedelta(days=1)]
            cursor=date(2026,12,3)
            while cursor<today:
                existing=rows.get(str(cursor))
                if not existing or not (out/existing['file']).is_file(): periods.append(cursor)
                cursor+=timedelta(days=1)
        if any(day>today for day in periods): p.error('Future date')
        generate=e.daily
    else:
        current=today-timedelta(days=today.weekday())
        if a.week:
            if not re.fullmatch(r'\d{4}-W\d{2}',a.week): p.error('Use YYYY-Www')
            year,week=map(int,a.week.split('-W')); periods=[date.fromisocalendar(year,week,1)]
        else:
            periods=[current-timedelta(days=7)]; cursor=date(2026,11,30)
            while cursor<current:
                iso=cursor.isocalendar(); k=f'{iso.year}-W{iso.week:02d}'; existing=rows.get(k)
                if not existing or not (out/existing['file']).is_file(): periods.append(cursor)
                cursor+=timedelta(days=7)
        if any(day>=current for day in periods): p.error('Only completed UTC weeks are supported')
        generate=e.weekly
    for period in sorted(set(periods)):
        info=generate(period,archives,out); rows[info[key]]=info
        print(json.dumps(info,indent=2))
    tmp=index.with_suffix('.tmp'); tmp.write_text(json.dumps(sorted(rows.values(),key=lambda r:r[key],reverse=True),indent=2)+'\n'); tmp.replace(index)
    print('V22.6 report generation complete.')

if __name__=='__main__': main()
