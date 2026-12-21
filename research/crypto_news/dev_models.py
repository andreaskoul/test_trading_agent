"""Hyper-parameter choice on the development window (PREREG_crypto_news.md §5, 'Fitting').

    python -I research/crypto_news/dev_models.py THETA      # -> reports/research/crypto_news/DEV_MODELS.json, .md
    python -I research/crypto_news/dev_models.py THETA a4   # PREREG A4: tree rounds from 10 -> DEV_MODELS_A4.json, .md

Development only (2020-01-01 .. 2021-12-31; the guard refuses anything later). Training expands from 2020-01-01,
refits monthly; forecasts for 2021-01 .. 2021-12 are scored. For each horizon, every model is scored on the
common rows where the target, M and every representation are defined. The chosen hyper-parameter is the one with
the smallest out-of-sample MSE over 2021, separately for M (ridge), M (trees) and each M + A_k. The 2021 numbers
shown (R², Clark–West) are development diagnostics on the window used for the choice: they are not evidence.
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
import news_load as NL  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "crypto_news")
START, END = "2020-01-01", "2021-12-31 23:59:59"
FIRST, LAST = pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
ALPHAS = [10.0 ** k for k in range(-2, 6)]
TREES = [(d, r) for d in (3, 5) for r in (50, 100, 200, 400, 800)]
TREES_A4 = [(d, r) for d in (3, 5) for r in (10, 20, 50, 100, 200, 400, 800)]   # PREREG A4: floor lowered to 10
MAPS = ("umap10", "umap5", "umap20", "pca10")
TREES_SKIP = ("A1",)                         # primary: ridge for A1, trees for A2 and A3; ridge on A2/A3 is secondary


def main(theta, a4=False):
    trees, sfx = (TREES_A4, "_A4") if a4 else (TREES, "")
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(REP, "DEV_STATE.json"))).items()}
    t0 = time.time()
    cache = os.path.join(NL.ROOT, "feat", f"dev_news_{theta}.pkl")
    if os.path.exists(cache):
        news = pd.read_pickle(cache)
    else:
        news = BD.build_news(theta, START, END, q95=q95, maps=MAPS)
        pd.to_pickle(news, cache)
    print("news built", {k: v.shape for k, v in news.items()}, round(time.time() - t0), flush=True)
    M, Y = BD.build_market("BTCUSDT", START, END)
    cdir = os.path.join(NL.ROOT, "feat", f"dev_oos_{theta}")      # forecasts per cell, so a restart resumes
    os.makedirs(cdir, exist_ok=True)
    res = {"theta": theta, "a4": a4, "trees_grid": trees, "q95": q95, "scored": [str(FIRST), str(LAST)], "train_start": START, "cells": {}}
    for H, n in MK.HORIZONS.items():
        y = Y[H][0]
        common = y.notna() & M.notna().all(1)
        for k, F in news.items():
            common &= F.reindex(M.index).notna().all(1)
        common &= (M.index > FIRST)
        for kind, hps in (("ridge", ALPHAS), ("trees", trees)):
            reps = {"M": M}
            reps.update({k: pd.concat([M, F.reindex(M.index)], axis=1) for k, F in news.items()
                         if kind == "ridge" or k.split(":")[0] not in TREES_SKIP})
            fc = {}
            for name, X in reps.items():
                t1 = time.time()
                cpath = os.path.join(cdir, f"{H}_{name.replace(':', '-')}_{kind}{'_a4' if a4 and kind == 'trees' else ''}.pkl")
                if os.path.exists(cpath):
                    P = pd.read_pickle(cpath)
                else:
                    P = EV.oos(X, y, n, kind, hps, FIRST, LAST, pd.Timestamp(START, tz="UTC"))
                    pd.to_pickle(P, cpath)
                mse = {str(h): float(((P.loc[common, str(h)] - y[common]) ** 2).mean()) for h in hps}
                best = min(hps, key=lambda h: mse[str(h)])
                fc[name] = P.loc[common, str(best)].values
                res["cells"][f"{H}|{name}|{kind}"] = {"mse": mse, "best": best, "n": int(common.sum()),
                                                     "seconds": round(time.time() - t1)}
                print(H, name, kind, best, round(time.time() - t1), flush=True)
            yy = y[common].values
            ys, idx = y[common], y.index[common]       # sign strategy on the time grid (gaps are flat)
            for name in reps:
                if name == "M":
                    continue
                cw, p, nn = EV.clark_west(yy, fc["M"], fc[name], n)
                c = res["cells"][f"{H}|{name}|{kind}"]
                c.update({"dev_r2_vs_zero": EV.r2_oos(yy, fc[name]), "dev_r2_M": EV.r2_oos(yy, fc["M"]),
                          "dev_cw": cw, "dev_cw_p": p,
                          "dev_sign_5bp": EV.sign_pnl(ys, pd.Series(fc[name], idx), n, 5),
                          "dev_sign_10bp": EV.sign_pnl(ys, pd.Series(fc[name], idx), n, 10)})
    json.dump(res, open(os.path.join(REP, f"DEV_MODELS{sfx}.json"), "w"), indent=1, default=str)
    L = [f"# Hyper-parameters chosen on the development window (2020-21; scored 2021){' — PREREG A4 tree grid' if a4 else ''}", "",
         "The 2021 numbers are diagnostics on the window used for the choice; they are not evidence.", "",
         "| horizon | model | kind | chosen | rows | R² (vs 0) | R² of M | CW t | sign net 5 bp | 10 bp |",
         "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for key, c in res["cells"].items():
        H, name, kind = key.split("|")
        f = lambda k, fmt: format(c[k], fmt) if k in c else ""  # noqa: E731
        L.append(f"| {H} | {name} | {kind} | {c['best']} | {c['n']:,} | {f('dev_r2_vs_zero', '.5f')} | "
                 f"{f('dev_r2_M', '.5f')} | {f('dev_cw', '.2f')} | {f('dev_sign_5bp', '.6f')} | {f('dev_sign_10bp', '.6f')} |")
    open(os.path.join(REP, f"DEV_MODELS{sfx}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(float(sys.argv[1]), a4=len(sys.argv) > 2 and sys.argv[2] == "a4")
