"""15-minute candles, the market base M and the targets (PREREG_crypto_news.md §4). Guarded by guard.check.

candles(sym, start, end) -> DataFrame indexed by candle close t (UTC; the candle covers [t - 15 min, t)):
    close, ret15 (log close-to-close), rv15 (sum of squared 1-min log returns), vol, taker (taker-buy share),
    complete (all 15 minutes present), entry (open of the 1-min bar starting at t: the first trade after t)
base(c) -> M: lagged returns (15 min, 1 h, 4 h, 1 d), HAR log RV (1 h, 1 d, 1 w), log volume / 30-day mean,
    taker share, hour-of-day and weekday (one-hot). Uses only candles ending at or before t.
targets(c, H) -> log(entry[t + H] / entry[t]) and realised variance over (t, t + H]; NaN where a minute is missing.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import binance_load as BL  # noqa: E402
import guard  # noqa: E402

HORIZONS = {"15m": 1, "1h": 4, "4h": 16, "1d": 96}                         # in candles


def minutes(sym, start, end):
    d, _ = BL.klines(sym)
    return d.loc[(d.index >= start - pd.Timedelta(days=40)) & (d.index < end + pd.Timedelta(days=2))]


def candles(sym, start, end):
    end = guard.check(end)
    start = pd.Timestamp(start, tz="UTC") if pd.Timestamp(start).tzinfo is None else pd.Timestamp(start)
    m = minutes(sym, start, end)
    full = pd.date_range(m.index.min().floor("15min"), m.index.max().floor("min"), freq="1min", tz="UTC")
    m = m[~m.index.duplicated()].reindex(full)
    lr = np.log(m["close"]).diff()
    g = m.groupby(m.index.floor("15min"))
    c = pd.DataFrame({"close": g["close"].last(), "rv15": (lr ** 2).groupby(m.index.floor("15min")).sum(min_count=1),
                      "vol": g["volume"].sum(min_count=1), "taker": g["taker_buy_base"].sum(min_count=1),
                      "n": g["close"].count()})
    c.index = c.index + pd.Timedelta(minutes=15)                         # label by the candle's close t
    c["complete"] = c["n"] == 15
    c["taker"] = c["taker"] / c["vol"].replace(0, np.nan)
    c["ret15"] = np.log(c["close"]).diff()
    c["entry"] = m["open"].reindex(c.index)                               # 1-min bar opening at t
    c = c.loc[(c.index > start) & (c.index <= end)]
    return c


def base(c):
    lc = np.log(c["close"])
    M = pd.DataFrame(index=c.index)
    for k, n in HORIZONS.items():
        M[f"r_{k}"] = lc - lc.shift(n)
    rv = c["rv15"]
    M["har_1h"] = np.log(rv.rolling(4, min_periods=3).mean() + 1e-12)
    M["har_1d"] = np.log(rv.rolling(96, min_periods=80).mean() + 1e-12)
    M["har_1w"] = np.log(rv.rolling(672, min_periods=560).mean() + 1e-12)
    M["lvol"] = np.log(c["vol"] + 1) - np.log(c["vol"].rolling(2880, min_periods=1000).mean() + 1)
    M["taker"] = c["taker"]
    hr = (c.index - pd.Timedelta(minutes=15)).hour                       # hour in which the candle ran
    for h in range(1, 24):
        M[f"h{h}"] = (hr == h).astype(np.float32)
    wd = (c.index - pd.Timedelta(minutes=15)).weekday
    for d in range(1, 7):
        M[f"wd{d}"] = (wd == d).astype(np.float32)
    return M


def targets(c, H):
    n = HORIZONS[H]
    e = c["entry"]
    y = np.log(e.shift(-n) / e)
    rv = c["rv15"][::-1].rolling(n, min_periods=n).sum()[::-1].shift(-1)  # candles t+15m .. t+H
    ok = c["complete"][::-1].rolling(n, min_periods=n).min()[::-1].shift(-1) == 1
    y[~ok], rv[~ok] = np.nan, np.nan
    # the last target must end inside the allowed window
    lim = guard.allowed_end()
    y[c.index + pd.Timedelta(minutes=15 * n) > lim] = np.nan
    rv[c.index + pd.Timedelta(minutes=15 * n) > lim] = np.nan
    return y, rv
