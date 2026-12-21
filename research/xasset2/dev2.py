"""xa-2 §6.2 inner evaluation, in the open window (PREREG_xasset2.md §5–§7, amendment A5).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/dev2.py

Refuses until xa-1's read record (reports/research/xasset/READ_validation.json) is in HEAD (§6.2; A5 item 5).

* Annual refits on 2022-01-01, 2023-01-01 and 2024-01-01. Each is fitted on the decisions from the start (the first
  universe month) to the refit time less 24 h, and forecasts the calendar year that starts at it (A5 items 1 and 4).
* D-P's configuration: the d x L grid, seeds 0-2 at each refit, the lowest mean of the nine inner losses (A5 item 1).
* Every model of §5 at each refit (study2.fit_predict), the grid's seeds reused (A5 item 2).
* B's centroids on the decision times of the first refit's training span, frozen (A5 item 3).
* The cells on the pooled forecasts, and the power table (§7.3, A5 item 4).

Writes reports/research/xasset2/DEV2.json and DEV2.md, and the inner forecasts to <ROOT>/xasset2/dev2_preds.npz.
Fitted grid networks and each refit's forecasts are cached under <ROOT>/xasset2/dev2_<code sha> (a restart resumes;
a change of code or input manifest starts a new cache).
"""
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import evalx as EV  # noqa: E402  (xa-1)
import models as MD  # noqa: E402  (xa-1)
import models2 as M2  # noqa: E402
import panel2 as P2  # noqa: E402
import study2 as S2  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
XA1_READ = "reports/research/xasset/READ_validation.json"
REFITS = [pd.Timestamp(f"{y}-01-01", tz="UTC") for y in (2022, 2023, 2024)]
INNER_END = pd.Timestamp("2024-12-31 23:00", tz="UTC")             # the last decision time of the open window
GRID = [{"d": 32, "L": 1}, {"d": 32, "L": 2}, {"d": 64, "L": 1}, {"d": 64, "L": 2}]   # A5 item 1: tie order
GRID_SEEDS = 3
TEST_START, TEST_END = pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2026-11-30 23:00", tz="UTC")
# §2.4, the archives' date ranges: the union is live through 2025-12-03 (CryptoPanic's end; every archive is live in
# December 2024), and katelabs covers 2026-02-01 .. 2026-04-30.
LIVE = [("2024-12-01", "2025-12-03"), ("2026-02-01", "2026-04-30")]
NEWS = os.path.join(P2.XDIR, "news", "20200101_20241231")
NEWS_NOCC = os.path.join(P2.XDIR, "news", "20200101_20241231_nocc")
CODE = [os.path.join(HERE, f) for f in ("dev2.py", "study2.py", "models2.py", "panel2.py", "hourly2.py", "window.py")] + \
       [os.path.join(os.path.dirname(HERE), "xasset", f) for f in ("evalx.py", "models.py", "study.py", "panel.py",
                                                                  "hourly.py")]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def committed(path):
    return subprocess.run(["git", "-C", REPO, "cat-file", "-e", f"HEAD:{path}"], capture_output=True).returncode == 0


