"""Contract tests for the crypto sentiment study (PREREG_SENT.md). Run:
~/.fund-runner/venv-vol/bin/python -I research/sentiment/test_sent.py"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "research", "volforecast"))
import features as FE  # noqa: E402
import sent_models as SM  # noqa: E402


def _panel(n_assets=8, n=900, H=7, seed=3):
    rng = np.random.default_rng(seed)
    cal = pd.date_range("2019-01-01", periods=n, freq="D")
    out = []
    for a in range(n_assets):
        z = pd.Series(rng.standard_normal(n), index=cal)
        rv = pd.Series(np.exp(-8 + 0.3 * z.shift(1).fillna(0) + rng.standard_normal(n) * 0.4), index=cal)
        D = pd.DataFrame({"rv": rv, "r2": rv * rng.chisquare(1, n), "ret": rng.standard_normal(n) * 0.02,
                          "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0})
        X = pd.concat([FE.common_features(D, lags=(7, 30)), FE.targets(D, horizons=(H,))], axis=1)
        X["zf"] = z
        X["asset"] = f"C{a}"
        out.append(X)
    P = pd.concat(out)
    P.index.name = "date"
    return P.reset_index().set_index(["asset", "date"]).sort_index()


def test_pooled_model_uses_only_closed_targets():
    H = 7
    P = _panel(H=H)
    d0 = P.index.get_level_values("date").unique()[600]
    f = SM.pooled_loghar(P, H, "2030-01-01", ["zf"])
    P2 = P.copy()
    late = pd.to_datetime(P2[f"end{H}"]) >= d0
    P2.loc[late, f"y{H}"] = P2.loc[late, f"y{H}"] * 40
    f2 = SM.pooled_loghar(P2, H, "2030-01-01", ["zf"])
    at = P.index.get_level_values("date") <= d0
    assert np.allclose(f[at].values, f2[at].values, equal_nan=True)
    assert not np.allclose(f[~at].values, f2[~at].values, equal_nan=True)


def test_feature_with_information_helps_in_synthetic():
    """A feature that drives next-day variance must lower QLIKE against the base on held-out rows (power check of the
    machinery, synthetic only)."""
    H = 1
    P = _panel(H=H)
    fb = SM.pooled_loghar(P, H, "2030-01-01")
    fx = SM.pooled_loghar(P, H, "2030-01-01", ["zf"])
    y = P[f"y{H}"].values
    ok = np.isfinite(fb.values) & np.isfinite(fx.values) & np.isfinite(y) & (y > 0)
    q = lambda f: np.mean(y[ok] / f[ok] - np.log(y[ok] / f[ok]) - 1)              # noqa: E731
    assert q(fx.values) < q(fb.values) * 0.97


def _with_synthetic_proxies(SF, bump=None):
    """Patch every proxy reader with synthetic series; `bump` (a date) multiplies that day's values by 10."""
    rng = np.random.default_rng(7)
    cal = SF.CAL
    base = {k: pd.Series(rng.random(len(cal)) + 1, index=cal) for k in ("w", "wm", "g", "gt", "gv", "dv", "fr")}
    met = pd.DataFrame({c: rng.random(len(cal)) + 1 for c in ("oi", "ls", "tk")}, index=cal)
    if bump is not None:
        for s in base.values():
            s.loc[bump] *= 10
        met.loc[bump] *= 10
    SF.wiki = lambda key: base["wm"] if key == "MARKET" else base["w"]
    SF.fng = lambda: base["g"] * 50
    SF.gdelt = lambda key, mode: base["gt"] if mode == "timelinetone" else base["gv"]
    SF.dvol = lambda c: base["dv"] * 50
    SF.funding = lambda sym: base["fr"] / 1e4
    SF.metrics = lambda sym: met
    return pd.Series(rng.random(len(cal)) * 1e-4 + 1e-5, index=cal)


def test_coin_features_never_see_the_origin_day():
    import importlib
    import sent_features as SF
    importlib.reload(SF)
    t = SF.CAL[2000]
    rv = _with_synthetic_proxies(SF)
    F0 = SF.coin_features("BTCUSDT", rv)
    importlib.reload(SF)
    _with_synthetic_proxies(SF, bump=t)
    F1 = SF.coin_features("BTCUSDT", rv)
    assert np.allclose(F0.loc[:t].values, F1.loc[:t].values, equal_nan=True), "a feature at t moved with day-t proxies"
    nxt = SF.CAL[2001]
    assert not np.allclose(F0.loc[nxt].values, F1.loc[nxt].values, equal_nan=True)   # day t enters at t+1
    importlib.reload(SF)


def test_family_lists():
    import sent_features as SF
    assert set(SF.FAM["F5"]) == set(SF.FAM["F1"] + SF.FAM["F2"] + SF.FAM["F3"] + SF.FAM["F4"])
    assert len(SF.FAM["F5"]) == 13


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
