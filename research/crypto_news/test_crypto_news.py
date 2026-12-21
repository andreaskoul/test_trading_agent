"""Contract tests for the crypto-news study (CLAUDE.md rule 12), on real fixtures cut from the downloaded files.

    python -I research/crypto_news/test_crypto_news.py

Each test is built to fail under the defect it guards against; the mutations named in the docstrings were tried.
"""
import io
import json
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

    def spy(Xtr, ytr, Xte, alphas, smear=False):
        seen.append((Xtr[:, 0].max(), Xte[:, 0].min()))
        return real(Xtr, ytr, Xte, alphas, smear=smear)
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


def test_state_checkpoints_resume_to_the_same_result():
    """SA.run with a checkpoint directory: a fresh run equals the run without one; a run resumed after chunks were
    lost equals it too; a chunk on disk is used, not recomputed (shown by planting a marked chunk).
    Mutations caught: checkpoints never read; chunks assembled out of tau order."""
    rng = np.random.default_rng(5)
    T = pd.date_range("2021-01-01 00:15", "2021-01-20", freq="15min", tz="UTC")
    n = 2500
    avail = pd.Series(np.sort(T[0] - pd.Timedelta(days=8) + pd.to_timedelta(
        rng.uniform(0, (T[-1] - T[0]).total_seconds() + 8 * 86400, n), unit="s")))
    keep = pd.DataFrame({"avail": avail})
    V = SA.unit(rng.normal(size=(n, 16)).astype(np.float32))
    axes = SA.unit(rng.normal(size=(5, 16)))
    S0, F0 = SA.run(keep, V, T, 24, axes, np.inf, workers=2)
    assert len(S0) > 60 and len(F0) > 1000
    assert S0.index.is_monotonic_increasing and F0["idx"].is_monotonic_increasing        # flows in arrival order
    with tempfile.TemporaryDirectory() as d:
        S1, F1 = SA.run(keep, V, T, 24, axes, np.inf, workers=2, ckpt=d)
        files = sorted(os.listdir(d))
        assert len(files) == 16 and S1.equals(S0) and F1.equals(F0)
        for f in files[::3]:
            os.remove(os.path.join(d, f))                                    # chunks lost in a stopped run
        S2, F2 = SA.run(keep, V, T, 24, axes, np.inf, workers=2, ckpt=d)
        assert S2.equals(S0) and F2.equals(F0) and len(os.listdir(d)) == 16
        p = os.path.join(d, files[1])
        r, f = pd.read_pickle(p)
        r[0] = dict(r[0], n_nodes=-7)
        pd.to_pickle((r, f), p)
        S3, _ = SA.run(keep, V, T, 24, axes, np.inf, workers=2, ckpt=d)
        assert (S3["n_nodes"] == -7).sum() == 1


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


def _grid_candles(rng, n, start="2021-01-01 00:15"):
    t = pd.date_range(start, periods=n, freq="15min", tz="UTC")
    return t, pd.DataFrame({"ret15": rng.normal(0, 0.003, n), "complete": True}, index=t)


def test_beta_is_trailing_ols_on_complete_pairs():
    """A6 S3: beta at t is the OLS slope (with intercept) over the window of candles closing at or before t, complete
    pairs only. Mutations caught: a centred window, a window shifted one candle into the future, ignoring 'complete'."""
    import secondary as SE
    rng = np.random.default_rng(5)
    t, cB = _grid_candles(rng, 900)
    cA = cB.copy()
    cA["ret15"] = 1.3 * cB["ret15"] + rng.normal(0, 0.002, len(t))
    cA.iloc[[100, 400, 401], cA.columns.get_loc("complete")] = False          # three incomplete ETH candles
    w, mp = 200, 150
    b = SE.beta(cA, cB, window=w, min_pairs=mp)
    for i in (420, 600, 899):
        sl = slice(i - w + 1, i + 1)
        ok = cA["complete"].values[sl] & cB["complete"].values[sl]
        ref = np.polyfit(cB["ret15"].values[sl][ok], cA["ret15"].values[sl][ok], 1)[0]
        assert abs(b.iloc[i] - ref) < 1e-10, (i, b.iloc[i], ref)
    assert b.iloc[: mp - 1].isna().all() and np.isfinite(b.iloc[mp + 5])
    later = cA.copy()
    later.iloc[601:, later.columns.get_loc("ret15")] = 0.5                     # the future changes wildly
    assert abs(SE.beta(later, cB, window=w, min_pairs=mp).iloc[600] - b.iloc[600]) < 1e-15


def test_hedged_sign_strategy_charges_both_legs():
    """A6 S3: cost c*(|d pos| + |d pos*b|); a missing b is flat. Mutations caught: charging the ETH leg only,
    trading where b is missing."""
    import evaluate as EV
    t = pd.date_range("2021-01-01 00:15", periods=5, freq="15min", tz="UTC")
    y = pd.Series([0.01, -0.02, 0.03, 0.01, -0.01], t)
    f = pd.Series([1.0, 1.0, -1.0, 1.0, 1.0], t)
    b = pd.Series([1.2, 0.8, 0.8, np.nan, 1.0], t)
    c = 10 / 1e4
    pos = np.array([1, 1, -1, 0, 1.0])
    pb = pos * np.nan_to_num(b.values)
    turn = np.abs(np.diff(np.r_[0, pos])) + np.abs(np.diff(np.r_[0, pb]))
    expect = ((pos * y.values).sum() - c * turn.sum()) / 4                    # 4 periods with f and b
    got = EV.sign_pnl(y, f, 1, 10, hedge=b)
    assert abs(got - expect) < 1e-15, (got, expect)
    assert abs(EV.sign_pnl(y, f, 1, 10) - got) > 1e-4                         # the unhedged figure differs
    try:
        EV.sign_pnl(y, f, 1, 10, hedge=pd.Series([1.0], [t[0] + pd.Timedelta(minutes=7)]))
        raise AssertionError("an off-grid hedge was accepted")
    except ValueError:
        pass


def test_variance_link_smearing_and_qlike():
    """A6 S5: log-RV models with Duan's smearing are unbiased for RV, the streamed ridge equals the in-memory ridge
    with smearing, and QLIKE is 0 at h = RV and minimised near the mean. Mutations caught: dropping the smearing
    factor (mean RV/h moves to about exp(s^2/2) = 1.65), smearing with exp(mean residual)."""
    import evaluate as EV
    rng = np.random.default_rng(3)
    t = pd.date_range("2020-01-01 00:15", "2020-12-31 23:45", freq="15min", tz="UTC")
    X = pd.DataFrame(rng.normal(size=(len(t), 4)), t)
    lrv = pd.Series(-9 + 0.5 * X.iloc[:, 0] + rng.normal(0, 1.0, len(t)), t)     # log RV, residual sd 1
    rv = np.exp(lrv)
    first, last = pd.Timestamp("2020-07-01", tz="UTC"), pd.Timestamp("2020-12-31 23:59:59", tz="UTC")
    for H in (1, 16):
        r = EV.oos(X, lrv, H, "ridge", [1.0], first, last, t[0], link="log_smear")["1.0"]
        s = EV.ridge_stream([X.iloc[:, :2], X.iloc[:, 2:]], lrv, H, 1.0, first, last, t[0], block=4000,
                            link="log_smear")
        m = r.notna()
        assert m.sum() > 15000 and np.allclose(s[m], r[m], rtol=1e-9)
        assert abs((rv[m] / r[m]).mean() - 1) < 0.03, (rv[m] / r[m]).mean()
        tr = EV.oos(X, lrv, H, "trees", [(3, 50)], first, last, t[0], link="log_smear")["(3, 50)"]
        assert abs((rv[m] / tr[m]).mean() - 1) < 0.03
    assert np.allclose(EV.qlike(np.array([2.0, 5.0]), np.array([2.0, 5.0])), 0)
    grid = np.linspace(0.5, 2.5, 81) * rv.mean()
    best = grid[np.argmin([EV.qlike(rv.values, h).mean() for h in grid])]
    assert abs(best / rv.mean() - 1) < 0.03                                    # QLIKE's minimiser is the mean
    try:
        EV.oos(X, lrv, 1, "ridge", [1.0], first, last, t[0], link="log")
        raise AssertionError("an unknown link was accepted")
    except ValueError:
        pass


