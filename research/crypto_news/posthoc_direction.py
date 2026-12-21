"""EXPLORATORY, written after the lock-1 validation read (2026-12-07). Not registered; no verdict rests on it.

Question (the owner, 2026-12-07): what share of long or short calls is right, per horizon, and is a model's call
better than a coin flip given what was already known?

A coin flip at 50% is the wrong yardstick: BTC rose in more than half of the windows, so "always long" already beats
50%. The yardstick here is the hit rate expected if the model's calls were unrelated to the outcome, given how often it
calls long (p_f) and how often the price rose (p_y): p_f·p_y + (1 − p_f)(1 − p_y). This is the idea of Pesaran and
Timmermann (1992; cited from memory, not re-read here). Their test assumes independent observations; the targets here
overlap (a 1-day return is scored every 15 minutes), so the test used is the regression of 1{y > 0} on 1{f > 0} with
an intercept and a Newey–West variance at lag H (the read's lag), one-sided for a positive slope. The slope b is
P(up | long call) − P(up | short call), and hit − expected = 2·p_f·(1 − p_f)·b, so the two say the same thing.

For each cell of the primary family and of S1 (news alone), and for the benchmark M (each model, at its own choice):
* n: the read's rows (inside the scored window, target defined, every forecast used finite); checked against the read;
* zero_share: share of those rows where the return is exactly 0 (no direction; left out of every hit rate);
* up_share: share of the rest where the price rose (the hit rate of always long);
* long_share: share of the rest called long;
* hit, hit_expected (independent calls with the same two rates), excess = hit − hit_expected;
* slope b, its HAC t and one-sided p; Holm over the 28 cells of each family (exploratory, for orientation);
* hit by year; and the cell against M with the same model: hit difference and a one-sided HAC t on the per-row
  difference of hits (Diebold–Mariano on a 0/1 loss).
Forecasts are only read, from the read's cache (code c841f29c03e0); nothing is refitted.
Run: CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json CRYPTO_DATA=… python3 -I research/crypto_news/posthoc_direction.py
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

LOCKED_CODE = "c841f29c03e0"


def hac_slope(u, d, lag):
    """OLS of u on [1, d]; slope, Newey–West t (Bartlett, `lag`), one-sided p for slope > 0. NaN if d is constant."""
    from scipy.stats import norm
    if d.min() == d.max():
        return float("nan"), float("nan"), float("nan")
    X = np.column_stack([np.ones(len(d)), d])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ u)
    e = u - X @ b
    g = X * e[:, None]
    S = g.T @ g
    for k in range(1, lag + 1):
        G = g[k:].T @ g[:-k]
        S += (1 - k / (lag + 1)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    t = b[1] / np.sqrt(V[1, 1])
    return float(b[1]), float(t), float(1 - norm.cdf(t))


def direction(y, f, lag, years):
    nz = y != 0
    yy, ff, yr = y[nz], f[nz], years[nz]
    u, d = (yy > 0).astype(float), (ff > 0).astype(float)
    hit = float((u == d).mean())
    pf, py = float(d.mean()), float(u.mean())
    exp = pf * py + (1 - pf) * (1 - py)
    b, t, p = hac_slope(u, d, lag)
    return {"zero_share": float(1 - nz.mean()), "up_share": py, "long_share": pf, "hit": hit, "hit_expected": exp,
            "excess": hit - exp, "slope": b, "slope_t": t, "p": p,
            "hit_by_year": {str(k): float((u[yr == k] == d[yr == k]).mean()) for k in sorted(set(yr))}}


def main():
    t0 = time.time()
    cfg = RD.MODES["validation"]
    R = json.load(open(os.path.join(RD.REP, "READ_validation.json")))
    if R["code_sha256"][:12] != LOCKED_CODE:
        raise SystemExit("READ_validation.json is not the read this check was written for")
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    fc = RD.Forecasts.__new__(RD.Forecasts)
    fc.dir = os.path.join(RD.NL.ROOT, "feat", f"read_validation_{LOCKED_CODE}")

    def cached(job):
        p = fc.path(job)
        if not os.path.exists(p):
            raise SystemExit(f"the read's forecast is missing: {p}")
        return pd.read_pickle(p).values

    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    years = grid.year.values
    out = {"note": "EXPLORATORY, after the lock-1 read; not registered", "read_code_sha256": R["code_sha256"],
           "script_code_sha256": RD.code_hash(), "primary": {}, "S1_news_alone": {}, "bench_M": {}}
    for H, n in MK.HORIZONS.items():
        y = Y[H][0].values
        for tab, src, bench in (("primary", R["a4"], "M"), ("S1_news_alone", R["secondary"]["S1_news_alone"], "none")):
            for key, c in src.items():
                if not key.startswith(H + "|"):
                    continue
                _, rep, kind = key.split("|")
                f1 = cached(("btc", H, bench, rep, kind, RD.hp_of(c["hp"]) if c["hp"] is not None else None, 0))
                j0 = (("btc", H, "M", "BENCH", kind, RD.hp_of(c["hp_bench"]), 0) if bench == "M"
                      else ("btc", H, "none", "PM", "pm", None, 0))
                f0 = cached(j0)
                rows = win & np.isfinite(y) & np.isfinite(f0) & np.isfinite(f1)
                if int(rows.sum()) != c["n"]:
                    raise SystemExit(f"{tab} {key}: {int(rows.sum())} rows, the read has {c['n']}")
                o = direction(y[rows], f1[rows], n, years[rows])
                b0 = direction(y[rows], f0[rows], n, years[rows])
                nz = y[rows] != 0
                h1 = ((y[rows] > 0) == (f1[rows] > 0))[nz].astype(float)
                h0 = ((y[rows] > 0) == (f0[rows] > 0))[nz].astype(float)
                dt, dp, _, _ = EV.diebold_mariano(h1 - h0, n)
                o.update({"n": c["n"], "bench_hit": b0["hit"], "hit_minus_bench": float(h1.mean() - h0.mean()),
                          "vs_bench_t": dt, "vs_bench_p": dp, "read_holm_p": c["holm_p"], "read_pass": c["pass"]})
                out[tab][key] = o
                if tab == "primary" and f"{H}|M|{kind}" not in out["bench_M"]:
                    out["bench_M"][f"{H}|M|{kind}"] = dict(b0, n=c["n"], hp=c["hp_bench"])
                print(f"{tab:14s} {key:22s} hit {o['hit']:.4f} expected {o['hit_expected']:.4f} up {o['up_share']:.4f} "
                      f"long {o['long_share']:.3f} slope t {o['slope_t']:+.2f} | M hit {b0['hit']:.4f}", flush=True)
    for tab in ("primary", "S1_news_alone"):
        ps = {k: o["p"] for k, o in out[tab].items() if np.isfinite(o["p"])}
        hp = RD.holm(ps)
        for k, o in out[tab].items():
            o["holm_p"] = hp.get(k, float("nan"))
    json.dump(out, open(os.path.join(RD.REP, "POSTHOC_direction.json"), "w"), indent=1)
    write_md(out)
    print("wrote POSTHOC_direction.json/.md", round(time.time() - t0), "s")


def write_md(out):
    L = ["# Direction of the calls, lock-1 validation read (EXPLORATORY; not registered)", "",
         "Written by `research/crypto_news/posthoc_direction.py` from the read's cached forecasts (2022–24, code "
         "c841f29c03e0); nothing is refitted and no verdict changes. Hit = share of candles where the sign of the "
         "forecast equals the sign of the realised return (returns of exactly 0 left out). Expected = the hit rate of "
         "calls unrelated to the outcome with the same share of long calls and the same share of rises. Slope t: "
         "Newey–West t (lag H) of P(up | long) − P(up | short); one-sided p; Holm over the family's 28 cells.", "",
         "## Benchmark M alone, and always long", "",
         "| horizon | model | rows | zero returns | up share (= always long) | long calls | hit | expected | slope t |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, o in out["bench_M"].items():
        H, _, kind = k.split("|")
        L.append(f"| {H} | M {kind} | {o['n']:,} | {o['zero_share']:.2%} | {o['up_share']:.2%} | {o['long_share']:.1%} | "
                 f"{o['hit']:.2%} | {o['hit_expected']:.2%} | {o['slope_t']:+.2f} |")
    for tab, title in (("primary", "Primary family: M + A_k"), ("S1_news_alone", "S1: news alone (stage 1)")):
        L += ["", f"## {title}", "",
              "| horizon | cell | long calls | hit | expected | excess | slope t | Holm p | hit 2022 / 2023 / 2024 | "
              "hit − benchmark | t vs benchmark | read: all conditions |",
              "|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|"]
        for k, o in out[tab].items():
            H, rep, kind = k.split("|")
            hy = " / ".join(f"{v:.2%}" for v in o["hit_by_year"].values())
            st = "n/a (no short calls)" if not np.isfinite(o["slope_t"]) else f"{o['slope_t']:+.2f}"
            hp = "n/a" if not np.isfinite(o["holm_p"]) else f"{o['holm_p']:.4f}"
            L.append(f"| {H} | {rep} {kind} | {o['long_share']:.1%} | {o['hit']:.2%} | {o['hit_expected']:.2%} | "
                     f"{o['excess'] * 100:+.2f} pp | {st} | {hp} | {hy} | {o['hit_minus_bench'] * 100:+.2f} pp | "
                     f"{o['vs_bench_t']:+.2f} | {'yes' if o['read_pass'] else 'no'} |")
    open(os.path.join(RD.REP, "POSTHOC_direction.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
