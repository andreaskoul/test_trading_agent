"""Contract tests for the noise measures (noise.py, PREREG_VOL.md Amendment 2). Each has a planted fault or a
null case it must get right. Run: ~/.fund-runner/venv-vol/bin/python -I research/volforecast/test_noise.py"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import noise as N  # noqa: E402


def _sim(days, slots, sig, omega, seed):
    """Efficient log price with constant per-slot variance sig^2, observed with i.i.d. noise of variance omega^2."""
    rng = np.random.default_rng(seed)
    p = np.cumsum(rng.standard_normal((days, slots + 1)) * sig, axis=1)
    obs = p + rng.standard_normal(p.shape) * omega
    return np.diff(obs, axis=1)


def test_two_freq_recovers_planted_noise():
    sig, om = 1e-3, 4e-4
    R = _sim(4000, 78, sig, om, 1)
    X = N.two_freq_noise(R, 5, 5, 30)
    est = X["omega2"].mean()
    assert abs(est / om ** 2 - 1) < 0.08, est / om ** 2
    assert X["ac1"].mean() < -0.05                                  # bid-ask-like bounce shows negative autocorrelation


def test_two_freq_null_no_noise():
    """Null case: with no noise the estimator is ~0 and the share of RV_fast attributed to noise is ~0."""
    R = _sim(4000, 78, 1e-3, 0.0, 2)
    X = N.two_freq_noise(R, 5, 5, 30)
    assert abs(X["omega2"].mean()) < 0.05 * (4e-4) ** 2
    assert abs(X["noise_share"].median()) < 0.05
    assert abs(X["ac1"].mean()) < 0.02


def test_aggregate_blocks_and_missing():
    R = np.arange(12, dtype=float).reshape(2, 6)
    R[1, 4] = np.nan
    A = N.aggregate(R, 3)
    assert A[0, 0] == 0 + 1 + 2 and A[0, 1] == 3 + 4 + 5
    assert np.isnan(A[1, 1]) and A[1, 0] == 6 + 7 + 8


def test_interval_score():
    assert N.interval_score(np.array([1.0]), np.array([0.5]), np.array([2.0]), 0.2)[0] == 1.5
    assert abs(N.interval_score(np.array([0.1]), np.array([0.5]), np.array([2.0]), 0.2)[0] - (1.5 + 10 * 0.4)) < 1e-12


def _panel(n=300):
    idx = pd.MultiIndex.from_product([["A"], pd.bdate_range("2020-01-01", periods=n)], names=["asset", "date"])
    rng = np.random.default_rng(3)
    e = pd.Series(rng.standard_normal(n), index=idx)
    dates = idx.get_level_values("date")
    end = pd.Series(list(dates[5:]) + [pd.NaT] * 5, index=idx)                 # target closes 5 sessions later
    return e, end


def test_past_error_uses_only_closed_targets():
    e, end = _panel()
    x = N.past_mean_sq_error(e, end)
    t0 = 150
    e2 = e.copy()
    e2.iloc[t0 - 4:] = 100.0                                                   # rows whose targets close at or after t0+1
    x2 = N.past_mean_sq_error(e2, end)
    # origin t0 may use rows whose target closed strictly before t0: rows <= t0-6 (row s closes at s+5)
    assert np.allclose(x.iloc[:t0 + 1].values, x2.iloc[:t0 + 1].values, equal_nan=True)


def test_past_error_fault_is_detected():
    """Planted fault: allowing targets that close ON the origin date (side='right') must change the feature."""
    e, end = _panel()
    good = N.past_mean_sq_error(e, end)
    ens = pd.to_datetime(end.values).values
    dt = e.index.get_level_values("date").values
    ok = ~pd.isna(ens)
    order = np.argsort(ens[ok])
    c = np.r_[0.0, np.cumsum(e.values[ok][order] ** 2)]
    k = np.searchsorted(ens[ok][order], dt, side="right")
    lo = np.maximum(0, k - N.ERR_WIN)
    bad = np.where(k - lo >= 10, (c[k] - c[lo]) / np.maximum(k - lo, 1), np.nan)
    assert not np.allclose(good.values, bad, equal_nan=True)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("ok  ", name)
        except Exception as e:                                                  # noqa: BLE001
            fails += 1
            print("FAIL", name, repr(e)[:200])
    sys.exit(1 if fails else 0)
