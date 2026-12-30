"""Tests for l3_book.py and l3_costs.py on real files, with a look-ahead test and code mutations (CLAUDE.md rule 12).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/test_l3.py
"""
import csv
import io
import json
import math
import os
import sys
import time
import types
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRCS = {f: (HERE / f).read_text() for f in ("l3_book.py", "l3_costs.py")}
B, E = "BTCUSDT", "ETHUSDT"
A0, A1 = "2017-09-18", "2018-05-28"


def module(f, src):
    m = types.ModuleType(f[:-3])
    m.__file__ = str(HERE / f)
    exec(compile(src, f, "exec"), m.__dict__)
    return m


_C = {}


def candles(L):
    if not _C:
        _C.update({s: L.LD.load(s, "2017-08", "2018-06") for s in (B, E)})
    return _C


_RAW = {}


def raw(sym):
    """[(end of bar, close)] of bars with trades, from the zip lines."""
    if sym not in _RAW:
        out = []
        for m in ("2018-02", "2018-03"):
            p = Path(os.environ["CRYPTO_DATA"]) / "binance/spot/monthly/klines" / sym / "1m" / f"{sym}-1m-{m}.zip"
            with zipfile.ZipFile(p) as z:
                for r in csv.reader(io.TextIOWrapper(z.open(f"{sym}-1m-{m}.csv"))):
                    if float(r[5]) > 0:
                        out.append((int(r[0]) + 60000, float(r[4])))
        _RAW[sym] = out
    return _RAW[sym]


def last_before(rows, t):
    v = None
    for e, c in rows:
        if e > t:
            break
        v = c
    return v


def t_golden(L, C):
    """Monday 2018-03-26: signal, volatility and size of both coins from raw lines."""
    pos, R = L.positions(candles(L), A0, A1)
    T = int(pd.Timestamp("2018-03-26", tz="UTC").timestamp()) * 1000
    for s in (B, E):
        rows = raw(s)
        p, j = [], -1
        for h in range(-720, 1):
            while j + 1 < len(rows) and rows[j + 1][0] <= T + h * 3600000:
                j += 1
            p.append(rows[j][1])
        vol = math.sqrt(sum(math.log(b / a) ** 2 for a, b in zip(p, p[1:])) * 365 / 30)
        on = last_before(rows, T) > last_before(rows, T - 28 * 86400000)
        r = pos[s].loc["2018-03-26"]
        assert abs(r["vol"] / vol - 1) < 1e-9 and r["on"] == on, (s, r["vol"], vol, r["on"], on)
        assert abs(r["full"] - min(1, 0.2 / vol)) < 1e-9 and r["size"] == (r["full"] if on else 0)


def t_calendar(L, C):
    pos, _ = L.positions(candles(L), A0, A1)
    ix = pos[B].index
    assert len(ix) == 37 and (ix.dayofweek == 0).all() and str(ix[0]) == "2017-09-18 00:00:00+00:00"
    assert (L.FIRST, L.LAST_ENTRY, L.LOOKBACK_D, L.TARGET, L.CAP, L.SHARE) == ("2017-09-18", "2026-10-19", 28, 0.20, 1.0, 0.5)
    assert len(pd.date_range(L.FIRST, L.LAST_ENTRY, freq="W-MON")) == 475


def t_no_lookahead(L, C):
    """Every price after a Monday 00:00 changed at random: that Monday's row and all before must not move."""
    base, _ = L.positions(candles(L), A0, A1)
    rng = np.random.default_rng(1)
    for day in ("2017-12-11", "2018-03-26"):                   # the first is in the weeks of bars that start at :20.8
        T = int(pd.Timestamp(day, tz="UTC").timestamp()) * 1000
        bad = {}
        for s in (B, E):
            k = candles(L)[s]
            late = k["open_ms"] + 60000 > T
            bad[s] = {**k, "close": np.where(late, k["close"] * np.exp(rng.normal(1, 1, len(late))), k["close"])}
        got, _ = L.positions(bad, A0, A1)
        for s in (B, E):
            pd.testing.assert_frame_equal(got[s][:day], base[s][:day])
            assert not got[s].iloc[-8:].equals(base[s].iloc[-8:])


