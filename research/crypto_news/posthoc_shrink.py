"""EXPLORATORY, written after the lock-1 validation read (2026-12-07). Not registered; no verdict rests on it.

Question: in the ridge cells of READ_validation.json where time-shifted (placebo) news gains about as much as aligned
news, how much of the cell's gain does the benchmark get on its own when it is fitted at the cell's penalty?

The registered comparison is M + A_k at the cell's penalty (its A4 or A6 choice) against M at M's own penalty. In
ridge the penalty also shrinks M's coefficients, so the two forecasts differ in that shrinkage as well as in the news
(A7 item 5 records the same mechanism for S5). For each cell listed below:
* gain_json: the cell's gain as READ_validation.json records it;
* gain_here: the same, recomputed here from the read's cached forecasts on the rows used here (a check that the rows
  and forecasts are the read's: it must equal gain_json);
* gain_shrink: R²(benchmark alone at the cell's penalty) − R²(benchmark at its own penalty), same rows;
* gain_same_penalty, cw_t_same_penalty, p_same_penalty: the cell against the benchmark at the cell's penalty
  (Clark–West one-sided, HAC lag H), i.e. what the news adds when the penalty is held equal.

Rows: inside the scored window, target defined, and every forecast used finite. The benchmark-alone forecasts at the
cell's penalty use no news; they are computed here with the read's own job code (read.Forecasts) and cached in a
directory of their own. The read's forecasts are only read.
Run: CRYPTO_DATA=… python3 -I research/crypto_news/posthoc_shrink.py  →  reports/research/crypto_news/POSTHOC_shrink.json
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import market as MK  # noqa: E402
import read as RD  # noqa: E402
import secondary as SE  # noqa: E402

LOCKED_CODE = "c841f29c03e0"                       # the read's forecast cache (READ_validation.json code_sha256)
CELLS = [("a4", "1h|A1|ridge"),
         ("S2_eth", "1h|A1|ridge"),
         ("S3_eth_residual", "1h|A1|ridge"),
         ("S3_eth_residual", "4h|A1|ridge"),
         ("S3_eth_residual", "4h|A3:loose|ridge"),
         ("S3_eth_residual", "4h|A3:tight|ridge"),
         ("S4_umap20", "1h|A2:umap20|ridge"),
         ("S4_umap5", "1h|A2:umap5|ridge")]
TARGET = {"a4": ("btc", "M"), "S2_eth": ("eth", "M_ETH"), "S3_eth_residual": ("res", "M_RES"),
          "S4_umap20": ("btc", "M"), "S4_umap5": ("btc", "M")}


def main():
    t0 = time.time()
    cfg = RD.MODES["validation"]
    R = json.load(open(os.path.join(RD.REP, "READ_validation.json")))
    if R["code_sha256"][:12] != LOCKED_CODE:
        raise SystemExit("READ_validation.json is not the read this check was written for")
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    E = SE.eth(cfg["start"], cfg["last"], grid)
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}, "eth": E["y_ETH"], "res": E["resid"]}
    B = {"M": [M], "M_ETH": [E["M_ETH"]], "M_RES": [E["M_RES"]]}
    new = RD.Forecasts("posthoc", cfg, grid, T, B, {}, {})
    vdir = os.path.join(RD.NL.ROOT, "feat", f"read_validation_{LOCKED_CODE}")
    vpath = (lambda job: os.path.join(vdir, os.path.basename(new.path(job))))  # noqa: E731

    def cached(job):
        p = vpath(job)
        if not os.path.exists(p):
            raise SystemExit(f"the read's forecast is missing: {p}")
        return pd.read_pickle(p)

    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    out = {"note": "EXPLORATORY, after the lock-1 read; not registered", "read_code_sha256": R["code_sha256"],
           "script_code_sha256": RD.code_hash(), "cells": {}}
    for tab, key in CELLS:
        H, rep, kind = key.split("|")
        target, bench = TARGET[tab]
        c = R["a4"][key] if tab == "a4" else R["secondary"][tab][key]
        hp, hp0 = c["hp"], c["hp_bench"]
        y = T[target][H]
        f0 = cached((target, H, bench, "BENCH", kind, hp0, 0))
        f1 = cached((target, H, bench, rep, kind, hp, 0))
        fs = new.get(target, H, bench, "BENCH", kind, hp, 0)
        rows = win & y.notna().values & np.isfinite(f0.values) & np.isfinite(f1.values) & np.isfinite(fs.values)
        yr = y.values[rows]
        r0, r1, rs = (EV.r2_oos(yr, f.values[rows]) for f in (f0, f1, fs))
        t, p, n = EV.clark_west(yr, fs.values[rows], f1.values[rows], MK.HORIZONS[H])
        o = {"hp": hp, "hp_bench": hp0, "n": int(rows.sum()), "n_json": c["n"], "gain_json": c["gain"],
             "gain_here": r1 - r0, "gain_shrink": rs - r0, "gain_same_penalty": r1 - rs, "cw_t_same_penalty": t,
             "p_same_penalty": p, "placebo_gain_json": c.get("placebo_gain"), "holm_p_json": c["holm_p"]}
        if o["n"] != o["n_json"] or abs(o["gain_here"] - o["gain_json"]) > 1e-12:
            raise SystemExit(f"{tab} {key}: rows or gain differ from the read's ({o})")
        out["cells"][f"{tab} {key}"] = o
        print(f"{tab:16s} {key:20s} penalty {hp} vs {hp0} | n {o['n']} | gain {o['gain_here']:+.6f} | bench alone at "
              f"{hp}: {o['gain_shrink']:+.6f} | cell vs that: {o['gain_same_penalty']:+.6f} CW t {t:+.2f} p {p:.4f}",
              flush=True)
    jp = os.path.join(RD.REP, "POSTHOC_shrink.json")
    json.dump(out, open(jp, "w"), indent=1)
    print("wrote", jp, round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
