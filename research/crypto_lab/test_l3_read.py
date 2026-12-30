"""Tests for l3_read.py: hand-worked books, simulated candles, the lock, the gate and code mutations (CLAUDE.md rule 12).

    python3 -I -W ignore research/crypto_lab/test_l3_read.py

No real price is read here: fills are tested on made-up candles, so running the tests shows nothing about L3's result.
"""
import ast
import hashlib
import json
import math
import sys
import tempfile
import time
import types
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = (HERE / "l3_read.py").read_text()
CUR = [SRC]


def module(src):
    m = types.ModuleType("l3_read_under_test")
    m.__file__ = str(HERE / "l3_read.py")
    exec(compile(src, "l3_read", "exec"), m.__dict__)
    return m


def raises(exc, want, f, *a, **k):
    try:
        f(*a, **k)
    except exc as e:
        assert want in str(e), f"stopped for another reason: {e}"
        return
    raise AssertionError(f"did not stop with '{want}'")


def rand(T=40, seed=0):
    g = np.random.default_rng(seed)
    w = np.where(g.random((T, 2)) < .5, 0, g.random((T, 2)) * .5)
    return w, np.r_[np.ones((1, 2)), np.cumprod(1 + g.normal(0, .1, (T, 2)), 0)], np.abs(g.normal(0, .001, T))


def t_hand_book(R):
    """Two weeks by hand: buy 40% of A, it gains 10%; then target 20% of B, which loses 50%; sold at the end."""
    w = np.array([[.4, 0], [0, .2]])
    P = np.array([[10, 8], [11, 9], [99, 4.5]], float)
    rf, c = np.array([.001, .002]), .01
    x, tr = R.weekly_excess(w, P, rf, c)
    v1 = .4 * 1.1 + (1 - .4 - .004) * 1.001
    h = .44 / v1
    v2 = .2 * .5 + (1 - .2 - .01 * (h + .2)) * 1.002
    s = .1 / v2
    assert abs(x[0] - (v1 - 1 - .001)) < 1e-12 and abs(x[1] - (v2 * (1 - .01 * s) - 1 - .002)) < 1e-12
    assert np.allclose(tr, [.4, h + .2, s], atol=1e-12)


def t_ledger(R):
    for seed in range(5):
        w, P, rf = rand(seed=seed)
        x, _ = R.weekly_excess(w, P, rf, .0035)
        assert abs(R.ledger(w, P, rf, .0035) / np.prod(1 + x + rf) - 1) < 1e-12


def t_cash_earns_the_bill(R):
    w, P, rf = rand()
    assert np.abs(R.weekly_excess(w * 0, P, rf, .01)[0]).max() < 1e-15


def t_bill(R):
    """2017-09-18 uses Friday 2017-09-15; a Monday after a Friday holiday uses Thursday (2018-04-02, Good Friday 03-30)."""
    raw = dict(l.strip().split(",") for l in open(R.DTB3).readlines()[1:])
    got = R.bill_weekly(pd.to_datetime(["2017-09-18", "2018-04-02"], utc=True))
    assert raw.get("2018-03-30", "") in ("", ".")
    for g, d in zip(got, ("2017-09-15", "2018-03-29")):
        x = float(raw[d]) / 100
        assert abs(g - 365 * x / (360 - 91 * x) * 7 / 365) < 1e-15
    assert float(raw["2017-09-18"]) != float(raw["2017-09-15"])
    raises(R.InputDefect, "without a rate", R.bill_weekly, pd.to_datetime(["2027-02-01"], utc=True))
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "d.csv"
        p.write_text("d,v\n2020-01-02,1.5\n2020-01-03,150\n")
        raises(R.InputDefect, "out of range", R.bill_weekly, pd.to_datetime(["2020-01-06"], utc=True), p)