def test_diebold_mariano_direction_and_prevailing_mean():
    """DM: d = loss(benchmark) - loss(model) > 0 favours the model; its HAC equals Clark-West's. The prevailing mean
    uses only ended targets. Mutations caught: flipping d, dropping the purge (t + H <= s)."""
    import evaluate as EV
    rng = np.random.default_rng(9)
    d = 0.2 + rng.normal(size=4000)
    t1, p1, p2, n = EV.diebold_mariano(d, 4)
    assert t1 > 5 and p1 < 1e-6 and abs(p2 - 2 * p1) < 1e-12 and n == 4000
    t2, q1, q2, _ = EV.diebold_mariano(-d, 4)
    assert abs(t2 + t1) < 1e-12 and q1 > 0.999 and abs(q2 - p2) < 1e-15
    y, f0 = rng.normal(size=3000), rng.normal(size=3000) * 0.1
    f1 = f0 + 0.3 * y + rng.normal(size=3000) * 0.1
    a = (y - f0) ** 2 - ((y - f1) ** 2 - (f0 - f1) ** 2)
    assert abs(EV.clark_west(y, f0, f1, 3)[0] - EV.diebold_mariano(a, 3)[0]) < 1e-12
    t = pd.date_range("2020-01-01 00:15", "2020-03-31 23:45", freq="15min", tz="UTC")
    yy = pd.Series(rng.normal(size=len(t)), t)
    first, last = pd.Timestamp("2020-02-01", tz="UTC"), pd.Timestamp("2020-03-31 23:59:59", tz="UTC")
    pm = EV.prevailing_mean(yy, 96, first, last, t[0])
    feb = (t > first) & (t <= pd.Timestamp("2020-02-29 23:59", tz="UTC"))
    ended = (t + pd.Timedelta(hours=24)) <= first
    assert abs(pm[feb].iloc[0] - yy[ended].mean()) < 1e-15 and pm[feb].nunique() == 1
    y2 = yy.copy()
    y2[pd.Timestamp("2020-01-31 12:00", tz="UTC")] = 1e6                       # ends after the 02-01 refit
    assert abs(EV.prevailing_mean(y2, 96, first, last, t[0])[feb].iloc[0] - pm[feb].iloc[0]) < 1e-15


def test_cols_and_placebo_rows_equal_the_frames():
    """The read's ridge holds A1 per dtype and maps placebo rows instead of copying: forecasts must equal those from
    the plain frames. Mutations caught: rows without the column-order restore, a placebo map that ignores missing rows."""
    import evaluate as EV
    rng = np.random.default_rng(13)
    t = pd.date_range("2020-01-01 00:15", "2020-12-31 23:45", freq="15min", tz="UTC")
    F = pd.DataFrame(rng.normal(size=(len(t), 5)).astype(np.float32), t, columns=list("abcde"))
    F["f"] = rng.normal(size=len(t))                                           # one float64 column, as in A1
    F = F[["a", "f", "b", "c", "d", "e"]]                                      # float64 column in the middle
    F.iloc[rng.choice(len(t), 400, replace=False), 2] = np.nan
    M = pd.DataFrame(rng.normal(size=(len(t), 3)), t)
    y = pd.Series(0.2 * F["a"].astype(float).fillna(0) + 0.1 * F["f"] + rng.normal(size=len(t)), t)
    C = EV.Cols(F)
    ix = rng.choice(len(t), 50, replace=False)
    assert np.array_equal(C.rows(ix), F.values[ix].astype(np.float64), equal_nan=True)
    first, last = pd.Timestamp("2020-09-01", tz="UTC"), pd.Timestamp("2020-12-31 23:59:59", tz="UTC")
    for w in (4, 26):
        a = EV.ridge_stream([M, EV.placebo_shift(F, w)], y, 4, 10.0, first, last, t[0])
        b = EV.ridge_stream([M, C], y, 4, 10.0, first, last, t[0], perms=[None, EV.placebo_index(len(t), w)])
        assert a.notna().sum() > 10000 and (a.notna() == b.notna()).all()
        assert np.array_equal(a.values, b.values, equal_nan=True)
    assert np.array_equal(EV.ridge_stream([M, F], y, 4, 10.0, first, last, t[0]).values,
                          EV.ridge_stream([M, C], y, 4, 10.0, first, last, t[0]).values, equal_nan=True)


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


def test_read_families_jobs_and_rows():
    """read.py (A6): 8 secondary families and 144 tests; each family's jobs use its own target, benchmark and
    hyper-parameters, with the four placebos where condition 5 is defined; a family's rows need its target, its
    benchmark features and every one of its representations (A6 §2), and nothing else."""
    import evaluate as EV
    import market as MK
    import read as RD

    class HP(dict):
        def __missing__(self, k):
            return 1.0 if k.endswith("|ridge") else (3, 10)
    reg, a4, sec = HP(), HP(), {"S1": HP(), "S5": HP()}
    reg["15m|M|trees"], a4["15m|M|trees"], sec["S5"]["15m|M|trees"] = (5, 50), (3, 20), (5, 10)
    FAM = RD.families(reg, a4, sec)
    assert len(RD.SECONDARY) == 8 and set(RD.SECONDARY) <= set(FAM)
    assert sum(len(FAM[f]["cells"]) for f in RD.SECONDARY) * len(MK.HORIZONS) == 144
    assert len(FAM["primary"]["cells"]) == 7 and len(FAM["registered"]["cells"]) == 4
    J = {f: RD.jobs_for(FAM[f], "15m", RD.MODES["validation"]) for f in FAM}
    assert ("btc", "15m", "M", "BENCH", "trees", (3, 20), 0) in J["primary"]
    assert ("btc", "15m", "M", "BENCH", "trees", (5, 50), 0) in J["registered"]      # the registered M choice
    assert ("lrv", "15m", "M", "BENCH", "trees", (5, 10), 0) in J["S5_variance"]      # the S5 M choice
    assert ("btc", "15m", "none", "PM", "pm", None, 0) in J["S1_news_alone"]          # the prevailing mean
    assert ("eth", "15m", "M_ETH", "BENCH", "ridge", 1.0, 0) in J["S2_eth"]
    assert ("res", "15m", "M_RES", "BENCH", "ridge", 1.0, 0) in J["S3_eth_residual"]
    for f in FAM:
        shifts = sorted({j[6] for j in J[f]})
        assert shifts == ([0] if f in ("registered", "S4c_contrast") else [0, 52, 104, 156, 208]), f
        assert {j[0] for j in J[f]} == {FAM[f]["target"]}, f
        for rep, kind in FAM[f]["cells"]:                                  # every cell is computed, unshifted
            if f != "S4c_contrast":
                assert (FAM[f]["target"], "15m", FAM[f]["bench"] or "none", rep, kind, 1.0 if kind == "ridge"
                        else (3, 10), 0) in J[f], (f, rep, kind)
    assert {j[3] for j in J["S4c_contrast"]} == {"A2:umap10", "A2:pca10"}
    assert all(j[2] == "none" for j in J["S1_news_alone"])                 # A_k alone: no M in stage 1
    assert {j[3] for j in J["S1_news_alone"] if j[4] != "pm"} == set(RD.PRIMARY)
    t = pd.date_range("2022-01-01", periods=8, freq="15min", tz="UTC")

    def s(bad):
        return pd.Series([np.nan if i in bad else 0.1 for i in range(8)], index=t)

    def fr(bad):
        return pd.DataFrame({"a": s(bad), "b": 0.0}, index=t)
    T = {k: {"15m": s({0})} for k in ("btc", "res", "lrv")}
    T["eth"] = {"15m": s({1})}
    B = {"M": [fr({2})], "M_ETH": [fr({3})], "M_RES": [fr({4})]}
    news = {r: fr(set()) for r in RD.PRIMARY + ("A2:umap5", "A2:umap20")}
    news["A3:tight"], news["A2:pca10"], news["A1"] = fr({5}), fr({6}), EV.Cols(fr({7}))
    win = np.ones(8, bool)
    R = {f: set(np.where(~RD.family_rows(FAM[f], "15m", win, T, B, news))[0]) for f in FAM}
    assert R["primary"] == R["registered"] == R["S5_variance"] == {0, 2, 5, 7}
    assert R["S1_news_alone"] == {0, 5, 7}                                 # M is not needed in stage 1
    assert R["S2_eth"] == {1, 3, 5, 7}
    assert R["S3_eth_residual"] == {0, 4, 5, 7}
    assert R["S4_umap5"] == {0, 2} and R["S4_pca10"] == R["S4c_contrast"] == {0, 2, 6}


