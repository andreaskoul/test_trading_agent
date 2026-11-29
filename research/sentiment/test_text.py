"""Contract tests for the headline-text study (PREREG_TEXT.md). Run:
~/.fund-runner/venv-vol/bin/python -I research/sentiment/test_text.py"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "research", "volforecast"))
import sent_models as SM  # noqa: E402
import test_sent as T0  # noqa: E402
import text_features as TF  # noqa: E402
import text_score as TS  # noqa: E402


def _scores(days, per_day=3, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for d in days:
        for j in range(per_day):
            r = {"ts": pd.Timestamp(d, tz="UTC") + pd.Timedelta(hours=1 + 7 * j), "title": f"{d} {j}", "source": "x"}
            for s in TF.SC:
                p = rng.dirichlet([1, 1, 1])
                r.update({f"bear_{s}": p[0], f"neu_{s}": p[1], f"bull_{s}": p[2]})
            rows.append(r)
    return TS.dedup(pd.DataFrame(rows))


def test_day_boundary_is_utc_midnight():
    ts = pd.Series(pd.to_datetime(["2022-03-01 23:59:59", "2022-03-02 00:00:00", "2022-03-01 22:30:00"]))
    ts = ts.dt.tz_localize("UTC")
    got = TS.assign_day(ts).dt.strftime("%Y-%m-%d").tolist()
    assert got == ["2022-03-01", "2022-03-02", "2022-03-01"], got
    # a non-UTC timestamp is converted, not truncated: 2022-03-01 20:00 at UTC-5 is 01:00 UTC on 03-02
    ts2 = pd.Series([pd.Timestamp("2022-03-01 20:00", tz="America/New_York")])
    assert TS.assign_day(ts2).iloc[0] == pd.Timestamp("2022-03-02")


def test_dedup_same_day_only():
    D = pd.DataFrame({"ts": pd.to_datetime(["2022-01-01 01:00", "2022-01-01 05:00", "2022-01-02 01:00"], utc=True),
                      "title": ["same", "same", "same"], "source": ["a", "b", "a"]})
    out = TS.dedup(D)
    assert len(out) == 2 and out["day"].nunique() == 2
    assert out["ts"].iloc[0] == pd.Timestamp("2022-01-01 01:00", tz="UTC")                 # the first copy is kept


def test_abnormal_reference_excludes_today_and_future():
    cal = pd.date_range("2021-01-01", periods=300, freq="D")
    x = pd.Series(np.random.default_rng(0).standard_normal(300), index=cal)
    a = TF.abnormal(x)
    k = 200
    exp = x.iloc[k] - x.iloc[k - 90:k].mean()
    assert abs(a.iloc[k] - exp) < 1e-12
    x2 = x.copy()
    x2.iloc[k] += 100.0
    a2 = TF.abnormal(x2)
    assert np.allclose(a.iloc[:k].values, a2.iloc[:k].values, equal_nan=True)             # no look-ahead
    assert abs(a2.iloc[k] - a.iloc[k] - 100.0) < 1e-9                                     # today enters only as x(d)
    assert np.allclose(a.iloc[k + 91:].values, a2.iloc[k + 91:].values)                   # reference is 90 days
    assert a.iloc[:60].isna().all() and np.isfinite(a.iloc[60])                            # at least 60 days


def test_missing_day_is_missing_not_zero():
    days = [d for d in pd.date_range("2021-01-01", periods=200, freq="D") if d != pd.Timestamp("2021-05-01")]
    F = TF.features(TF.daily(_scores(days)), pd.date_range("2021-01-01", periods=200, freq="D"))
    assert F.loc["2021-05-01"].isna().all()
    assert F.loc["2021-05-02"].notna().all()


def test_lag_blocks_and_indicator():
    cal = pd.date_range("2021-01-01", periods=200, freq="D")
    F = TF.features(TF.daily(_scores(cal)), cal)
    b0, b1 = TF.market_block(F, "A", 0), TF.market_block(F, "A", 1)
    assert np.allclose(b0["A0_bear1_CB"].shift(1).values[100:], b1["A1_bear1_CB"].values[100:])
    t = pd.Timestamp("2021-06-01")
    assert b0.loc[t, "A0_bear1_CB"] == F.loc[t, "bear1_CB"]                               # lag 0 = same UTC day
    ok = b0[TF.ok_col("A", 0)]
    allf = b0[TF.cols("A", 0, "Q5")].notna().all(1)
    assert set(ok[allf].unique()) == {0.0} and ok[~allf].isna().all()


def test_zero_indicator_changes_nothing_but_rows():
    """B with the all-zero indicator equals B without it where the indicator exists from the start (§4)."""
    H = 7
    P = T0._panel(H=H)
    P["ok"] = 0.0
    a = SM.pooled_loghar(P, H, "2030-01-01")
    b = SM.pooled_loghar(P, H, "2030-01-01", ["ok"])
    m = np.isfinite(a.values) & np.isfinite(b.values)
    # the coefficient of the zero column is 0; the only trace is one degree of freedom in s2 = SSR / (n - k), which
    # moves the forecast by < 1e-4 relative (measured max 4.1e-5 on this fixture), and Y_k carry the same column
    assert m.sum() > 1000 and np.allclose(a.values[m], b.values[m], rtol=1e-4)
    assert not np.allclose(a.values[m], b.values[m], rtol=1e-8)                           # the test can tell them apart
    # and where the indicator is missing, B neither trains nor forecasts on those rows
    d = P.index.get_level_values("date")
    P.loc[d < d.unique()[400], "ok"] = np.nan
    c = SM.pooled_loghar(P, H, "2030-01-01", ["ok"])
    assert np.isnan(c.values[d < d.unique()[400]]).all()
    assert not np.allclose(c.values[m & (d >= d.unique()[600])], a.values[m & (d >= d.unique()[600])])


def test_manifest_refuses_tampered_archive():
    real = TS.man
    try:
        TS.man = lambda: {"files": {TS.RAW["B"]: "0" * 64}}
        try:
            TS.checked(TS.RAW["B"])
        except SystemExit:
            pass
        else:
            raise AssertionError("a wrong sha256 was accepted")
    finally:
        TS.man = real


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as e:                                                  # noqa: BLE001
                fails += 1
                print(f"FAIL {name}: {e!r}")
    print(f"{fails} failed")
    sys.exit(1 if fails else 0)
