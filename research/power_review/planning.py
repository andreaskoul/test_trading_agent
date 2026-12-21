"""Paired power sensitivities. No loader. Use only artificial or authorized development inputs."""
import math

import numpy as np
from scipy.optimize import brentq
from scipy.stats import nct, t


def unknown_sd(k, N=98, power=.8):
    """Exact only for IID Gaussian weekly differences with unknown variance."""
    if type(k) is not int or k < 2 or type(N) is not int or N < 1 or not .5 <= power < 1:
        raise ValueError('horizon, count or power')
    c = t.isf(.1/N, k-1)
    d = brentq(lambda x: nct.sf(c, k-1, x*math.sqrt(k))-power, 0., 1e4)
    return dict(critical=float(c), standardized=float(d),
                max_TE_bp_for_1bp_week=math.sqrt(52)/d, min_annual_bp_if_TE100bp=math.sqrt(52)*d*100)


def _paths(centered, periods, length, draws, rng):
    """Circular blocks preserve all columns together. Return simulated sample means."""
    size = len(centered)
    nb = (periods+length-1)//length
    out = np.empty((draws, 3))
    for j in range(0, draws, 256):
        batch = min(draws-j, 256)
        starts = rng.integers(0, size, size=(batch, nb))
        indices = (starts[:, :, None] + np.arange(length)) % size
        out[j:j+batch] = centered[indices.reshape(batch, -1)[:, :periods]].mean(axis=1)
    return out


def joint_screen(dev, periods, normal_se, N=98, draws=99999):
    """Pre-read planning approximation, never an actual p-value or lock.

    Columns are paired weekly loss savings at live costs, 5 bp and gross.
    Each column is centered then shifted by half its development mean.
    normal_se is the forecast SE of the live-cost mean at the planned horizon.
    The empirical critical means come from independent null simulations.
    """
    from scipy.stats import norm
    x = np.asarray(dev, dtype=float)
    if (x.ndim != 2 or x.shape[1] != 3 or len(x) < 52 or not np.isfinite(x).all()
            or np.ptp(x[:, 0]) == 0 or type(periods) is not int or periods < 13
            or type(N) is not int or N < 1 or type(draws) is not int or draws < 999
            or not math.isfinite(normal_se) or normal_se <= 0):
        raise ValueError('development inputs')
    mu = x.mean(axis=0)
    centered = x-mu
    rng = np.random.default_rng(20261215)
    critical = [normal_se * norm.isf(.1/N)]
    for length in (4, 13):
        draws0 = _paths(centered, periods, length, draws, rng)
        critical.append(np.quantile(draws0[:, 0], 1-.1/N, method='higher'))
    out = {}
    for length in (4, 13):
        trial = _paths(centered, periods, length, draws, rng) + .5 * mu
        success = (trial[:, 0] > max(critical)) & (trial[:, 1] >= 0) & (trial[:, 2] > 0)
        out[length] = float(success.mean())
    return dict(critical_means=list(map(float, critical)), sensitivity=out, lower=min(out.values()))


if __name__ == '__main__':
    import json
    print(json.dumps({k: unknown_sd(k) for k in (13, 26, 46, 52, 350)}, indent=2))