def test_read_forecasts_compute_every_job_kind():
    """read.Forecasts.compute on synthetic data, one job of each kind the families make: the prevailing mean; stage 1
    (news alone, ridge and trees); a benchmark alone; M_ETH and M_RES with placebos; the variance link. Stage 1 must
    equal the ridge on the news part alone (no M); variance forecasts must be positive.
    Mutations caught: a stage-1 job looked up as a benchmark; M added to stage 1; placebo applied to the benchmark."""
    import evaluate as EV
    import read as RD
    rng = np.random.default_rng(17)
    t = pd.date_range("2020-01-01 00:15", "2020-04-30 23:45", freq="15min", tz="UTC")
    n = len(t)

    def frame(k, seed):
        r = np.random.default_rng(seed)
        return pd.DataFrame(r.normal(size=(n, k)), t, columns=[f"c{j}" for j in range(k)])
    M, ME, MR = frame(3, 1), frame(3, 2), frame(5, 3)
    news = {"A1": EV.Cols(frame(6, 4).astype(np.float32)), "A2:umap10": frame(4, 5), "A3:loose": frame(4, 6)}
    y = pd.Series(0.01 * news["A2:umap10"]["c0"].values + rng.normal(size=n) * 0.01, t)
    rv = pd.Series(np.exp(rng.normal(size=n) - 9), t)
    T = {"btc": {"1h": y}, "eth": {"1h": y * 1.1}, "res": {"1h": y * 0.5}, "lrv": {"1h": np.log(rv)}}
    fc = RD.Forecasts.__new__(RD.Forecasts)                                # no cache directory: compute only
    fc.cfg, fc.grid, fc.T, fc.B, fc.news, fc.RV = {}, t, T, {"M": [M], "M_ETH": [ME], "M_RES": [MR]}, news, {"1h": rv}
    fc.first, fc.last, fc.start = (pd.Timestamp("2020-03-01", tz="UTC"), pd.Timestamp("2020-04-30 23:59:59", tz="UTC"),
                                   t[0])
    jobs = [("btc", "1h", "none", "PM", "pm", None, 0), ("btc", "1h", "none", "A1", "ridge", 1.0, 0),
            ("btc", "1h", "none", "A2:umap10", "trees", (3, 10), 0), ("btc", "1h", "M", "BENCH", "trees", (3, 10), 0),
            ("eth", "1h", "M_ETH", "A2:umap10", "ridge", 1.0, 4), ("res", "1h", "M_RES", "A3:loose", "trees", (3, 10), 4),
            ("lrv", "1h", "M", "A1", "ridge", 1.0, 0), ("lrv", "1h", "M", "BENCH", "trees", (3, 10), 0)]
    out = {j: fc.compute(j) for j in jobs}
    scored = (t > fc.first) & (t <= fc.last)
    for j, f in out.items():
        assert isinstance(f, pd.Series) and f.index.equals(t), j
        assert np.isfinite(f[scored]).mean() > 0.99 and f[~scored & (t < fc.first)].isna().all(), j
    a = EV.ridge_stream([news["A1"]], y, 4, 1.0, fc.first, fc.last, t[0])
    assert np.array_equal(out[jobs[1]].values, a.values, equal_nan=True)   # stage 1: the news part alone
    b = EV.ridge_stream([ME, news["A2:umap10"]], T["eth"]["1h"], 4, 1.0, fc.first, fc.last, t[0],
                        perms=[None, EV.placebo_index(n, 4)])
    assert np.array_equal(out[jobs[4]].values, b.values, equal_nan=True)   # the placebo moves the news part only
    assert (out[jobs[6]][scored] > 0).all() and (out[jobs[7]][scored] > 0).all()
    assert out[jobs[0]][scored].nunique() == 2                             # the prevailing mean: one value a month


def test_read_end_to_end_on_synthetic_data():
    """read.run_read on synthetic data at one horizon: every family is scored on its own rows, the report and the
    record are written, the counts match A6 (36 secondary tests at one horizon), the gate passes, and S3's sign
    strategy is the hedged one. A signal planted in A2-umap10 passes exactly its two primary cells (a positive
    control). Run before each dry read so that a fault in scoring cannot surface only after hours of forecasts."""
    import evaluate as EV
    import market as MK
    import read as RD
    rng = np.random.default_rng(19)
    t = pd.date_range("2020-01-01 00:15", "2020-04-30 23:45", freq="15min", tz="UTC")
    n = len(t)

    def frame(k, seed, dtype=np.float64):
        r = np.random.default_rng(seed)
        return pd.DataFrame(r.normal(size=(n, k)).astype(dtype), t, columns=[f"c{j}" for j in range(k)])
    news = {r: frame(4, 30 + i) for i, r in enumerate(RD.PRIMARY + ("A2:umap5", "A2:umap20", "A2:pca10"))}
    news["A1"] = EV.Cols(frame(6, 40, np.float32))
    y = pd.Series(0.01 * news["A2:umap10"]["c0"].values + rng.normal(size=n) * 0.01, t)
    rv = pd.Series(np.exp(rng.normal(size=n) - 9), t)
    beta = pd.Series(0.8 + 0.1 * rng.normal(size=n), t)
    res_y = y * 0.5 + rng.normal(size=n) * 0.005
    eth_y = y * 1.1
    # missing values that differ by family, at disjoint candles of the scored window. Feature gaps sit in its last
    # 13 days: a placebo moves a gap by 2, 4 or 6 weeks, which from there lands in January (not scored), so every
    # placebo forecast stays defined on the family's rows; a gap whose image is scored fails the gate, by design.
    inwin = np.where(t > pd.Timestamp("2020-03-01", tz="UTC"))[0]
    late = np.where(t > pd.Timestamp("2020-04-18", tz="UTC"))[0]
    g_feat = rng.choice(late, 70, replace=False)
    g_tight, g_u5 = g_feat[:40], g_feat[40:]
    g_tg = rng.choice(np.setdiff1d(inwin, g_feat), 160, replace=False)
    g_eth, g_res = g_tg[:100], g_tg[100:]
    eth_y.iloc[g_eth] = np.nan
    res_y.iloc[g_res] = np.nan
    news["A3:tight"].iloc[g_tight, 0] = np.nan
    news["A2:umap5"].iloc[g_u5, 1] = np.nan
    T = {"btc": {"1h": y}, "eth": {"1h": eth_y}, "res": {"1h": res_y}, "lrv": {"1h": np.log(rv)}}
    M = frame(3, 1)
    fc = RD.Forecasts.__new__(RD.Forecasts)
    fc.cfg, fc.grid, fc.T, fc.news, fc.RV = {}, t, T, news, {"1h": rv}
    fc.B = {"M": [M], "M_ETH": [frame(3, 2)], "M_RES": [frame(5, 3)]}
    cfg = dict(start="2020-01-01", first="2020-03-01", last="2020-04-30 23:59:59", shifts=(2, 4, 6), years=("2021",),
               periods=[("a", "2020-03-01", "2020-03-20 23:59:59"), ("b", "2020-03-21", "2020-04-09 23:59:59"),
                        ("c", "2020-04-10", "2020-04-30 23:59:59")])
    fc.first, fc.last, fc.start = RD.ts(cfg["first"]), RD.ts(cfg["last"]), RD.ts(cfg["start"])

    class HP(dict):
        def __missing__(self, k):
            return 1.0 if k.endswith("|ridge") else (3, 10)
    FAM = RD.families(HP(), HP(), {"S1": HP(), "S5": HP()})
    saved = MK.HORIZONS, RD.WORKERS
    MK.HORIZONS, RD.WORKERS = {"1h": 4}, 1
    try:
        with tempfile.TemporaryDirectory() as d:
            fc.dir = d
            res = RD.run_read("test", cfg, None, fc, FAM, M, {"beta": beta}, {"2021": 10 ** 6}, d, 0.0)
            assert os.path.exists(os.path.join(d, "READ_test.json")) and os.path.exists(os.path.join(d, "READ_test.md"))
            md = open(os.path.join(d, "READ_test.md")).read()
            f1 = pd.read_pickle(RD.Forecasts.path(fc, ("res", "1h", "M_RES", "A1", "ridge", 1.0, 0)))
    finally:
        MK.HORIZONS, RD.WORKERS = saved
    assert res["gate"]["passed"], res["gate"]
    # the planted signal (in A2-umap10 only) is found by its two cells and by no other cell of the primary family
    assert set(res["summary"]["primary_pass"]) == {"1h|A2:umap10|trees", "1h|A2:umap10|ridge"}
    assert res["summary"]["n_secondary_tests"] == 36 and res["summary"]["n_secondary_families"] == 8
    assert sum(len(v) for v in res["secondary"].values()) == 36 and len(res["a4"]) == 7 and len(res["registered"]) == 4
    for f in RD.SECONDARY:
        assert f"{f}:" in md, f
        for k, c in res["secondary"][f].items():
            assert np.isfinite(c["p"]) and 0 <= c["holm_p"] <= 1 and "conditions" in c, (f, k)
    assert "5_placebo" in res["secondary"]["S5_variance"]["1h|A1|ridge"]["conditions"]
    assert "4_sign" not in res["secondary"]["S5_variance"]["1h|A1|ridge"]["conditions"]
    W = len(inwin)
    expect = {"primary": W - 40, "S1_news_alone": W - 40, "S2_eth": W - 140, "S3_eth_residual": W - 100,
              "S4_umap5": W - 30, "S4_umap20": W, "S5_variance": W - 40}
    for f, rws in expect.items():
        assert res["family_rows"][f]["1h"] == {"candles": W, "rows": rws}, f
        tab = res["a4"] if f == "primary" else res["secondary"][f]
        assert all(c["n"] == rws for c in tab.values()), f                 # each cell scored on its family's rows
    rows = pd.Series(np.isfinite(res_y.values) & (t > fc.first) & (t <= fc.last), t)
    rows.iloc[g_tight] = False
    c = res["secondary"]["S3_eth_residual"]["1h|A1|ridge"]
    assert c["n"] == int(rows.sum())
    assert c["sign_5bp"] == EV.sign_pnl(res_y[rows], f1[rows], 4, 5, hedge=beta[rows])
    assert c["sign_5bp"] != EV.sign_pnl(res_y[rows], f1[rows], 4, 5)
    s1 = res["secondary"]["S1_news_alone"]["1h|A2:umap10|trees"]
    assert s1["hp_bench"] is None and s1["r2"] - s1["r2_bench"] == s1["gain"]
    # a feature gap whose 2-week placebo image is a scored candle: the gate fails, after the record is written
    news["A2:umap20"].iloc[inwin[100], 0] = np.nan
    MK.HORIZONS, RD.WORKERS = {"1h": 4}, 1
    try:
        with tempfile.TemporaryDirectory() as d:
            fc.dir = d
            try:
                RD.run_read("test", cfg, None, fc, FAM, M, {"beta": beta}, {"2021": 10 ** 6}, d, 0.0)
                raise AssertionError("the gate must fail")
            except SystemExit as e:
                assert "S4_umap20 1h|A2:umap20" in str(e) and "S4_umap5" not in str(e), e
            assert not json.load(open(os.path.join(d, "READ_test.json")))["gate"]["passed"]
    finally:
        MK.HORIZONS, RD.WORKERS = saved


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


