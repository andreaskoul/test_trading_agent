"""Read the pinned shadow and operations evidence only. No screening, pricing or writes."""
import csv
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
STATUS = 'fund_state/live/lifecycle/p11/status.json'
NOW = '2026-12-15 11:00:00'  # fixed UTC replay of this review


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify(b, expected):
    sha = hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
    require(sha == expected, 'snapshot does not match manifest')


def read(path):
    return json.loads(path.read_bytes())


def review(code, data, versions=None):
    spec = read(HERE / 'p11_inputs.json')
    for root, name in [(code, 'code_files'), (data, 'data_files')]:
        for rel, sha in spec[name].items():
            verify((root / rel).read_bytes(), sha)
    sys.path.insert(0, str(code / 'fund'))
    import common
    import p11
    require(common.MODE == 'live' and str(p11.P11_SHADOW.date()) == '2026-11-16',
            'wrong mode or shadow date')
    live = data / 'fund_state/live'
    lc = live / 'lifecycle'
    entries = read(lc / 'p11/entries.json')
    lots = p11.live_entries(str(lc))
    dates = sorted(p.parent.name for p in live.glob('2026-*/p11_screen.json')
                   if '2026-11-18' <= p.parent.name <= '2026-12-09')
    require(dates == ['2026-11-18', '2026-11-25', '2026-12-02', '2026-12-09'], 'screens')
    screens = {d: read(live / d / 'p11_screen.json') for d in dates}
    for d, s in screens.items():
        require(s['asof'] == d and s['status'] == 'ok' and
                len(s['rows']) == s['coverage']['members'], 'screen quality')
    expected = set()
    errors = [0., 0.]
    counts = dict.fromkeys(dates, 0)
    inside = 0
    logs = {}
    for path in (lc / 'live').glob('20*.json'):
        if path.name.endswith('.plan.json'):
            continue
        row = read(path)
        if '2026-11-16' <= row['day'] <= '2026-12-14':
            require(row['day'] == path.stem and row['status'] == 'submitted', 'bad log')
            logs[row['day']] = row
    halted = 0
    for d, lot in lots:
        key = '|'.join(lot[k] for k in ('cohort', 'ticker', 'entry_day'))
        require(key in entries and key not in expected, 'missing or duplicated entry')
        expected.add(key)
        rec = entries[key]
        require(all(rec[k] == lot[k] for k in
                    ('cohort', 'ticker', 'entry_day', 'H', 'W', 'sigma_e', 'beta')), 'live mismatch')
        counts[lot['cohort']] += 1
        halted += int(bool(logs[d]['halt']))
        s = screens[lot['cohort']]
        row = s['rows'][lot['ticker']]
        require(not rec['defect'] and rec['calendar'] and rec['n_firm'] > 0 and
                all(rec[k] == row[k] for k in ('calendar', 'c_star', 'n_firm', 'c_firm'))
                and rec['c_pooled'] == s['pooled']['c'] and rec['k'] == s['pooled']['k'],
                'calendar or multiple defect')
        days = [pd.Timestamp(x) for x in s['sessions']]
        require(sorted(set(days)) == days, 'bad calendar order')
        h = rec['H']
        win = p11.window_sessions(d, h, days)
        news = [p11.catalyst_session(x, days) for x in row['calendar']]
        require(win and len(win) == h, 'session coverage')
        n = sum(x in win for x in news)
        require(win and rec['window'] == [str(x.date()) for x in (win[0], win[-1])]
                and n == rec['n_E'] and bool(n) == rec['report_inside'], 'window mismatch')
        inside += int(n > 0)
        require(abs(rec['sigma_e_check'] - rec['sigma_e']) <= p11.SIGMA_TOL * rec['sigma_e']
                and abs(rec['W'] - rec['sigma_e'] * math.sqrt(h)) <= 1e-9
                and rec['sigma_d'] == max(rec['sigma_d_ewma'], p11.FLOOR * rec['sigma_d_252']),
                'input check failed')
        calc = p11.shadow_width(rec['sigma_d'], h, n, row['c_star'])
        for j, field in enumerate(('W11', 'scalar')):
            diff = abs(calc[j] - rec[field])
            require(math.isfinite(diff) and diff == 0, 'shadow arithmetic')
            errors[j] = max(diff, errors[j])
    require(expected and expected == set(entries), 'unmatched entry set')
    status = read(data / STATUS)
    require(p11.status('nightly', str(data / 'fund_state'), now=NOW) == 'ok'
            and status['expected'] == status['entries'] == len(entries)
            and status['report_inside'] == inside, 'nightly mismatch')
    for rev, updated, sha in spec['history']:
        raw = ((versions / (rev + '.json')).read_bytes() if versions else
               subprocess.check_output(['git', '-C', str(data), 'show', rev + ':' + STATUS]))
        verify(raw, sha)
        st = json.loads(raw)
        require(st['updated'] == updated and st['status'] == 'ok' and st['missing_returns'] == 0
                and st['entries'] == st['expected'] == st['counts']['ok'], 'archived status')
    calendar = read(code / 'fund/tests/fixtures/p11/calendar.json')
    sessions = {x['date'] for x in calendar if '2026-11-16' <= x['date'] <= '2026-12-14'}
    missing = sessions - logs.keys()
    events = read(lc / 'state.json')['events']
    held = {x['day'] for x in events if x['day'] in sessions and x['action'] == 'no_live_run'}
    require(logs.keys() <= sessions and missing == held, 'unknown missing session')
    resumed = read(live / 'execution/halt_history.json')[-1]['resume_decided']
    require(resumed == '2026-12-02' and not (live / 'HALT').exists(), 'halt state')
    with (live / 'execution/fills.csv').open(newline='') as f:
        fills = Counter()
        for row in csv.DictReader(f):
            if resumed < row['exec_day'] <= '2026-12-14':
                require(row['status'] == 'filled' and row['exec_day'] in logs, 'fill exception')
                fills[row['exec_day']] += 1
    post = [d for d in logs if d > resumed]
    for d in post:
        a = logs[d]
        r = a['reconciled']
        require(not a['halt'] and not a['p9']['halted'] and not a['p9']['problems']
                and not a['valuation_hold'] and not a['problems'] and r['n_not_filled'] == 0
                and r['n_filled'] == r['n_orders'] == len(a['orders']) == fills[d], 'trade exception')
    for d in set(logs[k]['asof'] for k in post):
        require(read(live / d / 'screen.json')['beta_b1_status'] == 'ok', 'B1 screen')
    checks = read(lc / 'checks.json')
    require(not checks['fails'] and not checks['no_price'], 'reconciliation')
    return dict(asof_utc=NOW, entries=len(entries), by_cohort=counts, while_halted=halted,
                calendar_by_cohort={d: s['coverage'] for d, s in screens.items()},
                report_inside=inside, max_abs_error=dict(zip(('W11', 'scalar'), errors)),
                first_report_window_end=min(r['window'][1] for r in entries.values()
                                            if r['report_inside']),
                nightly_versions=len(spec['history']), audit_rows=status['audit_rows'],
                missing_returns=status['missing_returns'], removal=status['removal_rule'],
                sessions=len(sessions), submitted=len(logs), no_live_run=sorted(missing),
                resumed_sessions=len(post), filled_since_resume=sum(fills.values()),
                incident_clearance='requires separate operational review')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        sys.exit('usage: p11_recheck.py CODE_ROOT DATA_ROOT [EXPORTED_STATUS_DIR]')
    print(json.dumps(review(*(Path(p).resolve() for p in sys.argv[1:])), indent=2, sort_keys=True))