def t_fills(R):
    """Made-up candles: each bar's close is its own minute number, so the fill shows which bar was used."""
    n = 30 * 1440
    t0 = int(pd.Timestamp("2022-03-01", tz="UTC").timestamp()) * 1000
    c = np.arange(n, dtype=float) + 1
    k = {"open_ms": t0 + 60000 * np.arange(n), "close": c, "volume": np.ones(n)}
    mon = pd.date_range("2022-03-07", periods=2, freq="W-MON", tz="UTC")
    P = R.real_fills({"BTCUSDT": k, "ETHUSDT": {**k, "close": c * 2}}, mon)
    want = np.array([6, 13, 20]) * 1440 + 1.0
    assert np.array_equal(P[:, 0], want) and np.array_equal(P[:, 1], 2 * want)
    keep = np.abs(k["open_ms"] - k["open_ms"][20 * 1440]) > 3 * 3600000            # an outage around the last Monday
    raises(R.InputDefect, "without a usable fill", R.real_fills,
           {s: {x: v[keep] for x, v in k.items()} for s in ("BTCUSDT", "ETHUSDT")}, mon)


def _pos(R, T=6):
    ix = pd.date_range("2018-12-10", periods=T, freq="W-MON", tz="UTC")
    g = np.random.default_rng(3)
    out = {}
    for s in ("BTCUSDT", "ETHUSDT"):
        full, on = g.uniform(.1, .5, T), np.arange(T) % 3 != (1 if s[0] == "B" else 2)
        out[s] = pd.DataFrame({"on": on, "vol": .2 / full, "full": full, "size": np.where(on, full, 0)}, index=ix)
    return out


def t_comparison_room(R):
    p = _pos(R)
    w, a = R.book_inputs(p)
    assert np.allclose(w[:, 0], p["BTCUSDT"]["size"] / 2) and np.allclose(w[:, 1], p["ETHUSDT"]["size"] / 2)
    assert np.allclose(w.mean(0), a.mean(0), atol=1e-15)
    for i, s in enumerate(p):
        q = a[:, i] / p[s]["full"].to_numpy()
        assert np.ptp(q) < 1e-15 and (a[:, i] > 0).all()


def t_interval(R):
    g = np.random.default_rng(5)
    x = g.standard_t(3, 60) / 50 + .002
    idx = R.boot_index(60, 4000, 8, 1)
    r = R.interval(x, idx)
    m = sum(x) / 60
    e = [v - m for v in x]
    lrv = sum(v * v for v in e) / 60 + sum(2 * (1 - j / 9) * sum(e[t] * e[t - j] for t in range(j, 60)) / 60 for j in range(1, 9))
    h = 1.959964 * math.sqrt(lrv / 60)
    y = 365 / 7
    assert abs(r["mean"] - m * y) < 1e-12 and abs(r["newey_west"][0] - (m - h) * y) < 1e-6 and abs(r["newey_west"][1] - (m + h) * y) < 1e-6
    b = sorted(x[i].mean() for i in idx)
    assert b[95] * y < r["bootstrap"][0] < b[105] * y and b[3895] * y < r["bootstrap"][1] < b[3905] * y
    assert r["low"] == min(r["newey_west"][0], r["bootstrap"][0]) and r["high"] == max(r["newey_west"][1], r["bootstrap"][1])
    skew = np.r_[np.zeros(55), np.full(5, .3)]                              # the two methods' ends differ on each side
    q = R.interval(skew, idx)
    assert q["low"] < max(q["newey_west"][0], q["bootstrap"][0]) and q["high"] > min(q["newey_west"][1], q["bootstrap"][1])


def t_bootstrap_blocks(R):
    idx = R.boot_index(475, 400, R.BLOCK, 11)
    run = np.mean(idx[:, 1:] == (idx[:, :-1] + 1) % 475)
    assert abs(1 / (1 - run) - 8) < .4 and idx.min() == 0 and idx.max() == 474


def t_constants(R):
    assert (R.WEEKS, R.LAG, R.BLOCK, R.DRAWS, R.SEED) == (475, 8, 8, 10_000, 20261230) and abs(R.YEAR - 365 / 7) < 1e-12