def sha_files(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(open(p, "rb").read())
    return h.hexdigest()


def inputs_sha():
    """The code, the hourly and universe records and the news manifests: the cache key."""
    recs = [os.path.join(P2.XDIR, f) for f in sorted(os.listdir(P2.XDIR)) if f.startswith(("hourly_manifest",
                                                                                            "universe_2"))]
    news = [os.path.join(d, "manifest.json") for d in (NEWS, NEWS_NOCC)]
    return sha_files(CODE + recs + news)


# ---------------------------------------------------------------- §7.3 power inputs (A5 item 4)

def covered_share():
    """The share of the test window's UTC days whose 7 previous days all lie inside an archive's date range (§2.4)."""
    days = pd.date_range(TEST_START, TEST_END.normalize(), freq="D")
    live = pd.DatetimeIndex([], tz="UTC")
    for a, b in LIVE:
        live = live.union(pd.date_range(pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC"), freq="D"))
    ok = np.ones(len(days), bool)
    for i in range(1, 8):
        ok &= (days - pd.Timedelta(days=i)).isin(live)
    return {"share": float(ok.mean()), "covered_days": int(ok.sum()), "days": int(len(days))}


def n_test(cell):
    """xa-1's n_read on the test window: volatility and B-ret cells use the hours less H; E1 cells the H-hour periods."""
    hours = int((TEST_END - TEST_START) / pd.Timedelta("1h")) + 1
    H = int(cell.split("-")[-1])
    if "-vol-" in cell or cell.startswith("B-ret"):
        return hours - H
    return hours // H - (1 if H == 24 else 0)


def power_table(prim, share):
    rows = {}
    for c in S2.PRIMARY:
        stat, se, n_in = S2.stat_and_se(prim, c)
        nt = n_test(c)
        if c.startswith("N-"):
            nt = int(round(nt * share))
        delta = 0.5 * stat
        se_t = se * np.sqrt(n_in / nt)
        P = float(stats.norm.cdf(delta / se_t - S2.Z_PROG)) if se_t > 0 else 0.0
        rows[c] = {"inner_stat": stat, "inner_se": se, "n_inner": int(n_in), "n_test": nt, "delta": delta,
                   "se_test": se_t, "mde_P50": S2.Z_PROG * se_t, "power": P, "confirmatory": P >= 0.5}
    return rows


# ---------------------------------------------------------------- the grid (A5 item 1)

def freeze(m):
    """A fitted network for the cache: xa-1's network class is local to build_net, so the weights are kept."""
    z = {k: v for k, v in m.items() if k != "net"}
    z["state"] = {k: v.detach().cpu().clone() for k, v in m["net"].state_dict().items()}
    return z


def thaw(z):
    st = z["state"]
    fx, fm, seq_c = st["mx.0.weight"].shape[1], st["mm.0.weight"].shape[1], st["conv.0.weight"].shape[1]
    net = MD.build_net(fx, fm, z["cfg"]["d"], z["cfg"]["L"], seq_c=seq_c)
    net.load_state_dict(st)
    net.eval()
    m = {k: v for k, v in z.items() if k != "state"}
    m["net"] = net
    return m


def grid_fit(D, dec, dec_start, spans, cache):
    import torch
    grid, chosen_mods = [], {}
    for cfg in GRID:
        losses, epochs, stop, mods = [], [], [], {}
        for r, tau in enumerate(REFITS):
            tr_idx = np.where(EV.train_mask(dec, tau, dec_start))[0]
            f_rows, s_rows = S2.split(dec, tr_idx)
            mods[r] = []
            for s in range(GRID_SEEDS):
                f = os.path.join(cache, f"grid_d{cfg['d']}_L{cfg['L']}_{tau.date()}_s{s}.pkl")
                if os.path.exists(f):
                    z, loss = pickle.load(open(f, "rb"))
                    m = thaw(z)
                    log(f"grid {cfg} {tau.date()} seed {s}: cached, inner loss {loss:.5f}")
                else:
                    t1 = time.time()
                    m = M2.fit_d(D, f_rows, s_rows, cfg, seed=s, arm="P")
                    T = M2.DTask(D, spans[r], m["inp"], m["tstats"])
                    loss = float(MD.eval_loss(m["net"], T, torch))
                    pickle.dump((freeze(m), loss), open(f + ".tmp", "wb"))
                    os.replace(f + ".tmp", f)
                    log(f"grid {cfg} {tau.date()} seed {s}: inner loss {loss:.5f}, {m['epochs']} epochs, "
                        f"{time.time() - t1:.0f} s")
                losses.append(loss)
                epochs.append(m["epochs"])
                stop.append(float(m["stop_loss"]))
                mods[r].append(m)
        grid.append({"cfg": cfg, "inner_loss": losses, "mean": float(np.mean(losses)), "epochs": epochs,
                     "stop_loss": stop, "order": "refit-major: (2022 s0..s2, 2023 s0..s2, 2024 s0..s2)"})
        chosen_mods[json.dumps(cfg)] = mods
        log(f"grid {cfg}: mean inner loss {np.mean(losses):.5f}")
    cfg = choose(grid)
    return grid, cfg, chosen_mods[json.dumps(cfg)]


def choose(grid):
    """A5 item 1: the lowest mean of a configuration's nine inner losses; min keeps the first of equal means, which is
    the A5 tie order (the order of GRID)."""
    return min(grid, key=lambda g: float(np.mean(g["inner_loss"])))["cfg"]


# ---------------------------------------------------------------- main

def main():
    if not committed(XA1_READ):
        raise SystemExit(f"refused: xa-1's read record {XA1_READ} is not committed (PREREG §6.2, A5 item 5)")
    for d in (NEWS, NEWS_NOCC):
        if not os.path.exists(os.path.join(d, "manifest.json")):
            raise SystemExit(f"input_defect: news run {d} has no manifest")
    import torch
    torch.set_num_threads(4)
    t0 = time.time()
    uni, _ = P2.load_universe()
    dec_start = pd.Timestamp(min(uni) + "-01", tz="UTC")
    cache = os.path.join(P2.XDIR, f"dev2_{inputs_sha()[:12]}")
    os.makedirs(cache, exist_ok=True)
    log(f"decisions from {dec_start.date()}; cache {cache}")
    P = P2.build(str(dec_start.date()), "2024-12-31")
    news = M2.load_news(NEWS, NEWS_NOCC)
    D = M2.assemble(P, dec_start, news)
    dec = pd.DatetimeIndex(D["dec"])
    spans = []
    for r, tau in enumerate(REFITS):
        nxt = REFITS[r + 1] if r + 1 < len(REFITS) else INNER_END + pd.Timedelta("1h")
        spans.append(np.where((dec >= tau) & (dec < nxt))[0])
    log(f"rows {len(dec)}; inner forecast rows by refit {[len(s) for s in spans]}; news-on rows "
        f"{ {k[3:]: int((D[k] > 0).sum()) for k in D if k.startswith('on_')} }")
    k0 = np.unique(D["k"][EV.train_mask(dec, REFITS[0], dec_start)])
    B = MD.fit_buckets(P["f"]["S"][k0])                                   # A5 item 3
    grid, cfg, dp_mods = grid_fit(D, dec, dec_start, spans, cache)
    log(f"chosen {cfg}")
    parts, metas = [], []
    for r, tau in enumerate(REFITS):
        f = os.path.join(cache, f"refit_{tau.date()}_d{cfg['d']}_L{cfg['L']}.pkl")
        if os.path.exists(f):
            idx, out, meta = pickle.load(open(f, "rb"))
            if not np.array_equal(idx, spans[r]):
                raise SystemExit(f"cached refit {f} has different rows")
            log(f"refit {tau.date()}: cached")
        else:
            t1 = time.time()
            log(f"refit {tau.date()}: {len(spans[r])} forecast rows")
            out, meta = S2.fit_predict(D, tau, spans[r], cfg, B, dec_start, log=log, d_models={"D-P": dp_mods[r]})
            meta["seconds"] = round(time.time() - t1)
            pickle.dump((spans[r], out, meta), open(f + ".tmp", "wb"))
            os.replace(f + ".tmp", f)
        parts.append((spans[r], out))
        metas.append(meta)
    idx, preds = S2.concat_preds(parts)
    prim, sec = S2.evaluate(D, idx, preds, B, P)
    cs = covered_share()
    pw = power_table(prim, cs["share"])
    out = {"refits": [str(t) for t in REFITS], "decisions_from": str(dec_start), "inner_end": str(INNER_END),
           "rows": int(len(dec)), "forecast_rows": [int(len(s)) for s in spans], "grid": grid, "chosen": cfg,
           "buckets": {k: v.tolist() for k, v in B.items()}, "bucket_rows": int(len(k0)), "meta": metas,
           "primary": strip(prim), "secondary": strip(sec), "primary_p": S2.primary_p(prim),
           "conditions": strip(S2.conditions(prim, (2022, 2023, 2024))), "covered_share": cs, "power": pw,
           "confirmatory": [c for c in S2.PRIMARY if pw[c]["confirmatory"]], "inputs_sha256": inputs_sha(),
           "seconds": round(time.time() - t0)}
    os.makedirs(REP, exist_ok=True)
    json.dump(out, open(os.path.join(REP, "DEV2.json"), "w"), indent=1, default=float)
    np.savez(os.path.join(P2.XDIR, "dev2_preds.npz"), idx=idx,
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
    L = ["# xa-2 inner evaluation (open window, refits 2022-01-01, 2023-01-01, 2024-01-01)", "",
         f"Written by `research/xasset2/dev2.py` (PREREG_xasset2.md §6.2, amendment A5). Decisions from "
         f"{o['decisions_from'][:10]}; each refit is fitted to its time less 24 h and forecasts its calendar year. "
         "Development numbers are leads, not evidence: the power gate halves them before use (§9).", "",
         "## D-P configuration (A5 item 1: mean of nine inner losses, 3 refits × seeds 0–2)", "",
         "| d | L | inner loss, 2022 s0–s2 · 2023 s0–s2 · 2024 s0–s2 | mean | epochs |", "|---:|---:|---|---:|---|"]
    for g in o["grid"]:
        ls = g["inner_loss"]
        txt = " · ".join(", ".join(f"{x:.5f}" for x in ls[i:i + 3]) for i in range(0, len(ls), 3))
        L.append(f"| {g['cfg']['d']} | {g['cfg']['L']} | {txt} | {g['mean']:.5f} | {g['epochs']} |")
    L += ["", f"Chosen: d = {o['chosen']['d']}, L = {o['chosen']['L']}.", "",
          "## Primary cells on the inner span (pooled 2022–24)", "",
          "| cell | statistic | NW se | t | one-sided p | conditions (2022, 2023, 2024) | n inner | n test | power | "
          "confirmatory |", "|---|---:|---:|---:|---:|---|---:|---:|---:|---|"]
    for c in S2.PRIMARY:
        pw = o["power"][c]
        cond = ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in o["conditions"][c].items())
        t = pw["inner_stat"] / pw["inner_se"] if pw["inner_se"] > 0 else float("nan")
        L.append(f"| {c} | {pw['inner_stat']:.6g} | {pw['inner_se']:.3g} | {t:.2f} | {o['primary_p'][c]:.4g} | {cond} "
                 f"| {pw['n_inner']} | {pw['n_test']} | {pw['power']:.3f} | {'yes' if pw['confirmatory'] else 'no'} |")
    cs = o["covered_share"]
    L += ["", f"Confirmatory cells (power ≥ 0.5): {', '.join(o['confirmatory']) or 'none'}.", "",
          f"N cells' n test: the covered share of the test window from §2.4's dates, {cs['covered_days']} of "
          f"{cs['days']} days ({cs['share']:.4f}).", "",
          "Volatility statistic: the mean over decision times of the cross-coin mean QLIKE(base) − QLIKE(model) (> 0: "
          "the model is better). P-ret: the mean net per period of the E1 book at 7 bp per side. B-ret: Clark–West. "
          "N-ret: D-PN's E1 net minus D-P's, per covered period.", "", "### Volatility cells: QLIKE ratio", ""]
    for c in S2.PRIMARY:
        if "-vol-" in c:
            L.append(f"* {c}: ratio {o['primary'][c]['ratio']:.4f}; by year {o['primary'][c]['years']}")
    L += ["", "### Return cells", ""]
    for c in ("P-ret-4", "P-ret-24"):
        x = o["primary"][c]
        L.append(f"* {c}: rank IC {x['ic']['mean']:.4f} (t {x['ic']['t']:.2f}); book at 7 bp: net "
                 f"{x['book']['hL']['mean_net'] * 1e4:.2f} bp per period (gross {x['book']['hL']['mean_gross'] * 1e4:.2f},"
                 f" turnover {x['book']['hL']['turnover']:.2f}); at 10 bp: net {x['book']['hR']['mean_net'] * 1e4:.2f} bp")
    for c in ("B-ret-4", "B-ret-24"):
        x = o["primary"][c]
        L.append(f"* {c}: R² gain {x['cw']['r2_gain']:.5f}, CW t {x['cw']['t']:.2f}; timing net at 10 bp "
                 f"{x['books']['hR']['timing_net'] * 1e4:.2f} bp vs long {x['books']['hR']['long_net'] * 1e4:.2f} bp")
    for c in ("N-ret-4", "N-ret-24"):
        x = o["primary"][c]
        L.append(f"* {c}: difference {x['mean'] * 1e4:.2f} bp per period (t {x['t']:.2f}, {x['periods']} covered "
                 f"periods); D-PN's own net at 10 bp {x['pn_net_hR'] * 1e4:.2f} bp")
    L += ["", "## Secondary (measurement)", ""]
    for k, v in o["secondary"].items():
        if "ratio" in v:
            L.append(f"* {k}: statistic {v['mean']:.6g}, t {v['t']:.2f}, ratio {v['ratio']:.4f}")
        elif "ic" in v:
            L.append(f"* {k}: IC {v['ic']['mean']:.4f} (t {v['ic']['t']:.2f}); net at 7 bp "
                     f"{v['book']['hL']['mean_net'] * 1e4:.2f} bp, at 10 bp {v['book']['hR']['mean_net'] * 1e4:.2f} bp")
        elif "cw" in v:
            L.append(f"* {k}: R² gain {v['cw']['r2_gain']:.5f}, CW t {v['cw']['t']:.2f}")
        elif "scaled" in v:
            L.append(f"* {k}: scaled Sharpe {v['scaled']['sharpe']:.2f}, unscaled {v['unscaled']['sharpe']:.2f}")
        elif "mean" in v:
            L.append(f"* {k}: {v['mean'] * 1e4:.2f} bp per period, t {v['t']:.2f}")
    L += ["", "## Refits", "", "| refit | train rows | fit | stop | seconds |", "|---|---:|---:|---:|---:|"]
    for m in o["meta"]:
        L.append(f"| {m['tau'][:10]} | {m['train_rows']} | {m['fit_rows']} | {m['stop_rows']} | {m.get('seconds', '')} |")
    L += ["", f"Run time {o['seconds']} s."]
    open(os.path.join(REP, "DEV2.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
