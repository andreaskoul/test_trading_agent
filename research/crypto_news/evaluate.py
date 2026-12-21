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
sign_pnl(y, f, n, cost_bp, hedge=None) -> mean net log return per position over the n phase offsets, rebalanced every
    n candles of time (Series on the 15-minute grid; gaps are flat, not skipped). With a hedge ratio (A6, S3) the
    position is long or short ETH against hedge·BTC and both legs pay the cost.
link='log_smear' (A6, S5): the model is fitted to log RV and the forecast returned is exp(f)·s, s the mean of
    exp(training residual) at that refit (Duan's smearing).
prevailing_mean(y, H, first, last, train_start) -> the training-row mean of y at each refit (A6, S1 benchmark).
qlike(rv, h); diebold_mariano(d, lag) -> (t, one-sided p for mean d > 0, two-sided p, n), Newey-West at `lag`.
"""
import numpy as np
import pandas as pd

TREE_PARAMS = dict(objective="regression", learning_rate=0.05, min_child_samples=500, subsample=1.0,
                   colsample_bytree=1.0, reg_lambda=0.0, deterministic=True, force_row_wise=True, num_threads=1,
                   random_state=20261205, verbose=-1)


def month_starts(first, last):
    return pd.date_range(pd.Timestamp(first).floor("D"), last, freq="MS", tz="UTC")


def _smear(f_te, ytr, f_tr):
    """Variance forecast from a log-RV model: exp(f) times the mean of exp(training residual) (Duan's smearing)."""
    return np.exp(f_te) * np.mean(np.exp(ytr - f_tr))


def _ridge_path(Xtr, ytr, Xte, alphas, smear=False):
    mu, sd = Xtr.mean(0), Xtr.std(0)
    sd[sd < 1e-12] = 1.0
    A = (Xtr - mu) / sd
    B = (Xte - mu) / sd
    ym = ytr.mean()
    lam, Q = np.linalg.eigh(A.T @ A)
    lam = np.maximum(lam, 0)
    qy = Q.T @ (A.T @ (ytr - ym))
    BQ = B @ Q
    out = {a: ym + BQ @ (qy / (lam + a * len(A))) for a in alphas}
    if smear:
        AQ = A @ Q
        out = {a: _smear(f, ytr, ym + AQ @ (qy / (lam + a * len(A)))) for a, f in out.items()}
    return out


def _trees_path(Xtr, ytr, Xte, hps, smear=False):
    import lightgbm as lgb
    out = {}
    for d in sorted({d for d, _ in hps}):
        rounds = sorted(r for dd, r in hps if dd == d)
        m = lgb.LGBMRegressor(max_depth=d, num_leaves=2 ** d - 1, n_estimators=max(rounds), **TREE_PARAMS)
        m.fit(Xtr, ytr)
        for r in rounds:
            out[(d, r)] = m.predict(Xte, num_iteration=r)
            if smear:
                out[(d, r)] = _smear(out[(d, r)], ytr, m.predict(Xtr, num_iteration=r))
    return out


def oos(X, y, H, kind, hps, first, last, train_start, link="identity"):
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
        f = (_ridge_path if kind == "ridge" else _trees_path)(Xv[tr.values], yv[tr.values], Xv[te.values], hps,
                                                               smear=_link(link))
        for h, p in f.items():
            out[te.values, col[h]] = p
    return pd.DataFrame(out, index=idx, columns=[str(h) for h in hps])


def _link(link):
    if link not in ("identity", "log_smear"):
        raise ValueError(f"unknown link {link}")
    return link == "log_smear"


def _hac_t(a, lag):
    """t statistic of mean(a) with a Newey-West (Bartlett) variance at `lag`."""
    u = a - a.mean()
    n = len(a)
    s = (u @ u) / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / n
    return a.mean() / np.sqrt(s / n)


def clark_west(y, f0, f1, lag):
    """H0: the larger model (f1) does not improve on the nested one (f0). One-sided."""
    from scipy.stats import norm
    m = np.isfinite(y) & np.isfinite(f0) & np.isfinite(f1)
    y, f0, f1 = y[m], f0[m], f1[m]
    a = (y - f0) ** 2 - ((y - f1) ** 2 - (f0 - f1) ** 2)
    t = _hac_t(a, lag)
    return float(t), float(1 - norm.cdf(t)), int(len(a))


def diebold_mariano(d, lag):
    """d = loss(benchmark) - loss(model), per row. Returns (t, one-sided p for mean d > 0, two-sided p, n)."""
    from scipy.stats import norm
    d = np.asarray(d, dtype=np.float64)
    d = d[np.isfinite(d)]
    t = _hac_t(d, lag)
    return float(t), float(1 - norm.cdf(t)), float(2 * (1 - norm.cdf(abs(t)))), int(len(d))


def qlike(rv, h):
    """QLIKE loss of a variance forecast h for a realised variance rv (both > 0); 0 when h = rv."""
    x = np.asarray(rv, dtype=np.float64) / np.asarray(h, dtype=np.float64)
    return x - np.log(x) - 1.0


def prevailing_mean(y, H, first, last, train_start):
    """A6, S1 benchmark: at each refit, the mean of the training targets that have ended (same windows as oos)."""
    idx = y.index
    out = np.full(len(idx), np.nan)
    edges = list(month_starts(first, last)) + [pd.Timestamp(last)]
    for s, e in zip(edges[:-1], edges[1:]):
        tr = y.notna() & (idx >= train_start) & (idx + pd.Timedelta(minutes=15 * H) <= s)
        te = (idx > s) & (idx <= e)
        if tr.sum() < 1000 or te.sum() == 0:
            continue
        out[np.asarray(te)] = float(y[tr].mean())
    return pd.Series(out, index=idx)


def r2_oos(y, f, f_bench=None):
    m = np.isfinite(y) & np.isfinite(f)
    b = np.zeros(m.sum()) if f_bench is None else f_bench[m]
    return float(1 - ((y[m] - f[m]) ** 2).sum() / ((y[m] - b) ** 2).sum())


def sign_pnl(y, f, n, cost_bp, hedge=None):
    """Mean over the n phase offsets of the mean net return per period of a unit sign position held n candles.

    y, f: Series on a 15-minute DatetimeIndex; rows may be missing. Both are first put on the full 15-minute grid, so
    "every n candles" is n candles in time, not n rows: a gap in the rows does not shift the phases. A candle without
    a forecast is flat (exiting costs one side). Plain arrays are refused, since their positions are not times.
    hedge (A6, S3): a Series of hedge ratios b on the same grid. The position pos is pos units of ETH against
    -pos·b units of BTC, b fixed at entry; the cost is c·(|change in pos| + |change in pos·b|), both legs. Where b is
    missing the position is flat.
    """
    if not (isinstance(y, pd.Series) and isinstance(f, pd.Series)):
        raise TypeError("sign_pnl needs Series on a 15-minute DatetimeIndex")
    lo, hi = min(y.index.min(), f.index.min()), max(y.index.max(), f.index.max())
    g = pd.date_range(lo, hi, freq="15min")
    if not (y.index.isin(g).all() and f.index.isin(g).all()):
        raise ValueError("sign_pnl: index is not on the 15-minute grid")
    y, f = y.reindex(g).values.astype(np.float64), f.reindex(g).values.astype(np.float64)
    if hedge is not None:
        if not isinstance(hedge, pd.Series) or not hedge.index.isin(g).all():
            raise ValueError("sign_pnl: hedge must be a Series on the same 15-minute grid")
        b = hedge.reindex(g).values.astype(np.float64)
    res = []
    c = cost_bp / 1e4
    for ph in range(n):
        yy, ff = y[ph::n], f[ph::n]
        pos = np.sign(ff)
        pos[~np.isfinite(ff)] = 0.0
        if hedge is not None:
            bb = b[ph::n]
            pos[~np.isfinite(bb)] = 0.0
        r = np.where(np.isfinite(yy), pos * yy, 0.0)
        turn = np.abs(np.diff(np.concatenate([[0.0], pos])))
        if hedge is not None:
            turn = turn + np.abs(np.diff(np.concatenate([[0.0], pos * np.where(np.isfinite(bb), bb, 0.0)])))
        held = np.isfinite(ff) & np.isfinite(bb) if hedge is not None else np.isfinite(ff)
        res.append(float((r - c * turn).sum() / max(1, held.sum())))
    return float(np.mean(res))


class Cols:
    """A feature frame held as one array per dtype; rows(ix) returns float64 rows in the frame's column order.

    The values are those of F.values (upcasting float32 to float64 is exact) without materialising F.values, which for
    a mixed-dtype frame is a full float64 copy (A1 over 2020-24: 4.3 GB per call).
    """

    def __init__(self, F):
        self.index, self.columns = F.index, F.columns
        dts = [str(t) for t in F.dtypes]
        self.groups = []
        for dt in sorted(set(dts)):
            cols = [i for i, t in enumerate(dts) if t == dt]
            self.groups.append((cols, F.iloc[:, cols].to_numpy()))
        self.inv = np.argsort(np.concatenate([c for c, _ in self.groups]))
        self.notna = np.logical_and.reduce([~np.isnan(a).any(axis=1) for _, a in self.groups])

    def rows(self, ix):
        return np.hstack([a[ix].astype(np.float64) for _, a in self.groups])[:, self.inv]


def placebo_index(n, weeks):
    """Row map of placebo_shift for n rows on the full 15-minute grid: row i takes row src[i]."""
    k, P = int(weeks) * 672, (n // 672) * 672
    if not 0 < k < P:
        raise ValueError("shift must be shorter than the span in whole weeks")
    i = np.arange(n)
    return np.where(i >= k, i - k, i - k + P)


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
    src = placebo_index(len(F), weeks)
    G = F.iloc[src].copy()                                       # keeps each column's dtype (A1: float32 blocks)
    G.index = F.index
    return G


def ridge_stream(parts, y, H, alpha, first, last, train_start, block=20000, link="identity", perms=None):
    """The ridge of oos(kind='ridge') for one penalty, built from running cross-products (validation read).

    parts: DataFrames (or Cols) on one 15-minute index, used side by side as the features (rows with any NaN are not
    used). perms: per part None or a row map (placebo_index); part j then supplies row perms[j][i] at row i, which
    equals passing placebo_shift(part) without copying it.
    Same windows, rows, standardisation and solution as _ridge_path: features standardised on the training rows
    (population sd), unpenalised intercept, penalty alpha on the mean squared error. Training rows are added in
    time order as their targets end, so the full design matrix is never held in float64. Sums are taken about a
    fixed reference (the first block's mean) to keep the variance arithmetic exact enough. Returns a Series of
    forecasts (NaN outside the scored months). link='log_smear': y is log RV, and the forecast is exp(f) times the mean
    of exp(residual) over the same training rows (a second pass over them at each refit).
    """
    smear = _link(link)
    parts = [p if isinstance(p, Cols) else Cols(p) for p in parts]
    perms = list(perms) if perms is not None else [None] * len(parts)
    if len(perms) != len(parts):
        raise ValueError("ridge_stream: one perm (or None) per part")
    idx = parts[0].index
    for p in parts:
        if not p.index.equals(idx):
            raise ValueError("ridge_stream: parts must share one index")
    ok = y.notna().values.copy()
    for p, pm in zip(parts, perms):
        ok &= p.notna if pm is None else p.notna[pm]                   # a placebo part: row i holds row pm[i]
    yv = y.values.astype(np.float64)
    elig = np.where(ok & (idx >= train_start))[0]
    tend = idx[elig] + pd.Timedelta(minutes=15 * H)
    out = np.full(len(idx), np.nan)

    def rows(ix):
        return np.hstack([p.rows(ix if pm is None else pm[ix]) for p, pm in zip(parts, perms)])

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
        w = Q @ ((Q.T @ Aty) / (lam + alpha * n))                  # coefficients on the standardised features
        f = ym + ((rows(te) - ref - mu) / sd) @ w
        if smear:
            acc = 0.0
            for j in range(0, cut, block):
                ix = elig[j:min(cut, j + block)]
                acc += float(np.exp(yv[ix] - (ym + ((rows(ix) - ref - mu) / sd) @ w)).sum())
            f = np.exp(f) * acc / n
        out[te] = f
    return pd.Series(out, index=idx)


def hac_slope(u, d, lag):
    """OLS of u on [1, d]; the slope, its Newey–West t (Bartlett, `lag`) and the one-sided p for slope > 0. NaN when d is
    constant (every call the same)."""
    from scipy.stats import norm
    if d.min() == d.max():
        return float("nan"), float("nan"), float("nan")
    X = np.column_stack([np.ones(len(d)), d])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ u)
    g = X * (u - X @ b)[:, None]
    S = g.T @ g
    for k in range(1, lag + 1):
        G = g[k:].T @ g[:-k]
        S += (1 - k / (lag + 1)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    t = b[1] / np.sqrt(V[1, 1])
    return float(b[1]), float(t), float(1 - norm.cdf(t))


def direction(y, f, lag):
    """Directional record (PREREG A9): how often the sign of f is the sign of y, against calls unrelated to y.

    Rows with y == 0 are left out. hit = P(sign f == sign y); expected = p_f·p_y + (1 − p_f)(1 − p_y), the hit rate of
    calls independent of the outcome with the same share of long calls (p_f) and of rises (p_y), the yardstick of
    Pesaran and Timmermann (1992; cited from memory). Their test assumes independent rows; overlapping targets do not,
    so the test is the regression of 1{y > 0} on 1{f > 0} with a Newey–West variance at `lag` (one-sided, slope > 0).
    The slope is P(up | long) − P(up | short), and hit − expected = 2·p_f·(1 − p_f)·slope.
    """
    y, f = np.asarray(y, dtype=np.float64), np.asarray(f, dtype=np.float64)
    nz = y != 0
    u, d = (y[nz] > 0).astype(float), (f[nz] > 0).astype(float)
    pf, py = float(d.mean()), float(u.mean())
    hit = float((u == d).mean())
    exp = pf * py + (1 - pf) * (1 - py)
    b, t, p = hac_slope(u, d, lag)
    return {"n": int(nz.sum()), "zero_share": float(1 - nz.mean()), "up_share": py, "long_share": pf, "hit": hit,
            "hit_expected": exp, "excess": hit - exp, "slope": b, "slope_t": t, "p": p,
            "gross_bp": float((np.sign(f[nz]) * y[nz]).mean() * 1e4)}
