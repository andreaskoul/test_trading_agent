"""Array kernels for the unsigned hedge design. No file, data-feed or trading hooks.

Inputs are pre-aligned and restricted to a decision's information set by the caller.
All amounts are decimals. Any non-finite result or numerical failure is a defect.
"""
import numpy as np


def require(ok, label):
    if not ok:
        raise ValueError(label)


def array(x, dim):
    a = np.asarray(x, dtype=float)
    require(a.ndim == dim and a.size > 0 and np.isfinite(a).all(), 'shape or nonfinite')
    return a


def b1_at(features, target, maturity, cutoff):
    """OLS intercept + hf21, hf63, daily. maturity is the target's last session ID."""
    x = np.asarray(features, float)
    y = np.asarray(target, float)
    m = np.asarray(maturity)
    require(x.shape == (len(m), 3) and y.shape == m.shape and m.ndim == 1
            and m.dtype.kind in 'iu' and (m >= 0).all() and type(cutoff) is int,
            'B1 input or maturity')
    take = m <= cutoff
    xx = array(x[take], 2)
    yy = array(y[take], 1)
    require(len(yy) > 4, 'B1 history')
    coef, _, rank, _ = np.linalg.lstsq(np.c_[np.ones(len(yy)), xx], yy, rcond=None)
    require(rank == 4, 'B1 rank')
    return coef


def _neutral(y, m, x, train):
    """Refit intercepts and market projections within each fold."""
    market = np.c_[np.ones(len(y)), m]
    a = np.column_stack((y, x))
    b, _, rank, _ = np.linalg.lstsq(market[train], a[train], rcond=None)
    require(rank == 2, 'singular market')
    z = a - market @ b
    norms = np.sqrt(np.mean(z[train, 1:] ** 2, axis=0))
    require((norms > 1e-12).all(), 'flat prototype')
    return z[:, 0], z[:, 1:] / norms, norms, b[1, 1:]


GRID = np.geomspace(1., .05, 16)


def _path(x, y):
    """MCP gamma 3, cyclic coordinate descent, warm start from the null."""
    gram = x.T @ x / len(y)
    cov = x.T @ y / len(y)
    scale = np.max(np.abs(cov))
    b = np.zeros(len(cov))
    for frac in GRID:
        lam = frac * scale
        for _ in range(500):
            prev = b.copy()
            for j in range(len(b)):
                # columns standardized to mean square one
                z = cov[j] - gram[j] @ b + b[j]
                if abs(z) <= lam:
                    b[j] = 0.
                elif abs(z) < 3 * lam:
                    b[j] = np.sign(z) * (abs(z) - lam) * 1.5
                else:
                    b[j] = z
            if np.max(np.abs(b - prev)) <= 1e-10 * max(1., scale):
                break
        else:
            raise ValueError('MCP convergence')
        yield b.copy()


def _refit(x, y, b):
    ix = np.flatnonzero(b)
    if len(ix) > 20:
        return None
    out = np.zeros_like(b)
    if len(ix):
        fit, _, rank, _ = np.linalg.lstsq(x[:, ix], y, rcond=None)
        if rank != len(ix):
            return None
        out[ix] = fit
    return out


def select(y, market, etfs, sessions, keep, previous=None):
    """One stock, 63 sessions, ordered ETF IDs. keep drops whole report/gap days.

    Four expanding validation blocks of seven calendar-session slots. One session
    embargo. Loss uses post-selection OLS. Shrink on final selected support only.
    Caller supplies previous coefficients reindexed to the same ETF IDs.
    """
    day = np.asarray(sessions)
    mask = np.asarray(keep)
    require(day.ndim == 1 and day.dtype.kind in 'iu' and mask.dtype.kind == 'b'
            and set(day) == set(range(63)) and (np.diff(day) >= 0).all()
            and mask.shape == (63,) and mask.sum() >= 50, 'session mask')
    y, m, x = array(y, 1), array(market, 1), array(etfs, 2)
    require(len(day) == len(y) == len(x) == len(m), 'unaligned')
    old = np.zeros(x.shape[1]) if previous is None else array(previous, 1)
    require(old.shape == (x.shape[1],), 'old weights')
    use = mask[day]
    loss = np.full((len(GRID), 4), np.inf)
    for k, start in enumerate((35, 42, 49, 56)):
        train = use & (day < start - 1)
        valid = use & (day >= start) & (day < start + 7)
        require(len(np.unique(day[train])) >= 24 and len(np.unique(day[valid])) >= 3,
                'fold coverage')
        u, z, _, _ = _neutral(y, m, x, train)
        for i, b in enumerate(_path(z[train], u[train])):
            fit = _refit(z[train], u[train], b)
            if fit is not None:
                loss[i, k] = np.mean((u[valid] - z[valid] @ fit)**2)
    means = loss.mean(axis=1)
    best = int(means.argmin())
    require(np.isfinite(means[best]), 'no valid model')
    upper = means[best] + loss[best].std(ddof=1) / 2
    u, z, norms, loading = _neutral(y, m, x, use)
    for i, b in enumerate(_path(z[use], u[use])):
        if means[i] <= upper:
            fit = _refit(z[use], u[use], b)
            if fit is not None:
                out = np.where(b != 0, (fit / norms + old) / 2, 0.)
                return out, loading, float(GRID[i])
    raise ValueError('full refit outside cap')


def instruments(beta, slopes, market_loadings):
    """Actual SPY and ETF positions per +1 stock, for x_k = ETF_k - gamma_k SPY."""
    b, g = array(slopes, 1), array(market_loadings, 1)
    require(b.shape == g.shape and np.isfinite(beta), 'exposures')
    return np.r_[-beta + b @ g, -b]


def week(stock, spy, etfs, beta, slopes, market_loadings, cost0, cost1):
    """Collapse all same-week errors together. Caller enforces paired IDs and dates."""
    r, a = array(stock, 1), array(etfs, 1)
    b, g = array(slopes, 2), array(market_loadings, 2)
    bet, c0, c1 = [array(v, 1) for v in (beta, cost0, cost1)]
    require(b.shape == g.shape == (len(r), len(a)) and r.shape == bet.shape == c0.shape == c1.shape
            and np.isfinite(spy) and min(c0.min(), c1.min()) >= 0, 'paired panel')
    e0 = r - bet * spy
    offset = (b * (a - g * spy)).sum(axis=1)
    e1 = e0 - offset
    base = np.mean((e0 - c0)**2)
    new = np.mean((e1 - c1)**2)
    return dict(base=float(base), candidate=float(new), net=float(base - new),
                gross=float(np.mean(2*e0*offset - offset**2)),
                extra_cost=float(np.mean(c1-c0)))