def t_verdict(R):
    f = lambda lo, hi: {"low": lo, "high": hi}
    up, mid, down = f(.1, .3), f(-.1, .1), f(-.3, -.1)
    assert R.verdict(up, up, up) == "propose"
    assert R.verdict(up, up, mid) == R.verdict(up, mid, up) == R.verdict(mid, mid, mid) == R.verdict(up, up, down) == "measurement only"
    assert R.verdict(mid, down, mid) == "measurement only" and R.verdict(down, down, up) == "stop"


def t_analyse_wiring(R):
    """Each reported line is the right book at the right cost."""
    p = _pos(R, 60)
    w, a = R.book_inputs(p)
    _, P, rf = rand(60, 9)
    idx = R.boot_index(60, 300, 8, 2)
    mon = p["BTCUSDT"].index
    r = R.analyse(w, a, P, rf, .003, .02, idx, mon)
    b = {(n, c): R.weekly_excess(x, P, rf, c)[0] for n, x in (("w", w), ("a", a)) for c in (.003, .02)}
    y = 365 / 7
    want = {"excess_live": b["w", .003], "excess_stress": b["w", .02], "timing_live": b["w", .003] - b["a", .003],
            "timing_stress": b["w", .02] - b["a", .02]}
    for k, x in want.items():
        assert abs(r["main"][k]["mean"] - x.mean() * y) < 1e-12, k
    assert r["verdict"] == R.verdict(r["main"]["excess_live"], r["main"]["excess_stress"], r["main"]["timing_stress"])
    s = r["secondary_no_decision"]
    late = mon >= "2019-01-01"
    assert s["from_2019"]["L3"]["weeks"] == late.sum() < 60 and abs(s["from_2019"]["L3"]["annual_excess"] - want["excess_live"][late].mean() * y) < 1e-12
    assert sum(v["weeks"] for v in s["by_year"].values()) == 60 and abs(s["by_year"]["2018"]["L3_sum_of_excess"] - want["excess_live"][:4].sum()) < 1e-12
    only = np.c_[np.zeros(60), w[:, 1]]
    assert abs(s["L3 ETHUSDT alone (share of whole capital)"]["annual_excess"] - R.weekly_excess(only, P, rf, .003)[0].mean() * y) < 1e-12
    assert r["weekly"]["L3_excess_live"] == want["excess_live"].tolist() and r["weekly"]["monday"][0] == "2018-12-10"
    bad = P.copy()
    bad[5, 0] = np.nan
    raises(R.InputDefect, "fill prices", R.analyse, w, a, bad, rf, .003, .02, idx)
    raises(R.InputDefect, "fill prices", R.analyse, w, a, P[:-1], rf, .003, .02, idx)


def t_rise_without_timing(R):
    """Coins that rise every week by about the same: a clear excess, no timing, so no proposal."""
    g = np.random.default_rng(8)
    w = np.where(g.random((200, 2)) < .5, 0, .2)
    a = np.tile(w.mean(0), (200, 1))
    P = np.r_[np.ones((1, 2)), np.cumprod(1.02 + g.normal(0, .001, (200, 2)), 0)]
    r = R.analyse(w, a, P, np.full(200, 3e-4), .003, .0035, R.boot_index(200, 300, 8, 1))
    assert r["main"]["excess_stress"]["low"] > 0 > r["main"]["timing_stress"]["low"] and r["verdict"] == "measurement only"


def t_describe(R):
    d = R.describe(np.array([.1, -.5, .2, -.1]))
    assert abs(d["worst_drawdown"] - (1.1 * .5 * 1.2 * .9 / 1.1 - 1 if 1.2 * .9 < 1 else -.5)) < 1e-12
    assert abs(R.describe(np.array([-.2, .1]))["worst_drawdown"] + .2) < 1e-12
    assert abs(d["sharpe"] - np.mean([.1, -.5, .2, -.1]) / np.std([.1, -.5, .2, -.1], ddof=1) * math.sqrt(365 / 7)) < 1e-12


