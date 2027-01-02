"""Tests for l3_forward.py on made-up prices, with code mutations (CLAUDE.md rule 12). No network, no real return.

    python3 -I -W ignore research/crypto_lab/test_l3_forward.py
"""
import copy
import datetime as dt
import gzip
import json
import math
import subprocess
import sys
import tempfile
import time
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = (HERE / "l3_forward.py").read_text()
T = dt.datetime(2027, 1, 4, tzinfo=dt.timezone.utc)
H = dt.timedelta(hours=1)
Z = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
DT = "observation_date,DTB3\n2026-12-29,4.33\n2026-12-30,4.32\n2027-01-01,\n2027-01-04,9.99\n"


def module(src):
    m = types.ModuleType("l3_forward_under_test")
    m.__file__ = str(HERE / "l3_forward.py")
    exec(compile(src, "l3_forward", "exec"), m.__dict__)
    return m


def raises(want, f, *a, exc=Exception, **k):
    try:
        f(*a, **k)
    except (exc, SystemExit) as e:
        assert want in str(e), f"stopped for another reason: {e}"
        return
    raise AssertionError(f"did not stop with '{want}'")


def hours(seed=0, drift=0.0, T=T):
    g = np.random.default_rng(seed)
    p = 50000 * np.exp(np.cumsum(g.normal(drift, .005, 721)))
    return [[Z(T - H * (721 - i)), float(p[i])] for i in range(721)]


