"""Contract tests for the event study (PREREG_news_events.md §7). Each check runs on the clean input and on a planted
fault, which must make it fail. Real fixtures: BTC minute returns 2019-12 – 2020-03 and the kept headlines of 2020-Q1.

    python -I research/news_events/test_events.py      # one line per check; exits 1 on any failure
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ev  # noqa: E402

FIX = os.path.join(HERE, "fixtures")
FAILED = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name, flush=True)
    if not cond:
        FAILED.append(name)


def grid(mod=None):
    r = pd.read_parquet(os.path.join(FIX, "btc_r_2019-12_2020-03.parquet"))["r"]
    r.index = pd.DatetimeIndex(r.index)
    r = r.copy()
    if mod:
        mod(r)
    return ev.Grid(r)


def kept_pos(G):
    k = pd.read_parquet(os.path.join(FIX, "kept_2020q1.parquet"))
    return np.sort(G.pos(pd.DatetimeIndex(k["pub"]).floor("min")))


def a_valid_minute(G, start="2020-02-10 12:00"):
    i = G.pos([pd.Timestamp(start, tz="UTC")])[0]
    while not ev.measure(G, np.array([i]))[0][0]:
        i += 1
    return i


# 1. alignment: a jump at the publication minute lands in bin [0, 1)
def check_alignment(to_minute):
    G0 = grid()
    i = a_valid_minute(G0)
    t = G0.t0 + pd.Timedelta(minutes=int(i)) + pd.Timedelta(seconds=20)          # published 20 s into minute i

    def plant(r):
        r.iloc[i] += 0.05
    G = grid(plant)
    pos = G.pos([to_minute(pd.DatetimeIndex([t]))[0]])
    _, act, _, _ = ev.measure(G, pos)
    j0 = ev.BINS.index((0, 1))
    return act[0, j0] > 100 and all(act[0, j] < 20 for j in range(j0))


def test_alignment():
    ok(check_alignment(lambda t: t.floor("min")), "alignment: a jump at the publication minute is in bin [0, 1)")
    ok(not check_alignment(lambda t: t.ceil("min")), "alignment (fault: m0 = ceil(p)): the check flags it")


# 2. controls: a minute with a kept headline in [c − 30, c] is not quiet
def check_controls(quiet):
    G = grid()
    kp = kept_pos(G)
    c = kp[len(kp) // 2] + 10                                                    # a headline 10 minutes before c
    lo = kp[np.searchsorted(kp, c - 30)] if np.searchsorted(kp, c - 30) < len(kp) else None
    return lo is not None and not quiet(G, np.array([c]), kp)[0]


def test_controls():
    ok(check_controls(ev.quiet), "controls: a minute 10 min after a kept headline is not quiet")
    ok(not check_controls(lambda G, i, kp: np.ones(len(i), bool)), "controls (fault: window check skipped): flagged")


# 3. scale: σ uses only minutes before m0 − 30
def check_scale():
    G0 = grid()
    i = a_valid_minute(G0)
    s0 = ev.measure(G0, np.array([i]))[3][0]

    def plant(r):
        r.iloc[i - 20:i] += 0.01
    G = grid(plant)
    return np.isclose(ev.measure(G, np.array([i]))[3][0], s0)


def test_scale():
    ok(check_scale(), "scale: moves in the 30 minutes before m0 leave σ (and the 0–14 activity) unchanged")
    keep = ev.SIG_END
    ev.SIG_END = 1
    bad = check_scale()
    ev.SIG_END = keep
    ok(not bad, "scale (fault: σ window ending at m0): the check flags it")


# 4. continuation sign
def check_sign():
    G0 = grid()
    i = a_valid_minute(G0)
    res = []
    for later in (+0.0005, -0.0005):
        def plant(r, later=later):
            r.iloc[i:i + 5] = 0.002
            r.iloc[i + 5:i + 30] = later
        res.append(ev.measure(grid(plant), np.array([i]))[2][0, 0])
    return res[0] > 0 and res[1] < 0


def test_sign():
    ok(check_sign(), "sign: a planted continuation gives ĉ > 0, a planted reversal ĉ < 0")
    keep = ev.W1
    ev.W1 = (0, 5)                                                              # the later window = the sign's own
    bad = check_sign()
    ev.W1 = keep
    ok(not bad, "sign (fault: continuation measured over the sign's own window): the check flags it")


# 5. day-clustered bootstrap
def check_boot(days_fn):
    r = np.random.default_rng(1)
    day_eff = np.repeat(r.normal(size=100), 20)
    v = day_eff + 0.1 * r.normal(size=2000)
    days = np.repeat(np.arange(100), 20)
    _, lo, hi = ev.boot(v, days_fn(days), draws=2000)
    _, lo2, hi2 = ev.boot(v, np.arange(2000), draws=2000)
    return (hi - lo) > 2 * (hi2 - lo2)


def test_boot():
    ok(check_boot(lambda d: d), "bootstrap: with a common day effect, day resampling gives a much wider interval")
    ok(not check_boot(lambda d: np.arange(len(d))), "bootstrap (fault: events resampled one by one): flagged")


# 6. guard
def check_guard():
    try:
        ev.minute_grid("BTCUSDT", end=pd.Timestamp("2022-01-02", tz="UTC"))
    except SystemExit:
        return True
    except Exception:
        return False
    return False


def test_guard():
    ok(check_guard(), "guard: a minute after 2021-12-31 is refused")
    keep = ev.guard.check
    ev.guard.check = lambda end: pd.Timestamp("2021-12-31", tz="UTC")           # bypassed: returns an allowed end
    bad = check_guard()
    ev.guard.check = keep
    ok(not bad, "guard (fault: bypassed): nothing is refused, so the check can fail")


# 7. missing minutes
def check_missing(mask_counts):
    G0 = grid()
    i = a_valid_minute(G0)

    def plant(r):
        r.iloc[i + 50] = np.nan
    G = grid(plant)
    if mask_counts:
        G.cM[:] = 0
    return not ev.measure(G, np.array([i]))[0][0]


def test_missing():
    ok(check_missing(False), "missing minutes: an event with a missing minute in its window is dropped")
    ok(not check_missing(True), "missing minutes (fault: missing count ignored): the check flags it")


if __name__ == "__main__":
    for f in (test_alignment, test_controls, test_scale, test_sign, test_boot, test_guard, test_missing):
        f()
    print(f"{len(FAILED)} failed: {FAILED}" if FAILED else "all checks passed")
    sys.exit(1 if FAILED else 0)
