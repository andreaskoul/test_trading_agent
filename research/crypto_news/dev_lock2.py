"""Development choices for lock 2 (PREREG_crypto_news.md A6 §4, A8, A9). Development window only (2020-01-01 ..
2021-12-31; the guard refuses anything later); no validation-window value is read.

    CRYPTO_DATA=... python -I research/crypto_news/dev_lock2.py     # -> reports/research/crypto_news/DEV_LOCK2.json, .md

1. W = 30 days. The A3-loose state with a 30-day window on the development grid (build.grid, cached for build_news);
   its novelty threshold is the 0.95 quantile of 'far' over the flow headlines available after 2020-01-01 (the rule of
   §3, as dev_state.py applies it for W = 7).
2. Hyper-parameters by the registered rule (minimum 2021 MSE over the ridge grid 10^-2 .. 10^5 and the A4 tree grid;
   expanding window, monthly refits, 2021 scored):
   * W30: M + A3-loose(W = 30), trees and ridge, four horizons; trained from 2020-01-01; rows where the target, M and
     the W = 30 features are defined.
   * M+: M plus the ten futures columns (mplus.py), trees and ridge, four horizons; and M+ + A_k for the seven A4 cell
     types (A_k of the registered stream, L = 30, the union); both trained from 2020-09-01, on the rows where the
     target, M+ and all four primary representations are defined.
3. Expected headline counts for the archive subsets of lock 2 (the quality gate's reference, as the plan's §2 table
   is for the union): unique titles by year of availability (L = 30), exact duplicates kept once at their earliest
   availability. The same count over the union must reproduce §2's table, which checks the counting rule.
Diagnostics (not evidence; this is the window of the choice): R² of each chosen cell and of its A8 benchmark (the
benchmark with the cell's hyper-parameters), and the Clark-West t between them.
"""
import json
import multiprocessing as mp
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import dev_models as DM  # noqa: E402
import evaluate as EV  # noqa: E402
import market as MK  # noqa: E402
import mplus as MP  # noqa: E402
import news_load as NL  # noqa: E402
import stream as STR  # noqa: E402

REP = DM.REP
THETA = 0.94
W30 = 30
PRIMARY = ("A1", "A2:umap10", "A3:loose", "A3:tight")
A4_CELLS = [("A1", "ridge"), ("A2:umap10", "trees"), ("A3:loose", "trees"), ("A3:tight", "trees"),
            ("A2:umap10", "ridge"), ("A3:loose", "ridge"), ("A3:tight", "ridge")]
GRID = {"ridge": DM.ALPHAS, "trees": DM.TREES_A4}
DEV_START = pd.Timestamp(DM.START, tz="UTC")
DEV_END = pd.Timestamp(DM.END, tz="UTC")
SUBSETS = {"noCC": ("cryptovision", "cryptopanic", "katelabs"), "CV": ("cryptovision",)}
CDIR = os.path.join(NL.ROOT, "feat", "dev_lock2")
_X = {}


def w30_state():
    """The W = 30 loose state on the development grid and its novelty threshold (dev_state.run with W = 30)."""
    st, X = STR.stream(30, until=DEV_END)
    keep = st[st["dup_sim"] < THETA].reset_index(drop=True)
    V = X[keep["row"].values]
    axes = np.load(os.path.join(NL.ROOT, "models", "g11_axes.npy"))
    T = BD.grid(DEV_START, DEV_END)
    t0 = time.time()
    S, F = BD.state_run(keep, V, T, "loose", axes, BD.tag(THETA, 30, T, keep, W30), W_days=W30)
    S = S.loc[S.index > DEV_START]
    F = F.loc[(keep["avail"].iloc[F["idx"].values] > DEV_START).values]
    return {"theta": THETA, "W_days": W30, "taus": int(len(S)), "undefined_states": int(S["G1_keff"].isna().sum()),
            "flow_headlines": int(len(F)), "q95_far": round(float(np.quantile(F["far"].values, 0.95)), 6),
            "seconds": round(time.time() - t0), "nodes_median": float(S["n_nodes"].median()),
            "k_median": float(S["k"].median())}


