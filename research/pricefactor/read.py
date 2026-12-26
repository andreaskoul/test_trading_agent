"""The single read of the price-factor shadow record (PREREG.md). Refuses before READ_FROM, and refuses twice.

    python research/pricefactor/read.py --records fund_state/live/research/pricefactor [--state DIR]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "postmortem"))
import shadow  # noqa: E402

READ_FROM = "2028-01-08"


def interval(x):
    """Mean, 95% t interval and t over weekly or cohort values."""
    x = np.asarray(x, float)
    if len(x) < 20:
        return {"n": len(x), "verdict": "measurement only: fewer than 20 values"}
    m, se = x.mean(), x.std(ddof=1) / len(x) ** 0.5
    h = stats.t.ppf(0.975, len(x) - 1) * se
    v = "stop" if m + h < 0 else "propose a powered read on new data" if m - h > 0 else "measurement only"
    return {"n": len(x), "mean": m, "low": m - h, "high": m + h, "t": m / se, "verdict": v}


def arm_a(flags, lots):
    """Per cohort: the gain from halving the opposed lots minus the gain from halving as many lots at random.
    flags {(cohort, ticker): opposed}; lots: frame with cohort, ticker, net, n0. bp of entry notional, per lot."""
    d = lots.assign(bp=lots["net"] / lots["n0"] * 1e4,
                    opp=[flags.get(k) for k in zip(lots["cohort"], lots["ticker"])]).dropna(subset=["opp"])
    out = {}
    for c, g in d.groupby("cohort"):
        o = g["opp"].astype(bool)
        if 0 < o.sum() < len(g):                      # otherwise the choice of lots carries no information
            out[c] = float(-0.5 * (g.loc[o, "bp"] - g["bp"].mean()).sum() / len(g))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    ap.add_argument("--state")
    a = ap.parse_args()
    out = os.path.join(a.records, "READ.json")
    if str(pd.Timestamp.now("UTC").date()) < READ_FROM:
        sys.exit(f"sealed until {READ_FROM}")
    if os.path.exists(out):
        sys.exit("the read is spent: READ.json exists")
    import ledger
    T, _, _ = ledger.build(a.state or ledger.extract_state())
    due = shadow.expected(READ_FROM)
    F = {}
    for f in sorted(glob.glob(os.path.join(a.records, "a_*.json"))):
        d = json.load(open(f))
        F.update({(d["asof"], t): v["opposed"] for t, v in d["flags"].items() if v["status"] == "ok"})
    M = json.load(open(os.path.join(a.records, "marks.json")))
    if len(M) < 0.9 * len(due):
        sys.exit(f"{len(M)} of {len(due)} weeks marked: below the 90% gate, no read")
    A, W = arm_a(F, T), pd.DataFrame(M).T
    net, spy = W["net"].astype(float), W["spy"].astype(float)
    b = np.polyfit(spy, net, 1)
    R = {"a": interval(list(A.values())), "b": interval(net), "b_spy_beta": b[0], "b_alpha_weekly": b[1],
         "b_without_best_two": float(net.sort_values()[:-2].mean()), "weeks_due": len(due), "weeks_marked": len(M)}
    json.dump(R, open(out, "w"), indent=1)
    print(json.dumps(R, indent=1))


if __name__ == "__main__":
    main()
