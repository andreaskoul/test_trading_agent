"""Out-of-sample forecasts, Clark–West and the sign strategy (PREREG_crypto_news.md §5).

oos(X, y, H, kind, hps, first, last, train_start) -> DataFrame of forecasts, one column per hyper-parameter, labelled
    str(h).
    Expanding window from train_start, refit at the first candle of each calendar month in [first, last]. A training
    row t is used only if its target has ended by the refit time s (t + H <= s): no overlap with the future.
    kind 'ridge': features standardised on the training rows, intercept unpenalised; hps = penalties.
    kind 'trees': LightGBM, depth d (num_leaves 2^d - 1), learning rate 0.05, min_child_samples 500, no bagging,
        deterministic, one thread, no early stopping and no internal holdout; hps = (depth, rounds) pairs, one fit
        per depth predicting at each round count. The thread count does not change a forecast (deterministic=True;
        test_tree_threads_do_not_change_forecasts); one thread avoids OpenMP spin-waits when the CPU is shared.
clark_west(y, f0, f1, lag) -> (stat, one-sided p) with Newey–West HAC at `lag` (Bartlett kernel).
placebo_shift(F, weeks) -> F moved circularly by whole weeks along the 15-minute grid (PREREG A4, condition 5).
sign_pnl(y, f, n, cost_bp) -> mean net log return per position over the n phase offsets, rebalanced every n candles
    of time (Series on the 15-minute grid; gaps are flat, not skipped).
"""
import numpy as np
import pandas as pd

TREE_PARAMS = dict(objective="regression", learning_rate=0.05, min_child_samples=500, subsample=1.0,
                   colsample_bytree=1.0, reg_lambda=0.0, deterministic=True, force_row_wise=True, num_threads=1,
                   random_state=20261205, verbose=-1)


def month_starts(first, last):
    return pd.date_range(pd.Timestamp(first).floor("D"), last, freq="MS", tz="UTC")


def _ridge_path(Xtr, ytr, Xte, alphas):
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd < 1e-12] = 1.0
    A = (Xtr - mu) / sd
    B = (Xte - mu) / sd
    ym = ytr.mean()
    lam, Q = np.linalg.eigh(A.T @ A)
    lam = np.maximum(lam, 0)
    qy = Q.T @ (A.T @ (ytr - ym))
    BQ = B @ Q
    return {a: ym + BQ @ (qy / (lam + a * len(A))) for a in alphas}


def _trees_path(Xtr, ytr, Xte, hps):
    import lightgbm as lgb
    out = {}
    for d in sorted({d for d, _ in hps}):
        rounds = sorted(r for dd, r in hps if dd == d)
        m = lgb.LGBMRegressor(max_depth=d, num_leaves=2 ** d - 1, n_estimators=max(rounds), **TREE_PARAMS)
        m.fit(Xtr, ytr)
        for r in rounds:
            out[(d, r)] = m.predict(Xte, num_iteration=r)
    return out


def oos(X, y, H, kind, hps, first, last, train_start):
    """X: DataFrame of features (rows with any NaN are not used), y: Series, H: horizon in candles."""
    ok = X.notna().all(1) & y.notna()
    Xv, yv, idx = X.values.astype(np.float64), y.values.astype(np.float64), X.index
    out = np.full((len(idx), len(hps)), np.nan)
    col = {h: j for j, h in enumerate(hps)}
    ms = month_starts(first, last)
    edges = list(ms) + [pd.Timestamp(last)]
    for s, e in zip(edges[:-1], edges[1:]):
        tr = ok & (idx >= train_start) & (idx + pd.Timedelta(minutes=15 * H) <= s)
        te = ok & (idx > s) & (idx <= e)
        if tr.sum() < 1000 or te.sum() == 0:
            continue
        f = (_ridge_path if kind == "ridge" else _trees_path)(Xv[tr.values], yv[tr.values], Xv[te.values], hps)
        for h, p in f.items():
            out[te.values, col[h]] = p
    return pd.DataFrame(out, index=idx, columns=[str(h) for h in hps])


def clark_west(y, f0, f1, lag):
    """H0: the larger model (f1) does not improve on the nested one (f0). One-sided."""
    from scipy.stats import norm
    m = np.isfinite(y) & np.isfinite(f0) & np.isfinite(f1)
    y, f0, f1 = y[m], f0[m], f1[m]
    a = (y - f0) ** 2 - ((y - f1) ** 2 - (f0 - f1) ** 2)
    u = a - a.mean()
    n = len(a)
    s = (u @ u) / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / n
    t = a.mean() / np.sqrt(s / n)
    return float(t), float(1 - norm.cdf(t)), int(n)


def r2_oos(y, f, f_bench=None):
    m = np.isfinite(y) & np.isfinite(f)
    b = np.zeros(m.sum()) if f_bench is None else f_bench[m]
    return float(1 - ((y[m] - f[m]) ** 2).sum() / ((y[m] - b) ** 2).sum())


