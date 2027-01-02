"""Does the forward recorder on Alpaca bars give the locked Binance book's positions? Positions only, no return is computed.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/l3_forward_check.py      # L3_FORWARD_CHECK.json

Mondays 2023-02-06 .. 2026-10-19 (Alpaca's present venue). Also takes two recent Mondays through download() and build().
"""
import datetime as dt
import importlib.util
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def load(name):
    s = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


F, R = load("l3_forward"), load("l3_read")
A, B = dt.datetime(2023, 2, 6, tzinfo=dt.timezone.utc), dt.datetime(2026, 10, 19, tzinfo=dt.timezone.utc)


def main():
    _, pos, _, _ = R.load()
    jobs, t = [], A - 31 * 24 * F.H
    while t < B:
        e = min(t + 180 * 24 * F.H, B)
        jobs += [(s, t, e) for s in F.PAIRS]
        t = e
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda j: F.pages("bars", "bars", F.PAIRS[j[0]], timeframe="1Hour", start=F.iso(j[1]), end=F.iso(j[2] - F.H)), jobs))
    res = {"note": "positions only; no return computed", "coins": {}, "recent": []}
    for s in F.PAIRS:
        bars = [[b["t"], b["c"]] for j, g in zip(jobs, got) if j[0] == s for b in g]
        at = np.array([F.when(b[0]).timestamp() for b in bars])
        want, rows, defects = pos[s][pos[s].index >= A], [], []
        for T, w in zip(want.index.to_pydatetime(), want.itertuples()):
            i, k = np.searchsorted(at, [(T - (F.VOL_H + 1) * F.H).timestamp(), T.timestamp()])
            try:
                p = F.position(bars[i:k], T)
            except F.InputDefect as e:
                defects.append(f"{T.date()}: {e}")
                continue
            rows.append((str(T.date()), p["on"] == w.on, p["vol"] / w.vol - 1, p["decision_price"] / p["price_28d_earlier"] - 1))
        v = np.array([r[2] for r in rows])
        res["coins"][s] = {"mondays": len(want), "defects": defects, "same_signal": sum(r[1] for r in rows),
                           "different_signal": [f"{r[0]} (28-day move {100 * r[3]:+.2f}% on Alpaca)" for r in rows if not r[1]],
                           "volatility_ratio_median_pct": round(100 * float(np.median(v)), 2),
                           "volatility_ratio_worst_pct": round(100 * float(v[np.abs(v).argmax()]), 2)}
    for d in (dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 28, tzinfo=dt.timezone.utc)):
        res["recent"].append(F.build(F.download(d), d, d + F.H, None))
    (F.REP / "L3_FORWARD_CHECK.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
