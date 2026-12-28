"""Contract tests for lab_data.py on real Binance files, with planted faults and code mutations (CLAUDE.md rule 12).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/test_lab_data.py

Each fault rewrites one real monthly file in a scratch folder (with a matching sha256, except where the hash is the
test) and must be refused with its own message. Golden prices are read here from the raw lines, not with lab_data's
code. Then each mutation of lab_data.py must make at least one test fail.
"""
import csv
import hashlib
import io
import os
import sys
import tempfile
import time
import types
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "lab_data.py").read_text()


def module(src):
    m = types.ModuleType("lab_under_test")
    m.__file__ = str(HERE / "lab_data.py")
    exec(compile(src, "<lab_data>", "exec"), m.__dict__)
    return m


def ms(s):
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp() * 1000)


_ROWS = {}


def raw(sym, month):
    if (sym, month) not in _ROWS:
        base = Path(os.environ["CRYPTO_DATA"]) / "binance" / "spot" / "monthly" / "klines" / sym / "1m"
        with zipfile.ZipFile(base / f"{sym}-1m-{month}.zip") as z:
            _ROWS[sym, month] = list(csv.reader(io.TextIOWrapper(z.open(f"{sym}-1m-{month}.csv"))))
    return [list(r) for r in _ROWS[sym, month]]


def planted(L, sym, month, edit, member=None, keep_hash=False, write=True):
    """Write the edited month to a scratch folder and read it with the module under test."""
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        p = Path(tmp) / L.rel(sym, month)
        p.parent.mkdir(parents=True)
        rows = raw(sym, month)
        rows = edit(rows) or rows
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rows)
        if write:
            with zipfile.ZipFile(p, "w", zipfile.ZIP_STORED) as z:
                z.writestr(member or f"{sym}-1m-{month}.csv", buf.getvalue())
        h = L.load_hashes()
        if write and not keep_hash:
            h[L.rel(sym, month)] = hashlib.sha256(p.read_bytes()).hexdigest()
        return L.read_month(sym, month, tmp, h)


def refused(L, want, *a, **k):
    try:
        planted(L, *a, **k)
    except L.InputDefect as e:
        assert want in str(e), f"refused for another reason: {e}"
        return
    raise AssertionError(f"accepted a file that should fail with '{want}'")


B, E, M = "BTCUSDT", "ETHUSDT", "2022-03"


def cell(i, j, val):
    def f(rows):
        rows[i][j] = val(rows[i]) if callable(val) else val
    return f


def drop(i):
    def f(rows):
        del rows[i]
    return f


def quiet(n, bad=False):
    """n bars in a row without a trade, each repeating the price before (as Binance writes them)."""
    def f(rows):
        c = rows[999][4]
        for r in rows[1000:1000 + n]:
            r[1:6] = [c, c, c, c, "0"]
            r[7:11] = ["0", "0", "0", "0"]
        if bad:
            rows[1000][2] = str(float(c) * 1.001)
    return f


def shift_all(d):
    def f(rows):
        for r in rows:
            r[0], r[6] = str(int(r[0]) + d), str(int(r[6]) + d)
    return f