# ---- lock 2 (PREREG A6 §4, A8, A9) ----------------------------------------------------------------------------------
FUT = os.path.join(FX, "futures")


def _fx_metrics(*days):
    d = pd.concat([pd.read_csv(os.path.join(FUT, f"BTCUSDT-metrics-{x}.csv")) for x in days], ignore_index=True)
    d["t"] = pd.to_datetime(d["create_time"], utc=True)
    return d


def _fx_funding(*months):
    f = pd.concat([pd.read_csv(os.path.join(FUT, f"BTCUSDT-fundingRate-{x}.csv")) for x in months], ignore_index=True)
    f["t"] = pd.to_datetime(f["calc_time"], unit="ms", utc=True)
    return f


def _same(a, b):
    return np.allclose(a.values, b.values, equal_nan=True, rtol=0, atol=0)


def test_mplus_reads_metrics_five_minutes_before_t_and_funding_settled_by_t():
    """A6 §4: a metrics row stamped s is used at t only if s <= t - 5 min; a funding settlement only if calc_time <= t.
    Real files (2021-05-22 metrics, 2021-05 funding). Mutations caught: LAG 0 or 10 min; side='left' in the funding
    lookup."""
    import mplus as MP
    m, f = MP.clean_metrics(_fx_metrics("2021-05-22")), MP.clean_funding(_fx_funding("2021-05"))
    T = pd.date_range("2021-05-22 06:00", "2021-05-22 23:45", freq="15min", tz="UTC")
    A = MP.asof(m, f, T)
    t = pd.Timestamp("2021-05-22 12:00", tz="UTC")
    mA = m.copy()
    mA.loc[t] = mA.loc[t] * 1.5                                           # stamped t: first usable at t + 5 min
    B = MP.asof(mA, f, T)
    assert _same(B.loc[:t], A.loc[:t])
    assert B.loc[t + pd.Timedelta(minutes=15), "l_taker_1h"] != A.loc[t + pd.Timedelta(minutes=15), "l_taker_1h"]
    mC = m.copy()
    mC.loc[t - pd.Timedelta(minutes=5)] = mC.loc[t - pd.Timedelta(minutes=5)] * 1.5     # stamped t - 5 min: used at t
    C = MP.asof(mC, f, T)
    assert _same(C.loc[:t - pd.Timedelta(minutes=15)], A.loc[:t - pd.Timedelta(minutes=15)])
    for c in ("oi_d1h", "l_top_acc", "l_top_pos", "l_acc", "l_taker_1h", "oiv_rel30"):
        assert not np.isclose(C.loc[t, c], A.loc[t, c]) or np.isnan(A.loc[t, c]), c
    assert np.isclose(C.loc[t, "l_acc"] - A.loc[t, "l_acc"], np.log(1.5))
    # funding: the last settlement with calc_time <= t, the mean of the last three; one planted exactly at a candle
    for tt in T:
        past = f[f.index <= tt]
        assert A.loc[tt, "fund_last"] == past.iloc[-1] and np.isclose(A.loc[tt, "fund_mean3"], past.iloc[-3:].mean())
    s = f.index[(f.index > T[0]) & (f.index < T[-1])][0]                  # a real settlement a few ms after the hour
    assert s > s.floor("15min") and A.loc[s.floor("15min"), "fund_last"] != f.loc[s]
    assert A.loc[s.floor("15min") + pd.Timedelta(minutes=15), "fund_last"] == f.loc[s]
    f2 = f.drop(s)
    f2.loc[s.floor("15min")] = f.loc[s]                                  # the same settlement, exactly on the candle
    f2 = f2.sort_index()
    assert MP.asof(m, f2, T).loc[s.floor("15min"), "fund_last"] == f.loc[s]


