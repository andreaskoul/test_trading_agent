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