def t_signal_sign(L, C):
    k = candles(L)
    up = {s: {**k[s], "close": np.exp(np.linspace(0, 1, len(k[s]["close"])))} for s in k}
    flat = {s: {**k[s], "close": np.ones(len(k[s]["close"]))} for s in k}
    down = {s: {**k[s], "close": np.exp(-np.linspace(0, 1, len(k[s]["close"])))} for s in k}
    p = L.positions(up, A0, A1)[0]
    assert all(p[s]["on"].all() and (p[s]["size"] == 1).all() for s in p)                # calm rise: capped at 100%
    assert all(not L.positions(x, A0, A1)[0][s]["on"].any() for x in (flat, down) for s in p)


def t_stale(L, C):
    k = candles(L)
    T = int(pd.Timestamp("2018-03-13 06:00", tz="UTC").timestamp()) * 1000
    m = (k[B]["open_ms"] < T) | (k[B]["open_ms"] > T + 4 * 86400000)
    try:
        L.positions({B: {x: v[m] for x, v in k[B].items()}, E: k[E]}, A0, A1)
    except L.InputDefect as e:
        assert "fresh price" in str(e), str(e)
    else:
        raise AssertionError("accepted a volatility window with 4 days missing")
    T = int(pd.Timestamp("2018-03-11 22:00", tz="UTC").timestamp()) * 1000
    m = (k[B]["open_ms"] < T) | (k[B]["open_ms"] > T + 8 * 3600000)
    try:
        L.positions({B: {x: v[m] for x, v in k[B].items()}, E: k[E]}, A0, A1)
    except L.InputDefect as e:
        assert "without a usable price" in str(e), str(e)
        return
    raise AssertionError("accepted a Monday inside an outage")


def _hand(L):
    ix = pd.date_range("2020-01-06", periods=4, freq="W-MON", tz="UTC")
    mk = lambda on, full: pd.DataFrame({"on": on, "vol": 0.5, "full": full, "size": np.where(on, full, 0.0)}, index=ix)
    pos = {B: mk([True, True, False, True], [.4, .2, .2, .4]), E: mk([False, True, True, False], [.2, .2, .4, .4])}
    g = np.sqrt(0.36 / (365 * 24))                            # hourly size for 60% volatility
    r = np.tile(g, (4, 720))
    return pos, {B: r, E: r * np.where(np.arange(720) % 4 == 0, -1, 1)}      # correlation 0.5


def t_summary_hand(L, C):
    s = L.summary(*_hand(L), 30.0, 35.0)
    # weights (BTC .2 .1 0 .2, ETH 0 .1 .2 0): traded .2 + .2 + .2 + .4 + .2 = 1.2 over 28 days
    y = 28 / 365
    assert abs(s["L3"]["traded_per_year"] - 1.2 / y) < 2e-3 and abs(s["L3"]["average_invested"] - 0.2) < 1e-9
    assert abs(s["L3"]["cost_live_pct_year"] - 1.2 / y * .30) < 2e-3 and abs(s["L3"]["cost_stress_pct_year"] - 1.2 / y * .35) < 2e-3
    v = [.36 * (a * a + b * b + a * b) for a, b in ((.2, 0), (.1, .1), (0, .2), (.2, 0))]
    assert abs(s["L3"]["expected_vol"] - math.sqrt(sum(v) / 4)) < 1e-4 and s["correlation"] == 0.5
    ra, rb = .5 / .6, .3 / .6
    assert abs(s["coins"][B]["room_factor"] - ra) < 1e-4 and abs(s["coins"][E]["room_factor"] - rb) < 1e-4
    assert abs(s["always_long_same_room"]["average_invested"] - 0.2) < 1e-9
    w = [(.2, 0), (.1, .1), (0, .2), (.2, 0)]
    f = [(.2 * ra, .1 * rb), (.1 * ra, .1 * rb), (.1 * ra, .2 * rb), (.2 * ra, .2 * rb)]
    d = [(a - c, b - e) for (a, b), (c, e) in zip(w, f)]
    assert abs(s["timing_difference_vol"] - math.sqrt(sum(.36 * (a * a + b * b + a * b) for a, b in d) / 4)) < 1e-4
    assert s["coins"][B]["switches"] == 3 and s["coins"][E]["switches"] == 2


