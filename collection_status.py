import json
from datetime import datetime, timezone
from pathlib import Path

PATH = Path('docs/collection_status.json')

def now():
    return datetime.now(timezone.utc).isoformat()

def monitored(source, collect, nil_reports=None):
    state = json.loads(PATH.read_text()) if PATH.exists() else {'schema_version': 1}
    previous = state.get(source, {})
    entry = dict(status='failed', attempted_utc=now(), completed_utc=None,
                 last_success_utc=previous.get('last_success_utc'), expected_airports=1,
                 covered_airports=0, missing_airports=['ELLX'], reports_received=0,
                 reports_by_airport={'ELLX': 0}, error=None,
                 provider='AWC' if source == 'metar' else 'Ogimet')
    try:
        count = collect()
        if not count:
            raise RuntimeError('No valid reports returned')
        entry.update(status='success', covered_airports=1, missing_airports=[],
                     reports_received=count, reports_by_airport={'ELLX': count})
    except Exception as exc:
        entry['error'] = str(exc)[:500]
        raise
    finally:
        entry['completed_utc'] = now()
        if entry['status'] == 'success':
            entry['last_success_utc'] = entry['completed_utc']
        if source == 'taf':
            entry['nil_reports'] = list(nil_reports or [])
        state[source] = entry
        PATH.parent.mkdir(parents=True, exist_ok=True)
        temp = PATH.with_suffix('.tmp')
        temp.write_text(json.dumps(state, indent=2)+'\n')
        temp.replace(PATH)
