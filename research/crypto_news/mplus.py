"""M+ (PREREG_crypto_news.md A6 §1, §4): futures positioning as of t, from the Binance USD-M BTCUSDT files. Guarded.

extras(T, end) -> DataFrame on the candle closes T (UTC), the ten columns that M+ adds to M:
    oi_d1h, oi_d4h, oi_d1d   change in log open interest (sum_open_interest) over 1 h, 4 h and 1 day
    oiv_rel30                log open-interest value (sum_open_interest_value) relative to its 30-day mean
    l_top_acc, l_top_pos     logs of the two top-trader ratios (count_toptrader_long_short_ratio,
                             sum_toptrader_long_short_ratio)
    l_acc                    log of the account long/short ratio (count_long_short_ratio)
    l_taker_1h               log of the 1-hour mean of the taker long/short volume ratio (sum_taker_long_short_vol_ratio)
    fund_last, fund_mean3    the last settled funding rate and the mean of the last three settlements

Point in time (A6 §4): a metrics row stamped s (create_time) is used at t only if s <= t - 5 min, so every metrics
quantity at t is read at x = t - 5 min on the 5-minute grid. A funding settlement (calc_time) is used at t only if
calc_time <= t. Exact duplicate rows are dropped; duplicate stamps with different values are an input_defect. Blank
or non-positive metric values are missing, and a value is carried forward at most one hour (12 stamps). The funding
rate is signed, so the non-positive rule does not apply to it; a blank rate is missing.
Specifics (PREREG A9): the 30-day mean is over the valid values of the 8,640 stamps ending at x and needs at least
4,320 of them (15 days); the 1-hour taker mean is over the valid values of the 12 stamps ending at x and is missing
when none is valid (which is the one-hour carry-forward limit); the changes in log open interest are differences of
the carried-forward values at x and x - h.
Files are chosen from binance_manifest.json by typed path (futures_check.files), never by globbing.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guard  # noqa: E402

METRIC_COLS = ["sum_open_interest", "sum_open_interest_value", "count_toptrader_long_short_ratio",
               "sum_toptrader_long_short_ratio", "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]
COLS = ["oi_d1h", "oi_d4h", "oi_d1d", "oiv_rel30", "l_top_acc", "l_top_pos", "l_acc", "l_taker_1h", "fund_last",
        "fund_mean3"]
STAMP = pd.Timedelta(minutes=5)
LAG = pd.Timedelta(minutes=5)                     # a row stamped s is used from t = s + 5 min
CARRY = 12                                        # stamps: one hour
MEAN30, MEAN30_MIN = 8640, 4320                   # stamps: 30 days, at least 15 days
START = pd.Timestamp("2020-09-01", tz="UTC")      # A6 §1: BTCUSDT metrics start here; M+ is trained from here


class InputDefect(Exception):
    pass


def clean_metrics(m):
    """Rows (t, METRIC_COLS) -> one row per 5-minute stamp; blank or non-positive values NaN."""
    missing = [c for c in ["t"] + METRIC_COLS if c not in m.columns]
    if missing:
        raise InputDefect(f"metrics lack {missing}")
    m = m[["t"] + METRIC_COLS].drop_duplicates()
    if m["t"].duplicated().any():
        raise InputDefect(f"{int(m['t'].duplicated().sum())} metrics stamps with conflicting duplicate rows")
    u = m.set_index("t").sort_index().astype(np.float64)
    if (u.index != u.index.floor("5min")).any():
        raise InputDefect("metrics stamps off the 5-minute grid")
    return u.where(u > 0)


def clean_funding(f):
    """Rows (t, last_funding_rate) -> one rate per settlement time, sorted; a blank rate stays NaN (signed: no
    non-positive rule)."""
    missing = [c for c in ("t", "last_funding_rate") if c not in f.columns]
    if missing:
        raise InputDefect(f"funding lacks {missing}")
    f = f[["t", "last_funding_rate"]].drop_duplicates()
    if f["t"].duplicated().any():
        raise InputDefect("funding settlements with conflicting duplicate rows")
    return f.set_index("t").sort_index()["last_funding_rate"].astype(np.float64)


def asof(m, f, T):
    """The ten M+ columns on the candle closes T from cleaned metrics m (clean_metrics) and funding f (clean_funding)."""
    T = pd.DatetimeIndex(T)
    x = T - LAG
    G = pd.date_range(m.index.min(), max(x.max(), m.index.max()), freq="5min")
    u = m.reindex(G)                                                  # a missing stamp is a missing value
    ff = u.ffill(limit=CARRY)
    lo = np.log(ff["sum_open_interest"])
    out = pd.DataFrame(index=T)
    for name, k in (("oi_d1h", 12), ("oi_d4h", 48), ("oi_d1d", 288)):
        out[name] = (lo - lo.shift(k)).reindex(x).values
    v = u["sum_open_interest_value"]
    mean30 = v.rolling(MEAN30, min_periods=MEAN30_MIN).mean()
    out["oiv_rel30"] = np.log(ff["sum_open_interest_value"] / mean30).reindex(x).values
    out["l_top_acc"] = np.log(ff["count_toptrader_long_short_ratio"]).reindex(x).values
    out["l_top_pos"] = np.log(ff["sum_toptrader_long_short_ratio"]).reindex(x).values
    out["l_acc"] = np.log(ff["count_long_short_ratio"]).reindex(x).values
    taker = u["sum_taker_long_short_vol_ratio"].rolling(CARRY, min_periods=1).mean()
    out["l_taker_1h"] = np.log(taker).reindex(x).values
    # funding: the last settlement with calc_time <= t, and the mean of the last three
    tn = f.index.values.astype("datetime64[ns]").astype(np.int64)
    i = np.searchsorted(tn, T.values.astype("datetime64[ns]").astype(np.int64), side="right") - 1
    r = f.values
    m3 = f.rolling(3, min_periods=3).mean().values
    out["fund_last"] = np.where(i >= 0, r[np.maximum(i, 0)], np.nan)
    out["fund_mean3"] = np.where(i >= 0, m3[np.maximum(i, 0)], np.nan)
    return out[COLS]


def load(end, sym="BTCUSDT"):
    """Cleaned metrics and funding up to the guard's allowed end (rows after `end` are not read further)."""
    import futures_check as FC
    end = guard.check(end)
    m = FC.metrics(sym)
    m = m.loc[m["t"] <= end]
    f = FC.funding(sym)
    f = f.loc[f["t"] <= end]
    return clean_metrics(m), clean_funding(f)


def extras(T, end, sym="BTCUSDT"):
    m, f = load(end, sym)
    return asof(m, f, T).astype(np.float64)
