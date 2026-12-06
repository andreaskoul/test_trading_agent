"""Contract tests for the crypto-news study (CLAUDE.md rule 12), on real fixtures cut from the downloaded files.

    python -I research/crypto_news/test_crypto_news.py

Each test is built to fail under the defect it guards against; the mutations named in the docstrings were tried.
"""
import io
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, "fixtures")
os.environ["CRYPTO_DATA"] = FX                                              # loaders read the fixtures
sys.path.insert(0, HERE)
import binance_load as BL  # noqa: E402
import features as FE  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402
import state as SA  # noqa: E402
import stream as STR  # noqa: E402

NL.RAW = os.path.join(FX, "raw")


def test_cryptopanic_exclusions():
    """Social posts out, outlet rows in; times read as UTC. Mutation: dropping the SOCIAL filter fails it."""
    d = NL.cryptopanic()
    raw = pd.read_csv(os.path.join(NL.RAW, "cryptopanic_x", "news_currencies_source_joinedResult.csv"))
    assert len(raw) == 7 and len(d) == 3
    assert not d["source"].isin(["twitter.com", "reddit.com"]).any()
    first = raw[raw["sourceDomain"] == "cointelegraph.com"].iloc[0]
    assert d["published_utc"].iloc[0] == pd.Timestamp(first["newsDatetime"], tz="UTC")


def test_cryptovision_drops_cryptopanic_rows():
    """CryptoVision rows from cryptopanic.com (6 h late) are excluded. Mutation: keeping them fails it."""
    d = NL.cryptovision()
    assert len(d) == 5 and not (d["source"] == "cryptopanic.com").any()


def test_availability_rule():
    """Publication + L for archives without an ingestion time; katelabs uses ingested_at.
    Mutation: using published_utc for katelabs fails it."""
    d = NL.load_all()
    av = STR.availability(d, 30)
    k = d["archive"] == "katelabs"
    assert (av[k] == d.loc[k, "available_utc"]).all()
    assert (av[~k] == d.loc[~k, "published_utc"] + pd.Timedelta(minutes=30)).all()
    assert (av[k] > d.loc[k, "published_utc"]).all()


def test_sim_prev_sees_only_strictly_earlier_within_24h():
    """Mutation: side='right' in first_same (ties see each other) or a 48 h window fails it."""
    t0 = pd.Timestamp("2021-01-01", tz="UTC")
    a = pd.Series([t0, t0, t0 + pd.Timedelta(hours=1), t0 + pd.Timedelta(hours=26)])
    v = np.tile(np.array([[1.0, 0.0]], np.float32), (4, 1))
    s = STR.sim_prev(a.values, v)
    assert s[0] == -1 and s[1] == -1                                         # same instant: not earlier
    assert abs(s[2] - 1) < 1e-6                                              # sees both at t0
    assert s[3] == -1                                                        # 25 h after the last one


def test_near_duplicates_need_the_same_numbers():
    """Amendment A1: a dated series item is not a near duplicate of the previous day's; a re-post with the same
    numbers is. Mutation: dropping the group condition in sim_prev fails it."""
    t0 = pd.Timestamp("2021-10-18 12:00", tz="UTC")
    titles = ["Market Analysis Report (18 Oct 2021)", "Market Analysis Report (19 Oct 2021)",
              "Beeple NFT Sold for Record-Setting $69.3M", "Beeple NFT Artwork Sells for $69.3 Million",
              "Ethereum 2.0 goes live", "Eth2 goes live", "Bitcoin passes $1,000", "Bitcoin passes $1000.0"]
    a = pd.Series([t0 + pd.Timedelta(hours=h) for h in (0, 20, 1, 2, 3, 4, 5, 6)])
    order = np.argsort(a.values, kind="stable")
    a, titles = a.iloc[order].reset_index(drop=True), [titles[i] for i in order]
    g = np.array([STR.numkey(t) for t in titles])
    v = np.tile(np.array([[1.0, 0.0]], np.float32), (len(titles), 1))
    s = dict(zip(titles, STR.sim_prev(a.values, v, group=g)))
    assert s["Market Analysis Report (19 Oct 2021)"] == -1                  # 18 vs 19: different items
    assert abs(s["Beeple NFT Artwork Sells for $69.3 Million"] - 1) < 1e-6   # same numbers: a re-post
    assert abs(s["Eth2 goes live"] - 1) < 1e-6                              # 2.0 == 2
    assert abs(s["Bitcoin passes $1000.0"] - 1) < 1e-6                      # 1,000 == 1000.0