def test_mplus_duplicates_nonpositive_and_one_hour_carry():
    """A6 §4 on real files: exact duplicate rows dropped (2020-09-27 has 284), a conflicting duplicate is an
    input_defect; zero and blank values are missing (the zero taker ratio at 11:35, the zero open interest of
    2021-05-22 04:25-05:10); a value is carried forward at most one hour (the 5 h 20 min gap after 2021-02-19 20:00).
    Mutations caught: the non-positive rule dropped; no carry-forward limit; duplicates kept; the hour taken as 12
    rows instead of 12 stamps."""
    import mplus as MP
    raw = _fx_metrics("2020-09-27")
    assert raw["t"].duplicated().sum() == 284
    m = MP.clean_metrics(raw)
    assert len(m) == 284 and m.index.is_unique
    bad = raw.copy()
    bad.loc[1, "sum_open_interest"] *= 1.001                              # row 1 repeats row 0's stamp
    try:
        MP.clean_metrics(bad)
        raise AssertionError("a conflicting duplicate must be an input_defect")
    except MP.InputDefect:
        pass
    f = MP.clean_funding(_fx_funding("2021-02"))
    T = pd.date_range("2020-09-27 06:00", "2020-09-27 18:00", freq="15min", tz="UTC")
    A = MP.asof(m, f, T)
    tk = m["sum_taker_long_short_vol_ratio"]
    assert np.isnan(tk.loc["2020-09-27 11:35"])                           # a zero ratio is missing
    w = tk.loc["2020-09-27 11:00":"2020-09-27 11:55"]
    assert w.notna().sum() == 5 and len(w) == 8                           # 11:15-11:30 are not in the file at all:
    assert np.isclose(A.loc["2020-09-27 12:00", "l_taker_1h"], np.log(w.mean()))  # the hour is 12 stamps, not rows
    # zero open interest: missing, the 04:20 value carried (10 stamps) and used for the changes
    m5 = MP.clean_metrics(_fx_metrics("2021-05-22"))
    T5 = pd.date_range("2021-05-22 02:00", "2021-05-22 08:00", freq="15min", tz="UTC")
    A5 = MP.asof(m5, f, T5)
    oi = m5["sum_open_interest"]
    one_day = ["oi_d1h", "l_top_acc", "l_top_pos", "l_acc", "l_taker_1h"]       # defined from a single day's file
    assert np.isnan(oi.loc["2021-05-22 04:25"]) and np.isfinite(A5[one_day].values).all()
    assert np.isclose(A5.loc["2021-05-22 05:15", "oi_d1h"],
                      np.log(oi.loc["2021-05-22 04:20"]) - np.log(oi.loc["2021-05-22 04:10"]))
    # the long gap: 55 minutes old is used, 70 minutes old is not
    mg = MP.clean_metrics(_fx_metrics("2021-02-19", "2021-02-20"))
    last = mg.loc[:"2021-02-19 23:59"].index.max()
    assert last == pd.Timestamp("2021-02-19 20:00", tz="UTC") and mg.index[mg.index > last][0] == \
        pd.Timestamp("2021-02-20 01:20", tz="UTC")
    Tg = pd.date_range("2021-02-19 20:00", "2021-02-20 02:00", freq="15min", tz="UTC")
    G = MP.asof(mg, f, Tg)
    assert np.isclose(G.loc["2021-02-19 21:00", "l_acc"], np.log(mg.loc[last, "count_long_short_ratio"]))
    assert np.isfinite(G.loc["2021-02-19 21:00", ["oi_d1h", "l_top_acc", "l_taker_1h"]]).all()
    assert G.loc["2021-02-19 21:15":"2021-02-20 01:15", MP.COLS[:8]].isna().all(axis=None)
    assert G.loc["2021-02-20 01:30", ["l_acc", "l_top_pos", "l_taker_1h"]].notna().all()


def test_mplus_blank_2022_fields_are_missing_and_leave_the_m_plus_rows():
    """A10 on a real file (BTCUSDT-metrics-2022-03-15, Binance's daily file, zip sha256 afcad624...; most of 2022 is
    like this): every row has the top-trader ratios and the taker ratio blank (""), and the account ratio is blank at
    10:25-10:45. Blank values are missing, never zero and never an error. The columns built on them are undefined at
    every candle of the day; the account ratio is carried over its 25-minute gap; so no candle of the day is in the M+
    families' rows (read2.mask, the row rule's M+ term). Mutation caught: blanks read as 1 (log 0)."""
    import mplus as MP
    import read2 as R2
    raw = _fx_metrics("2022-03-15")
    assert len(raw) == 288
    for c in ("count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio", "sum_taker_long_short_vol_ratio"):
        assert raw[c].isna().all(), c
    assert raw["count_long_short_ratio"].isna().sum() == 5
    m = MP.clean_metrics(raw)
    T = pd.date_range("2022-03-15 01:15", "2022-03-15 23:45", freq="15min", tz="UTC")
    A = MP.asof(m, MP.clean_funding(_fx_funding("2021-05")), T)
    for c in ("l_top_acc", "l_top_pos", "l_taker_1h"):
        assert A[c].isna().all(), c
    assert A["l_acc"].notna().all() and A["oi_d1h"].notna().all()
    acc = m["count_long_short_ratio"]
    assert np.isnan(acc.loc["2022-03-15 10:40"])
    assert A.loc["2022-03-15 10:45", "l_acc"] == np.log(acc.loc["2022-03-15 10:20"])      # carried 20 minutes
    assert not R2.mask(A).any()


def test_mplus_thirty_day_mean_is_trailing():
    """oiv_rel30 at t = log(value at t - 5 min / mean of the valid values over the 8,640 stamps ending there), defined
    only with at least 4,320 of them; later values never enter. Synthetic metrics (40 days); mutation caught: a
    centred rolling mean, or min_periods dropped."""
    import mplus as MP
    rng = np.random.default_rng(23)
    G = pd.date_range("2021-01-01", "2021-02-09 23:55", freq="5min", tz="UTC")
    m = pd.DataFrame({c: np.exp(rng.normal(size=len(G)) * 0.1) for c in MP.METRIC_COLS}, index=G)
    m.iloc[3000:3100] = np.nan
    f = pd.Series([0.0001, 0.0002, 0.0003], index=pd.DatetimeIndex(["2020-12-31", "2021-01-01", "2021-01-02"],
                                                                     tz="UTC"))
    T = pd.date_range("2021-01-14", "2021-02-09 23:45", freq="15min", tz="UTC")
    A = MP.asof(m, f, T)
    v = m["sum_open_interest_value"]
    for t in T[::97]:
        x = t - pd.Timedelta(minutes=5)
        w = v.loc[x - pd.Timedelta(minutes=5 * 8639):x].dropna()
        ok = len(w) >= 4320
        assert (np.isclose(A.loc[t, "oiv_rel30"], np.log(v.ffill(limit=12).loc[x] / w.mean())) if ok
                else np.isnan(A.loc[t, "oiv_rel30"])), t
    assert A.loc[:"2021-01-16 00:00", "oiv_rel30"].isna().all() and A.loc["2021-01-17":, "oiv_rel30"].notna().all()
    m2 = m.copy()
    m2.loc["2021-02-01":] *= 3.0
    B = MP.asof(m2, f, T)
    assert _same(B.loc[:"2021-02-01 00:00"], A.loc[:"2021-02-01 00:00"])


def test_archive_subset_comes_before_exact_and_near_duplicates():
    """A6 §4: a subset of archives is chosen by the typed `archive` field before exact and near duplicates are found.
    Real fixture rows, two planted: a CryptoVision copy of a CryptoCompare title an hour later (the union keeps the
    CryptoCompare row; CryptoVision alone keeps its own) and a CryptoVision near duplicate (same numbers, same vector)
    of a CryptoCompare headline nine hours later (dropped in the union, kept alone). Mutations caught: the filter
    applied after the exact-duplicate drop, or after the near-duplicate search; an unknown archive name
    accepted."""
    d = NL.load_all()
    d.loc[10, "title"] = d.loc[3, "title"]
    d.loc[10, "published_utc"] = d.loc[3, "published_utc"] + pd.Timedelta(hours=1)
    d.loc[9, "title"] = "Staking to generate $16 billion of crypto activity with Ethereum 2.0"
    d.loc[9, "published_utc"] = d.loc[0, "published_utc"] + pd.Timedelta(hours=9)
    d["key"] = d["title"].map(NL.key)
    keys = d["key"].unique()
    rowmap = pd.Series(np.arange(len(keys)), index=keys)
    X = SA.unit(np.random.default_rng(29).normal(size=(len(keys), 8))).astype(np.float32)
    X[rowmap[d.loc[9, "key"]]] = X[rowmap[d.loc[0, "key"]]]
    saved = NL.load_all
    NL.load_all = lambda: d.copy()
    try:
        U, _ = STR.stream(30, X=X, rowmap=rowmap)
        C, _ = STR.stream(30, X=X, rowmap=rowmap, archives=("cryptovision",))
        for bad in (("coindesk",), ()):
            try:
                STR.stream(30, X=X, rowmap=rowmap, archives=bad)
                raise AssertionError("an unknown archive must be refused")
            except ValueError:
                pass
    finally:
        NL.load_all = saved
    U, C = U.set_index("key"), C.set_index("key")
    k10, k9 = d.loc[10, "key"], d.loc[9, "key"]
    assert k10 in U.index and k10 in C.index and k9 in U.index and k9 in C.index
    assert U.loc[k10, "archive"] == "cryptocompare" and C.loc[k10, "archive"] == "cryptovision"
    assert U.loc[k9, "dup_sim"] >= 0.94 and C.loc[k9, "dup_sim"] == -1
    assert set(C["archive"]) == {"cryptovision"} and len(C) == 5 and len(U) == 10     # 6 + 5 - 1 copy