def title_counts():
    """Unique titles by year of availability (L = 30) for the union and each subset (counts only, no content)."""
    d = NL.load_all()
    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)].copy()
    d["avail"] = STR.availability(d, 30)
    out = {}
    for name, arch in [("union", STR.ARCHIVES)] + list(SUBSETS.items()):
        s = d[d["archive"].isin(arch)].sort_values(["avail", "archive", "key"]).drop_duplicates("key", keep="first")
        y = s["avail"].dt.year
        out[name] = {str(k): int(v) for k, v in y[(y >= 2019) & (y <= 2026)].value_counts().sort_index().items()}
    return out


def _fit(job):
    name, kind, H, start = job
    p = os.path.join(CDIR, f"{name.replace(':', '-')}_{H}_{kind}.pkl")
    if not os.path.exists(p):
        X, y = _X[name], _X["y"][H]
        P = EV.oos(X, y, MK.HORIZONS[H], kind, GRID[kind], DM.FIRST, DM.LAST, start)
        pd.to_pickle(P, p + ".tmp")
        os.replace(p + ".tmp", p)
    return job


def _init():
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)


def main():
    t0 = time.time()
    os.makedirs(CDIR, exist_ok=True)
    res = {"theta": THETA, "scored": [str(DM.FIRST), str(DM.LAST)], "grids": {k: [str(h) for h in v] for k, v in
                                                                              GRID.items()}}
    res["W30_state"] = w30_state()
    q95 = res["W30_state"]["q95_far"]
    print("W30 state", res["W30_state"], round(time.time() - t0), "s", flush=True)
    res["titles"] = title_counts()
    print("titles", res["titles"], flush=True)
    wc = os.path.join(CDIR, "w30_news.pkl")
    if not os.path.exists(wc):
        F = BD.build_news(THETA, DM.START, DM.END, q95={"loose": q95}, cadences=("loose",), maps=(), with_a1=False,
                          W_days=W30)["A3:loose"]
        pd.to_pickle(F, wc)
    W = pd.read_pickle(wc)
    news = pd.read_pickle(os.path.join(NL.ROOT, "feat", f"dev_news_{THETA}.pkl"))       # built by dev_models.py
    M, Y = BD.build_market("BTCUSDT", DM.START, DM.END)
    for F in [W] + [news[r] for r in PRIMARY]:
        if not F.index.equals(M.index):
            raise SystemExit("input_defect: news and market grids differ")
    E = MP.extras(M.index, DM.END)
    MPF = pd.concat([M, E], axis=1)
    res["mplus_defined_2021"] = {c: float(E.loc[E.index > DM.FIRST, c].notna().mean()) for c in E.columns}
    _X.update({"y": {H: Y[H][0] for H in MK.HORIZONS}, "W30": pd.concat([M, W], axis=1), "MP": MPF, "M9": M})
    for rep in PRIMARY:
        _X[f"MP+{rep}"] = pd.concat([MPF, news[rep]], axis=1)
    jobs = []
    for H in MK.HORIZONS:
        for kind in ("ridge", "trees"):
            jobs += [("W30", kind, H, DEV_START), ("MP", kind, H, MP.START), ("M9", kind, H, MP.START)]
        jobs += [(f"MP+{rep}", kind, H, MP.START) for rep, kind in A4_CELLS]
    heavy = [j for j in jobs if j[0] == "MP+A1"]
    for j in heavy:                                                  # A1: one at a time, all BLAS threads
        t1 = time.time()
        _fit(j)
        print("fit", j[:3], round(time.time() - t1), "s", flush=True)
    rest = [j for j in jobs if j[0] != "MP+A1"]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork"), initializer=_init) as ex:
        for j in ex.map(_fit, rest, chunksize=1):
            print("fit", j[:3], round(time.time() - t0), "s", flush=True)
    load = lambda name, H, kind: pd.read_pickle(os.path.join(CDIR, f"{name.replace(':', '-')}_{H}_{kind}.pkl"))  # noqa: E731
    res["W30"], res["MP"], res["MPplus"] = {}, {}, {}
    allnews = np.logical_and.reduce([news[r].notna().all(axis=1).values for r in PRIMARY])
    for H, n in MK.HORIZONS.items():
        y = Y[H][0]
        win = (M.index > DM.FIRST) & y.notna().values
        rw = win & M.notna().all(axis=1).values & W.notna().all(axis=1).values
        rm = win & MPF.notna().all(axis=1).values & allnews
        for kind in ("ridge", "trees"):
            ref = pd.read_pickle(os.path.join(NL.ROOT, "feat", f"dev_oos_{THETA}",
                                              f"{H}_M_{kind}{'_a4' if kind == 'trees' else ''}.pkl"))
            specs = [("W30", f"{H}|A3:loose|{kind}", load("W30", H, kind), ref, rw),
                     ("MP", f"{H}|MP|{kind}", load("MP", H, kind), load("M9", H, kind), rm)]
            specs += [("MPplus", f"{H}|{rep}|{kind}", load(f"MP+{rep}", H, kind), load("MP", H, kind), rm)
                      for rep, k in A4_CELLS if k == kind]
            for tab, key, P, P0, rows in specs:
                yr = y[rows]
                mse = {str(h): float(((P.loc[rows, str(h)] - yr) ** 2).mean()) for h in GRID[kind]}
                best = min(GRID[kind], key=lambda h: mse[str(h)])
                f1, f0 = P.loc[rows, str(best)].values, P0.loc[rows, str(best)].values
                cw, p, nn = EV.clark_west(yr.values, f0, f1, n)
                res[tab][key] = {"best": best, "mse": mse, "n": int(nn), "dev_r2": EV.r2_oos(yr.values, f1),
                                 "dev_r2_bench_same_hp": EV.r2_oos(yr.values, f0), "dev_cw_same_hp": cw,
                                 "dev_cw_p": p}
                print(tab, key, best, flush=True)
    res["seconds"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(REP, "DEV_LOCK2.json"), "w"), indent=1, default=str)
    write_md(res)
    print("total", res["seconds"], "s")


