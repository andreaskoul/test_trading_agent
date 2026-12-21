"""Implementation check of book.py (action plan, action 12). Not a read: it re-runs a study already read.

The exposure study (research/exposure/, read 2026-11-04) recorded Sharpe 0.4507 for buy-and-hold (P0) and 0.5785
for the 200-day core (P3) on Ken French's daily US market, 1927-06-01 to 2026-09-30. This script rebuilds both
policies as target weights, runs them through book.run, and compares.

    python3 -I -W ignore research/multiasset/check_exposure.py --french-daily <F-F_Research_Data_Factors_daily.csv>

Three columns are reported, so that a data revision is not mistaken for an engine fault:
  recorded  - research/exposure/results.json
  formula   - exposure.py's own formula on the file given here
  engine    - book.run on the same file
Pass: |engine - recorded| <= 0.005 for both Sharpe ratios, and |engine - formula| <= 0.002.
The result is saved first; the script then exits 1 if the check fails.
"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import book  # noqa: E402

RECORDED = ROOT / "research" / "exposure" / "results.json"
OUT = HERE / "check_exposure.json"
START, END = "1927-06-01", "2026-09-30"
TOL_RECORDED, TOL_FORMULA = 0.005, 0.002


def french_daily(path):
    raw = pd.read_csv(path, skiprows=4, names=["d", "mkt_rf", "smb", "hml", "rf"], dtype=str)
    raw = raw[raw.d.str.strip().str.fullmatch(r"\d{8}", na=False)]
    df = pd.DataFrame({"mkt": raw.mkt_rf.astype(float).to_numpy() / 100 + raw.rf.astype(float).to_numpy() / 100,
                       "rf": raw.rf.astype(float).to_numpy() / 100},
                      index=pd.to_datetime(raw.d.str.strip(), format="%Y%m%d"))
    df = df.loc[:END]
    # content contract: the recorded study had 26,338 sessions from 1926-07-01 to 2026-09-30
    if len(df) != 26338 or str(df.index[0].date()) != "1926-07-01" or str(df.index[-1].date()) != END:
        raise book.InputDefect(f"French daily file: {len(df)} sessions {df.index[0].date()} - {df.index[-1].date()}, "
                               "expected 26338 from 1926-07-01 to 2026-09-30")
    return df


def targets(r):
    """Signal-date targets: P0 holds 1.0; P3 holds 1.3 if the total-return index closed above its 200-session
    average at this close, else 0.7. Fill at the same close (lag 0), as exposure.py did."""
    idx = (1 + r).cumprod()
    ma = idx.rolling(200).mean()
    p3 = pd.Series(np.where(ma.isna(), np.nan, np.where(idx > ma, 1.3, 0.7)), index=r.index)
    return {"P0": pd.Series(1.0, index=r.index), "P3": p3}


def formula(r, rf, w_signal):
    """exposure.py's policy_returns, with its weight for day t = the signal at close t-1."""
    w = w_signal.shift(1)
    dw = w.diff().abs().fillna(0.0)
    return w * r + (1 - w) * rf - np.maximum(w - 1, 0) * 0.01 / 252 - 0.0002 * dw


def engine(r, rf, w_signal):
    ret = pd.DataFrame({"mkt": r})
    tg = pd.DataFrame({"mkt": w_signal})
    b = book.run(ret, rf, tg, {"mkt": "funded"}, cost={"mkt": 0.0002}, band={"mkt": 0.0}, lag=0,
                 rebalance="daily", borrow_spread=0.01)
    return b.daily["ret"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--french-daily", required=True)
    a = ap.parse_args()
    path = Path(a.french_daily)
    df = french_daily(path)
    r, rf = df.mkt, df.rf
    rec = json.loads(RECORDED.read_text())["full"]
    res = {"input": {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "first_line": path.read_text().splitlines()[0].strip()},
           "window": [START, END], "policies": {}}
    ok = True
    for k, w in targets(r).items():
        f = book.summary(formula(r, rf, w).loc[START:], rf)
        e = book.summary(engine(r, rf, w).loc[START:], rf)
        row = {"recorded": {m: rec[k][m] for m in ("sharpe", "cagr", "vol", "maxdd")},
               "formula": {m: f[m] for m in ("sharpe", "cagr", "vol", "maxdd", "sessions")},
               "engine": {m: e[m] for m in ("sharpe", "cagr", "vol", "maxdd", "sessions")}}
        row["engine_minus_recorded"] = e["sharpe"] - rec[k]["sharpe"]
        row["engine_minus_formula"] = e["sharpe"] - f["sharpe"]
        row["pass"] = bool(abs(row["engine_minus_recorded"]) <= TOL_RECORDED
                           and abs(row["engine_minus_formula"]) <= TOL_FORMULA)
        ok = ok and row["pass"]
        res["policies"][k] = row
    res["pass"] = ok
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    for k, v in res["policies"].items():
        print(f"{k}: Sharpe recorded {v['recorded']['sharpe']:.4f}  formula {v['formula']['sharpe']:.4f}  "
              f"engine {v['engine']['sharpe']:.4f}  -> {'pass' if v['pass'] else 'FAIL'}")
    print("check:", "PASS" if ok else "FAIL")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