def test_state_window_passes_through_and_w7_keys_unchanged():
    """W (A6 §4, W = 30) reaches the state run through state_run and a3_frame; the cache key gains '_W30' only when
    W != 7, so lock-1 keys are unchanged. build_news passes W, the archives and the kept headlines' times through.
    Mutations caught: W dropped in state_run, in a3_frame or in build_news; W appended to every key."""
    import hashlib
    import build as BD
    import features as FE2
    rng = np.random.default_rng(31)
    T = pd.date_range("2021-01-10 00:15", "2021-01-12", freq="15min", tz="UTC")
    n = 1500
    avail = pd.Series(np.sort(T[0] - pd.Timedelta(days=9) + pd.to_timedelta(
        rng.uniform(0, 11 * 86400, n), unit="s")))
    keep = pd.DataFrame({"avail": avail, "key": [f"k{i}" for i in range(n)], "sim_prev24": 0.0, "dup_sim": 0.0})
    V = SA.unit(rng.normal(size=(n, 16)).astype(np.float32))
    axes = SA.unit(rng.normal(size=(5, 16)))
    h = hashlib.sha1("|".join(keep["key"]).encode()).hexdigest()[:12]
    assert BD.tag(0.94, 30, T, keep) == f"0.94_30_202101100015_202101120000_{h}" == BD.tag(0.94, 30, T, keep, 7)
    assert BD.tag(0.94, 30, T, keep, 30) == f"0.94_30_202101100015_202101120000_{h}_W30"
    S7, _ = BD.state_run(keep, V, T, "loose", axes, workers=1)
    S2, _ = BD.state_run(keep, V, T, "loose", axes, workers=1, W_days=2)
    R2, _ = SA.run(keep, V, T, 24, axes, np.inf, W_days=2, workers=1)
    assert S2.equals(R2) and (S2["n_nodes"] < S7["n_nodes"]).all()
    ech = FE2.echo(keep, 0.9, T)
    _, A2, _ = BD.a3_frame(keep, V, T, "loose", axes, 0.5, ech, workers=1, W_days=2)
    assert A2.equals(S2)
    # build_news: stub the stream and the A3 frame, record what they receive
    calls = {}

    def fake_stream(L, until=None, archives=None):
        calls["stream"] = (L, archives)
        st = keep.assign(row=np.arange(n), title="t")
        return st, V

    def fake_a3(kp, Vk, Tk, c, ax, q, e, workers=None, key=None, W_days=7):
        calls["a3"] = (key, W_days)
        return pd.DataFrame({"x": 0.0}, index=Tk), None, None
    saved = STR.stream, BD.a3_frame, BD.DR.MODELS
    with tempfile.TemporaryDirectory() as dd:
        np.save(os.path.join(dd, "g11_axes.npy"), axes)
        STR.stream, BD.a3_frame, BD.DR.MODELS = fake_stream, fake_a3, dd
        try:
            info = {}
            BD.build_news(0.94, "2021-01-01", "2021-01-12", L_min=15, q95={"loose": 0.5}, cadences=("loose",), maps=(),
                          with_a1=False, W_days=30, archives=("cryptovision",), info=info)
        finally:
            STR.stream, BD.a3_frame, BD.DR.MODELS = saved
    assert calls["stream"] == (15, ("cryptovision",)) and calls["a3"][1] == 30 and calls["a3"][0].endswith("_W30")
    assert info["kept_avail"].equals(keep["avail"])



class _HP(dict):
    def __missing__(self, k):
        return 1.0 if k.endswith("|ridge") else (3, 10)


def _lock2_choices():
    a4, dev2 = _HP(), {"W30": _HP(), "MP": _HP(), "MPplus": _HP()}
    a4["1h|M|ridge"], a4["1h|M|trees"] = 100.0, (3, 20)                 # the benchmark's own choice differs
    a4["1h|A3:loose|ridge"] = 10.0
    dev2["MP"]["1h|MP|ridge"], dev2["MP"]["1h|MP|trees"] = 10.0, (5, 10)
    dev2["W30"]["1h|A3:loose|ridge"], dev2["MPplus"]["1h|A3:tight|trees"] = 1000.0, (5, 20)
    return a4, dev2


def test_read2_families_jobs_and_hyper_parameters():
    """read2 (A6 §4, A8): 7 families and 124 tests; every cell's decision benchmark is fitted with the cell's own
    hyper-parameter and the A6 record benchmark with the benchmark's own choice; L15/L60/noCC/CV use the A4 choice of
    the same cell type, W30 and M+ the lock-2 development choices; M+ against M uses M from 2020-09-01 and has no
    placebo; M+ + A_k covers the seven A4 cell types of the registered stream. Mutations caught: the decision benchmark
    at the benchmark's choice; a variant's cells mapped to another variant's representations; placebos for M+ vs M."""
    import market as MK
    import read2 as R2
    a4, dev2 = _lock2_choices()
    F = R2.families(a4, dev2)
    assert tuple(F) == R2.FAMILIES or set(F) == set(R2.FAMILIES)
    assert sum(len(F[f]["cells"]) for f in R2.FAMILIES) * len(MK.HORIZONS) == R2.N_TESTS == 124
    cfg = __import__("read").MODES["validation"]
    J = {f: R2.jobs_for(F[f], "1h", cfg) for f in F}
    for v in ("L15", "L60", "noCC", "CV"):
        assert {r for r, _ in F[v]["cells"]} == {f"{v}:A1", f"{v}:A2:umap10", f"{v}:A3:loose"}
        assert ("btc", "1h", "M", "BENCH", "ridge", 10.0, 0) in J[v]                 # A3-loose ridge: the cell's α
        assert ("btc", "1h", "M", "BENCH", "ridge", 100.0, 0) in J[v]                # the A6 record: M's own α
        assert ("btc", "1h", "M", f"{v}:A3:loose", "ridge", 10.0, 156) in J[v]
        assert {R2.variant(j[3]) for j in J[v]} == {None, v}
    assert ("btc", "1h", "M", "W30:A3:loose", "ridge", 1000.0, 0) in J["W30"]
    assert ("btc", "1h", "M", "BENCH", "ridge", 1000.0, 0) in J["W30"]
    assert set(J["MPvsM"]) == {("btc", "1h", "M9", "MPX", "ridge", 10.0, 0), ("btc", "1h", "M9", "BENCH", "ridge", 10.0, 0),
                               ("btc", "1h", "M9", "BENCH", "ridge", 100.0, 0), ("btc", "1h", "M9", "MPX", "trees", (5, 10), 0),
                               ("btc", "1h", "M9", "BENCH", "trees", (5, 10), 0), ("btc", "1h", "M9", "BENCH", "trees", (3, 20), 0)}
    assert {r for r, _ in F["MPplus"]["cells"]} == {f"L30:{r}" for r in __import__("read").PRIMARY}
    assert ("btc", "1h", "MP", "L30:A3:tight", "trees", (5, 20), 208) in J["MPplus"]
    assert ("btc", "1h", "MP", "BENCH", "trees", (5, 20), 0) in J["MPplus"]          # decision: the cell's hp
    assert ("btc", "1h", "MP", "BENCH", "trees", (5, 10), 0) in J["MPplus"]          # record: M+'s own choice
    assert R2.base("noCC:A2:umap10") == "A2:umap10" and R2.variant("noCC:A2:umap10") == "noCC"
    assert R2.base("MPX") == "MPX" and R2.variant("MPX") is None and R2.variant("BENCH") is None


