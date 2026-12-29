"""Contract tests for lab_forecasts.py on the real saved file, with planted faults and code mutations (rule 12).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/test_lab_forecasts.py

Golden volatilities are summed here bar by bar from the raw zip lines, not with the module's code.
"""
import csv
import hashlib
import io
import math
import os
import sys
import tempfile
import time
import types
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = (HERE / "lab_forecasts.py").read_text()
B, E = "BTCUSDT", "ETHUSDT"


def module(src):
    m = types.ModuleType("fc_under_test")
    m.__file__ = str(HERE / "lab_forecasts.py")
    exec(compile(src, "<lab_forecasts>", "exec"), m.__dict__)
    return m


_C = {}


def candles(L):
    if not _C:
        _C.update({s: L.LD.load(s, "2021-11", "2022-06") for s in L.LD.SYMS})
    return _C


def arrays(L):
    z = np.load(L.FILE)
    return {k: z[k].copy() for k in z.files}


def planted(L, edit):
    a = arrays(L)
    a = edit(a) or a
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        p = Path(tmp) / "f.npz"
        np.savez(p, **a)
        return L.read(p, hashlib.sha256(p.read_bytes()).hexdigest())


def refused(L, want, f):
    try:
        f()
    except L.InputDefect as e:
        assert want in str(e), f"refused for another reason: {e}"
        return
    raise AssertionError(f"accepted input that should fail with '{want}'")


def put(k, i, v):
    def f(a):
        a[k][i] = v(a[k][i]) if callable(v) else v
    return f


def t_clean(L):
    fc, a = planted(L, lambda a: None), arrays(L)
    assert list(fc) == [B, E] and all(len(d) == 26303 for d in fc.values())
    i = int(np.flatnonzero((a["symbol"] == E) & (a["decision_utc_s"] == 1704067200))[0])     # 2024-01-01 00:00
    for k in L.FC:
        assert fc[E].loc["2024-01-01 00:00+00:00", k] == a[k][i]


def t_hash(L):
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        p = Path(tmp) / "f.npz"
        np.savez(p, **arrays(L))
        refused(L, "sha256 differs", lambda: L.read(p))


def t_arrays(L):
    refused(L, "arrays", lambda: planted(L, lambda a: {**a, "realised": a["D_vol1"]}))
    refused(L, "arrays", lambda: planted(L, lambda a: {k: v for k, v in a.items() if k != "V0_F1"}))


def t_types(L):
    refused(L, "number types", lambda: planted(L, lambda a: {**a, "D_vol24": a["D_vol24"].astype("float32")}))


def t_lengths(L):
    refused(L, "different length", lambda: planted(L, lambda a: {**a, "V0_F24": a["V0_F24"][:-1]}))


def t_coins(L):
    refused(L, "coins", lambda: planted(L, lambda a: {**a, "symbol": np.where(a["symbol"] == E, "SOLUSDT", B)}))


def t_order(L):
    def f(a):
        a["decision_utc_s"][[100, 102]] = a["decision_utc_s"][[102, 100]]
    refused(L, "out of order", lambda: planted(L, f))


def t_lost_hour(L):
    refused(L, "differ from the expected", lambda: planted(L, lambda a: {k: np.delete(v, 500) for k, v in a.items()}))


def t_moved_hours(L):
    refused(L, "differ from the expected",
            lambda: planted(L, lambda a: {**a, "decision_utc_s": a["decision_utc_s"] + 3600}))


def t_values(L):
    for v in (np.nan, 0.0, -1e-4, np.inf):
        refused(L, "missing, zero or negative", lambda: planted(L, put("D_vol24", 700, v)))


def t_units(L):
    refused(L, "implied volatility", lambda: planted(L, lambda a: {**a, "D_vol24": a["D_vol24"] * 365}))
    refused(L, "implied volatility", lambda: planted(L, lambda a: {**a, "V0_F24": np.sqrt(a["V0_F24"]) * 40}))
    refused(L, "implied volatility", lambda: planted(L, lambda a: {**a, "V0_F1": a["V0_F1"] / 24}))


def t_horizons_swapped(L):
    refused(L, "times 24 x", lambda: planted(L, lambda a: {**a, "V0_F24": np.clip(a["V0_F24"] * 2, 0, .05)}))
    refused(L, "times 24 x", lambda: planted(L, lambda a: {**a, "D_vol24": np.clip(a["D_vol24"] / 2, 2e-5, 1)}))


