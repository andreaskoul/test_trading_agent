"""xa-1 §7: statistics, books and the training purge (pure functions; contract-tested in test_xasset.py)."""
import numpy as np
import pandas as pd
from scipy import stats

PURGE = pd.Timedelta("24h")


# ---------------------------------------------------------------- statistics

def qlike(rv, f):
    x = rv / f
    return x - np.log(x) - 1.0


def nw(x, lag):
    """Mean, Newey-West (Bartlett) standard error, t and one-sided p (mean > 0) of a series (NaNs dropped)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 3:
        return {"mean": np.nan, "se": np.nan, "t": np.nan, "p": 1.0, "n": n}
    m = x.mean()
    e = x - m
    v = e @ e / n
    for l in range(1, min(lag, n - 1) + 1):
        v += 2.0 * (1.0 - l / (lag + 1.0)) * (e[l:] @ e[:-l]) / n
    se = np.sqrt(max(v, 0.0) / n)
    t = m / se if se > 0 else np.nan
    return {"mean": float(m), "se": float(se), "t": float(t), "p": float(1.0 - stats.norm.cdf(t)) if np.isfinite(t)
            else 1.0, "n": int(n)}


def holm(p):
    """Holm step-down adjusted p-values (same order as p)."""
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (m - i) * p[j]))
        adj[j] = run
    return adj


def by_time(values, k):
    """Mean of `values` per decision index k (rows), as a series indexed by k (sorted)."""
    s = pd.Series(values).groupby(np.asarray(k)).mean()
    return s.sort_index()


def vol_stat(rv, f_model, f_bench, k, H):
    """§7.1: per decision time, mean over coins of QLIKE(bench) - QLIKE(model); NW t with lag max(H, 24)."""
    d = by_time(qlike(rv, f_bench) - qlike(rv, f_model), k)
    out = nw(d.values, max(H, 24))
    out["ratio"] = float(np.mean(qlike(rv, f_model)) / np.mean(qlike(rv, f_bench)))
    return out, d


def rank_ic(pred, real, k, H):
    df = pd.DataFrame({"k": k, "p": pred, "r": real})
    ic = df.groupby("k").apply(lambda g: stats.spearmanr(g["p"], g["r"])[0] if len(g) >= 5 else np.nan,
                               include_groups=False)
    return nw(ic.values, H), ic


def clark_west(y, f0, f1, k, H):
    """CW adjusted loss difference per row, averaged per decision time; NW lag max(H, 24). R² gain of f1 over f0."""
    d = (y - f0) ** 2 - ((y - f1) ** 2 - (f0 - f1) ** 2)
    out = nw(by_time(d, k).values, max(H, 24))
    out["r2_gain"] = float(1.0 - np.sum((y - f1) ** 2) / np.sum((y - f0) ** 2))
    return out


# ---------------------------------------------------------------- books

def ls_book(periods, cost):
    """§7.1 E1. periods: list of (t, coins, pred, simple_ret) at the rebalance times, in time order.
    Longs = previous longs ranked above the median ∪ top quintile; shorts = previous shorts ranked below the median ∪
    bottom quintile; equal weight to 1 per side. Turnover = Σ|w_new − w_old| (target weights); cost = cost × turnover.
    Returns a DataFrame per period: gross, turnover, net, n_long, n_short."""
    rows, w_old = [], {}
    longs, shorts = set(), set()
    for t, coins, pred, ret in periods:
        coins = np.asarray(coins)
        n = len(coins)
        if n < 5:
            rows.append({"t": t, "gross": 0.0, "turnover": sum(abs(v) for v in w_old.values()), "n_long": 0,
                         "n_short": 0})
            w_old, longs, shorts = {}, set(), set()
            continue
        order = np.argsort(-np.asarray(pred), kind="stable")
        rank = np.empty(n, int)
        rank[order] = np.arange(n)
        q = max(1, n // 5)
        pos = {c: r for c, r in zip(coins, rank)}
        keep_l = {c for c in longs if c in pos and pos[c] < n / 2}
        keep_s = {c for c in shorts if c in pos and pos[c] >= n / 2}
        longs = keep_l | {coins[i] for i in order[:q]}
        shorts = keep_s | {coins[i] for i in order[-q:]}
        w = {c: 1.0 / len(longs) for c in longs}
        w.update({c: -1.0 / len(shorts) for c in shorts})
        turn = sum(abs(w.get(c, 0.0) - w_old.get(c, 0.0)) for c in set(w) | set(w_old))
        r = dict(zip(coins, ret))
        gross = sum(wi * r[c] for c, wi in w.items())
        rows.append({"t": t, "gross": gross, "turnover": turn, "n_long": len(longs), "n_short": len(shorts)})
        w_old = w
    df = pd.DataFrame(rows)
    df["cost"] = cost * df["turnover"]
    df["net"] = df["gross"] - df["cost"]
    return df


def timing_book(pos, ret, cost):
    """Position pos_t in {-1, +1} on the EW basket over each period; cost × |Δpos| (from 0 at the start)."""
    pos = np.asarray(pos, float)
    d = np.abs(np.diff(np.r_[0.0, pos]))
    gross = pos * np.asarray(ret, float)
    return pd.DataFrame({"gross": gross, "turnover": d, "net": gross - cost * d})


# ---------------------------------------------------------------- purge

def train_mask(dec, tau, start):
    """Training decisions for a refit at tau: start <= t <= tau - 24 h (targets end by tau for H <= 24 h)."""
    return (dec >= start) & (dec <= tau - PURGE)


def es_split(dec_train):
    """Early-stopping split of a (sorted) training span: fit = t <= t_s - 24 h, stop = t >= t_s, where t_s is the
    85th-percentile decision time."""
    t_s = np.sort(np.asarray(dec_train))[int(0.85 * len(dec_train))]
    return dec_train <= t_s - PURGE, dec_train >= t_s