def test_read2_forecasts_train_each_benchmark_from_its_own_start():
    """A6 §1: M+ and the M of M+ vs M are trained from 2020-09-01, M elsewhere from 2020-01-01. On synthetic data the
    M9 forecast equals the ridge of M with the later start and differs from M's; a placebo of a benchmark alone is
    refused. Mutation caught: every benchmark trained from the read's start."""
    import evaluate as EV
    import read2 as R2
    rng = np.random.default_rng(37)
    t = pd.date_range("2020-01-01 00:15", "2020-04-30 23:45", freq="15min", tz="UTC")
    M = pd.DataFrame(rng.normal(size=(len(t), 3)), t, columns=list("abc"))
    X = pd.DataFrame(rng.normal(size=(len(t), 2)), t, columns=["oi", "fund"])
    y = pd.Series(0.01 * M["a"].values + 0.01 * rng.normal(size=len(t)), t)
    fc = R2.Forecasts.__new__(R2.Forecasts)
    fc.grid, fc.T, fc.B, fc.news = t, {"btc": {"1h": y}}, {"M": [M], "M9": [M], "MP": [M, X]}, {"MPX": X}
    fc.first, fc.last = pd.Timestamp("2020-03-01", tz="UTC"), pd.Timestamp("2020-04-30 23:59:59", tz="UTC")
    late = pd.Timestamp("2020-01-20", tz="UTC")
    fc.starts = {"M": t[0], "M9": late, "MP": late}
    a = fc.compute(("btc", "1h", "M", "BENCH", "ridge", 1.0, 0))
    b = fc.compute(("btc", "1h", "M9", "BENCH", "ridge", 1.0, 0))
    c = fc.compute(("btc", "1h", "M9", "MPX", "ridge", 1.0, 0))
    assert np.array_equal(b.values, EV.ridge_stream([M], y, 4, 1.0, fc.first, fc.last, late).values, equal_nan=True)
    assert np.array_equal(c.values, EV.ridge_stream([M, X], y, 4, 1.0, fc.first, fc.last, late).values, equal_nan=True)
    assert not np.allclose(a.dropna().values, b.dropna().values)
    tr = fc.compute(("btc", "1h", "MP", "BENCH", "trees", (3, 10), 0))
    assert np.array_equal(tr.values, EV.oos(pd.concat([M, X], axis=1), y, 4, "trees", [(3, 10)], fc.first, fc.last,
                                            late)["(3, 10)"].values, equal_nan=True)
    try:
        fc.compute(("btc", "1h", "M", "BENCH", "ridge", 1.0, 4))
        raise AssertionError("a placebo of a benchmark alone must be refused")
    except ValueError:
        pass


def test_direction_record_against_independent_calls():
    """EV.direction (A9 record): equals statsmodels' OLS with Newey–West (no small-sample correction) on the slope; hit −
    expected = 2·p_f·(1 − p_f)·slope; calls shuffled against the outcome give |t| < 2 (failure control); always long
    has hit = up share = expected and no test; returns of exactly 0 are left out."""
    import statsmodels.api as sm
    import evaluate as EV
    rng = np.random.default_rng(41)
    y = np.convolve(rng.normal(size=20003), np.ones(4), "valid")
    f = y + 3 * rng.normal(size=len(y))
    u, d = (y > 0).astype(float), (f > 0).astype(float)
    r = sm.OLS(u, sm.add_constant(d)).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": False})
    o = EV.direction(y, f, 4)
    assert np.isclose(o["slope"], r.params[1]) and np.isclose(o["slope_t"], r.tvalues[1]) and o["slope_t"] > 20
    assert np.isclose(o["hit"] - o["hit_expected"], 2 * o["long_share"] * (1 - o["long_share"]) * o["slope"])
    assert abs(EV.direction(y, rng.permutation(f), 4)["slope_t"]) < 2
    a = EV.direction(y, np.abs(f) + 1e-9, 4)
    assert a["hit"] == a["up_share"] == a["hit_expected"] and np.isnan(a["slope_t"])
    y0 = y.copy()
    y0[:100] = 0.0
    z = EV.direction(y0, f, 4)
    assert z["n"] == len(y) - 100 and np.isclose(z["zero_share"], 100 / len(y))


def test_read2_checks_the_locked_choice_files():
    """Lock 2 names every development-choice file the read opens with its sha256, and the read refuses a file that
    differs or is not named. Failure controls: one byte changed in DEV_LOCK2.json; DEV_STATE.json left out of the
    lock. Mutation caught: the hash comparison skipped."""
    import read as RD
    import read2 as R2
    with tempfile.TemporaryDirectory() as d:
        for i, f in enumerate(R2.CHOICES):
            open(os.path.join(d, f), "w").write(json.dumps({"file": f, "i": i}))
        L = {"choices": {f: RD.sha256(os.path.join(d, f)) for f in R2.CHOICES}}
        R2.check_choices(L, d)
        open(os.path.join(d, "DEV_LOCK2.json"), "a").write(" ")
        for bad, msg in ((L, "DEV_LOCK2.json differs"),
                         ({"choices": {f: h for f, h in L["choices"].items() if f != "DEV_STATE.json"}},
                          "does not name the choice files ['DEV_STATE.json']")):
            try:
                R2.check_choices(bad, d)
                raise AssertionError("a changed or unnamed choice file must be refused")
            except SystemExit as e:
                assert msg in str(e), e