def raw(sym, month):
    p = Path(os.environ["CRYPTO_DATA"]) / "binance" / "spot" / "monthly" / "klines" / sym / "1m" / f"{sym}-1m-{month}.zip"
    with zipfile.ZipFile(p) as z:
        return [(int(r[0]), float(r[4])) for r in csv.reader(io.TextIOWrapper(z.open(f"{sym}-1m-{month}.csv")))]


def t_trailing_golden(L):
    """30 days to 2022-03-31 00:00 and one hour to 2022-03-15 07:00, summed line by line."""
    rows = raw(B, "2022-02") + raw(B, "2022-03")
    k = candles(L)[B]
    for end, mins in (("2022-03-31 00:00", 30 * 1440), ("2022-03-15 07:00", 60)):
        T = int(pd.Timestamp(end, tz="UTC").timestamp()) * 1000
        tot = n = 0
        for (t0, c0), (t1, c1) in zip(rows, rows[1:]):
            if T - mins * 60000 < t1 + 60000 <= T and t1 - t0 == 60000:
                tot, n = tot + math.log(c1 / c0) ** 2, n + 1
        v, m = L.trailing(k, np.array([T]), mins)
        assert m[0] == n == mins and abs(v[0] / tot - 1) < 1e-9, (v[0], tot)


def t_trailing_gap(L):
    """A return across a gap is not a 1-minute return; missing minutes are scaled for; too many are refused."""
    t = 60000 * np.arange(4000)
    c = np.exp(np.where(np.arange(4000) % 2, 0.001, 0.0))
    keep = np.ones(4000, bool)
    keep[3000:3101] = False                              # 101 bars out: 102 returns lost
    c[3101:] *= 2.0                                      # a jump during the gap
    k = {"open_ms": t[keep], "close": c[keep]}
    v, n = L.trailing(k, np.array([60000 * 4000]), 2000)
    assert n[0] == 1898 and abs(v[0] / (2000 * 1e-6) - 1) < 1e-9, (v[0], n[0])
    keep[2900:3110] = False
    refused(L, "less than 90%", lambda: L.trailing({"open_ms": t[keep], "close": c[keep]}, np.array([60000 * 4000]), 2000))


def t_l1_daily(L):
    fc, C = L.read(), dict(candles(L))
    big = {s: {**C[s], "open_ms": C[s]["open_ms"]} for s in C}
    # the scratch candles end in 2022-06, so test the join on a shortened calendar
    src = SRC_RUN[0].replace('days = pd.date_range("2022-01-01", "2024-12-31"', 'days = pd.date_range("2022-01-01", "2022-06-30"')
    S = module(src)
    d = S.l1_daily(fc, big)
    assert len(d[B]) == 181 and list(d[B].columns) == ["D_vol24", "V0_F24", "trail30"]
    T = pd.Timestamp("2022-03-31", tz="UTC")
    assert d[E].loc[T, "D_vol24"] == fc[E].loc[T, "D_vol24"] and d[E].loc[T, "V0_F24"] == fc[E].loc[T, "V0_F24"]
    want = L.trailing(C[E], L.to_ms([T]), 43200)[0][0] / 30
    assert abs(d[E].loc[T, "trail30"] / want - 1) < 1e-12 and 0.2 < math.sqrt(365 * want) < 1.5
    bad = {s: fc[s].copy() for s in fc}
    bad[B].loc[T, "D_vol24"] *= 60
    refused(S, "times the trailing", lambda: S.l1_daily(bad, big))
    refused(S, "midnight forecast is missing", lambda: S.l1_daily({**fc, B: fc[B].drop(T)}, big))


def t_timing(L):
    fc = {s: d[:"2022-06-30 20:00"] for s, d in L.read().items()}
    C = candles(L)
    r = L.timing(fc, C)
    assert r[B]["V0_F24"][0] > 0.999 and r[E]["V0_F24"][0] > 0.999
    for h in (-1, 1):
        for k in ("D_vol24", "V0_F24"):
            bad = {s: d.copy() for s, d in fc.items()}
            bad[E][k] = bad[E][k].shift(h)
            bad[E] = bad[E].dropna()
            refused(L, f"{E} {k}: matches the candles best at {-h:+d} h", lambda: L.timing(bad, C))
    for k in ("D_vol24", "V0_F24"):
        bad = {s: d.copy() for s, d in fc.items()}
        bad[B][k], bad[E][k] = fc[E][k], fc[B][k]
        refused(L, "better than its own candles", lambda: L.timing(bad, C))


TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
SRC_RUN = [SRC]

MUTATIONS = [
    ("skip the hash", "== (SHA256 if sha is None else sha)", "!= ''"),
    ("skip the array names", 'need(sorted(z.files) == sorted(FC + ("decision_utc_s", "symbol"))', "need(True"),
    ("skip the types", "need(t.dtype == np.int64 and all(z[k].dtype == np.float64 for k in FC)", "need(True"),
    ("skip the lengths", "need(all(z[k].shape == t.shape for k in FC) and s.shape == t.shape", "need(True"),
    ("skip the coins", "need(set(np.unique(s)) == set(LD.SYMS)", "need(True"),
    ("skip the order", "need(d.index.is_monotonic_increasing and d.index.is_unique", "need(True"),
    ("skip coverage", "need(len(d) == len(want) and (d.index == want).all()", "need(True"),
    ("coverage by count only", "len(d) == len(want) and (d.index == want).all()", "len(d) == len(want)"),
    ("allow blanks", "np.isfinite(v).all() and ", ""),
    ("allow zero", "(v > 0).all()", "(v >= 0).all()"),
    ("skip the volatility range", "need(a.between(*VOL_RANGE[h]).all()", "need(True"),
    ("skip the horizon ratio", "need(RATIO_24_1[0] <= r <= RATIO_24_1[1]", "need(True"),
    ("horizon ratio, top only", "need(RATIO_24_1[0] <= r <=", "need(r <="),
    ("horizon ratio, bottom only", "need(RATIO_24_1[0] <= r <= RATIO_24_1[1]", "need(RATIO_24_1[0] <= r"),
    ("returns across gaps", "ok = np.diff(k[\"open_ms\"]) == LD.MIN", "ok = np.diff(k[\"open_ms\"]) >= LD.MIN"),
    ("simple differences", 'np.diff(np.log(k["close"]))', 'np.diff(k["close"])'),
    ("absolute returns", "r[ok] ** 2", "np.abs(r[ok])"),
    ("bars dated at their open", '[1:][ok] + LD.MIN', '[1:][ok]'),
    ("window excludes the last bar", 'np.searchsorted(end, T, side="right")', 'np.searchsorted(end, T, side="left")'),
    ("window one bar long", 'T - minutes * LD.MIN, side="right"', 'T - minutes * LD.MIN, side="left"'),
    ("no scaling for gaps", "* minutes / np.maximum(n, 1)", ""),
    ("no 90% rule", "if (n < 0.9 * minutes).any() and minutes > 1440", "if False"),
    ("30-day sum, not a day's mean", "30 * 1440)[0] / 30", "30 * 1440)[0]"),
    ("V0 from the 1 h column", '[["D_vol24", "V0_F24"]]', '[["D_vol24", "V0_F1"]].set_axis(["D_vol24", "V0_F24"], axis=1)'),
    ("D from V0", '[["D_vol24", "V0_F24"]]', '[["V0_F24", "V0_F24"]].set_axis(["D_vol24", "V0_F24"], axis=1)'),
    ("skip the midnight blank test", "need(not d.isna().any().any()", "need(True"),
    ("skip the trailing ratio", "need(r.between(*RATIO_30D).all()", "need(True"),
    ("skip the shift test", "need(best == 0", "need(True"),
    ("shift test within an hour", "need(best == 0", "need(abs(best) <= 1"),
    ("shift the wrong way", "h) * 60 * LD.MIN", "-h) * 60 * LD.MIN"),
    ("skip the own-coin test", 'need(r[0] > r["other coin"]', "need(True"),
]


def run(src, first_only=False):
    SRC_RUN[0] = src
    L, bad = module(src), []
    for t in TESTS:
        try:
            t(L)
        except Exception as e:  # noqa: BLE001  any failure counts, and is named
            bad.append(f"{t.__name__}: {type(e).__name__}: {str(e)[:110]}")
            if first_only:
                break
    return bad


def mutant(m):
    name, old, new = m
    if SRC.count(old) != 1:
        return name, None
    return name, run(SRC.replace(old, new), first_only=True)


if __name__ == "__main__":
    t0 = time.time()
    bad = run(SRC)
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
                print(f"caught  {name:32s} {r[0][:100]}")
    print(f"{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught ({time.time() - t0:.0f} s)")
    sys.exit(1 if missed else 0)