def sign_pnl(y, f, n, cost_bp):
    """Mean over the n phase offsets of the mean net return per period of a unit sign position held n candles.

    y, f: Series on a 15-minute DatetimeIndex; rows may be missing. Both are first put on the full 15-minute grid, so
    "every n candles" is n candles in time, not n rows: a gap in the rows does not shift the phases. A candle without
    a forecast is flat (exiting costs one side). Plain arrays are refused, since their positions are not times.
    """
    if not (isinstance(y, pd.Series) and isinstance(f, pd.Series)):
        raise TypeError("sign_pnl needs Series on a 15-minute DatetimeIndex")
    lo, hi = min(y.index.min(), f.index.min()), max(y.index.max(), f.index.max())
    g = pd.date_range(lo, hi, freq="15min")
    if not (y.index.isin(g).all() and f.index.isin(g).all()):
        raise ValueError("sign_pnl: index is not on the 15-minute grid")
    y, f = y.reindex(g).values.astype(np.float64), f.reindex(g).values.astype(np.float64)
    res = []
    c = cost_bp / 1e4
    for ph in range(n):
        yy, ff = y[ph::n], f[ph::n]
        pos = np.sign(ff)
        pos[~np.isfinite(ff)] = 0.0
        r = np.where(np.isfinite(yy), pos * yy, 0.0)
        turn = np.abs(np.diff(np.concatenate([[0.0], pos])))
        res.append(float((r - c * turn).sum() / max(1, np.isfinite(ff).sum())))
    return float(np.mean(res))


def placebo_shift(F, weeks):
    """PREREG A4: the news features F moved circularly by `weeks` weeks along its own rows.

    F must be on the full 15-minute grid (no missing rows). The row at t receives the features of t - weeks; rows
    within `weeks` of the start wrap around with a period of P = the span rounded down to whole weeks, so every row,
    wrapped or not, keeps its time of day and weekday and only the alignment with returns is broken. The caller
    passes F over the span the amendment names (2020-01-01 .. 2024-12-31 for validation).
    """
    d = np.diff(F.index.values).astype("timedelta64[m]").astype(np.int64)
    if len(F) < 2 or not (d == 15).all():
        raise ValueError("placebo_shift needs F on the full 15-minute grid")
    k, P = int(weeks) * 672, (len(F) // 672) * 672
    if not 0 < k < P:
        raise ValueError("shift must be shorter than the span in whole weeks")
    i = np.arange(len(F))
    src = np.where(i >= k, i - k, i - k + P)
    return pd.DataFrame(F.values[src], index=F.index, columns=F.columns)


def ridge_stream(parts, y, H, alpha, first, last, train_start, block=20000):
    """The ridge of oos(kind='ridge') for one penalty, built from running cross-products (validation read).

    parts: DataFrames on one 15-minute index, used side by side as the features (rows with any NaN are not used).
    Same windows, rows, standardisation and solution as _ridge_path: features standardised on the training rows
    (population sd), unpenalised intercept, penalty alpha on the mean squared error. Training rows are added in
    time order as their targets end, so the full design matrix is never held in float64. Sums are taken about a
    fixed reference (the first block's mean) to keep the variance arithmetic exact enough. Returns a Series of
    forecasts (NaN outside the scored months).
    """
    idx = parts[0].index
    ok = y.notna().values.copy()
    for p in parts:
        ok &= p.notna().all(axis=1).values
    yv = y.values.astype(np.float64)
    elig = np.where(ok & (idx >= train_start))[0]
    tend = idx[elig] + pd.Timedelta(minutes=15 * H)
    out = np.full(len(idx), np.nan)

    def rows(ix):
        return np.hstack([p.values[ix].astype(np.float64) for p in parts])

    S = sx = sxy = ref = None
    sy, n, cut = 0.0, 0, 0
    edges = list(month_starts(first, last)) + [pd.Timestamp(last)]
    for s, e in zip(edges[:-1], edges[1:]):
        new_cut = int(np.searchsorted(tend.values, np.datetime64(s.tz_convert(None) if s.tzinfo else s), side="right"))
        while cut < new_cut:
            ix = elig[cut:min(new_cut, cut + block)]
            Xb, yb = rows(ix), yv[ix]
            if ref is None:
                ref = Xb.mean(0)
                p_ = Xb.shape[1]
                S, sx, sxy = np.zeros((p_, p_)), np.zeros(p_), np.zeros(p_)
            Xb -= ref
            S += Xb.T @ Xb
            sx += Xb.sum(0)
            sxy += Xb.T @ yb
            sy += yb.sum()
            n += len(ix)
            cut += len(ix)
        te = np.where(ok & (idx > s) & (idx <= e))[0]
        if n < 1000 or len(te) == 0:
            continue
        mu = sx / n
        var = np.maximum(np.diag(S) / n - mu ** 2, 0.0)
        sd = np.sqrt(var)
        sd[sd < 1e-12] = 1.0
        ym = sy / n
        AtA = (S - n * np.outer(mu, mu)) / np.outer(sd, sd)
        Aty = (sxy - mu * sy) / sd
        lam, Q = np.linalg.eigh(AtA)
        lam = np.maximum(lam, 0)
        B = (rows(te) - ref - mu) / sd
        out[te] = ym + (B @ Q) @ ((Q.T @ Aty) / (lam + alpha * n))
    return pd.Series(out, index=idx)
