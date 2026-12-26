"""Pre-lock review, point 2: does the cross-wired placebo keep each market's long bias?

Synthetic data only (no market data is opened). Monthly excess returns are iid normal with UNEQUAL drifts and no
timing, so a trend book's true timing value is zero and a fair placebo should leave E[book - placebo] at about 0.
Compared: the cross-wired placebo (market i trades market (i+k) mod K's score), the review's own-time placebo (market
i trades its OWN score, cyclically shifted in time by k x 37 months within its scored span) and, from 2026-12-26,
the registered own-time placebo (read_m1.own_time_scores: shifts floor(k n / 14) over the scored span).
Second scenario: the tests' 'trend' panel (timing, no drift): both placebos must leave a clearly positive gap.
Costs 0, so only positions matter. Uses read_m1's own scores, vols, weights, run_book, net_excess, placebo_scores.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT / "research" / "multiasset"))
import data_m1  # noqa: E402
import read_m1 as D  # noqa: E402

MONTHS = data_m1.months_between("1975-01", "2026-11")
START = {"CA": "1977-01", "GOLD": "2005-02"}
SD = {"equity": 0.045, "bond": 0.02, "currency": 0.03, "commodity": 0.045}
# annual Sharpe of each market's drift: unequal by design (bonds and gold high, currencies around zero or negative)
DRIFT_SR = {"US": 0.4, "JP": 0.2, "DE": 0.3, "UK": 0.3, "FR": 0.3, "AU": 0.3, "CA": 0.3, "UST10": 0.6,
            "JPY": -0.2, "GBP": 0.0, "CHF": 0.1, "CAD": 0.0, "AUD": -0.1, "GOLD": 0.5}
ZERO = {e: 0.0 for e in data_m1.ETFS}
LAG = 37


def synth(seed, kind):
    rng = np.random.default_rng(seed)
    rf = {m: 0.003 for m in MONTHS}
    r = {}
    for j, (name, cls, *_ ) in enumerate(data_m1.MARKETS):
        sd = SD[cls]
        period, phase = 18 + 2 * j, 5 * j
        r[name] = {}
        for i, m in enumerate(MONTHS):
            if m < START.get(name, "1975-01"):
                continue
            if kind == "drift":
                mu = DRIFT_SR[name] * sd / math.sqrt(12)
            else:   # 'trend': the tests' timing panel, no drift
                mu = 0.6 * sd * (1 if ((i + phase) // period) % 2 == 0 else -1)
            r[name][m] = rf[m] + mu + rng.normal(0, sd)
    return D.frame(MONTHS, r, rf)


def own_time_scores(S, k):
    """Market i's own score, cyclically shifted by k*LAG months within its scored span."""
    out = pd.DataFrame(np.nan, index=S.index, columns=S.columns)
    for m in S.columns:
        s = S[m].dropna()
        n = len(s)
        out.loc[s.index, m] = np.roll(s.values, (k * LAG) % n)
    return out


def one(seed, kind):
    R, RF = synth(seed, kind)
    X = D.excess(R, RF)
    S, V = D.scores(X), D.vols(X)
    present = S.notna() & V.notna() & (V > 0)
    run = lambda W: D.net_excess(D.run_book(R, RF, W, ZERO), RF)  # noqa: E731
    x = run(D.weights(S, V, present))
    cross, own, reg = [], [], []
    for k in range(1, len(D.MARKETS)):
        cross.append(run(D.weights(D.placebo_scores(S, k), V, present)))
        own.append(run(D.weights(own_time_scores(S, k), V, present)))
        reg.append(run(D.weights(D.own_time_scores(S, k), V, present)))
    pc, po = pd.concat(cross, axis=1).mean(axis=1), pd.concat(own, axis=1).mean(axis=1)
    pr = pd.concat(reg, axis=1).mean(axis=1)
    # long bias per market: mean score, real vs the two placebos (averaged over k)
    bias = {m: {"book": float(S[m].mean()),
                "cross": float(np.nanmean([D.placebo_scores(S, k)[m].where(present[m]).mean()
                                           for k in range(1, len(D.MARKETS))])),
                "own": float(np.nanmean([own_time_scores(S, k)[m].mean() for k in range(1, len(D.MARKETS))]))}
            for m in D.MARKETS}
    return {"book": 12e4 * x.mean(), "gap_cross": 12e4 * (x - pc).mean(), "gap_own": 12e4 * (x - po).mean(), "gap_registered": 12e4 * (x - pr).mean(),
            "sd_book": 1e4 * math.sqrt(12) * x.std(ddof=1), "bias": bias}


def main():
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    res = {}
    for kind in ("drift", "trend"):
        rows = [one(1000 + s, kind) for s in range(seeds if kind == "drift" else 5)]
        g = lambda key: [r[key] for r in rows]  # noqa: E731
        summ = {key: {"mean": float(np.mean(g(key))), "se": float(np.std(g(key), ddof=1) / math.sqrt(len(rows)))}
                for key in ("book", "gap_cross", "gap_own", "gap_registered", "sd_book")}
        summ["runs"] = len(rows)
        summ["bias_mean_score"] = {m: {k: float(np.mean([r["bias"][m][k] for r in rows])) for k in ("book", "cross", "own")}
                                   for m in D.MARKETS}
        res[kind] = summ
    res["units"] = "bp a year of the book's net excess return at zero cost; book volatility in bp a year"
    print(json.dumps(res, indent=1))


main()
