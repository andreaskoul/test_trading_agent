"""Revision R3: BTC and ETH pooled, refitted each year on an expanding development window (PREREG §0c).

fit_from_grids(Gs, arm, alg, dev_end) -> (BucketModel with .side/.adj, {coin: Prep}, records)
    Gs: {coin: grid frame for one window H}; only rows at or before dev_end are used. Each coin is standardised by
    its own Prep; buckets are shared; the K rule counts episodes per coin and sums them.
records_pooled(...) -> per-bucket records on the record-month rows: means over time stamps (coins at the same time
    averaged first, so the two coins are not counted as independent), NW standard errors on that time series, and the
    first-half / second-half values for the sign check. Volatility uses RV/h divided by its mean over the coin's own
    scored record rows.
score(G, m, prep, arm, news_from=None) -> (labels, return series, return series at 10 bp, volatility series)
"""
import numpy as np
import pandas as pd

import bk


def _per_time(t, v):
    s = pd.Series(v, index=t)
    s = s[np.isfinite(s.values)]
    return s.groupby(level=0).mean().sort_index()


def records_pooled(lab, yex, q, defined, coin, t):
    ok = defined & np.isfinite(q) & (q > 0)
    qrel = np.full(len(q), np.nan)
    for c in np.unique(coin):
        i = ok & (coin == c)
        if i.any():
            qrel[i] = q[i] / q[i].mean()
    tt = pd.DatetimeIndex(t)
    tmed = tt[defined].sort_values()[int(defined.sum()) // 2] if defined.any() else tt.max()
    half = np.where(tt <= tmed, 1, 2)
    prev = {}
    entries = np.zeros(len(lab), bool)
    order = np.lexsort((tt.asi8, coin))
    for j in order:
        entries[j] = lab[j] >= 0 and prev.get(coin[j], -9) != lab[j]
        prev[coin[j]] = lab[j]
    R = []
    for k in range(int(lab.max()) + 1 if (lab >= 0).any() else 0):
        i = lab == k
        r = {"k": k, "n": int(i.sum()), "entries": int((i & entries).sum())}
        sm = _per_time(tt[i], yex[i])
        r["m"], r["s_m"] = (float(sm.mean()), bk.nw_se(sm.values)) if len(sm) > 2 else (np.nan, np.nan)
        sq = _per_time(tt[i], qrel[i])
        if len(sq) > 2:
            r["g"], r["s_g"] = float(np.log(sq.mean())), float(bk.nw_se(sq.values) / sq.mean())
        else:
            r["g"], r["s_g"] = np.nan, np.nan
        for h in (1, 2):
            ih = i & (half == h)
            a = _per_time(tt[ih], yex[ih])
            b = _per_time(tt[ih], qrel[ih])
            r[f"m_h{h}"] = float(a.mean()) if len(a) else np.nan
            r[f"g_h{h}"] = float(np.log(b.mean())) if len(b) else np.nan
        R.append(r)
    return R


def choose_halves(R, K):
    """bk.choose with the first and second halves of the record rows in place of the two calendar years."""
    R2 = [dict(r, m_2020=r["m_h1"], m_2021=r["m_h2"], g_2020=r["g_h1"], g_2021=r["g_h2"]) for r in R]
    return bk.choose(R2, K)


def stack(Gs, preps, arm, dev_end):
    parts = {}
    for ci, (c, G) in enumerate(sorted(Gs.items())):
        G = G[G.index <= dev_end]
        p = preps[c]
        yt, et, cls = p.targets(G)
        parts[c] = dict(X=p.x(G, arm), yt=yt, et=et, cls=cls, idx=G.index, defined=G["defined"].values,
                        coin=np.full(len(G), ci), yex=(G["y"] - p.ybar).values, q=(G["rv"] / G["h"]).values)
    cat = {k: np.concatenate([np.asarray(v[k]) for v in parts.values()]) for k in
           ("X", "yt", "et", "cls", "defined", "coin", "yex", "q")}
    cat["idx"] = pd.DatetimeIndex(np.concatenate([v["idx"].values for v in parts.values()])).tz_localize("UTC") \
        if parts[next(iter(parts))]["idx"].tz is None else \
        pd.DatetimeIndex(np.concatenate([v["idx"].tz_convert("UTC").tz_localize(None).values
                                         for v in parts.values()])).tz_localize("UTC")
    return cat


def fit_from_grids(Gs, arm, alg, dev_end):
    preps = {c: bk.Prep(G[G.index <= dev_end]) for c, G in Gs.items()}
    d = stack(Gs, preps, arm, dev_end)
    fitm = bk.fit_month(d["idx"])
    m = bk.BucketModel(alg, d["X"], d["yt"], d["et"], d["cls"], d["idx"], d["defined"], fitm, groups=d["coin"])
    R = []
    if m.K is None:
        m.side, m.adj = np.zeros(0), np.zeros(0)
        return m, preps, R
    rec = ~fitm
    lab = m.assign(d["X"][rec], d["defined"][rec])
    R = records_pooled(lab, d["yex"][rec], d["q"][rec], d["defined"][rec], d["coin"][rec], d["idx"][rec])
    m.side, m.adj = choose_halves(R, m.K)
    return m, preps, R


def score(G, m, prep, arm, news_from=None):
    X = prep.x(G, arm, news_from=news_from)
    lab = m.assign(X, G["defined"].values)
    if not m.K:
        return lab, None, None, None
    return (lab, bk.return_series(lab, m.side, G), bk.return_series(lab, m.side, G, cost=1e-3),
            bk.vol_series(lab, m.adj, G))