def t_gate(R):
    g = np.random.default_rng(4)
    w = np.where(g.random((475, 2)) < .5, 0, .2)
    a = np.tile(w.mean(0), (475, 1))
    P = np.r_[np.ones((1, 2)), np.cumprod(1 + g.normal(0, .05, (475, 2)), 0)]
    rf = np.full(475, 3e-4)
    idx = R.boot_index(475, 200, 8, 1)
    ok = R.analyse(w, a, P, rf, .003, .0035, idx)
    G = lambda r=ok, w=w, a=a, live=.003, stress=.0035: R.gate(r, w, a, P[:len(w) + 1], rf[:len(w)], live, stress)
    assert G() == [], G()
    assert "474 weeks" in G(w=w[:-1], a=a[:-1])[0]
    assert "average position" in " ".join(G(a=a * 1.01))
    r = json.loads(json.dumps(ok))
    r["main"]["timing_stress"]["low"] = float("nan")
    assert "interval" in " ".join(G(r))
    r = json.loads(json.dumps(ok))
    r["main"]["excess_stress"]["mean"] = r["main"]["excess_live"]["mean"]
    assert "stress costs" in " ".join(G(r))
    keep = R.weekly_excess
    R.weekly_excess = lambda *x: (keep(*x)[0] + 1e-6, keep(*x)[1])
    try:
        assert "ledger" in " ".join(G())
    finally:
        R.weekly_excess = keep


def t_lock(R):
    with tempfile.TemporaryDirectory() as t:
        root, lock = Path(t), Path(t) / "LOCK_L3.json"
        raises(SystemExit, "does not exist", R.check_lock, lock, root)
        for f in R.LOCKED_FILES:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(f)
        d = {"owner_signoff": "yes", "files": {f: hashlib.sha256(f.encode()).hexdigest() for f in R.LOCKED_FILES}}
        lock.write_text(json.dumps(d))
        assert R.check_lock(lock, root)["owner_signoff"] == "yes"
        lock.write_text(json.dumps({**d, "owner_signoff": " "}))
        raises(SystemExit, "no owner sign-off", R.check_lock, lock, root)
        lock.write_text(json.dumps(d))
        for f in R.LOCKED_FILES:
            (root / f).write_text("changed")
            raises(SystemExit, "lock mismatch", R.check_lock, lock, root)
            (root / f).write_text(f)
    need = {"l3_read.py", "l3_book.py", "lab_data.py", "DTB3.csv", "BINANCE_MANIFEST.json", "L3_COSTS.json", "PREREG_L3.md"}
    assert need <= {Path(f).name for f in R.LOCKED_FILES}


def t_read_order(R):
    """The read stops before touching data without a lock, with a record present, or on an unclean tree; and it saves and pushes
    before a failed gate makes it exit 1."""
    log = []
    with tempfile.TemporaryDirectory() as t:
        keep = {k: getattr(R, k) for k in ("check_lock", "git", "load", "OUT", "NOTE", "LOCK", "commit_push", "book_inputs", "bill_weekly",
                                           "real_fills", "analyse", "gate", "note", "boot_index", "WEEKS")}
        R.OUT, R.NOTE, R.LOCK = Path(t) / "r.json", Path(t) / "r.md", Path(t) / "l.json"
        R.LOCK.write_text("{}")
        ix = pd.date_range("2020-01-06", periods=3, freq="W-MON", tz="UTC")
        R.load = lambda: log.append("load") or ({}, {"BTCUSDT": pd.DataFrame(index=ix)}, .003, .0035)
        try:
            def no_lock(*a):
                raise SystemExit("no lock")
            R.check_lock, R.git = no_lock, lambda *a: ""
            raises(SystemExit, "no lock", R.read)
            R.git = lambda *a: "dirty"
            R.check_lock = lambda *a: {"locked_at_commit": "x"}
            raises(SystemExit, "not clean", R.read)
            R.git = lambda *a: ""
            R.OUT.write_text("{}")
            raises(SystemExit, "already run", R.read)
            R.OUT.unlink()
            assert log == []
            R.book_inputs = lambda p: (np.zeros((3, 2)),) * 2
            R.bill_weekly = R.real_fills = R.boot_index = lambda *a, **k: None
            R.analyse = lambda *a, **k: {"verdict": "measurement only"}
            R.gate = lambda *a, **k: ["planted"]
            R.note = lambda r: "note"
            R.commit_push = lambda p, m: log.append(("push", R.OUT.exists(), R.NOTE.exists()))
            try:
                R.read()
            except SystemExit as e:
                assert e.code == 1
            else:
                raise AssertionError("a failed gate did not stop the run")
            assert log == ["load", ("push", True, True)] and json.loads(R.OUT.read_text())["gate_failures"] == ["planted"]
        finally:
            for k, v in keep.items():
                setattr(R, k, v)


