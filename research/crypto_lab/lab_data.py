"""Crypto lab, step 2: content contracts for the BTC/ETH spot candles, and the daily prices the lab will use.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/lab_data.py     # writes LAB_DATA.json

Inputs: Binance spot 1-minute klines, BTCUSDT and ETHUSDT, 2017-08 .. 2026-10 (111 monthly zips each), read from a
declared month list and pinned by sha256 in reports/research/crypto_news/BINANCE_MANIFEST.json. The folder is never
listed: it also holds a later month that is not in that manifest.

Columns are Binance's documented order (open time, open, high, low, close, volume, close time, quote volume, trades,
taker base, taker quote, ignore). Anything outside the contract raises InputDefect; nothing is repaired or guessed.

Daily prices at a decision time T = 00:00 UTC (no return is computed here):
  * decision price: close of the last bar that traded and had ended by T (open + 60 s <= T). A bar with no trades
    repeats an older price, so it is never used. Bars that start off the minute (KNOWN_OFFGRID) follow the same
    rule: one that is still open at T is not used.
  * fill price: close of the first bar that traded and opened at or after T, so about a minute after the decision.
  * a day is tradable only if the decision price is at most MAX_LAG_MIN old and the fill opens within MAX_LAG_MIN.
"""
import hashlib
import io
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
BASE = Path(os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))) / "binance"
MANIFEST = REPO / "reports" / "research" / "crypto_news" / "BINANCE_MANIFEST.json"
YAHOO = HERE / "data" / "yahoo_20261228"
OUT = REPO / "reports" / "research" / "crypto_lab" / "LAB_DATA.json"

SYMS = ("BTCUSDT", "ETHUSDT")
FIRST, LAST = "2017-08", "2026-10"
MIN = 60_000                                    # one minute in milliseconds
US_FROM = "2025-01"                             # Binance stamps spot files in microseconds from this month
MAX_ZERO_RUN = 120                              # minutes in a row without a trade (longest on file: 93)
MAX_LAG_MIN = 60

# Minutes absent from the files, by month, as found on 2026-12-28: exchange outages (and the listing in 2017-08).
# A different count in any month is a defect.
KNOWN_MISSING = {"2017-08": 23280, "2017-09": 420, "2017-12": 76, "2018-01": 125, "2018-02": 2059, "2018-06": 705,
                 "2018-07": 457, "2018-10": 210, "2018-11": 420, "2019-03": 360, "2019-05": 600, "2019-06": 61,
                 "2019-08": 480, "2019-11": 263, "2020-02": 414, "2020-03": 128, "2020-04": 150, "2020-06": 210,
                 "2020-11": 60, "2020-12": 290, "2021-02": 79, "2021-03": 90, "2021-04": 434, "2021-08": 270,
                 "2021-09": 120, "2023-03": 80}
KNOWN_MISSING_ETH = {"2020-12": 291}            # the only month where the two coins differ
# Bars that start off the minute (after two outages) and bars cut short by an outage: counts by month, both coins.
KNOWN_OFFGRID = {"2017-12": 20401, "2018-02": 1201}
KNOWN_CUT = {"2017-09": 1, "2017-12": 3, "2018-01": 1, "2018-02": 3, "2018-07": 1, "2019-06": 1, "2020-02": 1,
             "2020-03": 1, "2020-12": 1, "2021-02": 1, "2021-04": 1, "2021-08": 1, "2021-12": 1, "2023-03": 1}


class InputDefect(Exception):
    pass


def months(first=FIRST, last=LAST):
    return [str(p) for p in pd.period_range(first, last, freq="M")]


def rel(sym, month):
    return f"spot/monthly/klines/{sym}/1m/{sym}-1m-{month}.zip"


def missing_allowed(sym, month):
    if sym == "ETHUSDT" and month in KNOWN_MISSING_ETH:
        return KNOWN_MISSING_ETH[month]
    return KNOWN_MISSING.get(month, 0)


def longest_run(x):
    e = np.flatnonzero(np.diff(np.r_[0, x.astype(int), 0]))
    return int((e[1::2] - e[::2]).max()) if len(e) else 0


def load_hashes():
    m = json.load(open(MANIFEST))["files"]
    return {k: v["sha256"] for k, v in m.items() if k.startswith("spot/")}


