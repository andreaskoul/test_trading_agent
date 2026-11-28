"""Contract tests for the volatility study's data layer (research/volforecast). Each test has a planted fault that it
must reject. Run: ~/.fund-runner/venv-vol/bin/python -I research/volforecast/test_vol.py"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as DATA  # noqa: E402
import features as F  # noqa: E402

IDX = pd.bdate_range("2020-01-01", periods=300)


def _series(vals):
    return pd.Series(np.asarray(vals, float), index=IDX[:len(vals)])


def test_forward_target_window_is_t_plus_1_to_t_plus_h():
    rv = _series(np.arange(1, 101))
    for H in (1, 5, 22):
        y = F.forward_target(rv, H)
        t = 10
        assert abs(y.iloc[t] - H * np.mean(np.arange(t + 2, t + 2 + H))) < 1e-9, H   # rv[t+1..t+H] = t+2..t+H+1
        assert y.iloc[-H:].isna().all()                                            # incomplete windows dropped
        assert y.iloc[:-H].notna().all()


def test_forward_target_fault_includes_day_t():
    """Planted fault: a target that includes day t (shift 0) must disagree with the registered one."""
    rv = _series(np.arange(1, 101))
    bad = 5 * rv.rolling(5).mean().shift(-4)                                      # rv[t..t+4]
    assert (F.forward_target(rv, 5) - bad).abs().max() > 1


def test_forward_target_valid_share():
    v = np.ones(60)
    v[11:13] = np.nan                                                              # 2 of the 5 days after t=10 missing
    y5 = F.forward_target(_series(v), 5)
    assert np.isnan(y5.iloc[10])                                                   # 3/5 valid < 80%
    v[12] = 1
    y5 = F.forward_target(_series(v), 5)
    assert abs(y5.iloc[10] - 5.0) < 1e-12                                          # 4/5 valid: H x mean of valid


def _frame(n=300, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.standard_normal(n) * 0.01
    c = 100 * np.exp(np.cumsum(r))
    o = c * np.exp(rng.standard_normal(n) * 0.002)
    h = np.maximum(o, c) * np.exp(np.abs(rng.standard_normal(n)) * 0.004)
    lo = np.minimum(o, c) * np.exp(-np.abs(rng.standard_normal(n)) * 0.004)
    D = pd.DataFrame({"open": o, "high": h, "low": lo, "close": c}, index=IDX[:n])
    D["ret"] = np.log(D["close"]).diff()
    D["rv"] = D["ret"] ** 2 * (1 + rng.random(n))
    D["r2"] = D["ret"] ** 2
    return D


def test_features_have_no_lookahead():
    D = _frame()
    X0 = F.common_features(D)
    t0 = 200
    D2 = D.copy()
    D2.iloc[t0 + 1:, :] = D2.iloc[t0 + 1:, :] * 3                                  # change only the future
    X1 = F.common_features(D2)
    a, b = X0.iloc[:t0 + 1], X1.iloc[:t0 + 1]
    assert np.allclose(a.values, b.values, equal_nan=True), "a feature at t moved when only t+1.. changed"


def test_lookahead_fault_is_detected():
    """Planted fault: a centred rolling mean reads the future; the same comparison must catch it."""
    D = _frame()
    t0 = 200
    D2 = D.copy()
    D2.iloc[t0 + 1:, :] *= 3
    f0 = D["rv"].rolling(5, center=True).mean().iloc[:t0 + 1]
    f1 = D2["rv"].rolling(5, center=True).mean().iloc[:t0 + 1]
    assert not np.allclose(f0.values, f1.values, equal_nan=True)


def test_masked_days_are_excluded_from_features():
    D = _frame()
    mask = pd.Series(False, index=D.index)
    mask.iloc[150] = True
    D2 = D.copy()
    D2.iloc[150, D2.columns.get_loc("rv")] = 1e3                                    # a huge report-day value
    X = F.common_features(D2, mask=mask)
    assert X["rv_w"].iloc[150:155].max() < 1                                         # never enters the averages


def test_realised_measures():
    rng = np.random.default_rng(1)
    r = rng.standard_normal(200_000) * 0.001
    m = DATA.measures(r)
    assert abs(m["rv"] - (r ** 2).sum()) < 1e-15
    assert abs(m["rs_pos"] + m["rs_neg"] - m["rv"]) < 1e-12
    assert abs(m["bv"] / m["rv"] - 1) < 0.01                                        # Gaussian: BV ~ RV
    rj = r.copy()
    rj[1000] = 0.05                                                                 # a jump
    mj = DATA.measures(rj)
    assert mj["rv"] - mj["bv"] > 0.5 * 0.05 ** 2                                    # BV is robust to the jump


def test_to15_sums_triples():
    R5 = pd.DataFrame(np.arange(78 * 2, dtype=float).reshape(2, 78), index=IDX[:2],
                      columns=[f"r{i:02d}" for i in range(1, 79)])
    R5.iloc[1, 3:6] = np.nan
    Q = F.to15(R5)
    assert Q.shape == (2, 26)
    assert Q.iloc[0, 0] == 0 + 1 + 2 and Q.iloc[0, 25] == 75 + 76 + 77
    assert np.isnan(Q.iloc[1, 1])                                                   # all three missing -> NaN


def test_early_close_truncation():
    F.EARLY = {pd.Timestamp("2020-01-02")}
    D = pd.DataFrame(np.ones((2, 26)), index=IDX[:2], columns=[f"q{i:02d}" for i in range(1, 27)])
    R = F.intraday(D, 15)
    assert R.iloc[1].notna().sum() == 14 and R.iloc[0].notna().sum() == 26          # 09:30-13:00 = 14 slots
    F.EARLY = None


def test_rolling_ls_matches_brute_force():
    """The cumulative-sum rolling regression equals lstsq on rows p-H-WIN .. p-H-1, weighted or not."""
    import models as M
    rng = np.random.default_rng(3)
    T, H = 1800, 5
    X = np.column_stack([np.ones(T), rng.random((T, 3))])
    y = X @ [0.1, 1, 2, -1] + rng.standard_normal(T) * 0.1
    y[rng.random(T) < 0.05] = np.nan
    w = rng.random(T) + 0.5
    for ww in (None, w):
        beta, n, _, _ = M.rolling_ls(X, y, H, w=ww)
        for p in (M.MINROWS + H + 50, 1200, T - 1):
            lo, hi = max(0, p - H - M.WIN), p - H
            ok = np.isfinite(y[lo:hi])
            sw = np.sqrt(np.ones(hi - lo) if ww is None else ww[lo:hi])[ok]
            b = np.linalg.lstsq(X[lo:hi][ok] * sw[:, None], y[lo:hi][ok] * sw, rcond=None)[0]
            assert np.allclose(beta[p], b, atol=1e-8), (p, beta[p], b)
            assert n[p] == ok.sum()


def test_rolling_ls_fault_window_off_by_one():
    """Planted fault: a window that includes row p-H (target not yet closed) must give different coefficients."""
    import models as M
    rng = np.random.default_rng(4)
    T, H = 1500, 5
    X = np.column_stack([np.ones(T), rng.random((T, 2))])
    y = X @ [0.0, 1, 1] + rng.standard_normal(T)
    beta, _, _, _ = M.rolling_ls(X, y, H)
    p = 1200
    lo, hi = p - H - M.WIN + 1, p - H + 1                                          # shifted by one: leaks row p-H
    b_bad = np.linalg.lstsq(X[lo:hi], y[lo:hi], rcond=None)[0]
    assert not np.allclose(beta[p], b_bad, atol=1e-10)


def test_stop_hits_matches_loop():
    import evaluate as EV
    rng = np.random.default_rng(5)
    idx = pd.MultiIndex.from_product([["A", "B"], IDX[:200]], names=["asset", "date"])
    ret = pd.Series(rng.standard_normal(400) * 0.02, index=idx)
    ret.iloc[50] = np.nan
    P = pd.DataFrame({"ret": ret})
    F = pd.DataFrame({"m": rng.random(400) * 0.01 + 0.002}, index=idx)
    H = 10
    rows = idx[(np.arange(400) % 200) < 180]
    got, _ = EV.stop_hits(P, F, H, ["m"], rows)
    hit = tot = 0
    for a in ("A", "B"):
        r = ret.loc[a].values
        for p in range(180):
            if p + H >= 200 or np.isnan(r[p + 1:p + H + 1]).any():
                continue
            path = np.cumsum(r[p + 1:p + H + 1])
            W = math.sqrt(F.loc[(a, IDX[p]), "m"])
            hit += (path.min() <= -2 * W) + (path.max() >= 2 * W)
            tot += 2
    assert abs(got["m"] - hit / tot) < 1e-12, (got["m"], hit / tot)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("ok  ", name)
        except Exception as e:                                                       # noqa: BLE001
            fails += 1
            print("FAIL", name, repr(e)[:200])
    sys.exit(1 if fails else 0)
