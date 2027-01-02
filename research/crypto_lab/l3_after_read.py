"""Crypto lab L3: checks made AFTER the locked read (2027-01-02). They cannot change its verdict; they ask whether it is an error.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/l3_after_read.py       # writes L3_AFTER_READ.json

1. Rebuild from another source with separate code: Yahoo's daily closes only (signal, 30-day volatility from daily returns, prices),
   plain Python loops, no function of l3_book or l3_read. Yahoo's ETH starts 2017-11-09, so both are compared on the same later weeks.
2. Trade late: the same locked targets filled 1 day and 7 days after the decision. A look-ahead error would vanish with a delay.
3. Concentration: what remains of the excess and the timing difference without their best 5, 10 and 20 weeks.
4. Last three years alone. No other lookback, size or rule is tried.
"""
import csv
import importlib.util
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("l3_read", HERE / "l3_read.py")
R = importlib.util.module_from_spec(_s)
sys.modules["l3_read"] = R
_s.loader.exec_module(R)


def yahoo_book(cost, first="2017-12-18", last="2026-10-19"):
    """Weekly excess of L3 and of the always-long comparison, from Yahoo closes alone."""
    px = {}
    for s in ("BTC-USD", "ETH-USD"):
        q = json.load(open(HERE / "data" / "yahoo_20261228" / f"{s}.json"))["chart"]["result"][0]
        for t, c in zip(q["timestamp"], q["indicators"]["quote"][0]["close"]):
            px[s, datetime.fromtimestamp(t, timezone.utc).date() + timedelta(days=1)] = c      # price at the midnight ending the date
    bill = [(r[0], float(r[1])) for r in list(csv.reader(open(R.DTB3)))[1:] if r[1] not in ("", ".")]
    d, end = datetime.fromisoformat(first).date(), datetime.fromisoformat(last).date()
    weeks = []
    while d <= end:
        row = {"rf": [v for day, v in bill[-1200:] if day < str(d)][-1:] or [v for day, v in bill if day < str(d)][-1:]}
        x = row["rf"][0] / 100
        row["rf"] = 365 * x / (360 - 91 * x) * 7 / 365
        for s in ("BTC-USD", "ETH-USD"):
            p = [px[s, d - timedelta(days=k)] for k in range(31)]
            vol = math.sqrt(sum(math.log(p[k] / p[k + 1]) ** 2 for k in range(30)) * 365 / 30)
            full = min(1, .2 / vol) / 2
            row[s] = (full if p[0] > p[28] else 0.0, full, px[s, d + timedelta(days=7)] / p[0] - 1)
        weeks.append(row)
        d += timedelta(days=7)
    room = {s: sum(w[s][0] for w in weeks) / sum(w[s][1] for w in weeks) for s in ("BTC-USD", "ETH-USD")}
    out = []
    for kind in (0, 1):
        held, xs = {s: 0.0 for s in room}, []
        for i, w in enumerate(weeks):
            tgt = {s: w[s][kind] * (room[s] if kind else 1) for s in room}
            fee = cost * sum(abs(tgt[s] - held[s]) for s in room)
            val = {s: tgt[s] * (1 + w[s][2]) for s in room}
            tot = sum(val.values()) + (1 - sum(tgt.values()) - fee) * (1 + w["rf"])
            held = {s: val[s] / tot for s in room}
            if i == len(weeks) - 1:
                tot *= 1 - cost * sum(held.values())
            xs.append(tot - 1 - w["rf"])
        out.append(np.array(xs))
    return out


def ci(x):
    r = R.interval(x, R.boot_index(len(x), R.DRAWS, R.BLOCK, R.SEED))
    return {k: round(100 * r[k], 2) for k in ("mean", "low", "high")}


def main():
    rec = json.load(open(R.OUT))
    xl, al = np.array(rec["weekly"]["L3_excess_live"]), np.array(rec["weekly"]["always_long_excess_live"])
    days = np.array(rec["weekly"]["monday"])
    candles, pos, live, _ = R.load()
    mon = pos["BTCUSDT"].index
    w, a = R.book_inputs(pos)
    rf = R.bill_weekly(mon)
    res = {"note": "after the read; cannot change the verdict", "locked": {"excess": ci(xl), "timing": ci(xl - al)}}

    yx, ya = yahoo_book(live)
    m = days >= "2017-12-18"
    res["yahoo_rebuild_same_weeks"] = {"weeks": int(m.sum()), "yahoo": {"excess": ci(yx), "timing": ci(yx - ya)},
                                       "locked_same_weeks": {"excess": ci(xl[m]), "timing": ci((xl - al)[m])},
                                       "weekly_correlation": round(float(np.corrcoef(yx, xl[m])[0, 1]), 4)}
    res["late_trading"] = {}
    for lag in (0, 1, 7):
        n = len(mon) - (1 if lag == 7 else 0)                       # seven days late: the last week has no end price
        ix = mon[:n] + pd.Timedelta(days=lag)
        P = R.real_fills(candles, ix) if lag != 1 else tuesday(candles, ix)
        x, y = R.weekly_excess(w[:n], P, rf[:n], live)[0], R.weekly_excess(a[:n], P, rf[:n], live)[0]
        res["late_trading"][f"{lag} days"] = {"excess": ci(x), "timing": ci(x - y)}
    res["without_best_weeks_annual_pct"] = {str(k): {n: round(100 * float(np.sort(v)[:-k].sum() / len(v) * R.YEAR), 2)
                                                     for n, v in (("excess", xl), ("timing", xl - al))} for k in (5, 10, 20)}
    q = days >= "2023-10-30"
    res["last_three_years"] = {"weeks": int(q.sum()), "excess": ci(xl[q]), "timing": ci((xl - al)[q])}
    res["invested_by_year"] = {y: round(float(w[np.char.startswith(days, y)].sum(1).mean()), 3) for y in sorted({x[:4] for x in days})}
    (R.REP / "L3_AFTER_READ.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


def tuesday(candles, ix):
    last = ix.append(pd.DatetimeIndex([ix[-1] + pd.Timedelta("7D")]))
    return np.stack([R.LD.daily(candles[s], last[0], last[-1]).reindex(last)["fill"].to_numpy() for s in R.LD.SYMS], 1)


if __name__ == "__main__":
    main()