def write_md(res):
    s = res["W30_state"]
    L = ["# Development choices for lock 2 (PREREG A6 §4, A8; 2020-21, scored 2021)", "",
         "Written by `research/crypto_news/dev_lock2.py`. The 2021 numbers are diagnostics on the window used for the "
         "choice; they are not evidence.", "",
         "## W = 30 days: the A3-loose state", "",
         f"{s['taus']:,} states over 2020–21 ({s['undefined_states']} undefined), median {s['nodes_median']:.0f} "
         f"headlines and {s['k_median']:.0f} clusters per state; {s['flow_headlines']:,} flow headlines; novelty "
         f"threshold q95 of 'far' = **{s['q95_far']}**.", "",
         "## Expected headline counts (unique titles by year of availability, L = 30)", "",
         "| stream | " + " | ".join(res["titles"]["union"]) + " |", "|---|" + "---:|" * len(res["titles"]["union"])]
    for k, v in res["titles"].items():
        L.append(f"| {k} | " + " | ".join(f"{v.get(y, 0):,}" for y in res["titles"]["union"]) + " |")
    L += ["", "M+ columns defined over 2021 (share of candles): " +
          ", ".join(f"{c} {v:.4f}" for c, v in res["mplus_defined_2021"].items()) + ".", ""]
    for tab, title in (("W30", "W = 30: M + A3-loose(W30) (trained from 2020-01-01)"),
                       ("MP", "M+ (trained from 2020-09-01); benchmark M from 2020-09-01 at the same hyper-parameter"),
                       ("MPplus", "M+ + A_k (trained from 2020-09-01); benchmark M+ at the same hyper-parameter")):
        L += [f"## {title}", "", "| horizon | cell | chosen | rows | R² | R² of benchmark, same hp | CW t |",
              "|---|---|---|---:|---:|---:|---:|"]
        for k, c in res[tab].items():
            H, rep, kind = k.split("|")
            L.append(f"| {H} | {rep} {kind} | {c['best']} | {c['n']:,} | {c['dev_r2']:.5f} | "
                     f"{c['dev_r2_bench_same_hp']:.5f} | {c['dev_cw_same_hp']:.2f} |")
        L.append("")
    open(os.path.join(REP, "DEV_LOCK2.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L), flush=True)


if __name__ == "__main__":
    main()