def test_features_ignore_future_headlines():
    """A1 memory at t uses only avail <= t. Mutation: searchsorted side='right' in candle_index fails it."""
    T = pd.date_range("2021-01-01 00:15", periods=12, freq="15min", tz="UTC")
    st = pd.DataFrame({"avail": [T[0] - pd.Timedelta(minutes=5), T[3], T[3] + pd.Timedelta(seconds=1)]})
    V = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 1.0]], np.float32)
    k = FE.candle_index(st["avail"], T)
    assert list(k) == [0, 3, 4]                                              # exactly at t belongs to candle t
    F1, _ = FE.mean_memory(st, V, T, halves=("1h",))
    V2 = V.copy()
    V2[2] = [5.0, 5.0]                                                       # change only the late headline
    F2, _ = FE.mean_memory(st, V2, T, halves=("1h",))
    assert np.allclose(F1.iloc[:4].values, F2.iloc[:4].values)
    assert not np.allclose(F1.iloc[4].values, F2.iloc[4].values)


def test_state_uses_only_headlines_before_tau():
    """S(tau) is fitted on avail < tau; a headline at tau is flow, not state. Mutation: 'right' in hi fails it."""
    rng = np.random.default_rng(0)
    T = pd.date_range("2021-01-08 00:15", periods=8, freq="15min", tz="UTC")
    n = 200
    avail = pd.Series(np.sort(T[0] - pd.to_timedelta(rng.uniform(60, 6 * 86400, n), unit="s")))
    tau = T[4]
    avail = pd.concat([avail, pd.Series([tau])], ignore_index=True)
    V = SA.unit(rng.normal(size=(n + 1, 16)).astype(np.float32))
    st = pd.DataFrame({"avail": avail})
    axes = SA.unit(rng.normal(size=(5, 16)))
    S1, F1 = SA.run(st, V, T, 1, axes, 0.5, workers=1)
    V2 = V.copy()
    V2[-1] = -V2[-1]
    S2, F2 = SA.run(st, V2, T, 1, axes, 0.5, workers=1)
    assert S1.loc[tau, "n_nodes"] == n and S2.loc[:tau].equals(S1.loc[:tau])
    later = S1.index > tau
    assert (S1.loc[later, "n_nodes"] == n + 1).all()
    assert (F1["idx"] == n).sum() == 1                                       # it is flow of the state before tau


def test_binance_timestamp_unit_change():
    """The 2024-12 file is in ms and the 2025-01 file in us; after reading, the minutes are contiguous.
    Mutation: a fixed unit='ms' fails it."""
    out = []
    for f in ("BTCUSDT-1m-2024-12.csv", "BTCUSDT-1m-2025-01.csv"):
        raw = pd.read_csv(os.path.join(FX, "binance", f), header=None, names=BL.COLS)
        t, unit = BL.to_utc(raw["open_time"])
        out.append((t, unit))
    assert [u for _, u in out] == ["ms", "us"]
    t = out[0][0].append(out[1][0])
    assert (np.diff(t.values).astype("timedelta64[s]").astype(int) == 60).all()
    assert out[1][0][0] == pd.Timestamp("2025-01-01", tz="UTC")


def test_targets_and_guard():
    """Targets are entry-to-entry log returns; a missing minute voids the target; nothing after the open window.
    Mutation: removing the completeness mask or the guard fails it."""
    raw = pd.read_csv(os.path.join(FX, "binance", "BTCUSDT-1m-2021-06-01.csv"), header=None, names=BL.COLS)
    raw["open_time"], _ = BL.to_utc(raw["open_time"])
    m = raw.set_index("open_time")
    drop = pd.Timestamp("2021-06-01 03:07", tz="UTC")
    m = m.drop(drop)
    MK.minutes = lambda sym, s, e: m                                         # the real day, one minute removed
    c = MK.candles("BTCUSDT", "2021-06-01", "2021-06-01 23:00")
    y, rv = MK.targets(c, "1h")
    t = pd.Timestamp("2021-06-01 01:00", tz="UTC")
    e = m["open"]
    assert abs(y[t] - np.log(e[t + pd.Timedelta(hours=1)] / e[t])) < 1e-12
    assert np.isnan(y[pd.Timestamp("2021-06-01 02:30", tz="UTC")])          # window holds 03:07
    assert np.isfinite(y[pd.Timestamp("2021-06-01 03:15", tz="UTC")])
    try:
        MK.candles("BTCUSDT", "2021-12-01", "2022-01-02")
        raise AssertionError("guard did not refuse a date after the open window")
    except SystemExit:
        pass


