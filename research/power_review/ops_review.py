"""Fixed Dec 15 operations replay and published MASTER cost arithmetic. No return calculator."""
import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / 'ops_inputs.json').read_bytes())
DAYS = ['2026-10-29','2026-11-05','2026-11-12','2026-11-19','2026-12-03']
LIVE = 'fund_state/live/'


def check(ok, err):
    if not ok:
        raise ValueError(err)


def get(root, path, sha=None):
    raw = (root / path).read_bytes()
    blob = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
    check(blob == (sha or PINS['files'][path]), 'snapshot mismatch ' + path)
    return raw.decode()


def pnl_precision_from_published(s):
    """Existing matched-vol summary only. No raw returns, new signals or future records."""
    v0, v1 = s['base_vol_pct']*100, s['trial_vol_pct']*100
    corr = s['corr']
    check(-1 <= corr <= 1 and v0 > 0 and v1 > 0 and s['weeks'] > 0 and s['t'] != 0,
          'prior statistics')
    se = abs(100*s['drift_pct']/s['t'])
    lrsd = se * math.sqrt(s['weeks']/52)
    z = NormalDist().inv_cdf(.975)
    cost = 100*(s['base_cost_pct']-s['trial_cost_pct'])
    turn = s['base_turnover']-s['trial_turnover']
    check(math.isclose(turn*5, cost), 'cost convention')
    return dict(weeks=s['weeks'], matched_annual_sd_bp=v0*math.sqrt(2*(1-corr)),
                raw_annual_sd_bp=math.sqrt((v1-v0)**2 + 2*v1*v0*(1-corr)),
                matched_annual_mean_se_bp=se, matched_NW4_long_run_sd_ann_bp=lrsd,
                halfwidth95_one_year_bp=z*lrsd, years_to_52bp=(z*lrsd/52)**2,
                ceiling_for_52bp_halfwidth_one_year=52/z,
                prior_book_turnover_saved_x_per_year=turn, prior_book_cost_saved_bp_per_year=cost)


def prior(archive=None):
    s = PINS['prior_input']
    if archive:
        raw = json.loads(get(archive, PINS['prior_path'], PINS['prior_sha']))
        b0, b1 = raw['summary']['B0'], raw['summary']['B1']
        cmp = raw['tests_vs_B0']['B1']
        check(b0['weeks'] == b1['weeks'], 'weeks')
        values = dict(weeks=b1['weeks'], base_vol_pct=b0['vol_pct'], trial_vol_pct=b1['vol_pct'],
                      base_turnover=b0['book_turnover_x_per_year'], trial_turnover=b1['book_turnover_x_per_year'],
                      base_cost_pct=b0['book_cost_pct_per_year'], trial_cost_pct=b1['book_cost_pct_per_year'],
                      drift_pct=cmp['matched_vol_diff_pct_per_year'], t=cmp['matched_vol_diff_nw_t'],
                      corr=cmp['corr_with_B0'])
        check(values == s, 'published prior')
    return pnl_precision_from_published(s)


def qty(x):
    q = Decimal(str(x))
    check(q.is_finite(), 'invalid quantity')
    return q


def positions(row):
    return {k: qty(v) for k,v in row['current_qty'].items() if qty(v) != 0}


def bridge(a, b):
    """Compare broker positions at consecutive recorded decisions, including signed fills."""
    q = positions(a)
    check(a['status'] == b['status'] == 'submitted' and a['day'] < b['day'], 'logs')
    check(a['reconciled']['n_not_filled'] == 0 and
          a['reconciled']['n_filled'] == len(a['orders']), 'reconcile')
    for o in a['orders']:
        side = o['side']
        check(side in ('buy','sell') and o['status'] == 'filled' and
              qty(o['filled_qty']) == qty(o['qty']) > 0, 'fill')
        k = o['symbol']
        q[k] = q.get(k, 0) + (1 if side == 'buy' else -1)*qty(o['filled_qty'])
    q = {k:v for k,v in q.items() if v}
    check(q and q == positions(b), 'unexplained change')
    return dict(start=a['day'], end=b['day'], matching_nonzero_positions=len(q))


def outage(data):
    days = ['2026-12-09','2026-12-11','2026-12-14']
    rows = [json.loads(get(data, LIVE+'lifecycle/live/'+d+'.json')) for d in days]
    check([x['day'] for x in rows] == days, 'dates')
    def reader(name):
        return csv.DictReader(io.StringIO(get(data, LIVE+'execution/'+name+'.csv')))
    d = '2026-12-10'
    return dict(position_checks=[bridge(a,b) for a,b in zip(rows,rows[1:])],
                dec10_fill_rows=sum(r['exec_day']==d for r in reader('fills')),
                dec10_cash_activity_rows=sum(r['date']==d for r in reader('activities')),
                dec10_history_date_rows=sum(r['date']==d for r in reader('nav')))


def target(rec, day):
    check(rec['asof'] == day and rec['dry'] is False and rec['expected_names'] >= 30 and
          rec['coverage']['master_h5'] >= .95*rec['expected_names'], 'record quality')
    b = rec['books']['fw_master_h5']
    check((b['model'], b['strategy'], b['h'], b['scale']) == ('master_h5','S1',5,1.),
          'different book')
    w = b['weights']
    check(w and 'SPY' not in w and all(math.isfinite(v) for v in [*w.values(),b['w_spy']]),
          'weights')
    for sign in (-1, 1):
        check(math.isclose(math.fsum(sign*v for v in w.values() if sign*v > 0),
                           .5, abs_tol=1e-10), 'side gross')
    return w, b['w_spy']


def change(a,b):
    stocks = math.fsum(abs(b[0].get(i,0.)-a[0].get(i,0.)) for i in a[0].keys()|b[0].keys())
    hedge = abs(b[1]-a[1])
    return dict(stocks_x=stocks, spy_x=hedge, turnover_x=stocks+hedge,
                modeled_cost_bp=5*(stocks+hedge))


def costs(root):
    # Fixed adjacent scheduled decisions. Thanksgiving was closed. Never bridge Dec 10.
    records = [json.loads(get(root,LIVE+'research/spx/spx_'+d+'.json')) for d in DAYS]
    check(len({r['models'] for r in records}) == 1, 'refit')
    books = [target(rec,day) for rec,day in zip(records,DAYS)]
    changes = [dict(start=DAYS[i], end=DAYS[i+1], **change(a,b))
               for i,(a,b) in enumerate(zip(books, books[1:]))]
    total = math.fsum(r['turnover_x'] for r in changes)
    hedge = math.fsum(r['spy_x'] for r in changes)
    return dict(changes=changes, total_turnover_x=total,
                spy_share=hedge / total if total else None, hedge_cost_bp=hedge*5,
                total_cost_bp=math.fsum(r['modeled_cost_bp'] for r in changes),
                savings_vs_S0_bp=None, gap='2026-12-10')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--archive', type=Path)
    p.add_argument('--fund-data', type=Path)
    p.add_argument('--research-data', type=Path)
    args = p.parse_args()
    result = dict(older_10_30=prior(args.archive))
    if args.fund_data:
        result['operational']=outage(args.fund_data)
    if args.research_data:
        result['S1_10_20']=costs(args.research_data)
    print(json.dumps(result, indent=2, allow_nan=False, sort_keys=True))
