"""EXPLORATORY, written after the lock-1 validation read (2026-12-07). Not registered; no verdict rests on it; it
generates hypotheses only. The owner, 2026-12-07: "see where and why calls could be incorrect and also plan a nice
portfolio allocation with leverage on cases (i.e. regimes) that we know our algo will perform well".

Hit rate of the long/short calls (as posthoc_direction.py) within regimes that are known at the time of each call:
* vol:       log realised variance of the last day (M's har_1d), in terciles whose cut points come from 2020–21;
* trend:     the sign of the last day's return (M's r_1d);
* session:   hour of the candle's close, UTC: 00–08, 08–16, 16–24;
* weekend:   Saturday or Sunday (UTC) against the rest;
* news:      unique titles (exact duplicates once, L = 30) available in the last hour, terciles with 2020–21 cut points;
* conf:      |forecast| ranked among the same forecaster's |forecast| over the previous 30 days (2,880 candles,
             trailing, at least 1,000): terciles of that rank.
Forecasters (chosen after posthoc_direction.py, i.e. after seeing the hit rates; selection is part of what this is):
M with ridge alone; M + A3-loose ridge; M + A2-umap10 trees; each at 15 min, 1 h, 4 h and 1 day.
Per regime: rows, up share, long share, hit, expected (calls unrelated to the outcome), excess, the Newey–West t (lag H)
of P(up | long) − P(up | short), and the gross mean of sign(f)·y in bp (before costs; positions at successive candles
overlap when H > 15 min). There are many cells here, and some will look good by chance: the report counts them and
gives the Bonferroni line. Any rule built from this must be written down first and tested once on data no model has
seen (the sealed window, 2025-01-01 – 2025-12-03, has not been used, because no lock-1 cell survived).
Run: CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json CRYPTO_DATA=… python3 -I research/crypto_news/posthoc_regimes.py
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402
import posthoc_direction as PD  # noqa: E402
import read as RD  # noqa: E402
import stream as STR  # noqa: E402

FORECASTERS = [("M", "BENCH", "ridge"), ("M+A3:loose", "A3:loose", "ridge"), ("M+A2:umap10", "A2:umap10", "trees")]


def news_per_hour(grid):
    """Unique titles (exact duplicates once at their earliest availability, L = 30) available in (t - 1 h, t]."""
    d = NL.load_all()
    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)].copy()
    d["avail"] = STR.availability(d, 30)
    d = d.sort_values(["avail", "archive", "key"]).drop_duplicates("key", keep="first")
    a = d["avail"].values.astype("datetime64[ns]").astype(np.int64)
    t = grid.values.astype("datetime64[ns]").astype(np.int64)
    hi = np.searchsorted(a, t, side="right")
    lo = np.searchsorted(a, t - np.int64(3600 * 10 ** 9), side="right")
    return pd.Series(hi - lo, index=grid, dtype=float)


def tercile(x, cuts):
    return pd.Series(np.where(x.isna(), np.nan, np.searchsorted(cuts, x.values, side="right")), index=x.index)


def main():
    t0 = time.time()
    cfg = RD.MODES["validation"]
    R = json.load(open(os.path.join(RD.REP, "READ_validation.json")))
    if R["code_sha256"][:12] != PD.LOCKED_CODE:
        raise SystemExit("READ_validation.json is not the read this check was written for")
    M, Y = BD.build_market("BTCUSDT", "2020-01-01", cfg["last"])
    grid = M.index
    dev = (grid > pd.Timestamp("2020-01-01", tz="UTC")) & (grid <= pd.Timestamp("2021-12-31 23:59:59", tz="UTC"))
    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    nph = news_per_hour(grid)
    cuts = {"vol": np.quantile(M.loc[dev, "har_1d"].dropna(), [1 / 3, 2 / 3]),
            "news": np.quantile(nph[dev], [1 / 3, 2 / 3])}
    hour = (grid - pd.Timedelta(minutes=15)).hour
    reg = {"vol": tercile(M["har_1d"], cuts["vol"]).map({0: "low", 1: "mid", 2: "high"}),
           "trend": pd.Series(np.where(M["r_1d"] > 0, "up day", np.where(M["r_1d"] < 0, "down day", None)), grid),
           "session": pd.Series(np.select([hour < 8, hour < 16], ["00-08", "08-16"], "16-24"), grid),
           "weekend": pd.Series(np.where((grid - pd.Timedelta(minutes=15)).weekday >= 5, "weekend", "weekday"), grid),
           "news": tercile(nph, cuts["news"]).map({0: "few", 1: "mid", 2: "many"})}
    fc = RD.Forecasts.__new__(RD.Forecasts)
    fc.dir = os.path.join(NL.ROOT, "feat", f"read_validation_{PD.LOCKED_CODE}")
    out = {"note": "EXPLORATORY, after the lock-1 read; not registered; hypotheses only",
           "cuts_2020_21": {k: [float(c) for c in v] for k, v in cuts.items()}, "cells": {}}
    for H, n in MK.HORIZONS.items():
        y = Y[H][0].reindex(grid)
        for name, rep, kind in FORECASTERS:
            c = R["a4"][f"{H}|A3:loose|ridge" if rep == "BENCH" else f"{H}|{rep}|{kind}"]   # M's choice: any cell's
            hp = RD.hp_of(c["hp_bench"] if rep == "BENCH" else c["hp"])
            f = pd.read_pickle(fc.path(("btc", H, "M", rep, kind, hp, 0))).reindex(grid)
            f0 = pd.read_pickle(fc.path(("btc", H, "M", "BENCH", kind, RD.hp_of(c["hp_bench"]), 0))).reindex(grid)
            rank = f.abs().rolling(2880, min_periods=1000).rank(pct=True)      # |f| now among the last 30 days' |f|
            conf = tercile(rank, np.array([1 / 3, 2 / 3])).map({0: "low", 1: "mid", 2: "high"})
            rows = win & y.notna().values & np.isfinite(f.values) & np.isfinite(f0.values) & (y.values != 0)
            res = {"all": stat(y[rows], f[rows], n)}
            for rname, r in list(reg.items()) + [("conf", conf)]:
                for lev in [v for v in pd.unique(r[rows]) if isinstance(v, str)]:
                    m = rows & (r == lev).values
                    res[f"{rname}={lev}"] = stat(y[m], f[m], n)
            out["cells"][f"{H}|{name}|{kind}"] = res
            print(H, name, kind, f"all hit {res['all']['hit']:.4f}", round(time.time() - t0), "s", flush=True)
    n_tests = sum(len(v) - 1 for v in out["cells"].values())
    out["n_regime_cells"], out["bonferroni_p"] = n_tests, 0.05 / n_tests
    json.dump(out, open(os.path.join(RD.REP, "POSTHOC_regimes.json"), "w"), indent=1)
    write_md(out)
    print("wrote POSTHOC_regimes.json/.md", n_tests, "regime cells", round(time.time() - t0), "s")


def stat(y, f, lag):
    o = PD.direction(y.values, f.values, lag, np.zeros(len(y), int))
    o.pop("hit_by_year")
    o["n"] = int(len(y))
    o["gross_bp"] = float((np.sign(f.values) * y.values).mean() * 1e4)
    return o


def write_md(out):
    L = ["# Where the calls are right: hit rate by regime, 2022–24 (EXPLORATORY; hypotheses only)", "",
         "Written by `research/crypto_news/posthoc_regimes.py` from the lock-1 read's cached forecasts. Regimes use "
         "only what is known at the time of the call; tercile cut points come from 2020–21 "
         f"({json.dumps(out['cuts_2020_21'])}). {out['n_regime_cells']} regime cells are shown; at a one-sided 5% "
         f"level with Bonferroni over all of them, p ≤ {out['bonferroni_p']:.6f} (t about "
         f"{-norm.ppf(out['bonferroni_p']):.2f}). The forecasters were "
         "chosen after seeing the overall hit rates. Gross: mean of sign(forecast) × return, in bp, before costs.", ""]
    for k, res in out["cells"].items():
        H, name, kind = k.split("|")
        L += [f"## {H}: {name} ({kind})", "",
              "| regime | rows | up share | long calls | hit | expected | excess | slope t | gross bp |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for r, o in res.items():
            st = "n/a" if not np.isfinite(o["slope_t"]) else f"{o['slope_t']:+.2f}"
            L.append(f"| {r} | {o['n']:,} | {o['up_share']:.2%} | {o['long_share']:.1%} | {o['hit']:.2%} | "
                     f"{o['hit_expected']:.2%} | {o['excess'] * 100:+.2f} pp | {st} | {o['gross_bp']:+.2f} |")
        L.append("")
    open(os.path.join(RD.REP, "POSTHOC_regimes.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