def test_oos_trains_only_on_targets_that_have_ended():
    """At a refit at s, a training row t needs t + H <= s. Mutation: dropping the purge (t <= s) fails it."""
    import evaluate as EV
    T = pd.date_range("2021-01-01 00:15", "2021-03-31", freq="15min", tz="UTC")
    rng = np.random.default_rng(1)
    tns = T.values.astype("datetime64[ns]").astype(np.int64).astype(np.float64)            # ns, whatever T's unit
    X = pd.DataFrame({"tns": tns, "x": rng.normal(size=len(T))}, index=T)
    y = pd.Series(rng.normal(size=len(T)), index=T)
    seen = []
    real = EV._ridge_path

    def spy(Xtr, ytr, Xte, alphas):
        seen.append((Xtr[:, 0].max(), Xte[:, 0].min()))
        return real(Xtr, ytr, Xte, alphas)
    EV._ridge_path = spy
    try:
        H = 96
        EV.oos(X, y, H, "ridge", [1.0], pd.Timestamp("2021-02-01", tz="UTC"), T[-1], T[0])
    finally:
        EV._ridge_path = real
    assert len(seen) == 2
    for tr_max, te_min in seen:
        s = pd.Timestamp(int(te_min), tz="UTC").floor("D")                    # the refit at the month start
        assert pd.Timestamp(int(tr_max), tz="UTC") + pd.Timedelta(minutes=15 * H) <= s


def test_a3_frame_ignores_future_headlines():
    """A3 per-candle features at t (as-of state + flow) do not change when later headlines change.
    Mutation: reindex(method='bfill') in the as-of join fails it."""
    import build as BD
    import features as FE2
    rng = np.random.default_rng(2)
    T = pd.date_range("2021-01-01 00:15", "2021-02-12", freq="15min", tz="UTC")
    n = 4000
    avail = pd.Series(np.sort(T[0] - pd.Timedelta(days=8) + pd.to_timedelta(
        rng.uniform(0, (T[-1] - T[0]).total_seconds() + 8 * 86400, n), unit="s")))
    keep = pd.DataFrame({"avail": avail, "sim_prev24": 0.0, "dup_sim": 0.0})
    V = SA.unit(rng.normal(size=(n, 16)).astype(np.float32))
    axes = SA.unit(rng.normal(size=(5, 16)))
    ech = FE2.echo(keep, 0.9, T)
    cut = pd.Timestamp("2021-02-08 03:00", tz="UTC")
    F1, _, _ = BD.a3_frame(keep, V, T, "loose", axes, 0.5, ech, workers=2)
    V2 = V.copy()
    later = (keep["avail"] > cut).values
    V2[later] = SA.unit(rng.normal(size=(later.sum(), 16)).astype(np.float32))
    F2, _, _ = BD.a3_frame(keep, V2, T, "loose", axes, 0.5, ech, workers=2)
    upto = F1.index <= cut
    assert F1.loc[upto].notna().any(axis=None)
    assert np.allclose(F1.loc[upto].values, F2.loc[upto].values, equal_nan=True)
    assert not np.allclose(F1.loc[~upto].values, F2.loc[~upto].values, equal_nan=True)


def test_sign_pnl_costs_and_clark_west_direction():
    """A flip costs two sides; CW is large when the bigger model carries the signal and the small one does not."""
    import evaluate as EV
    t4 = pd.date_range("2021-01-01", periods=4, freq="15min", tz="UTC")
    y = pd.Series([0.01, -0.01, 0.01, -0.01], t4)
    f = pd.Series([1.0, -1.0, 1.0, -1.0], t4)
    # one entry (1 side) + three flips (2 sides each) = 7 sides over 4 periods
    assert abs(EV.sign_pnl(y, f, 1, 5) - (0.04 - 7 * 5e-4) / 4) < 1e-12
    try:
        EV.sign_pnl(y.values, f.values, 1, 5)
        raise AssertionError("plain arrays must be refused")
    except TypeError:
        pass
    rng = np.random.default_rng(3)
    s = rng.normal(size=20000)
    yy = 0.2 * s + rng.normal(size=20000)
    t, p, _ = EV.clark_west(yy, np.zeros_like(yy), 0.2 * s, 1)
    assert t > 5 and p < 1e-6
    t0, p0, _ = EV.clark_west(yy, 0.2 * s, 0.2 * s + 0.05 * rng.normal(size=20000), 1)
    assert t0 < 2 and p0 > 0.02                                              # pure noise added: no rejection


