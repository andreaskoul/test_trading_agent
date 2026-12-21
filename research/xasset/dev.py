"""xa-1 §6 development pass (open window): inner fit to 2021-07-01, inner evaluation 2021-07-02 .. 2021-12-31.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/dev.py

Chooses D's configuration (d x L grid, 3 seeds each, lowest mean multi-task loss on the inner evaluation span), fits
every model, evaluates every cell, and writes the power table (§7.3). Writes reports/research/xasset/DEV.json and
DEV.md, and the inner forecasts to <ROOT>/xasset/dev_preds.npz.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evalx as EV  # noqa: E402
import models as MD  # noqa: E402
import panel as PN  # noqa: E402
import study as SD  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset")
TAU = pd.Timestamp("2021-07-02", tz="UTC")
GRID = [{"d": 32, "L": 1}, {"d": 32, "L": 2}, {"d": 64, "L": 1}, {"d": 64, "L": 2}]
SUB = 2
READ_START, READ_END = pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2024-12-31 23:00", tz="UTC")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def n_read(cell):
    hours = int((READ_END - READ_START) / pd.Timedelta("1h")) + 1
    if "-vol-" in cell or cell.startswith("B-ret"):
        H = int(cell.split("-")[-1])
        return hours - H
    H = int(cell.split("-")[-1])
    return hours // H - (1 if H == 24 else 0)


def power_table(prim):
    rows = {}
    for c in SD.PRIMARY:
        stat, se, n_in = SD.stat_and_se(prim, c)
        nr = n_read(c)
        delta = 0.5 * stat
        se_read = se * np.sqrt(n_in / nr)
        P = float(stats.norm.cdf(delta / se_read - SD.Z_PROG)) if se_read > 0 else 0.0
        rows[c] = {"inner_stat": stat, "inner_se": se, "n_inner": n_in, "n_read": nr, "delta": delta,
                   "se_read": se_read, "mde_P50": SD.Z_PROG * se_read, "power": P, "confirmatory": P >= 0.5}
    return rows


def main():
    import torch
    torch.set_num_threads(4)
    t0 = time.time()
    P = PN.build(str(PN.DEC_START.date()), "2021-12-31")
    D = MD.assemble(P)
    dec = pd.DatetimeIndex(D["dec"])
    tr = EV.train_mask(dec, TAU, PN.DEC_START)
    ev_idx = np.where(dec >= TAU)[0]
    tr_idx = np.where(tr)[0]
    fit_b, stop_b = EV.es_split(dec[tr_idx])
    fit_rows, stop_rows = tr_idx[fit_b], tr_idx[stop_b]
    log(f"rows {len(dec)}; train {tr.sum()} (fit {len(fit_rows)}, stop {len(stop_rows)}); inner eval {len(ev_idx)}")
    # buckets: centroids on the inner-fit decisions
    k_tr = np.unique(D["k"][tr])
    B = MD.fit_buckets(P["f"]["S"][k_tr])
    # D grid
    grid, models_by_cfg = [], {}
    for cfg in GRID:
        mods, losses = [], []
        for s in range(3):
            log(f"grid {cfg} seed {s}")
            m = MD.fit_d(D, fit_rows, stop_rows, cfg, seed=s, sub=SUB)
            T = MD.DTask(D, ev_idx, m["sx"], m["sm"], m["tstats"])
            losses.append(MD.eval_loss(m["net"], T, __import__("torch")))
            mods.append(m)
        grid.append({"cfg": cfg, "eval_loss": losses, "mean": float(np.mean(losses)),
                     "epochs": [m["epochs"] for m in mods], "stop_loss": [m["stop_loss"] for m in mods]})
        models_by_cfg[json.dumps(cfg)] = mods
        log(f"grid {cfg}: mean inner loss {np.mean(losses):.5f}")
    best = min(grid, key=lambda g: g["mean"])
    cfg = best["cfg"]
    log(f"chosen {cfg}")
    preds, meta = SD.fit_predict(D, TAU, ev_idx, cfg, B, sub=SUB, log=log,
                                 d_models={"D": models_by_cfg[json.dumps(cfg)]})
    prim, sec = SD.evaluate(D, ev_idx, preds, B)
    pw = power_table(prim)
    p = SD.primary_p(prim)
    out = {"tau": str(TAU), "sub": SUB, "grid": grid, "chosen": cfg, "buckets": {k: v.tolist() for k, v in B.items()},
           "meta": meta, "primary": strip(prim), "secondary": strip(sec), "primary_p": p,
           "conditions": SD.conditions(prim), "power": pw, "seconds": round(time.time() - t0)}
    os.makedirs(REP, exist_ok=True)
    json.dump(out, open(os.path.join(REP, "DEV.json"), "w"), indent=1, default=float)
    np.savez(os.path.join(PN.XDIR, "dev_preds.npz"), ev_idx=ev_idx,
             **{f"{n}__{k}": v for n, d in preds.items() for k, v in d.items() if isinstance(v, np.ndarray)})
    write_md(out)
    log("done", out["seconds"], "s")


def strip(d):
    """JSON-ready copy without pandas objects."""
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items() if not isinstance(v, (pd.DataFrame, pd.Series))}
    if isinstance(d, (list, tuple)):
        return [strip(v) for v in d]
    if isinstance(d, (np.floating, np.integer)):
        return d.item()
    if isinstance(d, np.bool_):
        return bool(d)
    return d


def write_md(o):
    L = ["# xa-1 development pass (open window, 2020-02 – 2021-12)", "",
         f"Written by `research/xasset/dev.py`. Inner fit: decisions to {o['tau'][:10]} less 24 h; inner evaluation: "
         f"{o['tau'][:10]} – 2021-12-31. D trained on every {o['sub']}nd decision time. Development numbers are leads, "
         "not evidence (RESEARCH_STATE §1 rule 4).", "",
         "## D configuration (grid, 3 seeds each; inner-evaluation multi-task loss)", "",
         "| d | L | loss (seeds) | mean | epochs |", "|---:|---:|---|---:|---|"]
    for g in o["grid"]:
        L.append(f"| {g['cfg']['d']} | {g['cfg']['L']} | {', '.join(f'{x:.5f}' for x in g['eval_loss'])} | "
                 f"{g['mean']:.5f} | {g['epochs']} |")
    L += ["", f"Chosen: d = {o['chosen']['d']}, L = {o['chosen']['L']}.", "",
          "## Primary cells on the inner evaluation span", "",
          "| cell | statistic | NW se | t | one-sided p | conditions | power on 2022–24 | confirmatory |",
          "|---|---:|---:|---:|---:|---|---:|---|"]
    for c in SD.PRIMARY:
        pw = o["power"][c]
        cond = ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in o["conditions"][c].items())
        L.append(f"| {c} | {pw['inner_stat']:.6g} | {pw['inner_se']:.3g} | {pw['inner_stat'] / pw['inner_se']:.2f} | "
                 f"{o['primary_p'][c]:.4f} | {cond} | {pw['power']:.3f} | {'yes' if pw['confirmatory'] else 'no'} |")
    L += ["", "Volatility statistic: mean over decision times of the cross-coin mean QLIKE(V0) − QLIKE(model) (> 0: "
          "the model is better). D-ret: mean net per period of the E1 book at 7 bp per side. B-ret: Clark–West "
          "adjusted loss difference.", "", "### Volatility cells: QLIKE ratio (model / V0)", ""]
    for c in SD.PRIMARY[:6]:
        L.append(f"* {c}: ratio {o['primary'][c]['ratio']:.4f}; by year {o['primary'][c]['years']}")
    L += ["", "### Return cells", ""]
    for c in ("D-ret-4", "D-ret-24"):
        x = o["primary"][c]
        L.append(f"* {c}: rank IC {x['ic']['mean']:.4f} (t {x['ic']['t']:.2f}); book at 7 bp: net "
                 f"{x['book']['hL']['mean_net'] * 1e4:.2f} bp per period (gross {x['book']['hL']['mean_gross'] * 1e4:.2f},"
                 f" turnover {x['book']['hL']['turnover']:.2f}); at 10 bp: net {x['book']['hR']['mean_net'] * 1e4:.2f} bp")
    for c in ("B-ret-4", "B-ret-24"):
        x = o["primary"][c]
        L.append(f"* {c}: R² gain {x['cw']['r2_gain']:.5f}, CW t {x['cw']['t']:.2f}; timing net at 10 bp "
                 f"{x['books']['hR']['timing_net'] * 1e4:.2f} bp vs long {x['books']['hR']['long_net'] * 1e4:.2f} bp")
    L += ["", "## Secondary (measurement)", ""]
    for k, v in o["secondary"].items():
        if "ratio" in v:
            L.append(f"* {k}: statistic {v['mean']:.6g}, t {v['t']:.2f}, ratio {v['ratio']:.4f}")
        elif "ic" in v:
            L.append(f"* {k}: IC {v['ic']['mean']:.4f} (t {v['ic']['t']:.2f}); net at 7 bp "
                     f"{v['book']['hL']['mean_net'] * 1e4:.2f} bp, at 10 bp {v['book']['hR']['mean_net'] * 1e4:.2f} bp")
        elif "mean" in v:
            L.append(f"* {k}: {v['mean'] * 1e4:.2f} bp per period, t {v['t']:.2f}")
        elif "cw" in v:
            L.append(f"* {k}: R² gain {v['cw']['r2_gain']:.5f}, CW t {v['cw']['t']:.2f}")
    L += ["", f"Run time {o['seconds']} s."]
    open(os.path.join(REP, "DEV.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
