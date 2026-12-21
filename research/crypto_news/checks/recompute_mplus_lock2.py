"""The 8 cells of "M+ against M" recomputed from the lock-2 read's cached forecasts, plus an always-long baseline on
the same rows. EXPLORATORY, after the lock-2 read; not registered; no verdict rests on it.

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK2_A10.json CRYPTO_DATA=/home/user/crypto_data \
        python3 -I research/crypto_news/checks/recompute_mplus_lock2.py [--control]

1. A check bound to the read: for every cell, the rows, R², benchmark R², gain, gain by year, sign results at 5 and
   10 bp and long share are recomputed from the read's cached forecasts (feat/read_lock2_validation_<code>/) with the
   read's own row rule (read2.family_rows) and scoring functions (evaluate.r2_oos, evaluate.sign_pnl). Each must equal
   READ2_validation.json to 1e-12, or the script exits 1. Failure control (--control): each cell is given the
   benchmark forecast of the next horizon (15m -> 1h -> 4h -> 1d -> 15m, same model) in place of its own; the check
   must then exit 1 with "differ from the read's", and it writes nothing.
2. Exploratory numbers the read does not report (POSTHOC_mplus_lock2.json): on each cell's rows, the net result per
   holding period of a position that is always long, and of the benchmark's own sign calls, at 5 and 10 bp per side.
   Why: three of the four cells that meet all conditions are long in 95% or more of their periods, and the M+ rows
   are mostly 2023–24 (A10 item 5), so condition 4 may say more about the market's drift than about M+.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import market as MK  # noqa: E402
import mplus as MP  # noqa: E402
import read as RD  # noqa: E402
import read2 as R2  # noqa: E402

READ = os.path.join(RD.REP, "READ2_validation.json")
OUT = os.path.join(RD.REP, "POSTHOC_mplus_lock2.json")
TOL = 1e-12
NEXT = {"15m": "1h", "1h": "4h", "4h": "1d", "1d": "15m"}


def hp_of(v):
    return tuple(v) if isinstance(v, list) else v


def main(control):
    t0 = time.time()
    R = json.load(open(READ))
    cfg = RD.MODES["validation"]
    cdir = os.path.join(RD.NL.ROOT, "feat", f"read_lock2_validation_{R['code_sha256'][:12]}")
    if not os.path.isdir(cdir):
        raise SystemExit(f"the read's forecast cache is missing: {cdir}")
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    X = MP.extras(grid, cfg["last"])
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}}
    B = {"M": [M], "M9": [M], "MP": [M, X]}
    a4, dev2, _ = R2.choices()
    fam = R2.families(a4, dev2)["MPvsM"]
    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    masks = {"MPX": R2.mask(X)}
    fc = R2.Forecasts("validation", cfg, grid, T, B, {"M": cfg["start"], "M9": MP.START, "MP": MP.START}, {"MPX": X})
    fc.dir = cdir

    def cached(job):
        p = fc.path(job)
        if not os.path.exists(p):
            raise SystemExit(f"the read's forecast is missing: {p}")
        f = pd.read_pickle(p)
        if not f.index.equals(grid):
            raise SystemExit(f"{p}: not on the read's grid")
        return f

    out = {"note": "EXPLORATORY, after the lock-2 read; not registered; no verdict rests on it",
           "read_code_sha256": R["code_sha256"], "cells": {}}
    bad = []
    for key, c in R["families"]["MPvsM"].items():
        H, rep, kind = key.split("|")
        hp = hp_of(c["hp"])
        n = MK.HORIZONS[H]
        rows = R2.family_rows(fam, H, win, T, B, masks)
        y = T["btc"][H][rows]
        Hb = NEXT[H] if control else H
        jd = ("btc", Hb, "M9", "BENCH", kind, hp_of(R["families"]["MPvsM"][f"{Hb}|{rep}|{kind}"]["hp"]), 0)
        f0 = cached(jd)[rows]
        f1 = cached(("btc", H, "M9", rep, kind, hp, 0))[rows]
        r2b, r2c = EV.r2_oos(y.values, f0.values), EV.r2_oos(y.values, f1.values)
        per = {}
        for lab, a, b in cfg["periods"]:
            m = (y.index >= RD.ts(a)) & (y.index <= RD.ts(b))
            per[lab] = EV.r2_oos(y.values[m], f1.values[m]) - EV.r2_oos(y.values[m], f0.values[m])
        here = {"n": int(rows.sum()), "r2": r2c, "r2_bench": r2b, "gain": r2c - r2b,
                "sign_5bp": EV.sign_pnl(y, f1, n, 5), "sign_10bp": EV.sign_pnl(y, f1, n, 10),
                "long_share": float((f1 > 0).mean()), **{f"gain_{k}": v for k, v in per.items()}}
        rec = {"n": c["n"], "r2": c["r2"], "r2_bench": c["r2_bench"], "gain": c["gain"], "sign_5bp": c["sign_5bp"],
               "sign_10bp": c["sign_10bp"], "long_share": c["long_share"],
               **{f"gain_{k}": v for k, v in c["gain_by_period"].items()}}
        diff = {k: (here[k], rec[k]) for k in rec if abs(here[k] - rec[k]) > TOL}
        if diff:
            bad.append(f"{key}: {diff}")
            continue
        one = pd.Series(1.0, index=y.index)
        years = {lab: int(((y.index >= RD.ts(a)) & (y.index <= RD.ts(b))).sum()) for lab, a, b in cfg["periods"]}
        out["cells"][key] = {
            "hp": c["hp"], "n": here["n"], "rows_by_year": years, "gain": c["gain"],
            "cell_net_5bp": c["sign_5bp"], "cell_net_10bp": c["sign_10bp"], "cell_long_share": c["long_share"],
            "always_long_net_5bp": EV.sign_pnl(y, one, n, 5), "always_long_net_10bp": EV.sign_pnl(y, one, n, 10),
            "bench_net_5bp": EV.sign_pnl(y, f0, n, 5), "bench_net_10bp": EV.sign_pnl(y, f0, n, 10),
            "bench_long_share": float((f0 > 0).mean())}
        o = out["cells"][key]
        print(f"{key:16s} n {o['n']:6d} {years} | net/period at 5 bp: cell {1e4 * o['cell_net_5bp']:+7.2f} bp, "
              f"always long {1e4 * o['always_long_net_5bp']:+7.2f}, benchmark {1e4 * o['bench_net_5bp']:+7.2f} | long "
              f"{o['cell_long_share']:.1%} vs benchmark {o['bench_long_share']:.1%}", flush=True)
    if bad:
        raise SystemExit(f"recomputed numbers differ from the read's in {len(bad)} of 8 cells:\n" + "\n".join(bad))
    if control:
        raise SystemExit("control: every cell matched with another horizon's benchmark; the check has no power")
    json.dump(out, open(OUT, "w"), indent=1)
    print(f"all 8 cells equal READ2_validation.json to {TOL}; wrote {OUT} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main("--control" in sys.argv[1:])