def raw(seed=0, T=T, bills=DT):
    q = [[Z(T - H / 4), 99.0, 101.0], [Z(T + dt.timedelta(seconds=30))[:-1] + ".5Z", 99.5, 100.5]]
    return {**{s: {"hour": hours(seed + i, (-1) ** (i + seed // 3) * .0005, T), "minute": [[Z(T), 100.0 + seed + i, 0], [Z(T + H / 60), 777.0, 3]],
                   "quotes": q} for i, s in enumerate(("BTCUSDT", "ETHUSDT"))}, "DTB3": bills}


def t_position_by_hand(F):
    h = hours(3)
    p = [c for _, c in h]
    r = F.position(h, T)
    v = math.sqrt(sum(math.log(b / a) ** 2 for a, b in zip(p, p[1:])) * 365 * 24 / 720)
    assert abs(r["vol"] - v) < 1e-12 and r["decision_price"] == p[-1] and r["price_28d_earlier"] == p[720 - 672]
    assert r["on"] == (p[-1] > p[48]) and abs(r["full"] - .2 / v) < 1e-12 and r["size"] == (r["full"] if r["on"] else 0)
    up, down = F.position(hours(1, .001), T), F.position(hours(1, -.001), T)
    assert up["on"] and up["size"] == up["full"] > 0 and not down["on"] and down["size"] == 0 < down["full"]
    flat = [[t, 100 + .01 * (i % 2)] for i, (t, _) in enumerate(h)]
    assert F.position(flat, T)["full"] == 1.0


def t_same_as_locked_book(F):
    """The locked l3_book on minute candles and this recorder on their hourly closes agree."""
    import importlib.util
    s = importlib.util.spec_from_file_location("l3_book", HERE / "l3_book.py")
    B = importlib.util.module_from_spec(s)
    s.loader.exec_module(B)
    n = 50 * 1440
    t0 = int((T - dt.timedelta(days=49)).timestamp()) * 1000
    g = np.random.default_rng(6)
    k = {x: {"open_ms": t0 + 60000 * np.arange(n), "close": 100 * np.exp(np.cumsum(g.normal(0, .0006, n))), "volume": np.ones(n)}
         for x in B.LD.SYMS}
    for M in (T - dt.timedelta(days=14), T):
        pos, _ = B.positions(k, str(M.date()), str(M.date()))
        for x in B.LD.SYMS:
            i = (int(M.timestamp()) * 1000 - t0) // 60000
            bars = [[Z(M - H * (721 - j)), float(k[x]["close"][i - 60 * (720 - j) - 1])] for j in range(721)]
            a, b = F.position(bars, M), pos[x].iloc[0]
            assert a["on"] == b["on"] and abs(a["vol"] / b["vol"] - 1) < 1e-12 and abs(a["size"] - b["size"]) < 1e-12


def t_bad_hours(F):
    h = hours(3)
    raises("after the decision", F.position, h + [[Z(T), 1.0]], T)
    raises("twice", F.position, h + [h[5]], T)
    raises("without a price", F.position, [[h[0][0], 0.0]] + h[1:], T)
    raises("without a price", F.position, [[h[0][0], None]] + h[1:], T)
    raises("off the hour", F.position, [[h[0][0].replace("00:00Z", "30:00Z"), 5.0]] + h[1:], T)
    raises("of the hours", F.position, h[:300] + h[380:], T)
    raises("last two hours", F.position, h[:-2], T)
    raises("28 days before", F.position, h[:47] + h[49:], T)
    raises("hourly move", F.position, h[:400] + [[t, c * 2] for t, c in h[400:]], T)
    r = F.position(h[:400] + h[403:], T)                                   # a small hole carries the last price
    p = [c for _, c in h]
    p[400:403] = [p[399]] * 3
    assert abs(r["vol"] - math.sqrt(sum(math.log(b / a) ** 2 for a, b in zip(p, p[1:])) * 365 * 24 / 720)) < 1e-12 and r["fresh_hours"] < 1
    assert F.position(h[:-1], T)["decision_price"] == h[-2][1]


def t_fill(F):
    assert F.fill([[Z(T), 5.0, 0], [Z(T + H / 60), 6.0, 1]], T)["fill_price"] == 5.0
    raises("no minute bar", F.fill, [], T)
    raises("no minute bar", F.fill, [[Z(T - H / 60), 5.0, 0]], T)
    raises("no minute bar", F.fill, [[Z(T + 2 * H), 5.0, 0]], T)


def t_spread(F):
    q = raw()["BTCUSDT"]["quotes"]
    assert abs(F.half_spread(q, T) - round((100 * 30.5 + 50 * 89.5) / 120, 3)) < 1e-9
    assert F.half_spread(q[1:], T) == 50.0 and F.half_spread([], T) is None and F.half_spread("failed: x", T) is None
    assert F.half_spread([[Z(T + dt.timedelta(seconds=70)), 99.0, 101.0]], T) is None
    assert F.half_spread([[Z(T), 101.0, 99.0]], T) is None


def t_bill(F):
    assert F.bill(DT, T) == ["2026-12-30", 4.32]
    assert F.bill(DT.replace("2026-12-30,4.32", "2026-12-30,."), T) == ["2026-12-29", 4.33]
    assert F.bill(DT, T + dt.timedelta(days=-3)) == ["2026-12-30", 4.32]
    old = "observation_date,DTB3\n2026-12-22,4.0\n"
    assert F.bill(old, T) is None and F.bill("<html>", T) is None and F.bill("failed: x", T) is None
    assert F.bill(DT.replace("4.32", "432"), T) is None and F.bill(DT.replace("DTB3", "DTB6"), T) is None


def t_build(F):
    r = F.build(raw(), T, T + H, "abc")
    b, e = r["coins"]["BTCUSDT"], r["coins"]["ETHUSDT"]
    assert b["on"] and not e["on"] and r["target_share_of_capital"] == {"BTCUSDT": b["size"] / 2, "ETHUSDT": 0.0}
    assert r["problems"] == [] and r["capital"] == 0 and r["previous_record_sha256"] == "abc" and b["fill_price"] == 100.0
    q = raw(bills="failed: timeout")
    q["ETHUSDT"]["quotes"] = []
    assert F.build(q, T, T + H, None)["problems"] == ["no usable bill rate", "ETHUSDT: no usable quotes"]


class Lab:
    """A temporary folder in place of the repository, with the network, git and lock replaced."""

    def __init__(self, F):
        self.F, self.t = F, tempfile.TemporaryDirectory()
        d = Path(self.t.name)
        self.log, self.keep = [], {k: getattr(F, k) for k in ("DIR", "REP", "download", "commit_push", "check_lock", "records", "dt", "reader")}
        F.DIR, F.REP = d / "fw", d
        F.DIR.mkdir()
        F.records = lambda folder=None: self.keep["records"](folder or F.DIR)
        F.check_lock = lambda *a: self.log.append("lock")
        F.commit_push = lambda p, m: self.log.append(("push", [Path(x).exists() for x in p]))
        self.raw = {}

        def down(T):
            self.log.append("download")
            return self.raw.get(T) or raw(T.day, T, bills(T))
        F.download = down

    def clock(self, now):
        real = dt.datetime

        class D(real):
            @classmethod
            def now(cls, tz=None):
                return now
        self.F.dt = types.SimpleNamespace(datetime=D, date=dt.date, timedelta=dt.timedelta, timezone=dt.timezone)

    def run(self, now, want=0):
        self.clock(now)
        try:
            self.F.record(now)
        except SystemExit as e:
            assert e.code == want, e.code
        finally:
            self.F.dt = dt

    def close(self):
        for k, v in self.keep.items():
            setattr(self.F, k, v)
        self.t.cleanup()


def bills(T):
    return f"observation_date,DTB3\n{(T - 3 * 24 * H).date()},{4 + T.day / 100}\n"


def t_record_once(F):
    L = Lab(F)
    try:
        L.run(T + H)
        f = F.DIR / "2027-01-04.json"
        first = f.read_bytes()
        assert L.log == ["lock", "download", ("push", [True, True])]
        raw_ = json.loads(gzip.decompress((F.DIR / "raw" / "2027-01-04.json.gz").read_bytes()))
        r = json.loads(first)
        assert raw_ == raw(4, T, bills(T)) and r["raw_sha256"] == F.sha(F.DIR / "raw" / "2027-01-04.json.gz") and r["previous_record_sha256"] is None
        L.run(T + 2 * H)                                                    # a second run only pushes again
        assert f.read_bytes() == first and L.log[3:] == ["lock", ("push", [True, True])]
        U = T + dt.timedelta(days=7)
        L.raw[U] = {**raw(5, U), "DTB3": "failed: x"}
        L.run(U + H, want=1)                                                # a missing rate: saved and pushed, then exit 1
        assert L.log[-1] == ("push", [True, True]) and json.loads((F.DIR / "2027-01-11.json").read_text())["previous_record_sha256"] == F.sha(f)
        V = U + dt.timedelta(days=7)
        L.raw[V] = copy.deepcopy(raw(6, V))
        L.raw[V]["BTCUSDT"]["hour"] = []
        L.clock(V + H)
        raises("", F.record, V + H)                                         # no prices: nothing is written
        F.dt = dt
        assert not (F.DIR / "2027-01-18.json").exists()
    finally:
        L.close()


def t_when_allowed(F):
    L = Lab(F)
    try:
        for now in (T - dt.timedelta(days=7) + H, T + dt.timedelta(minutes=5), T + dt.timedelta(days=1, hours=1), T - H):
            raises("only on a Monday", F.record, now)
        assert "download" not in L.log
        L.clock(T + 25 * H)                                                 # the clock passes midnight during the download
        raises("missed", F.record, T + 23.9 * H)
        F.dt = dt
        assert not list(F.DIR.glob("*.json"))
    finally:
        L.close()


def t_chain(F):
    L = Lab(F)
    try:
        for i in range(3):
            L.run(T + dt.timedelta(days=7 * i) + H)
        recs, _ = F.records()
        assert [r["monday"] for r in recs] == ["2027-01-04", "2027-01-11", "2027-01-18"]
        day = T.date() + dt.timedelta(days=28)
        assert F.missed(recs, day) == ["2027-01-25"] and F.missed(recs, day + dt.timedelta(days=1))[-1] == "2027-02-01"
        f = F.DIR / "2027-01-11.json"
        old = f.read_text()
        f.write_text(old.replace('"capital": 0', '"capital": 1'))
        raises("chain", F.records)
        f.write_text(old)
        f.unlink()
        raises("chain", F.records)
        f.write_text(old)
        g = F.DIR / "2027-01-18.json"
        g.write_text(g.read_text().replace('"written_utc": "2027-01-18', '"written_utc": "2027-01-20'))
        raises("own Monday", F.records)
    finally:
        L.close()


def t_lock(F):
    with tempfile.TemporaryDirectory() as t:
        root, lock = Path(t), Path(t) / "L.json"
        raises("missing", F.check_lock, lock, root)
        for f in F.LOCKED_FILES:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(f)
        d = {"owner": "yes", "files": {f: F.sha(root / f) for f in F.LOCKED_FILES}}
        lock.write_text(json.dumps(d))
        F.check_lock(lock, root)
        for f in F.LOCKED_FILES:
            (root / f).write_text("x")
            raises("changed since", F.check_lock, lock, root)
            (root / f).write_text(f)
        lock.write_text(json.dumps({**d, "owner": ""}))
        raises("changed since", F.check_lock, lock, root)
    assert {"l3_forward.py", "l3_read.py", "PREREG_L3_FORWARD.md"} <= {Path(f).name for f in F.LOCKED_FILES}


def sh(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()


class Two:
    """A real bare repository with two homes: branch `work` (folder fw) and branch `rd` (folder r/l3)."""

    def __init__(self, F):
        self.F, self.t, self.keep = F, tempfile.TemporaryDirectory(), F.ROOT
        d = Path(self.t.name)
        self.bare, self.a = d / "o.git", d / "a"
        sh(d, "init", "-q", "--bare", "-b", "main", str(self.bare))
        sh(d, "clone", "-q", str(self.bare), str(self.a))
        sh(self.a, "checkout", "-q", "-b", "main")
        (self.a / "x").write_text("x")
        sh(self.a, "add", "x"); sh(self.a, "commit", "-q", "-m", "x"); sh(self.a, "push", "-q", "origin", "main")
        F.ROOT = self.a

    def put(self, branch, files):
        sh(self.a, "checkout", "-q", "-B", branch)
        for f, b in files.items():
            (self.a / f).parent.mkdir(parents=True, exist_ok=True)
            (self.a / f).write_bytes(b)
            sh(self.a, "add", f)
        sh(self.a, "commit", "-q", "-m", "r"); sh(self.a, "push", "-q", "-f", "origin", branch); sh(self.a, "checkout", "-q", "main")

    def close(self):
        self.F.ROOT = self.keep
        self.t.cleanup()


def t_other_place(F):
    W = Two(F)
    try:
        home = W.a / "home"
        assert F.other_place("rd:r/l3", home) == []                         # no such branch yet
        gz = bytes(range(256))
        W.put("rd", {"r/l3/2027-01-04.json": b"{}\n\n", "r/l3/raw/2027-01-04.json.gz": gz, "r/l3b/other.json": b"no", "r/spx.json": b"no"})
        new = F.other_place("rd:r/l3", home)
        assert sorted(str(f.relative_to(home)) for f in new) == ["2027-01-04.json", "raw/2027-01-04.json.gz"]
        assert (home / "raw/2027-01-04.json.gz").read_bytes() == gz and (home / "2027-01-04.json").read_bytes() == b"{}\n\n"
        assert F.other_place("rd:r/l3", home) == []                         # nothing new the second time
        (home / "2027-01-04.json").write_text("mine")
        raises("two different versions", F.other_place, "rd:r/l3", home)
        assert (home / "2027-01-04.json").read_text() == "mine"
        sh(W.a, "remote", "set-url", "origin", str(W.bare) + "-gone")
        raises("cannot reach", F.other_place, "rd:r/l3", home)
    finally:
        W.close()


def t_never_on_main(F):
    W = Two(F)
    try:
        f = W.a / "new.json"
        f.write_text("{}")
        before = sh(W.bare, "rev-parse", "main")
        raises("not on a research branch", F.commit_push, [f], "m")
        sh(W.a, "checkout", "-q", "--detach")
        raises("not on a research branch", F.commit_push, [f], "m")
        assert sh(W.bare, "rev-parse", "main") == before and sh(W.a, "rev-parse", "main") == before
    finally:
        W.close()


def t_folder_and_handover(F):
    """Monday 1 by the cloud, 2 by the Mac, 3 by the cloud again: one chain in both places, nothing written twice."""
    L = Lab(F)
    try:
        d = Path(L.t.name)
        mac, cloud = d / "mac", F.DIR
        mac.mkdir()

        def other(spec, folder):
            src, new = {"rd:l3": mac, "work:fw": cloud}[spec], []
            for f in (x for x in src.rglob("*") if x.is_file()):
                g = folder / f.relative_to(src)
                if not g.exists():
                    g.parent.mkdir(parents=True, exist_ok=True)
                    g.write_bytes(f.read_bytes())
                    new.append(g)
            return new
        keep, F.other_place = F.other_place, other
        try:
            weeks = [T + dt.timedelta(days=7 * i) for i in range(3)]
            def go(now, **k):
                L.clock(now)
                try:
                    F.record(now, **k)
                except SystemExit as e:
                    assert e.code == 0, e.code
                finally:
                    F.dt = dt
            go(weeks[0] + H, also="rd:l3")
            pushes = [x for x in L.log if x[0] == "push"]
            go(weeks[1] + H, folder=mac, also="work:fw")                    # the Mac: no git of its own
            assert [x for x in L.log if x[0] == "push"] == pushes and (mac / "2027-01-04.json").exists()
            n = L.log.count("download")
            go(weeks[1] + 5 * H, also="rd:l3")                              # the cloud only mirrors, and pushes the copy
            assert L.log.count("download") == n and L.log[-1][0] == "push" and len(L.log[-1][1]) == 4 and all(L.log[-1][1])
            go(weeks[2] + 5 * H, also="rd:l3")
            go(weeks[2] + 9 * H, folder=mac, also="work:fw")                # the Mac wakes up late
            assert L.log.count("download") == n + 1
            a, b = L.keep["records"](mac), L.keep["records"](cloud)
            assert a == b and len(a[0]) == 3
        finally:
            F.other_place = keep
    finally:
        L.close()


def t_review_booking(F):
    """With a missed Monday the coins are held: the book equals a dollar ledger that skips that week's trade."""
    L = Lab(F)
    try:
        for i in (0, 1, 3, 4):
            M = T + dt.timedelta(days=7 * i)
            L.raw[M] = {**raw(i, M, bills(M))}
            L.run(M + H)
        recs, _ = F.records()
        R = F.reader()
        w, a, P, rf, gap = F.review_inputs(recs, R)
        assert gap.tolist() == [1, 2, 1] and len(P) == 4 and abs(R.YEAR - 365 / 7 * 3 / 4) < 1e-12
        assert np.allclose(P[:, 0], [100, 101, 103, 104]) and np.allclose(w[:, 0], [r["coins"]["BTCUSDT"]["size"] / 2 for r in recs[:3]])
        assert np.allclose(w.mean(0), a.mean(0)) and a[:, 0].min() > 0
        x = (4 + 11 / 100) / 100
        assert abs(rf[1] - 2 * 365 * x / (360 - 91 * x) * 7 / 365) < 1e-15
        xs, _ = R.weekly_excess(w, P, rf, .003)
        assert abs(R.ledger(w, P, rf, .003) / np.prod(1 + xs + rf) - 1) < 1e-12
        recs[1]["bill"] = None
        raises("no bill rate", F.review_inputs, recs, R)
    finally:
        L.close()


def t_review_when(F):
    L = Lab(F)
    try:
        F.reader = lambda: L.log.append("reader")
        raises("first review", F.review, dt.datetime(2027, 12, 31, tzinfo=dt.timezone.utc))
        (F.REP / "L3_FORWARD_REVIEW_2028.json").write_text("{}")
        raises("one review a year", F.review, dt.datetime(2028, 1, 5, tzinfo=dt.timezone.utc))
        assert "reader" not in L.log
    finally:
        L.close()


def t_review_whole(F):
    """A full made-up year with one missed Monday: the record is written and pushed, describes, and gives no verdict."""
    L = Lab(F)
    try:
        for i in range(53):
            M = T + dt.timedelta(days=7 * i)
            if i != 20:
                L.raw[M] = raw(i % 9, M, bills(M))
                L.run(M + H)
        (F.REP / "L3_COSTS.json").write_text((HERE.parent.parent / "reports/research/crypto_lab/L3_COSTS.json").read_text())
        try:
            F.review(dt.datetime(2028, 1, 4, tzinfo=dt.timezone.utc))
        except SystemExit as e:
            assert e.code == 0, e.code
        r = json.loads((F.REP / "L3_FORWARD_REVIEW_2028.json").read_text())
        assert "verdict" not in r and r["weeks"] == 52 and r["records"] == 52 and r["missed_mondays"] == ["2027-05-24"]
        assert r["gate_failures"] == [] and L.log[-1] == ("push", [True]) and r["main"]["timing_stress"]["low"] < r["main"]["timing_stress"]["high"]
    finally:
        L.close()


def t_no_return_shown_weekly(F):
    """Nothing the weekly run prints or stores compares a price with the week before."""
    r = F.build(raw(), T, T + H, None)
    assert set(r) == {"monday", "written_utc", "capital", "source", "coins", "bill", "previous_record_sha256",
                      "target_share_of_capital", "problems"}
    assert set(r["coins"]["BTCUSDT"]) == {"decision_price", "price_28d_earlier", "on", "vol", "full", "size", "fresh_hours", "fill_price",
                                          "fill_bar", "half_spread_bp"}
    assert F.line(r).count("%") == 2 and "on," in F.line(r) and "off, 0.0%" in F.line(r)


TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
MUTATIONS = [
    ("signal reversed", '"on": now > old', '"on": now < old'),
    ("size when off", '"size": full if now > old else 0.0', '"size": full'),
    ("27 days back", "28 * 24, 0.20", "27 * 24, 0.20"),
    ("29-day volatility", "= 720, ", "= 696, "),
    ("target 25%", "28 * 24, 0.20", "28 * 24, 0.25"),
    ("no cap", "min(CAP, TARGET / vol)", "TARGET / vol"),
    ("252 days a year", "* 365 * 24 / VOL_H", "* 252 * 24 / VOL_H"),
    ("bar start as its end", "e = when(t) + H", "e = when(t)"),
    ("look ahead allowed", "if e > T:", "if False:"),
    ("double bars allowed", "or e in close or", "or"),
    ("coverage unchecked", "if fresh < MIN_FRESH", "if False"),
    ("stale decision price", "if T not in close and T - H not in close", "if False"),
    ("stale 28-day price", "if then not in close and then - H not in close", "if False"),
    ("jumps allowed", "if max(map(abs, r)) > MAX_JUMP", "if False"),
    ("second minute bar", '{"fill_price": float(minute[0][1])', '{"fill_price": float(minute[-1][1])'),
    ("late fill allowed", "T <= when(minute[0][0]) <= T + dt.timedelta(minutes=MAX_FILL_MIN)", "T <= when(minute[0][0])"),
    ("early fill allowed", "not T <= when(minute[0][0]) <=", "not when(minute[0][0]) <="),
    ("whole spread", "(a - b) / (a + b) * 1e4", "2 * (a - b) / (a + b) * 1e4"),
    ("spread not weighted", "(a - b) / (a + b) * 1e4 * (t1 - t0), dur + t1 - t0", "(a - b) / (a + b) * 1e4 * 60, dur + 60"),
    ("crossed quotes", "if b > 0 and a >= b and t1 > t0", "if b > 0 and t1 > t0"),
    ("Monday's own rate", "d < str(T.date())]", "d <= str(T.date())]"),
    ("old rate allowed", "(T.date() - dt.date.fromisoformat(ok[-1][0])).days > BILL_MAX_AGE", "False"),
    ("rate range unchecked", "or not -1 < ok[-1][1] < 20", ""),
    ("wrong series accepted", 'if not rows or rows[0] != ["observation_date", "DTB3"]', "if not rows"),
    ("whole capital per coin", 'c["size"] / 2 for s, c', 'c["size"] for s, c'),
    ("missing rate not reported", 'bad = [] if rec["bill"] else ["no usable bill rate"]', "bad = []"),
    ("missing quotes not reported", 'if c["half_spread_bp"] is None]', "if False]"),
    ("any day", "if T.weekday() or T.date() < FIRST", "if T.date() < FIRST"),
    ("before the start", "or T.date() < FIRST or", "or"),
    ("too early", " or now < T + dt.timedelta(minutes=READY_MIN)", ""),
    ("written after midnight", 'if rec["written_utc"][:10] != rec["monday"]', "if False"),
    ("overwrites", "if out.exists():\n        rec = recs[-1]", "if False:\n        rec = recs[-1]"),
    ("no chain", "rec = build(raw, T, dt.datetime.now(UTC), prev)", "rec = build(raw, T, dt.datetime.now(UTC), None)"),
    ("chain unchecked", 'or r["previous_record_sha256"] != prev', ""),
    ("date unchecked", 'or r["written_utc"][:10] != f.stem', ""),
    ("problems exit 0", 'sys.exit(1 if rec["problems"] else 0)', "sys.exit(0)"),
    ("exit before the push", "        commit_push([out, rawf", '        if rec["problems"]:\n            sys.exit(1)\n        commit_push([out, rawf'),
    ("lock unchecked", "    check_lock()\n    T = now", "    T = now"),
    ("changed files accepted", 'if d["files"].get(f) != sha(root / f)]', "if False]"),
    ("owner not needed", 'or not d.get("owner")', ""),
    ("missed Mondays hidden", "if str(d) not in have and d < today", "if False"),
    ("missed week's cash lost", "* 7 / 365 * gap", "* 7 / 365"),
    ("rows counted as weeks", "365 / 7 * len(gap) / gap.sum()", "365 / 7"),
    ("comparison not scaled", "a = f * np.divide(w.sum(0), f.sum(0))", "a = f"),
    ("review of whole coins", 'g("size")[:-1] / 2', 'g("size")[:-1]'),
    ("missing rate booked", 'if any(r["bill"] is None for r in recs[:-1])', "if False"),
    ("early review", "if now.year < FIRST_REVIEW", "if False"),
    ("second review", '    if out.exists():\n        raise SystemExit(f"{out.name}', '    if False:\n        raise SystemExit(f"{out.name}'),
    ("unreachable taken as empty", "    if r.returncode:\n", "    if False:\n"),
    ("missing branch stops", "    if r.returncode == 2:", "    if False:"),
    ("other version overwritten", "if not mine.exists():", "if True:"),
    ("two versions ignored", "elif mine.read_bytes() != data:", "elif False:"),
    ("neighbour folder copied", '"--", path + "/").split()', '"--").split()'),
    ("commits on main", 'in ("main", "HEAD")', 'in ("HEAD",)'),
    ("commits on a loose head", 'in ("main", "HEAD")', 'in ("main",)'),
    ("the Mac's recorder uses git", "    if not folder:\n", "    if True:\n"),
    ("other place not read", "other_place(also, home) if also else []", "[]"),
    ("copies not pushed", "commit_push([out, rawf, *copied]", "commit_push([out, rawf]"),
    ("review gives a verdict", 'res.pop("verdict")', "pass"),
]


def run(src, first_only=False):
    import contextlib
    import io
    F, bad = module(src), []
    for t in TESTS:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                t(F)
        except (Exception, SystemExit) as e:  # noqa: BLE001  any failure counts, and is named
            bad.append(f"{t.__name__}: {type(e).__name__}: {str(e)[:110]}".replace("\n", " "))
            if first_only:
                break
    return bad


def mutant(m):
    name, old, new = m
    return name, None if SRC.count(old) != 1 else run(SRC.replace(old, new), first_only=True)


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
                print(f"caught  {name:30s} {r[0][:90]}")
    print(f"{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught ({time.time() - t0:.0f} s)")
    sys.exit(1 if missed else 0)