def read_month(sym, month, base, hashes):
    """One month of one coin through the contract. Returns {"open_ms", "close", "volume"} as arrays."""
    path = Path(base) / rel(sym, month)

    def need(ok, what):
        if not ok:
            raise InputDefect(f"{sym} {month}: {what}")

    need(rel(sym, month) in hashes, "not in the manifest")
    need(path.exists(), "file missing")
    blob = path.read_bytes()
    need(hashlib.sha256(blob).hexdigest() == hashes[rel(sym, month)], "sha256 differs from the manifest")
    z = zipfile.ZipFile(io.BytesIO(blob))
    need(z.namelist() == [f"{sym}-1m-{month}.csv"], f"zip members {z.namelist()}")
    d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
    need(d.shape[1] == 12, f"{d.shape[1]} columns, expected 12")
    need(all(pd.api.types.is_numeric_dtype(d[c]) for c in d), "non-numeric cells")
    need(not d.isna().any().any(), "blank cells")

    t, end = d[0].to_numpy("int64"), d[6].to_numpy("int64")
    p = pd.Period(month, "M")
    unit = 1000 if month >= US_FROM else 1      # microseconds or milliseconds, by date; the month test checks it
    lo, hi = (int(x.start_time.timestamp() * 1000) * unit for x in (p, p + 1))
    m = MIN * unit
    need(((t >= lo) & (t < hi)).all(), "timestamps outside the month (or in the wrong unit)")
    need((np.diff(t) > 0).all(), "timestamps repeated or out of order")
    off = int((t % m != 0).sum())
    need(off == KNOWN_OFFGRID.get(month, 0), f"{off} bars off the minute, known {KNOWN_OFFGRID.get(month, 0)}")
    cut = int((end != t + m - 1).sum())
    need(cut == KNOWN_CUT.get(month, 0), f"{cut} bars without a full minute, known {KNOWN_CUT.get(month, 0)}")
    # One bar on file (2017-09-06 15:59, before an outage) is stamped to 16:00:00.000, 1 ms past its minute.
    need((end <= t + m).all() and (end[:-1] < t[1:]).all(), "bars overlap")
    lost, known = p.days_in_month * 1440 - len(t), missing_allowed(sym, month)
    need(lost == known, f"{lost} minutes missing, known {known}")

    o, h, lw, c, v, q, n = (d[i].to_numpy(float) for i in (1, 2, 3, 4, 5, 7, 8))
    need((lw > 0).all(), "a price is zero or negative")
    need(((lw <= np.minimum(o, c)) & (h >= np.maximum(o, c))).all(), "open or close outside the bar's range")
    need(((v >= 0) & (q >= 0)).all(), "negative volume")
    need(((v == 0) == (n == 0)).all(), "volume and trade count disagree")
    need((h[v == 0] == lw[v == 0]).all(), "price moved in a bar without trades")
    tr = v > 0
    vwap = q[tr] / v[tr]
    need(((vwap >= lw[tr] * (1 - 1e-4)) & (vwap <= h[tr] * (1 + 1e-4))).all(), "average price outside the bar's range")
    run = longest_run(~tr)
    need(run <= MAX_ZERO_RUN, f"{run} minutes in a row without a trade")
    return {"open_ms": t // unit, "close": c, "volume": v}


def _job(a):
    return read_month(*a)


def load(sym, first=FIRST, last=LAST, base=None, hashes=None, pool=None):
    if sym not in SYMS:
        raise InputDefect(f"{sym}: not one of the lab's coins")
    base = BASE if base is None else base
    hashes = load_hashes() if hashes is None else hashes
    parts = list((pool.map if pool else map)(_job, [(sym, m, base, hashes) for m in months(first, last)]))
    return {k: np.concatenate([p[k] for p in parts]) for k in ("open_ms", "close", "volume")}


def daily(k, first_day, last_day):
    """Decision and fill prices at each 00:00 UTC from first_day to last_day (see the module text)."""
    days = pd.date_range(first_day, last_day, freq="D", tz="UTC")
    T = np.array([int(x.timestamp()) * 1000 for x in days], dtype="int64")
    tr = k["volume"] > 0
    t, c = k["open_ms"][tr], k["close"][tr]
    i = np.searchsorted(t + MIN, T, side="right") - 1        # last traded bar that had ended by T
    j = np.searchsorted(t, T, side="left")                   # first traded bar opened at or after T
    if i.min() < 0 or j.max() >= len(t):
        raise InputDefect(f"daily prices {first_day} .. {last_day}: outside the candles")
    age, wait = (T - (t[i] + MIN)) / MIN, (t[j] - T) / MIN
    return pd.DataFrame({"decision": c[i], "fill": c[j], "age_min": age, "wait_min": wait,
                         "tradable": (age <= MAX_LAG_MIN) & (wait <= MAX_LAG_MIN)}, index=days)


def yahoo(sym):
    """Yahoo's daily close (its date's last price), indexed by the 00:00 UTC that ends the date. Cross-check only."""
    want = {"BTCUSDT": "BTC-USD", "ETHUSDT": "ETH-USD"}[sym]
    r = json.load(open(YAHOO / f"{want}.json"))["chart"]["result"][0]
    m = r["meta"]
    if (m["symbol"], m["currency"], m["instrumentType"], m["dataGranularity"]) != (want, "USD", "CRYPTOCURRENCY", "1d"):
        raise InputDefect(f"Yahoo file for {want}: {m['symbol']} {m['currency']} {m['instrumentType']}")
    ix = pd.to_datetime(r["timestamp"], unit="s", utc=True) + pd.Timedelta("1D")
    return pd.Series(r["indicators"]["quote"][0]["close"], index=ix, dtype=float).dropna()


def cross_check(sym, day, y):
    """Binance decision prices against Yahoo's closes: another source, in USD rather than USDT."""
    both = day.index.intersection(y.index)
    if len(both) < 0.9 * len(day):
        raise InputDefect(f"{sym}: Yahoo covers only {len(both)} of {len(day)} days")
    gap = (day.loc[both, "decision"] / y.loc[both] - 1).abs()
    if gap.median() > 0.005 or (gap > 0.03).mean() > 0.02:
        raise InputDefect(f"{sym}: prices disagree with Yahoo (median {gap.median():.2%}, "
                          f"over 3% on {(gap > 0.03).mean():.1%} of days)")
    return gap


def main():
    res, fails = {"coins": {}}, []
    hashes = load_hashes()
    with ProcessPoolExecutor(4) as pool:
        for sym in SYMS:
            try:
                k = load(sym, hashes=hashes, pool=pool)
                day = daily(k, "2017-08-18", "2026-10-31")
                gap = cross_check(sym, day, yahoo(sym))
            except InputDefect as e:
                fails.append(str(e))
                continue
            l1 = day["2022-01-01":"2024-12-31"]
            mon = day[day.index.dayofweek == 0]
            big = gap[gap > 0.03]
            res["coins"][sym] = {
                "files": len(months()), "bars": len(k["open_ms"]),
                "minutes_missing": sum(missing_allowed(sym, m) for m in months()),
                "bars_without_trades": int((k["volume"] == 0).sum()),
                "days": len(day), "days_not_tradable": [str(x.date()) for x in day.index[~day["tradable"]]],
                "L1_2022_2024": {"days": len(l1), "not_tradable": int((~l1["tradable"]).sum()),
                                 "max_age_min": float(l1["age_min"].max()), "max_wait_min": float(l1["wait_min"].max())},
                "mondays": {"count": len(mon), "first": str(mon.index[0].date()), "last": str(mon.index[-1].date()),
                            "not_tradable": int((~mon["tradable"]).sum()),
                            "max_age_min": round(float(mon["age_min"].max()), 2),
                            "max_wait_min": round(float(mon["wait_min"].max()), 2)},
                "yahoo": {"days": len(gap), "median_gap": round(float(gap.median()), 5), "days_over_3pct": len(big),
                          "by_year_over_3pct": {str(a): int(b) for a, b in big.groupby(big.index.year).size().items()},
                          "largest": {str(a.date()): round(float(b), 4) for a, b in gap.nlargest(5).items()},
                          "largest_2022_2024": round(float(gap["2022":"2024"].max()), 5)}}
    res["yahoo_sha256"] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(YAHOO.glob("*.json"))}
    res["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    res["failures"], res["passed"] = fails, not fails
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