def test_sign_pnl_steps_through_time_not_rows():
    """2026-12-05, found in the development pass: the strategy strided the common rows, so a gap shifted the phases.
    A missing row must count as a flat candle at its own time."""
    import evaluate as EV
    t = pd.date_range("2021-01-01", periods=40, freq="15min", tz="UTC")
    y = pd.Series(np.where(np.arange(40) % 4 == 0, 0.01, -0.002), t)
    f = pd.Series(1.0, t)
    gap = t[1]
    dropped = EV.sign_pnl(y.drop(gap), f.drop(gap), 4, 5)
    flat = EV.sign_pnl(y, f.where(t != gap), 4, 5)
    assert abs(dropped - flat) < 1e-15
    assert abs(dropped - EV.sign_pnl(y, f, 4, 5)) > 1e-7                    # the gap does matter, at its own time
    # the old row-striding result differs, so this test would have caught it
    yy, ff = y.drop(gap).values, f.drop(gap).values
    old = np.mean([(np.sign(ff[p::4]) * yy[p::4]).sum() / len(ff[p::4]) - 5e-4 / len(ff[p::4]) for p in range(4)])
    assert abs(old - dropped) > 1e-4


def test_placebo_shift_keeps_time_of_day_and_weekday():
    """PREREG A4: a placebo moves features by whole weeks along the full grid; it refuses a grid with gaps."""
    import evaluate as EV
    t = pd.date_range("2020-01-01", "2021-12-31 23:45", freq="15min", tz="UTC")
    F = pd.DataFrame({"slot": t.dayofweek * 96 + t.hour * 4 + t.minute // 15, "row": np.arange(len(t))}, t)
    for w in (26, 52, 78):
        S = EV.placebo_shift(F, w)
        assert (S["slot"].values == F["slot"].values).all()                  # same weekday and time of day
        k, P = w * 672, (len(t) // 672) * 672
        assert (S["row"].values[k:] == np.arange(len(t) - k)).all()          # t gets the features of t - w weeks
        assert (S["row"].values[:k] == np.arange(P - k, P)).all()            # the start wraps by whole weeks
    for bad in (F.drop(t[5]), F.iloc[:100]):
        try:
            EV.placebo_shift(bad, 52)
            raise AssertionError("must refuse")
        except ValueError:
            pass


def test_ridge_stream_equals_ridge_path():
    """The read's memory-light ridge must give the forecasts of oos(kind='ridge'), and use only ended targets."""
    import evaluate as EV
    rng = np.random.default_rng(11)
    t = pd.date_range("2020-01-01 00:15", "2020-12-31 23:45", freq="15min", tz="UTC")
    X = pd.DataFrame(rng.normal(size=(len(t), 6)) * [1, 2, 0.1, 5, 1, 1] + [0, 3, -9, 0, 50, 0], t)
    X.iloc[:, 5] = (t.hour == 3).astype(float)                                # a one-hot column
    y = pd.Series(0.3 * X.iloc[:, 0] - 0.01 * X.iloc[:, 4] + rng.normal(size=len(t)), t)
    y.iloc[rng.choice(len(t), 500, replace=False)] = np.nan
    X.iloc[rng.choice(len(t), 300, replace=False), 2] = np.nan
    first, last, start = pd.Timestamp("2020-07-01", tz="UTC"), pd.Timestamp("2020-12-31 23:59:59", tz="UTC"), t[0]
    for H in (1, 96):
        for a in (0.01, 10.0):
            ref = EV.oos(X, y, H, "ridge", [a], first, last, start)[str(a)]
            new = EV.ridge_stream([X.iloc[:, :3], X.iloc[:, 3:]], y, H, a, first, last, start, block=3000)
            m = ref.notna()
            assert m.sum() > 10000 and (new.notna() == m).all()
            assert np.allclose(new[m], ref[m], rtol=1e-9, atol=1e-12)
    # a target that has not ended by the refit must not enter: move one late training target far away
    y2 = y.copy()
    y2[pd.Timestamp("2020-06-30 23:00", tz="UTC")] = 1e6                     # ends after the 07-01 refit for H = 96
    a = EV.ridge_stream([X], y, 96, 10.0, first, last, start)
    b = EV.ridge_stream([X], y2, 96, 10.0, first, last, start)
    july = (a.index > first) & (a.index <= pd.Timestamp("2020-07-31 23:59", tz="UTC"))
    assert np.allclose(a[july].dropna(), b[july].dropna())


def test_read_decision_rules():
    """read.py: Holm step-down with monotone adjusted p; conditions 1-5 of §5 and A4 exactly as registered."""
    import read as RD
    h = RD.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert np.allclose([h["a"], h["c"], h["b"]], [0.03, 0.06, 0.06])
    base = {"p": 0.001, "gain": 0.002, "gain_by_period": {"y1": 0.001, "y2": -0.001, "y3": 0.003},
            "sign_5bp": 1e-5, "sign_10bp": 0.0, "placebo_gain": {"52": 0.001, "104": -0.002}}
    cells = {"x": dict(base), "y": dict(base, placebo_gain={"52": 0.0021}), "z": dict(base, sign_10bp=-1e-9),
             "w": dict(base, gain_by_period={"y1": 0.001, "y2": -0.001, "y3": 0.0}), "v": dict(base, p=0.2),
             "u": dict(base, placebo_gain={"52": 0.003, "104": -0.003})}       # beats the mean, not each placebo
    RD.verdicts(cells, True)
    assert cells["x"]["pass"]                                                  # all five hold (10 bp: does not lose)
    assert not cells["y"]["pass"] and not cells["y"]["conditions"]["5_placebo"]
    assert not cells["z"]["pass"] and not cells["z"]["conditions"]["4_sign"]
    assert not cells["u"]["pass"] and not cells["u"]["conditions"]["5_placebo"]
    assert not cells["w"]["pass"] and not cells["w"]["conditions"]["3_periods"]   # a zero gain is not a gain
    assert not cells["v"]["pass"] and abs(cells["v"]["holm_p"] - 0.2) < 1e-12   # last of 6: multiplier 1
    reg = {"x": dict(base, placebo_gain={"52": 0.01})}
    RD.verdicts(reg, False)
    assert reg["x"]["pass"] and "5_placebo" not in reg["x"]["conditions"]     # the registered table: 1-4 only


def test_read_quality_gate():
    """read.py gate (rule 9): coverage against what was expected (rule 3), finite forecasts, headline volume."""
    import read as RD
    cfg = dict(RD.MODES["validation"])
    good_rows = {"candles": 1000, "target_and_M": 950, "scored": 941, "target_missing_minute": 50}
    kept = {"2022": 41802, "2023": 63468, "2024": 131996}                  # 80% of the plan's counts, rounded up
    res = {"rows": {"1h": dict(good_rows)}, "a4": {"c": {"finite": True}}, "registered": {"c": {"finite": True}}}
    assert RD.gate(res, cfg, kept) == []
    bad = [dict(res, rows={"1h": dict(good_rows, target_and_M=949)}),       # 94.9% of candles have a target
           dict(res, rows={"1h": dict(good_rows, scored=940)}),             # news missing on > 1% of those
           dict(res, a4={"c": {"finite": False}}),                          # a forecast missing on a scored row
           dict(res, registered={"c": {"finite": False}})]
    for r in bad:
        assert len(RD.gate(r, cfg, kept)) == 1
    assert len(RD.gate(res, cfg, dict(kept, **{"2024": 131995}))) == 1       # one headline below 80% of 164,994
    assert len(RD.gate(res, cfg, {"2022": 41802, "2023": 63468})) == 1       # a year with no headlines at all


def test_tree_threads_do_not_change_forecasts():
    """2026-12-05: trees moved from 4 threads to 1 for speed. That is operational only if forecasts are identical."""
    import lightgbm as lgb
    import evaluate as EV
    rng = np.random.default_rng(7)
    X = rng.normal(size=(6000, 12))
    y = 0.02 * X[:, 0] - 0.01 * np.tanh(X[:, 1] * X[:, 2]) + 0.05 * rng.normal(size=6000)
    Xt = rng.normal(size=(500, 12))
    pred = {}
    for nt in (1, 4):
        p = dict(EV.TREE_PARAMS, num_threads=nt, min_child_samples=50)
        pred[nt] = lgb.LGBMRegressor(max_depth=5, num_leaves=31, n_estimators=200, **p).fit(X, y).predict(Xt)
    assert EV.TREE_PARAMS["deterministic"] and EV.TREE_PARAMS["num_threads"] == 1
    assert np.array_equal(pred[1], pred[4])
    assert pred[1].std() > 0                                                 # the trees did split


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok   {name}")
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"FAIL {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
