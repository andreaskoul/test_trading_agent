"""Development choices for the lock-1 secondary families that need them (PREREG A6 §3: S1 and S5).

    python -I research/crypto_news/dev_secondary.py THETA     # -> reports/research/crypto_news/DEV_SECONDARY.json, .md

Development only (2020-01-01 .. 2021-12-31), as dev_models.py: training expands from 2020-01-01, monthly refits,
2021 scored, the ridge grid 10^-2 .. 10^5 and the A4 tree grid.
* S1, news alone (BTC log return): A_k alone for the seven A4 cell types; the choice minimises 2021 MSE on the rows
  where the target and all four primary representations are defined. Diagnostics: Clark-West and R² against the
  prevailing mean.
* S5, variance (log realised variance, forecast exp(f)·smearing): M and M + A_k for the seven cell types; the choice
  minimises 2021 mean QLIKE on the rows where the target, M and all four representations are defined.
  Diagnostics: QLIKE ratio and Diebold-Mariano against M.
The 2021 numbers are diagnostics on the window used for the choice: they are not evidence.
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
import dev_models as DM  # noqa: E402
import evaluate as EV  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402
import secondary as SE  # noqa: E402

REP = DM.REP
PRIMARY = ("A1", "A2:umap10", "A3:loose", "A3:tight")
CELLS = [("A1", "ridge"), ("A2:umap10", "trees"), ("A3:loose", "trees"), ("A3:tight", "trees"),
         ("A2:umap10", "ridge"), ("A3:loose", "ridge"), ("A3:tight", "ridge")]
GRID = {"ridge": DM.ALPHAS, "trees": DM.TREES_A4}


def main(theta):
    t0 = time.time()
    news = pd.read_pickle(os.path.join(NL.ROOT, "feat", f"dev_news_{theta}.pkl"))      # built by dev_models.py
    news = {k: news[k] for k in PRIMARY}
    M, Y = BD.build_market("BTCUSDT", DM.START, DM.END)
    for F in news.values():
        if not F.index.equals(M.index):
            raise SystemExit("input_defect: news and market grids differ")
    start = pd.Timestamp(DM.START, tz="UTC")
    cdir = os.path.join(NL.ROOT, "feat", f"dev_sec_{theta}")
    os.makedirs(cdir, exist_ok=True)

    def fit(tag, X, y, n, kind, link):
        p = os.path.join(cdir, f"{tag}_{kind}.pkl")
        if os.path.exists(p):
            return pd.read_pickle(p)
        P = EV.oos(X, y, n, kind, GRID[kind], DM.FIRST, DM.LAST, start, link=link)
        pd.to_pickle(P, p)
        return P

    res = {"theta": theta, "scored": [str(DM.FIRST), str(DM.LAST)], "train_start": DM.START,
           "grids": {k: [str(h) for h in v] for k, v in GRID.items()}, "S1": {}, "S5": {}}
    for H, n in MK.HORIZONS.items():
        y, rv = Y[H]
        win = M.index > DM.FIRST
        allnews = np.logical_and.reduce([news[r].notna().all(axis=1).values for r in PRIMARY])
        # S1: news alone against the prevailing mean
        rows = win & y.notna().values & allnews
        pm = EV.prevailing_mean(y, n, DM.FIRST, DM.LAST, start)[rows]
        yr = y[rows]
        for rep, kind in CELLS:
            t1 = time.time()
            P = fit(f"S1_{H}_{rep.replace(':', '-')}", news[rep], y, n, kind, "identity")
            mse = {str(h): float(((P.loc[rows, str(h)] - yr) ** 2).mean()) for h in GRID[kind]}
            best = min(GRID[kind], key=lambda h: mse[str(h)])
            f = P.loc[rows, str(best)]
            cw, p, nn = EV.clark_west(yr.values, pm.values, f.values, n)
            res["S1"][f"{H}|{rep}|{kind}"] = {
                "best": best, "mse": mse, "n": int(nn), "dev_r2": EV.r2_oos(yr.values, f.values),
                "dev_r2_pm": EV.r2_oos(yr.values, pm.values), "dev_cw": cw, "dev_cw_p": p,
                "dev_sign_5bp": EV.sign_pnl(yr, f, n, 5), "dev_sign_10bp": EV.sign_pnl(yr, f, n, 10),
                "seconds": round(time.time() - t1)}
            print("S1", H, rep, kind, best, round(time.time() - t1), "s", flush=True)
        # S5: log realised variance, M + A_k against M
        lrv = SE.log_rv(rv)
        rows = win & lrv.notna().values & M.notna().all(axis=1).values & allnews
        rvr = rv[rows].values
        best_M = {}
        for kind in ("ridge", "trees"):
            P = fit(f"S5_{H}_M", M, lrv, n, kind, "log_smear")
            ql = {str(h): float(EV.qlike(rvr, P.loc[rows, str(h)].values).mean()) for h in GRID[kind]}
            best_M[kind] = min(GRID[kind], key=lambda h: ql[str(h)])
            res["S5"][f"{H}|M|{kind}"] = {"best": best_M[kind], "qlike": ql, "n": int(rows.sum())}
            print("S5", H, "M", kind, best_M[kind], flush=True)
        for rep, kind in CELLS:
            t1 = time.time()
            X = pd.concat([M, news[rep]], axis=1)
            P = fit(f"S5_{H}_{rep.replace(':', '-')}", X, lrv, n, kind, "log_smear")
            ql = {str(h): float(EV.qlike(rvr, P.loc[rows, str(h)].values).mean()) for h in GRID[kind]}
            best = min(GRID[kind], key=lambda h: ql[str(h)])
            P0 = pd.read_pickle(os.path.join(cdir, f"S5_{H}_M_{kind}.pkl"))
            l0 = EV.qlike(rvr, P0.loc[rows, str(best_M[kind])].values)
            l1 = EV.qlike(rvr, P.loc[rows, str(best)].values)
            t, p1, p2, nn = EV.diebold_mariano(l0 - l1, n)
            res["S5"][f"{H}|{rep}|{kind}"] = {"best": best, "qlike": ql, "n": int(nn),
                                             "dev_qlike_ratio": float(l1.mean() / l0.mean()), "dev_dm_t": t,
                                             "dev_dm_p": p1, "seconds": round(time.time() - t1)}
            print("S5", H, rep, kind, best, round(time.time() - t1), "s", flush=True)
    json.dump(res, open(os.path.join(REP, "DEV_SECONDARY.json"), "w"), indent=1, default=str)
    L = ["# Development choices for the lock-1 secondary families (PREREG A6; 2020-21, scored 2021)", "",
         "The 2021 numbers are diagnostics on the window used for the choice; they are not evidence.", "",
         "## S1: news alone (BTC log return), against the prevailing mean (minimum 2021 MSE)", "",
         "| horizon | cell | chosen | rows | R² | R² of prevailing mean | CW t | sign 5 bp | 10 bp |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for k, c in res["S1"].items():
        H, rep, kind = k.split("|")
        L.append(f"| {H} | {rep} {kind} | {c['best']} | {c['n']:,} | {c['dev_r2']:.5f} | {c['dev_r2_pm']:.5f} | "
                 f"{c['dev_cw']:.2f} | {c['dev_sign_5bp'] * 1e4:.2f} bp | {c['dev_sign_10bp'] * 1e4:.2f} bp |")
    L += ["", "## S5: log realised variance, M + A_k against M (minimum 2021 mean QLIKE, smearing included)", "",
          "| horizon | model | chosen | rows | mean QLIKE | QLIKE ratio to M | DM t |", "|---|---|---|---:|---:|---:|---:|"]
    for k, c in res["S5"].items():
        H, rep, kind = k.split("|")
        q = c["qlike"][str(c["best"])]
        extra = f"{c['dev_qlike_ratio']:.4f} | {c['dev_dm_t']:.2f}" if "dev_dm_t" in c else " | "
        L.append(f"| {H} | {rep} {kind} | {c['best']} | {c['n']:,} | {q:.5f} | {extra} |")
    open(os.path.join(REP, "DEV_SECONDARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L), flush=True)
    print("total", round(time.time() - t0), "s")


if __name__ == "__main__":
    main(float(sys.argv[1]))