def t_power_hand(L, C):
    p = L.power(0.10, 4.0, (0.0, 0.98))
    assert abs(p["standard_error_pct"] - 5) < 1e-9 and abs(p["half_width_pct"] - 9.8) < 1e-3
    assert p["table"][0]["propose"] == p["table"][0]["stop"] == 0.025 and abs(p["table"][1]["propose"] - 0.5) < 1e-3


def t_half_spread_hand(L, C):
    s = 10 ** 9
    a = lambda *x: np.array(x, float)
    # 1 bp for 30 s, 3 bp for 90 s; two quotes in one instant: the first stands for no time
    hs, sec = C.half_spread(np.array([0, 30 * s, 30 * s]), a(9999, 5000, 9997), a(10001, 15000, 10003))
    assert abs(hs - 2.5) < 1e-9 and sec == 120
    hs, sec = C.half_spread(np.array([0, 60 * s]), a(9999, 10003), a(10001, 9997))                      # crossed: not counted
    assert abs(hs - 1) < 1e-9 and sec == 60
    assert C.half_spread(np.array([], dtype="int64"), a(), a())[1] == 0
    try:
        C.half_spread(np.array([5, 1]), a(1, 1), a(2, 2))
    except ValueError:
        return
    raise AssertionError("accepted quotes out of order")


def t_window_prior(L, C):
    """A quiet ETH Monday: the quote standing at midnight is the raw prior quote, and covers the start."""
    import datetime as dt
    d = dt.date(2026, 2, 23)
    q = C.window(E, d)
    p = json.load(open(C.RAW / f"{E}_{d}_prior.json"))[0]
    assert q["t_ns"][0] == 0 and q["bid"][0] == p["bp"] and q["ask"][0] == p["ap"] and p["t"] < "2026-02-23"
    hs, sec = C.half_spread(q["t_ns"], q["bid"], q["ask"])
    first = (p["ap"] - p["bp"]) / (p["ap"] + p["bp"]) * 1e4
    assert sec == 120 and abs(hs - first) < 3


def t_upper_walk_hand(L, C):
    assert abs(C.upper([1, 2, 3, 4]) - (2.5 + 2.353363 * 1.290994 / 2)) < 1e-5
    book = [{"p": 100.0, "s": 5}, {"p": 101.0, "s": 5}]
    assert C.walk(book, 400) == 100 and C.walk(book, 5000) is None
    assert abs(C.walk(book, 1005) - 1005 / 10) < 1e-9


def t_recorded(L, C):
    """The recorded costs come from this code and the frozen quotes."""
    r = json.load(open(C.OUT))
    x = [C.half_spread(*[C.window(B, d)[k] for k in ("t_ns", "bid", "ask")])[0] for d in C.MONDAYS]
    assert len(x) == 52 and abs(C.upper(x) - r["coins"][B]["upper95_bp"]) < 2e-3
    assert abs(r["h_L_round_trip_bp"] - 2 * (25 + r["coins"][B]["upper95_bp"])) < 0.011 and r["h_R_round_trip_bp"] == 70


TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
K, Q = "l3_book.py", "l3_costs.py"
MUTATIONS = [
    (K, "volatility uses an open bar", 'end, c = k["open_ms"][tr] + LD.MIN', 'end, c = k["open_ms"][tr]'),
    (K, "volatility window an hour late", "np.arange(-VOL_H, 1)", "np.arange(-VOL_H + 1, 2)"),
    (K, "volatility uses quiet bars", 'tr = k["volume"] > 0', 'tr = k["volume"] < 0'),
    (K, "20-day window", "VOL_H, TARGET, CAP, SHARE = 28, 720", "VOL_H, TARGET, CAP, SHARE = 28, 480"),
    (K, "27-day signal", "SHARE = 28,", "SHARE = 27,"),
    (K, "signal reversed", "to_numpy() - 1 > 0", "to_numpy() - 1 < 0"),
    (K, "flat counts as on", "to_numpy() - 1 > 0", "to_numpy() - 1 >= 0"),
    (K, "signal from the fill price", 'on = now["decision"]', 'on = now["fill"]'),
    (K, "252-day year", "365 * 24 / VOL_H)\n        on", "252 * 24 / VOL_H)\n        on"),
    (K, "no cap", "np.minimum(CAP, TARGET / vol)", "TARGET / vol"),
    (K, "size ignores the signal", "np.where(on, full, 0.0)", "full"),
    (K, "Tuesdays", "freq=\"W-MON\"", "freq=\"W-TUE\""),
    (K, "no usable-price test", 'if not (now["tradable"].all() and then["tradable"].all())', "if False"),
    (K, "no freshness test", "if fresh.min() < 0.9", "if False"),
    (K, "whole capital per coin", 'pos[s]["size"].to_numpy() * SHARE', 'pos[s]["size"].to_numpy()'),
    (K, "covariance dropped", "+ 2 * x[:, 0] * x[:, 1] * cov[:, 2]", ""),
    (K, "last sale not counted", "x, np.zeros((1, 2))]", "x]"),
    (K, "first purchase not counted", "np.r_[np.zeros((1, 2)), x", "np.r_[x[:1], x"),
    (K, "one room factor for both", "w.sum(0) / f.sum(0)", "np.full(2, w.sum() / f.sum())"),
    (K, "half the cost", "t * one_way_bp / 100", "t * one_way_bp / 200"),
    (K, "stress cost at live", "t * stress_bp / 100", "t * one_way_bp / 100"),
    (K, "error by years, not root", "vol / np.sqrt(years)", "vol / years"),
    (K, "one-sided interval", "norm.ppf(0.975)", "norm.ppf(0.95)"),
    (Q, "full spread", "(ask[ok] + bid[ok]) * 1e4", "(ask[ok] + bid[ok]) * 2e4"),
    (Q, "not weighted by time", "(hs * d[ok]).sum() / d[ok].sum()", "hs.mean()"),
    (Q, "crossed quotes counted", "(ask >= bid) & ", ""),
    (Q, "order not checked", "if (np.diff(t_ns) < 0).any()", "if False"),
    (Q, "no standing quote", "    if prior:", "    if False:"),
    (Q, "two-sided bound", "ppf(0.95", "ppf(0.975"),
    (Q, "no standard error", "/ np.sqrt(len(x))", ""),
    (Q, "book depth ignored", 'take = min(left, lv["p"] * lv["s"])', "take = left"),
]


def run(srcs, first_only=False):
    L, C, bad = module(K, srcs[K]), module(Q, srcs[Q]), []
    for t in TESTS:
        try:
            t(L, C)
        except Exception as e:  # noqa: BLE001  any failure counts, and is named
            bad.append(f"{t.__name__}: {type(e).__name__}: {str(e)[:110]}".replace("\n", " "))
            if first_only:
                break
    return bad


def mutant(m):
    f, name, old, new = m
    if SRCS[f].count(old) != 1:
        return name, None
    return name, run({**SRCS, f: SRCS[f].replace(old, new)}, first_only=True)


if __name__ == "__main__":
    t0 = time.time()
    bad = run(SRCS)
    for b in bad:
        print("FAIL", b)
    print(f"{len(TESTS) - len(bad)} of {len(TESTS)} tests pass ({time.time() - t0:.0f} s)", flush=True)
    if bad:
        sys.exit(1)
    missed = 0
    with ProcessPoolExecutor(4) as pool:
        for name, r in pool.map(mutant, MUTATIONS):
            if not r:
                missed += 1
                print("MISSED" if r == [] else "NOT APPLIED", name)
            else:
                print(f"caught  {name:32s} {r[0][:90]}")
    print(f"{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught ({time.time() - t0:.0f} s)")
    sys.exit(1 if missed else 0)