def test_read2_end_to_end_on_synthetic_data():
    """read2.run_read on synthetic data at one horizon: the six news variants are loaded one at a time (each loader
    once, the news emptied after), every family is scored on its own rows, the counts match (31 tests at one
    horizon), the gate passes, and the decision benchmark of each cell is the benchmark at the cell's
    hyper-parameter while the A6 record uses the benchmark's own. A signal planted in CryptoVision's A2-umap10 passes
    exactly that variant's two A2-umap10 cells (a positive control). An 11-day M+ gap leaves the M+ families' rows
    at 82% of the candles: they are gated against their count from coverage (A10). Too few kept headlines in one
    variant, too many expected rows, or no coverage count for the M+ families fails the gate after the record is
    written."""
    import evaluate as EV
    import market as MK
    import read as RD
    import read2 as R2
    rng = np.random.default_rng(43)
    t = pd.date_range("2020-01-01 00:15", "2020-04-30 23:45", freq="15min", tz="UTC")
    n = len(t)

    def frame(k, seed, dtype=np.float64):
        r = np.random.default_rng(seed)
        return pd.DataFrame(r.normal(size=(n, k)).astype(dtype), t, columns=[f"c{j}" for j in range(k)])
    reps = {"L30": ("A1", "A2:umap10", "A3:loose", "A3:tight"), "L15": ("A1", "A2:umap10", "A3:loose"),
            "L60": ("A1", "A2:umap10", "A3:loose"), "noCC": ("A1", "A2:umap10", "A3:loose"),
            "CV": ("A1", "A2:umap10", "A3:loose"), "W30": ("A3:loose",)}
    frames = {v: {f"{v}:{r}": frame(6 if r == "A1" else 4, 100 + 10 * i + j, np.float32 if r == "A1" else np.float64)
                  for j, r in enumerate(rs)} for i, (v, rs) in enumerate(reps.items())}
    y = pd.Series(0.01 * frames["CV"]["CV:A2:umap10"]["c0"].values + 0.01 * rng.normal(size=n), t)
    late = np.where(t > pd.Timestamp("2020-04-18", tz="UTC"))[0]
    frames["noCC"]["noCC:A3:loose"].iloc[rng.choice(late, 30, replace=False), 0] = np.nan
    # a gap before the scored window (A9): CV's A3 undefined on 2020-02-01 .. 02-03; scored candles whose placebo
    # image (t - 2, 4 or 6 weeks) falls there leave CV's rows (counted here by date arithmetic, not placebo_index)
    gap = (t >= pd.Timestamp("2020-02-01", tz="UTC")) & (t < pd.Timestamp("2020-02-04", tz="UTC"))
    frames["CV"]["CV:A3:loose"].iloc[np.where(gap)[0], 1] = np.nan
    scored = (t > pd.Timestamp("2020-03-01", tz="UTC")) & (t <= pd.Timestamp("2020-04-30 23:59:59", tz="UTC"))
    hit = np.zeros(n, bool)
    for w in (2, 4, 6):
        back = t - pd.Timedelta(weeks=w)
        hit |= (back >= pd.Timestamp("2020-02-01", tz="UTC")) & (back < pd.Timestamp("2020-02-04", tz="UTC"))
    cv_lost = int((scored & hit).sum())
    assert cv_lost == 191 + 288, cv_lost                # 4 weeks: 03-01 00:15 .. 03-02 23:45; 6 weeks: 03-14 .. 03-16
    calls = []

    def loader(v):
        def load():
            calls.append(v)
            fr = {k: (EV.Cols(F) if k.endswith(":A1") else F) for k, F in frames[v].items()}
            return fr, pd.Series(pd.to_datetime(["2021-06-01"] * 50, utc=True))
        return load
    loaders = {v: loader(v) for v in R2.VARIANTS}
    M, X = frame(3, 1), frame(2, 2)
    # an M+ gap inside the scored window (A10: Binance's blank 2022 fields): X undefined 2020-03-25 .. 04-04, 11 days
    # of 96 candles; the M+ families lose exactly those rows at t, far below 94% of the candles
    mgap = (t >= pd.Timestamp("2020-03-25", tz="UTC")) & (t < pd.Timestamp("2020-04-05", tz="UTC"))
    X.iloc[np.where(mgap)[0], 1] = np.nan
    mp_lost = 11 * 96
    fc = R2.Forecasts.__new__(R2.Forecasts)
    fc.grid, fc.T, fc.B = t, {"btc": {"1h": y}}, {"M": [M], "M9": [M], "MP": [M, X]}
    fc.base_news, fc.news = {"MPX": X}, {"MPX": X}
    cfg = dict(start="2020-01-01", first="2020-03-01", last="2020-04-30 23:59:59", shifts=(2, 4, 6), years=("2021",),
               periods=[("a", "2020-03-01", "2020-03-20 23:59:59"), ("b", "2020-03-21", "2020-04-09 23:59:59"),
                        ("c", "2020-04-10", "2020-04-30 23:59:59")])
    fc.first, fc.last = RD.ts(cfg["first"]), RD.ts(cfg["last"])
    fc.starts = {"M": RD.ts(cfg["start"]), "M9": RD.ts("2020-01-15"), "MP": RD.ts("2020-01-15")}
    FAM = R2.families(*_lock2_choices())
    expected = {v: {"2021": 50} for v in R2.VARIANTS}
    saved = MK.HORIZONS, RD.WORKERS
    MK.HORIZONS, RD.WORKERS = {"1h": 4}, 1
    try:
        with tempfile.TemporaryDirectory() as d:
            fc.dir = d
            W = int(((t > fc.first) & (t <= fc.last)).sum())
            assert W - mp_lost < RD.FAMILY_MIN * W
            exp_rows = {"noCC": {"1h": W - 30}, "CV": {"1h": W - cv_lost},
                        "MPvsM": {"1h": W - mp_lost}, "MPplus": {"1h": W - mp_lost}}
            eat = {"MPvsM": {"1h": W - mp_lost}, "MPplus": {"1h": W - mp_lost}}
            res = R2.run_read("test", cfg, None, fc, FAM, M, loaders, expected, d, 0.0, exp_rows, eat)
            md = open(os.path.join(d, "READ2_test.md")).read()
            get = lambda *job: pd.read_pickle(R2.Forecasts.path(fc, job))  # noqa: E731
            rows = pd.Series(np.isfinite(y.values) & (t > fc.first) & (t <= fc.last), t)
            c = res["families"]["L15"]["1h|L15:A3:loose|ridge"]
            f10, f100 = get("btc", "1h", "M", "BENCH", "ridge", 10.0, 0), get("btc", "1h", "M", "BENCH", "ridge", 100.0, 0)
            assert c["hp"] == c["hp_bench"] == 10.0 and c["a6_record"]["hp_bench"] == 100.0
            assert c["r2_bench"] == EV.r2_oos(y[rows].values, f10[rows].values)
            assert c["a6_record"]["r2_bench"] == EV.r2_oos(y[rows].values, f100[rows].values) != c["r2_bench"]
    finally:
        MK.HORIZONS, RD.WORKERS = saved
    assert calls == list(R2.VARIANTS) and fc.news == {"MPX": X}
    assert res["gate"]["passed"], res["gate"]
    assert res["summary"]["n_tests"] == 31 and sum(len(v) for v in res["families"].values()) == 31
    passed = {f: v["all_conditions"] for f, v in res["summary"]["families"].items() if v["all_conditions"]}
    assert passed == {"CV": ["1h|CV:A2:umap10|trees", "1h|CV:A2:umap10|ridge"]}, passed
    assert res["family_rows"]["noCC"]["1h"] == {"candles": W, "rows_at_t": W - 30, "rows": W - 30}
    assert all(c["n"] == W - 30 for c in res["families"]["noCC"].values())
    assert res["family_rows"]["CV"]["1h"] == {"candles": W, "rows_at_t": W, "rows": W - cv_lost}
    assert all(c["n"] == W - cv_lost and c["finite"] for c in res["families"]["CV"].values())
    assert all(res["family_rows"][f]["1h"]["rows"] == W for f in R2.FAMILIES if f not in ("noCC", "CV", *R2.COVERAGE_FLOOR))
    for f in R2.COVERAGE_FLOOR:
        assert res["family_rows"][f]["1h"] == {"candles": W, "rows_at_t": W - mp_lost, "rows": W - mp_lost}, f
        assert all(c["n"] == W - mp_lost and c["finite"] for c in res["families"][f].values()), f
    assert "5_placebo" not in res["families"]["MPvsM"]["1h|MPX|ridge"]["conditions"]
    assert "5_placebo" in res["families"]["MPplus"]["1h|L30:A1|ridge"]["conditions"]
    cv = res["families"]["CV"]["1h|CV:A2:umap10|ridge"]["direction"]
    assert cv["hit"] > cv["hit_expected"] and cv["slope_t"] > 3 and cv["holm_p"] < 0.05
    for f in R2.FAMILIES:
        assert f"## {f}:" in md and f"Direction of the calls, {f}" in md, f
    # scored rows below their expected count: the gate fails, after the record is written
    MK.HORIZONS, RD.WORKERS = {"1h": 4}, 1
    try:
        with tempfile.TemporaryDirectory() as d:
            fc.dir = d
            try:
                R2.run_read("test", cfg, None, fc, FAM, M, loaders, expected, d, 0.0,
                            {"noCC": {"1h": W - 30}, "CV": {"1h": W}}, eat)
                raise AssertionError("the gate must fail")
            except SystemExit as e:
                assert f"CV 1h: {W - cv_lost} scored rows < 99% of {W} expected" in str(e), e
            assert not json.load(open(os.path.join(d, "READ2_test.json")))["gate"]["passed"]
            # A10: the M+ families' rows at t below their count from coverage fail the gate; without that count the
            # 94% floor of the candles applies to them as to every other family (same forecasts, cached in d)
            for at_t, msg in (({"MPvsM": {"1h": W}, "MPplus": {"1h": W - mp_lost}},
                               f"MPvsM 1h: {W - mp_lost} rows at t < 99% of {W} expected from coverage"),
                              (None, f"MPplus 1h: {W - mp_lost} rows at t of {W} candles")):
                try:
                    R2.run_read("test", cfg, None, fc, FAM, M, loaders, expected, d, 0.0, exp_rows, at_t)
                    raise AssertionError("the gate must fail")
                except SystemExit as e:
                    assert msg in str(e), e
                    assert "MPplus 1h" not in str(e) or at_t is None, e
                assert not json.load(open(os.path.join(d, "READ2_test.json")))["gate"]["passed"]
    finally:
        MK.HORIZONS, RD.WORKERS = saved
    # one variant with too few kept headlines: the gate fails, after the record is written
    expected["CV"] = {"2021": 1000}
    MK.HORIZONS, RD.WORKERS = {"1h": 4}, 1
    try:
        with tempfile.TemporaryDirectory() as d:
            fc.dir = d
            try:
                R2.run_read("test", cfg, None, fc, FAM, M, loaders, expected, d, 0.0, exp_rows, eat)
                raise AssertionError("the gate must fail")
            except SystemExit as e:
                assert "CV kept headlines 2021: 50" in str(e), e
            assert not json.load(open(os.path.join(d, "READ2_test.json")))["gate"]["passed"]
    finally:
        MK.HORIZONS, RD.WORKERS = saved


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
