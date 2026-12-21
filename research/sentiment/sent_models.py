"""Models of PREREG_SENT.md §4. B and X_k share one implementation (only the regressor list differs); T and T5 share
the volatility study's tree recipe. Training uses only targets closed strictly before the origin."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import models as M  # noqa: E402

MINROWS = 500
SEED = 20261128


def centre(P):
    """m_i(t): the coin's expanding mean of log daily realised variance, known at t."""
    lr = np.log(P["rv_d"].astype(float).where(P["rv_d"] > 0))
    return lr.groupby(level="asset").transform(lambda s: s.expanding(min_periods=30).mean())


def pooled_loghar(P, H, until, zcols=()):
    """Pooled log-HAR(-X): log(y_H/H) - m on [1, log rv_d - m, log rv_w - m, log rv_m - m, z...]; expanding OLS,
    refit daily from sums accumulated by target-close date; forecast H exp(m + fit + s2/2) (kappa applied later)."""
    m = centre(P)
    base = [np.log(P[c].astype(float).where(P[c] > 0)) - m for c in ("rv_d", "rv_w", "rv_m")]
    X = np.column_stack([np.ones(len(P))] + [b.values for b in base] + [P[c].astype(float).values for c in zcols])
    X[~np.isfinite(X)] = np.nan
    yl = P[f"y{H}"].astype(float).values / H
    y = np.log(np.where(yl > 0, yl, np.nan)) - m.values
    ok = np.isfinite(X).all(1)
    train = ok & np.isfinite(y)
    end = pd.to_datetime(P[f"end{H}"]).values
    k = X.shape[1]
    grp = pd.Series(np.where(train)[0]).groupby(end[train]).indices
    ends = np.array(sorted(grp))
    if not len(ends):
        return pd.Series(np.nan, index=P.index)
    idx = np.where(train)[0]
    XtX = np.array([X[idx[grp[e]]].T @ X[idx[grp[e]]] for e in ends])
    Xty = np.array([X[idx[grp[e]]].T @ y[idx[grp[e]]] for e in ends])
    yy = np.array([(y[idx[grp[e]]] ** 2).sum() for e in ends])
    n = np.array([len(grp[e]) for e in ends], float)
    lmin = np.array([yl[idx[grp[e]]].min() for e in ends])
    lsum = np.array([yl[idx[grp[e]]].sum() for e in ends])
    cX, cy, cyy, cn = XtX.cumsum(0), Xty.cumsum(0), yy.cumsum(), n.cumsum()
    cmin, csum = np.minimum.accumulate(lmin), lsum.cumsum()
    dates = P.index.get_level_values("date").values
    out = np.full(len(P), np.nan)
    sel = np.where(ok & (dates <= np.datetime64(until)))[0]
    for d, ix in pd.Series(sel).groupby(dates[sel]).indices.items():
        j = np.searchsorted(ends, np.datetime64(d), side="left") - 1            # targets closed strictly before d
        if j < 0 or cn[j] < MINROWS:
            continue
        b = np.linalg.solve(cX[j] + 1e-9 * np.eye(k), cy[j])
        s2 = (cyy[j] - 2 * b @ cy[j] + b @ cX[j] @ b) / max(cn[j] - k, 1)
        rows = sel[ix]
        fc = np.exp(m.values[rows] + X[rows] @ b + s2 / 2)
        fc = np.where(~np.isfinite(fc) | (fc <= 0) | (fc < cmin[j]), csum[j] / cn[j], fc)   # one-sided filter
        out[rows] = H * fc
    return pd.Series(out, index=P.index)


def trees(P, H, until, zcols=()):
    """S8 recipe (gamma loss, library defaults, retrained each January) with optional proxies; NaN handled natively."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    cols = M.s8_features("crypto") + list(zcols)
    X = P[cols].astype(float).values
    yl = P[f"y{H}"].astype(float).values / H
    end = pd.to_datetime(P[f"end{H}"]).values
    dates = P.index.get_level_values("date").values
    out = np.full(len(P), np.nan)
    for Y in range(pd.Timestamp(dates.min()).year + 1, pd.Timestamp(until).year + 1):
        cut = np.datetime64(f"{Y}-01-01")
        tr = (end < cut) & np.isfinite(yl) & (yl > 0)
        te = (dates >= cut) & (dates < np.datetime64(f"{Y + 1}-01-01")) & (dates <= np.datetime64(until))
        if tr.sum() < 5 * MINROWS or not te.any():
            continue
        # a column with fewer than two distinct training values carries no information that year (e.g. DVOL before
        # 2021) and breaks the histogram binning; it is left out of that year's fit only
        keep = [j for j in range(X.shape[1]) if np.unique(X[tr, j][np.isfinite(X[tr, j])]).size >= 2]
        mdl = HistGradientBoostingRegressor(loss="gamma", random_state=SEED).fit(X[tr][:, keep], yl[tr])
        fc = mdl.predict(X[te][:, keep])
        fc = np.where((fc <= 0) | (fc < yl[tr].min()), yl[tr].mean(), fc)
        out[te] = H * fc
    return pd.Series(out, index=P.index)


def kappa_all(P, H):
    K = [pd.Series(M.kappa(g.droplevel("asset"), H), index=g.index) for _, g in P.groupby(level="asset", sort=False)]
    return pd.concat(K).reindex(P.index)


def forecasts(P, H, until, fam):
    """{model: Series} for B, X1..X5, T, T5 (close-to-close level: times kappa)."""
    K = kappa_all(P, H)
    F = {"B": pooled_loghar(P, H, until)}
    for k in ("F1", "F2", "F3", "F4", "F5"):
        F["X" + k[1]] = pooled_loghar(P, H, until, fam[k])
    F["T"] = trees(P, H, until)
    F["T5"] = trees(P, H, until, fam["F5"])
    return {k: v * K for k, v in F.items()}
