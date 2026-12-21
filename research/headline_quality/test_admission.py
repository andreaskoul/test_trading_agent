"""Contract tests for the H1 rules in research/crypto_news/read.py (PLAN_H1_reruns.md §5, Clarifications C2, C4 and C5).
Each check is paired with a fault it must catch. Runs read.py's own functions in the clean root (HQ.json present).

    python -I research/headline_quality/test_admission.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CLEAN = "/home/user/crypto_data_hq"

CODE = r"""
import sys, json
sys.path.insert(0, 'research/crypto_news')
import numpy as np
from scipy.stats import norm
import read as R
out = {}
z = norm.ppf(1 - 0.10 / 147)
# Hand case, computed independently of read.py: gain 0.002, CW t 3.0, n 34,692 at 15 min.
se = 0.002 / 3.0 * np.sqrt(34692 / 105190)
out['hand'] = abs(R.h1_power({'gain': 0.002, 'cw_t': 3.0, 'n': 34692}, '15m') - norm.cdf(0.001 / se - z)) < 1e-12
out['hand_value'] = R.h1_power({'gain': 0.002, 'cw_t': 3.0, 'n': 34692}, '15m')
out['strong'] = R.h1_power({'gain': 0.002, 'cw_t': 8.0, 'n': 34692}, '1h') > 0.99
out['negative'] = R.h1_power({'gain': -0.002, 'cw_t': -3.0, 'n': 34692}, '4h') < 0.5
out['zero_t'] = abs(R.h1_power({'gain': 0.001, 'cw_t': 0.0, 'n': 34692}, '1d') - norm.cdf(-z)) < 1e-12
out['nan'] = R.h1_power({'gain': float('nan'), 'cw_t': 1.0, 'n': 10}, '15m') == 0.0
def cells():
    base = {'1_holm': True, '2_gain': True, '3_periods': True, '4_sign': True, '5_placebo': True}
    return {'15m|A1|ridge': {'p': 1e-6, 'conditions': dict(base), 'pass': True},
            '1h|A1|ridge': {'p': 1e-9, 'conditions': dict(base), 'pass': True},
            '4h|A1|ridge': {'p': 0.002, 'conditions': dict(base), 'pass': True},
            '1d|A1|ridge': {'p': 1e-6, 'conditions': dict(base), 'pass': True}}
L = {'N': 100, 'power': {'15m|A1|ridge': 0.6, '1h|A1|ridge': 0.4, '4h|A1|ridge': 0.9, '1d|A1|ridge': 0.5}}
c = cells(); ad = R.h1_admission(c, 'validation', L)
out['admit'] = c['15m|A1|ridge']['pass'] is True
out['low_power'] = c['1h|A1|ridge']['pass'] is False and c['1h|A1|ridge']['conditions']['6_admission'] is False
out['alpha'] = c['4h|A1|ridge']['pass'] is False and abs(ad['alpha'] - 0.001) < 1e-15
out['boundary'] = c['1d|A1|ridge']['pass'] is True
out['spent'] = ad['spent'] == ['15m|A1|ridge', '1d|A1|ridge', '4h|A1|ridge']
for bad in ({'power': L['power']}, {'N': 100}, {'N': 100, 'power': {'15m|A1|ridge': 0.6}}):
    try:
        R.h1_admission(cells(), 'validation', bad); out.setdefault('refuse', []).append(False)
    except SystemExit:
        out.setdefault('refuse', []).append(True)
out['refuse'] = all(out['refuse'])
# C4: placebo images enter the row rule (synthetic grid of 10 weeks; shift 2 weeks = 1,344 rows)
import pandas as pd
n = 672 * 10
grid = pd.date_range('2021-01-01', periods=n, freq='15min', tz='UTC')
F = pd.DataFrame({'a': np.ones(n)}, index=grid); F.iloc[100, 0] = np.nan
T = {'btc': {'1h': pd.Series(np.zeros(n), index=grid)}}
fam = {'target': 'btc', 'bench': None, 'reps': ['X'], 'placebo': True}
win = np.ones(n, dtype=bool)
r0 = R.family_rows(fam, '1h', win, T, {}, {'X': F})
r1 = R.family_rows(fam, '1h', win, T, {}, {'X': F}, (2,))
out['rows_at_t'] = (not r0[100]) and r0[100 + 1344] and r0.sum() == n - 1
out['rows_placebo'] = (not r1[100]) and (not r1[100 + 1344]) and r1.sum() == n - 2
fam2 = dict(fam, placebo=False)
out['rows_no_placebo_family'] = R.family_rows(fam2, '1h', win, T, {}, {'X': F}, (2,)).sum() == n - 1
cfg = {'years': ()}
def g(scored, expected, rows=1000):
    res = {'rows': {}, 'family_rows': {'primary': {'1h': {'candles': 1000, 'rows': rows, 'scored': scored,
                                                           'expected': expected}}}, 'a4': {}, 'registered': {}}
    return R.gate(res, cfg, {})
out['gate_ok'] = g(971, 980) == []
out['gate_fail'] = len(g(970, 980)) == 1 and 'expected from coverage' in g(970, 980)[0]
out['gate_missing'] = len(g(971, None)) == 1 and 'no expected row count' in g(971, None)[0]
out['gate_at_t'] = len(g(971, 980, rows=939)) == 1 and 'rows of 1000 candles' in g(971, 980, rows=939)[0]
print(json.dumps({k: (v if isinstance(v, float) else bool(v)) for k, v in out.items()}))
"""


def run():
    env = {**os.environ, "CRYPTO_DATA": CLEAN}
    env.pop("CRYPTO_READ_LOCK", None)
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", CODE], capture_output=True, text=True, env=env,
                       cwd=REPO)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        return None
    import json
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    res = run()
    if res is None:
        print("FAIL could not run read.py's admission functions")
        sys.exit(1)
    names = {"hand": "power equals Φ(δ/SE_val − z) on a hand case", "strong": "a strong cell has power > 0.99",
             "negative": "a negative gain has power < 0.5", "zero_t": "CW t = 0 gives Φ(−z)",
             "nan": "a non-finite gain gives power 0", "admit": "P ≥ 0.5 and p ≤ 0.10/N: admitted",
             "low_power": "P < 0.5 with a tiny p: not admitted", "alpha": "P ≥ 0.5 with p above 0.10/N: not admitted",
             "boundary": "P = 0.5 exactly: admitted", "spent": "the spent list is the cells with P ≥ 0.5",
             "refuse": "a validation lock without N or a full power table is refused",
             "rows_at_t": "C4: without shifts, a row whose placebo image is undefined stays",
             "rows_placebo": "C4: with shifts, that row leaves the rows (and the row undefined at t too)",
             "rows_no_placebo_family": "C4: a family without placebos ignores the shifts",
             "gate_ok": "C5 gate: 99% of the expected rows passes, though below 99% of the rows at t",
             "gate_fail": "C5 gate: below 99% of the expected rows fails",
             "gate_missing": "C5 gate: no expected count fails", "gate_at_t": "cn-1's 94% bar on rows at t stays"}
    failed = []
    for k, nm in names.items():
        print(("PASS " if res[k] else "FAIL ") + nm, flush=True)
        if not res[k]:
            failed.append(nm)
    print(f"hand-case power {res['hand_value']:.4f}")
    print("ALL PASS" if not failed else f"{len(failed)} FAILED")
    sys.exit(1 if failed else 0)