# ---------------------------------------------------------------------------------------------------------- tests
def t_clean_roundtrip(L):
    for sym, month in ((B, M), (E, "2017-12"), (B, "2018-02"), (B, "2025-02")):
        k, rows = planted(L, sym, month, lambda r: None), raw(sym, month)
        div = 1000 if month >= "2025-01" else 1
        assert list(k["open_ms"]) == [int(r[0]) // div for r in rows]
        assert list(k["close"]) == [float(r[4]) for r in rows]
        assert list(k["volume"]) == [float(r[5]) for r in rows]


def t_hash(L):
    refused(L, "sha256 differs", B, M, cell(5, 4, lambda r: r[1]), keep_hash=True)


def t_missing_file(L):
    refused(L, "file missing", B, M, lambda r: None, write=False)


def t_not_in_manifest(L):
    try:
        L.read_month(B, "2026-11", L.BASE, L.load_hashes())
    except L.InputDefect as e:
        assert "not in the manifest" in str(e)
        return
    raise AssertionError("read a month outside the manifest")


def t_member(L):
    refused(L, "zip members", B, M, lambda r: None, member=f"ETHUSDT-1m-{M}.csv")


def t_columns(L):
    refused(L, "columns", B, M, lambda rows: [r[:11] for r in rows])


def t_header_row(L):
    refused(L, "non-numeric", B, M, lambda rows: [["open_time"] + ["x"] * 11] + rows)


def t_blank(L):
    refused(L, "blank cells", B, M, cell(77, 4, ""))


def t_other_month(L):
    refused(L, "outside the month", B, M, lambda rows: raw(B, "2022-05"))


def t_wrong_unit(L):
    refused(L, "outside the month", B, "2025-02",
            lambda rows: [[r[0][:-3]] + r[1:6] + [r[6][:-3]] + r[7:] for r in rows])


def t_duplicate(L):
    def f(rows):
        rows[500] = list(rows[499])
    refused(L, "repeated or out of order", B, M, f)


def t_swapped(L):
    def f(rows):
        rows[500], rows[501] = rows[501], rows[500]
    refused(L, "repeated or out of order", B, M, f)


def t_off_minute(L):
    def f(rows):
        rows[500][0], rows[500][6] = str(int(rows[500][0]) + 5000), str(int(rows[500][6]) + 5000)
    refused(L, "off the minute", B, M, f)


def t_offgrid_month_repaired(L):
    # the known odd month arriving with a different number of odd bars is also a change
    def f(rows):
        r = next(r for r in rows if int(r[0]) % 60000)
        r[0] = str(int(r[0]) // 60000 * 60000 + 60000)
    refused(L, "off the minute", B, "2018-02", f)


def t_cut_bar(L):
    refused(L, "without a full minute", B, M, cell(500, 6, lambda r: str(int(r[6]) - 9000)))


def t_long_bar(L):
    # the month's one known cut bar replaced by one that runs into the next minute
    def f(rows):
        i = next(i for i, r in enumerate(rows) if int(r[6]) != int(r[0]) + 59999)
        rows[i][6] = str(int(rows[i][0]) + 59999)
        rows[100][6] = str(int(rows[100][0]) + 90000)
    refused(L, "bars overlap", B, "2021-04", f)


def t_lost_minute(L):
    refused(L, "1 minutes missing, known 0", B, M, drop(20000))


def t_lost_minute_in_known_month(L):
    refused(L, "81 minutes missing, known 80", B, "2023-03", drop(100))


def t_zero_price(L):
    refused(L, "zero or negative", B, M, cell(9, 3, "0"))


def t_close_above_high(L):
    refused(L, "open or close outside", B, M, cell(9, 4, lambda r: str(float(r[2]) * 1.0001)))


def t_open_below_low(L):
    refused(L, "open or close outside", B, M, cell(9, 1, lambda r: str(float(r[3]) * 0.9999)))


def t_negative_volume(L):
    refused(L, "negative volume", B, M, cell(9, 5, "-1"))


def t_trades_without_volume(L):
    refused(L, "volume and trade count", B, M, cell(9, 8, "0"))


def t_quiet_bar_moves(L):
    refused(L, "price moved in a bar without trades", B, M, quiet(3, bad=True))


def t_quote_volume_scale(L):
    refused(L, "average price outside", B, M, cell(9, 7, lambda r: str(float(r[7]) * 1.05)))


def t_quote_volume_low(L):
    refused(L, "average price outside", B, M, cell(9, 7, lambda r: str(float(r[7]) * 0.95)))


def t_quiet_run(L):
    planted(L, B, M, quiet(120))
    refused(L, "121 minutes in a row", B, M, quiet(121))


def t_wrong_coin(L):
    try:
        L.load("SOLUSDT", "2022-03", "2022-03")
    except L.InputDefect as e:
        assert "not one of the lab's coins" in str(e)
        return
    raise AssertionError("loaded a coin outside the lab")


def t_eth_known_month(L):
    k = L.load(E, "2020-12", "2020-12")
    assert len(k["close"]) == 31 * 1440 - 291


def t_daily_golden(L):
    """Prices at midnight against raw lines: the 23:59 bar's close, then the 00:00 bar's close."""
    k = L.load(B, "2022-02", "2022-03")
    d = L.daily(k, "2022-02-02", "2022-03-31")
    by = {int(r[0]): r for m in ("2022-02", "2022-03") for r in raw(B, m)}
    assert len(d) == 58 and d["tradable"].all()
    for day in ("2022-02-02", "2022-03-01", "2022-03-31"):
        T, r = ms(day), d.loc[day]
        assert r["decision"] == float(by[T - 60000][4]) and r["fill"] == float(by[T][4])
        assert r["age_min"] == 0 and r["wait_min"] == 0
    assert (d["decision"] != d["fill"]).sum() > 50


def t_daily_outage(L):
    """2018-02-09 00:00 fell inside a 33-hour outage: old decision price, late fill, not tradable."""
    d = L.daily(L.load(B, "2018-02", "2018-02"), "2018-02-02", "2018-02-28")
    r = d.loc["2018-02-09"]
    assert list(d.index[~d["tradable"]].strftime("%Y-%m-%d")) == ["2018-02-09"]
    rows = {int(x[0]): x for x in raw(B, "2018-02")}
    assert r["decision"] == float(rows[ms("2018-02-08T00:28:00")][4])
    assert r["age_min"] > 1400 and r["wait_min"] > 590


def t_daily_offgrid(L):
    """December 2017 bars start at :20.8, so the 23:59:20.8 bar is still open at midnight and must not be used."""
    d = L.daily(L.load(B, "2017-12", "2017-12"), "2017-12-02", "2017-12-31")
    rows = {int(x[0]): x for x in raw(B, "2017-12")}
    T = ms("2017-12-10")
    assert d.loc["2017-12-10", "decision"] == float(rows[T - 120000 + 20799][4])
    assert d.loc["2017-12-10", "fill"] == float(rows[T + 20799][4])


def _toy(L, vol):
    import numpy as np
    n = 2 * 1440
    t0 = ms("2022-03-01")
    v = np.ones(n)
    v[vol] = 0
    return {"open_ms": t0 + 60000 * np.arange(n), "close": np.arange(n, dtype=float) + 1, "volume": v}


def t_daily_skips_quiet_bars(L):
    d = L.daily(_toy(L, [1438, 1439, 1440]), "2022-03-02", "2022-03-02").iloc[0]
    assert (d["decision"], d["fill"], d["age_min"], d["wait_min"]) == (1438.0, 1442.0, 2.0, 1.0)


def t_daily_lag_limits(L):
    f = lambda q: bool(L.daily(_toy(L, q), "2022-03-02", "2022-03-02")["tradable"].iloc[0])
    assert f(range(1380, 1440)) and not f(range(1379, 1440))
    assert f(range(1440, 1500)) and not f(range(1440, 1501))


def t_daily_outside(L):
    k = _toy(L, [])
    for a in ("2022-03-01", "2022-03-03"):
        try:
            L.daily(k, a, a)
        except L.InputDefect:
            continue
        raise AssertionError(f"gave a price for {a}, outside the candles")


def t_cross_check(L):
    d, y = L.daily(L.load(B, "2022-01", "2022-06"), "2022-01-02", "2022-06-30"), L.yahoo(B)
    assert L.cross_check(B, d, y).median() < 0.002
    for bad, want in ((y.shift(1, freq="D"), "disagree"), (y * 1.01, "disagree"), (L.yahoo(E), "disagree"),
                      (y.where(y.index.day % 20 != 3, y * 1.2), "disagree"), (y[y.index.day > 5], "covers only")):
        try:
            L.cross_check(B, d, bad)
        except L.InputDefect as e:
            assert want in str(e), str(e)
            continue
        raise AssertionError(f"cross-check passed a wrong series ({want})")


TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]

# (name, old text, new text): every one must be caught
MUTATIONS = [
    ("skip the hash", "== hashes[rel(sym, month)], \"sha", "!= '', \"sha"),
    ("skip the member name", 'need(z.namelist() == [f"{sym}-1m-{month}.csv"]', "need(True"),
    ("skip the column count", "need(d.shape[1] == 12", "need(True"),
    ("skip blanks", "need(not d.isna().any().any()", "need(True"),
    ("skip the month test", "need(((t >= lo) & (t < hi)).all()", "need(True"),
    ("allow repeats", "np.diff(t) > 0", "np.diff(t) >= 0"),
    ("skip the off-minute count", "need(off == KNOWN_OFFGRID.get(month, 0)", "need(True"),
    ("off-minute as a ceiling", "need(off == KNOWN_OFFGRID", "need(off <= KNOWN_OFFGRID"),
    ("skip the cut-bar count", "need(cut == KNOWN_CUT.get(month, 0)", "need(True"),
    ("skip the overlap test", "need((end <= t + m).all() and (end[:-1] < t[1:]).all()", "need(True"),
    ("skip coverage", "need(lost == known", "need(True"),
    ("coverage against 99%", "need(lost == known", "need(lost <= 0.01 * len(t) + known"),
    ("skip positive prices", "need((lw > 0).all()", "need(True"),
    ("no upper range test", "& (h >= np.maximum(o, c))", ""),
    ("no lower range test", "((lw <= np.minimum(o, c)) & ", "("),
    ("skip negative volume", "need(((v >= 0) & (q >= 0)).all()", "need(True"),
    ("skip trade count", "need(((v == 0) == (n == 0)).all()", "need(True"),
    ("skip quiet-bar moves", "need((h[v == 0] == lw[v == 0]).all()", "need(True"),
    ("no lower average test", "(vwap >= lw[tr] * (1 - 1e-4)) & ", ""),
    ("no upper average test", " & (vwap <= h[tr] * (1 + 1e-4))", ""),
    ("longer quiet run", "MAX_ZERO_RUN = 120", "MAX_ZERO_RUN = 121"),
    ("shorter quiet run", "MAX_ZERO_RUN = 120", "MAX_ZERO_RUN = 119"),
    ("open price for close", '"close": c, "volume": v}', '"close": o, "volume": v}'),
    ("quote volume for volume", '"close": c, "volume": v}', '"close": c, "volume": q}'),
    ("wrong unit change", 'US_FROM = "2025-01"', 'US_FROM = "2025-03"'),
    ("times left in microseconds", "t // unit", "t"),
    ("ETH uses BTC's gap", 'if sym == "ETHUSDT" and', "if False and"),
    ("any coin", "if sym not in SYMS", "if False"),
    ("use quiet bars", 'tr = k["volume"] > 0', 'tr = k["volume"] >= 0'),
    ("decision uses an open bar", "np.searchsorted(t + MIN, T,", "np.searchsorted(t, T,"),
    ("decision one bar late", 'side="right") - 1', 'side="right")'),
    ("decision excludes the last bar", 'T, side="right") - 1', 'T, side="left") - 1'),
    ("fill one bar late", 't, T, side="left")', 't, T, side="right")'),
    ("fill at the decision bar", '"fill": c[j]', '"fill": c[i]'),
    ("no age limit", "(age <= MAX_LAG_MIN) & ", ""),
    ("no wait limit", " & (wait <= MAX_LAG_MIN)", ""),
    ("longer lag", "MAX_LAG_MIN = 60", "MAX_LAG_MIN = 61"),
    ("shorter lag", "MAX_LAG_MIN = 60", "MAX_LAG_MIN = 59"),
    ("no range guard", "if i.min() < 0 or j.max() >= len(t):", "if j.max() >= len(t):"),
    ("Yahoo a day early", 'pd.Timedelta("1D")', 'pd.Timedelta("0D")'),
    ("no median test", "gap.median() > 0.005 or ", ""),
    ("no large-gap test", " or (gap > 0.03).mean() > 0.02", ""),
    ("no Yahoo coverage test", "if len(both) < 0.9 * len(day)", "if False"),
]


def run(src, first_only=False):
    """Names of the tests that fail on this source (for a mutation, the first one is enough)."""
    L, bad = module(src), []
    for t in TESTS:
        try:
            t(L)
        except Exception as e:  # noqa: BLE001  any failure counts, and is named
            bad.append(f"{t.__name__}: {type(e).__name__}: {str(e)[:120]}")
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
                print(f"caught  {name:32s} {r[0][:95]}")
    print(f"{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught ({time.time() - t0:.0f} s)")
    sys.exit(1 if missed else 0)
