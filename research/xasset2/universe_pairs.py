"""xa-2 §6.1, the basis of amendment A4: pair statistics of the development universe (2018-08 – 2024-12), before any
model is fitted. No target, no forecast, no minute data: daily closes and quote volumes of the 1d files only.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/universe_pairs.py

For every month m and every pair (s, o) of symbols that meet rule 1 (typed LEVERAGED removed), rules 2 and 5, and the
60-day peg test, with o of higher median quote volume, on at least 40 common days of the 60 before m (after both
restarts): the correlation and beta of daily log returns, the range (max - min) of log(C_s / C_o), and the ratio of the
median quote volumes over the 30 days before m. Also every month at which a symbol passes the 60-day peg test within
12 months of a month at which it failed it (same history). Writes reports/research/xasset2/DEV_UNIVERSE_PAIRS.md.

LABELS below is the inspection's reading of names (CLAUDE.md rule 11). It labels rows of this report only; no rule of
universe.py reads a name.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import universe as UV  # noqa: E402
import window as W  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))

# the inspection's reading: symbols that are claims on another (wrapped, staked or redeemable for it), from a month on
UNDERLYING = {"WBTCUSDT": ("BTCUSDT", "2017-01"), "BETHUSDT": ("ETHUSDT", "2017-01"),
              "WBETHUSDT": ("ETHUSDT", "2017-01"),
              "ANTUSDT": ("ETHUSDT", "2024-01")}       # Aragon's ETH redemption (announced 2023-11): from 2024-01


def under(x, m):
    u = UNDERLYING.get(x)
    return u[0] if u and m >= u[1] else x


def label(s, o, m):
    """'claim': s is a claim on o; 'same': s and o are claims on one underlying; '': distinct."""
    us, uo = under(s, m), under(o, m)
    if us == o:
        return "claim"
    if us == uo:
        return "same"
    return ""


def typed_leveraged(root):
    reg = json.load(open(os.path.join(root, "xasset2", "registry", "exchangeInfo.json")))
    return {x["symbol"] for x in reg["symbols"]
            if "LEVERAGED" in {p for ps in x.get("permissionSets", []) for p in ps}}


def month_pairs(C, LC, R, Q, m, lev):
    start = pd.Timestamp(m + "-01", tz="UTC")
    w30 = (C.index >= start - pd.Timedelta(days=UV.COVER_DAYS)) & (C.index < start)
    w60 = (C.index >= start - pd.Timedelta(days=UV.RET_DAYS)) & (C.index < start)
    elig = []
    for s in C.columns:
        if s in lev:
            continue
        pres = C[s].notna()
        if not pres[C.index < start].any():
            continue
        r0 = UV.restart_day(pres, start)
        if r0 is None or r0 > start - pd.Timedelta(days=UV.HIST_DAYS) or pres[w30].sum() < UV.COVER_MIN:
            continue
        elig.append((s, r0))
    syms = [s for s, _ in elig]
    if "BTCUSDT" not in syms:
        return None, {}, {}
    Rw, Lw = R.loc[w60, syms].copy(), LC.loc[w60, syms].copy()
    for s, r0 in elig:
        Rw.loc[Rw.index <= r0, s] = np.nan
        Lw.loc[Lw.index < r0, s] = np.nan
    sd = Rw.std()
    thick = Rw.notna().sum() >= UV.MIN_COMMON
    ratio = {s: float(sd[s] / sd["BTCUSDT"]) for s in syms if thick[s]}      # the peg test (thin symbols: none)
    ok = [s for s in syms if Rw[s].notna().sum() >= UV.MIN_COMMON and sd[s] >= UV.PEG * sd["BTCUSDT"]]
    vol = {s: float(Q[s][w30].median()) for s in ok}
    order = sorted(ok, key=lambda x: -vol[x])
    corr = Rw[order].corr(min_periods=UV.MIN_COMMON).values
    L = Lw[order].values.T
    D = L[:, None, :] - L[None, :, :]
    com = np.isfinite(D).sum(axis=2)
    with np.errstate(all="ignore"):
        rng = np.nanmax(D, axis=2) - np.nanmin(D, axis=2)
    del D
    i, j = np.tril_indices(len(order), k=-1)                     # i: lower volume (s), j: higher volume (o)
    keep = com[i, j] >= UV.MIN_COMMON
    i, j = i[keep], j[keep]
    o = np.array(order)
    v = np.array([vol[s] for s in order])
    df = pd.DataFrame({"month": m, "s": o[i], "o": o[j], "corr": corr[i, j], "range": rng[i, j],
                       "vol_ratio": v[i] / v[j], "rank_s": i})
    X = Rw[order].values
    beta = np.full(len(df), np.nan)
    for k in np.where(np.abs(df["corr"].values) >= 0.80)[0]:     # beta where it is used (rule 4b/c) or reported
        a, b = X[:, i[k]], X[:, j[k]]
        f = np.isfinite(a) & np.isfinite(b)
        beta[k] = np.cov(a[f], b[f])[0, 1] / np.var(b[f], ddof=1)
    df["beta"] = beta
    return df, ratio, dict(elig)


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    man = json.load(open(os.path.join(root, "xasset2", f"daily_manifest_{last}.json")))
    lev = typed_leveraged(root)
    C, Q = UV.panel(root, man)
    LC = np.log(C)
    R = LC - LC.shift(1)
    months = [str(p) for p in pd.period_range("2018-08", last, freq="M")]
    frames, pegs, starts, ranks = [], {}, {}, {}
    for m in months:
        df, ratio, elig = month_pairs(C, LC, R, Q, m, lev)
        if df is None:
            continue
        frames.append(df)
        pegs[m] = {s: r for s, r in ratio.items() if r < UV.PEG}
        starts[m] = elig
        ranks[m] = ratio
        print(m, len(df), flush=True)
    P = pd.concat(frames, ignore_index=True)
    P["label"] = [label(s, o, m) for s, o, m in zip(P.s, P.o, P.month)]
    cl, sa, ot = P[P.label == "claim"], P[P.label == "same"], P[P.label == ""]
    f4 = lambda x: f"{x:.4f}"                                       # noqa: E731
    L = ["# xa-2 universe pairs (§6.1): the basis of amendment A4", "",
         f"Development months 2018-08 – {last}; daily 1d files of `daily_manifest_{last}.json`. Pairs (s, o) of "
         "symbols meeting rule 1 (typed LEVERAGED removed), rules 2 and 5 and the 60-day peg test, o of higher median "
         "quote volume, on at least 40 common days. No model, no target. Written by "
         "`research/xasset2/universe_pairs.py`.", "",
         f"* Pair-months: {len(P):,}.",
         f"* Pair-months with correlation ≥ 0.95: {int((P['corr'] >= 0.95).sum()):,}; with ≥ 0.97 (the A3 rule's "
         f"ρ*): {int((P['corr'] >= 0.97).sum()):,}, of which {int(((P['corr'] >= 0.97) & (P.label == '')).sum())} "
         f"are unlabelled (neither a claim nor two claims on one underlying).", "",
         "Labels are the inspection's reading of names (claims on another symbol: WBTC on BTC; BETH and WBETH on ETH; "
         "ANT on ETH from 2024-01, Aragon's redemption). No rule reads them.", "",
         "## Log price ratio range (rule 4a)", "",
         f"* Claims on their underlying: {len(cl)} pair-months; largest range {f4(cl['range'].max())}; largest "
         f"volume ratio {cl['vol_ratio'].max():.4f}.",
         f"* Two claims on one underlying: {len(sa)} pair-months; largest range {f4(sa['range'].max())} (each is "
         "also compared with the underlying itself).",
         f"* All other pairs: smallest range {f4(ot['range'].min())}.", "",
         "Smallest 15 ranges among all pairs:", "",
         "| month | s | o | corr | range | volume ratio | label |", "|---|---|---|---:|---:|---:|---|"]
    for _, r in P.sort_values("range").head(15).iterrows():
        L.append(f"| {r.month} | {r.s} | {r.o} | {r['corr']:.4f} | {f4(r['range'])} | {r.vol_ratio:.4f} | {r.label} |")
    L += ["", "Smallest 10 ranges among unlabelled pairs:", "",
          "| month | s | o | corr | range | volume ratio |", "|---|---|---|---:|---:|---:|"]
    for _, r in ot.sort_values("range").head(10).iterrows():
        L.append(f"| {r.month} | {r.s} | {r.o} | {r['corr']:.4f} | {f4(r['range'])} | {r.vol_ratio:.4f} |")
    L += ["", "Labelled claims, per pair:", "", "| s | o | months | largest range | largest volume ratio |",
          "|---|---|---:|---:|---:|"]
    for (s, o), g in cl.groupby(["s", "o"]):
        L.append(f"| {s} | {o} | {len(g)} | {f4(g['range'].max())} | {g.vol_ratio.max():.4f} |")
    eb = P[(P.s == "ETHUSDT") & (P.o == "BTCUSDT")]
    L += ["", f"ETH on BTC: smallest range {f4(eb['range'].min())} ({eb.sort_values('range').month.iloc[0]}); "
          f"5% quantile {f4(eb['range'].quantile(0.05))}; smallest volume ratio {eb.vol_ratio.min():.4f}.", "",
          "## Inverse and leveraged products (rules 4b and 4c)", "",
          "Every pair with correlation ≤ −0.80:", "", "| month | s | o | corr | beta |", "|---|---|---|---:|---:|"]
    for _, r in P[P["corr"] <= -0.80].sort_values(["month", "corr"]).iterrows():
        L.append(f"| {r.month} | {r.s} | {r.o} | {r['corr']:.4f} | {r.beta:.3f} |")
    hb = P[(P["corr"] >= 0.95) & (P.beta >= 1.5)]
    L += ["", "Every pair with correlation ≥ 0.95 and beta ≥ 1.5:", "", "| month | s | o | corr | beta |",
          "|---|---|---|---:|---:|"]
    for _, r in hb.sort_values("beta").iterrows():
        L.append(f"| {r.month} | {r.s} | {r.o} | {r['corr']:.4f} | {r.beta:.3f} |")
    # peg lapses: passes the 60-day test within 12 months of failing it, in the same history
    L += ["", "## Peg lapses (rule 3')", "",
          "Months at which a symbol passes the 60-day peg test (sd ratio ≥ 0.25) although it failed the test at one "
          "of the 12 previous month starts after its current history began (rule 5):", "",
          "| month | symbol | sd ratio | last failed | its ratio then |", "|---|---|---:|---|---:|"]
    ms = sorted(pegs)
    nl = 0
    for k, m in enumerate(ms):
        for s, r0 in starts[m].items():
            rt = ranks[m].get(s)
            if rt is None or not np.isfinite(rt) or rt < UV.PEG:
                continue
            prev = [p for p in ms[max(0, k - 12):k] if s in pegs[p] and pd.Timestamp(p + "-01", tz="UTC") > r0]
            if prev:
                nl += 1
                L.append(f"| {m} | {s} | {rt:.3f} | {prev[-1]} | {pegs[prev[-1]][s]:.3f} |")
    L += ["", f"Lapses: {nl}.", ""]
    out = os.path.join(REPO, "reports", "research", "xasset2", "DEV_UNIVERSE_PAIRS.md")
    open(out, "w").write("\n".join(L))
    print("written", out, "| pair-months", len(P), "| claims", len(cl), "| lapses", nl)


if __name__ == "__main__":
    main()