def t_dry_never_uses_real_fills(R):
    """real_fills is named in read() only, and dry() and load() compute nothing from the candles' prices."""
    tree = ast.parse(CUR[0])
    users = {f.name for f in tree.body if isinstance(f, ast.FunctionDef) for n in ast.walk(f)
             if isinstance(n, ast.Name) and n.id == "real_fills"}
    assert users == {"read"}
    d = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "dry")
    assert "candles" not in {n.id for n in ast.walk(d) if isinstance(n, ast.Name)}


TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
MUTATIONS = [
    ("fills from the week before", "R = P[1:] / P[:-1] - 1", "R = np.r_[np.zeros((1, 2)), P[1:-1] / P[:-2] - 1]"),
    ("no cost on trades", "cash = 1 - w[t].sum() - cost * traded[t]", "cash = 1 - w[t].sum()"),
    ("drift ignored", "held = end / total", "held = w[t]"),
    ("no final sale", "total *= 1 - cost * traded[T]", "pass"),
    ("cash earns nothing", "+ cash * (1 + rf[t])", "+ cash"),
    ("bill not taken off", "x[t] = total - 1 - rf[t]", "x[t] = total - 1"),
    ("the Monday's own rate", 'days.searchsorted(mondays, side="left") - 1', 'days.searchsorted(mondays, side="right") - 1'),
    ("bill as quoted", "return 365 * x / (360 - 91 * x) * 7 / 365", "return x * 7 / 365"),
    ("stale bill allowed", 'if ((mondays - days[i]) > pd.Timedelta("7D")).any()', "if False"),
    ("bill range unchecked", "if (x < -0.01).any() or (x > 0.20).any()", "if False"),
    ("decision price as fill", 'out.append(d["fill"]', 'out.append(d["decision"]'),
    ("unusable fill accepted", 'if not d["tradable"].all()', "if False"),
    ("last week a day short", 'mondays[-1] + pd.Timedelta("7D")', 'mondays[-1] + pd.Timedelta("6D")'),
    ("one scale for both coins", "f * (w.sum(0) / f.sum(0))", "f * (w.sum() / f.sum())"),
    ("comparison not scaled", "return w, f * (w.sum(0) / f.sum(0))", "return w, f"),
    ("shorter lag", "LAG, BLOCK, DRAWS, SEED, Z = 475, 365 / 7, 8, 8,", "LAG, BLOCK, DRAWS, SEED, Z = 475, 365 / 7, 4, 8,"),
    ("52 weeks a year", "475, 365 / 7,", "475, 52,"),
    ("no lag weights", "(1 - j / (LAG + 1)) * ", ""),
    ("90% interval", "[0.025, 0.975]", "[0.05, 0.95]"),
    ("inner lower end", "min(m - h, b[0])", "max(m - h, b[0])"),
    ("inner upper end", "max(m + h, b[1])", "min(m + h, b[1])"),
    ("single weeks, no blocks", "rng.random(draws) < 1.0 / block", "rng.random(draws) < 2.0"),
    ("propose on excess alone", 'if excess_stress["low"] > 0 and timing_stress["low"] > 0', 'if excess_stress["low"] > 0'),
    ("propose on timing alone", 'if excess_stress["low"] > 0 and timing_stress["low"] > 0', 'if timing_stress["low"] > 0'),
    ("stop on the mean", 'if excess_live["high"] < 0', 'if excess_live["low"] < 0'),
    ("timing at live cost", '"timing_stress": interval(xs - as_, idx)', '"timing_stress": interval(xl - al, idx)'),
    ("stress line at live cost", '"excess_stress": interval(xs, idx)', '"excess_stress": interval(xl, idx)'),
    ("comparison pays no stress", "as_, _ = weekly_excess(a, P, rf, stress)", "as_, _ = weekly_excess(a, P, rf, live)"),
    ("verdict uses live timing", 'main["excess_stress"], main["timing_stress"]), "main"', 'main["excess_stress"], main["excess_live"]), "main"'),
    ("read skips the lock", "    lock = check_lock()\n", "    lock = {'locked_at_commit': 'x'}\n"),
    ("bad fills accepted", "if not (np.isfinite(P).all() and (P > 0).all() and len(P) == len(w) + 1 == len(rf) + 1)", "if False"),
    ("coins swapped in secondary", "only[:, i] = w[:, i]", "only[:, 1 - i] = w[:, 1 - i]"),
    ("drawdown misses the start", "np.maximum.accumulate(np.r_[1.0, c])[1:]", "np.maximum.accumulate(c)"),
    ("gate: weeks", "if len(w) != WEEKS", "if False"),
    ("gate: ledger", "/ got - 1) > 1e-9", "/ got - 1) > 1e9"),
    ("gate: room", "if np.abs(w.mean(0) - a.mean(0)).max() > 1e-12", "if False"),
    ("gate: intervals", 'if not all(np.isfinite([v["low"]', 'if False and not all(np.isfinite([v["low"]'),
    ("gate: stress", 'if not (m["excess_stress"]["mean"] < m["excess_live"]["mean"])', "if False"),
    ("lock not needed", "if not lock_path.exists()", "if False"),
    ("sign-off not needed", 'if not str(lock.get("owner_signoff", "")).strip()', "if False"),
    ("changed files accepted", 'if lock.get("files", {}).get(f) != sha(root / f)]', "if False]"),
    ("draft not locked", '"reports/research/crypto_lab/L3_BOOK.json", "reports/research/crypto_lab/PREREG_L3.md"]', '"reports/research/crypto_lab/L3_BOOK.json"]'),
    ("second read allowed", "    if OUT.exists():\n        raise SystemExit(\"L3_READ", "    if False:\n        raise SystemExit(\"L3_READ"),
    ("unclean tree allowed", '    if git("status", "--porcelain"):', "    if False:"),
    ("failed gate exits 0", 'sys.exit(1 if res["gate_failures"] else 0)', "sys.exit(0)"),
    ("exit before the push", "    commit_push([OUT, NOTE], f\"Crypto", "    if res['gate_failures']:\n        sys.exit(1)\n    commit_push([OUT, NOTE], f\"Crypto"),
    ("dry run uses real fills", "    P = simulated_fills(np.random.default_rng(7), on, vol, (0.6, 0.6))", "    P = real_fills(_, mon)"),
]


def run(src, first_only=False):
    CUR[0] = src
    R, bad = module(src), []
    for t in TESTS:
        try:
            t(R)
        except (Exception, SystemExit) as e:  # noqa: BLE001  any failure counts, and is named
            bad.append(f"{t.__name__}: {type(e).__name__}: {str(e)[:110]}".replace("\n", " "))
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
                print(f"caught  {name:32s} {r[0][:90]}")
    print(f"{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations caught ({time.time() - t0:.0f} s)")
    sys.exit(1 if missed else 0)
