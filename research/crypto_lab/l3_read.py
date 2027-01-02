"""Crypto lab L3: the read (reports/research/crypto_lab/PREREG_L3.md).

    python3 -I -W ignore research/crypto_lab/l3_read.py --dry                  simulated prices only; writes L3_READ_DRY.json
    python3 -I -W ignore research/crypto_lab/l3_read.py --lock "<sign-off>"    writes LOCK_L3.json (owner's words, dated)
    python3 -I -W ignore research/crypto_lab/l3_read.py --read                 the one read; needs the lock

(with CRYPTO_DATA=/home/user/crypto_data). --dry uses the real calendar, positions and bill rates, but never the real fill prices:
real_fills() is called by --read alone, after the lock was checked. --read saves, commits and pushes its record first and exits
non-zero afterwards if the quality gate failed. It refuses to run twice. L3_COMMIT_TRAILER, if set, ends the commit message.
"""
import argparse
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REP = ROOT / "reports" / "research" / "crypto_lab"
_s = importlib.util.spec_from_file_location("l3_book", HERE / "l3_book.py")
BK = importlib.util.module_from_spec(_s)
sys.modules["l3_book"] = BK
_s.loader.exec_module(BK)
LD = BK.LD
InputDefect = LD.InputDefect

LOCK, OUT, NOTE = REP / "LOCK_L3.json", REP / "L3_READ.json", REP / "L3_READ.md"
DTB3 = ROOT / "research" / "multiasset" / "data" / "m1_20261215" / "fred" / "DTB3.csv"
LOCKED_FILES = ["research/crypto_lab/l3_read.py", "research/crypto_lab/l3_book.py", "research/crypto_lab/lab_data.py",
                "research/crypto_lab/test_l3_read.py", "research/multiasset/data/m1_20261215/fred/DTB3.csv",
                "reports/research/crypto_news/BINANCE_MANIFEST.json", "reports/research/crypto_lab/L3_COSTS.json",
                "reports/research/crypto_lab/L3_BOOK.json", "reports/research/crypto_lab/PREREG_L3.md"]
WEEKS, YEAR, LAG, BLOCK, DRAWS, SEED, Z = 475, 365 / 7, 8, 8, 10_000, 20261230, 1.959963984540054


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------- inputs
def bill_weekly(mondays, path=DTB3):
    """Each week's cash return: the last DTB3 rate dated before the Monday, bond-equivalent, times 7/365."""
    rows = [(r[0], float(r[1])) for r in list(csv.reader(open(path)))[1:] if r[1] not in ("", ".")]
    days = pd.to_datetime([r[0] for r in rows], utc=True)
    if not days.is_monotonic_increasing:
        raise InputDefect("DTB3 dates out of order")
    i = days.searchsorted(mondays, side="left") - 1
    if ((mondays - days[i]) > pd.Timedelta("7D")).any():
        raise InputDefect("DTB3: a Monday without a rate in the week before")
    x = np.array([rows[j][1] for j in i]) / 100
    if (x < -0.01).any() or (x > 0.20).any():
        raise InputDefect("DTB3: rate out of range")
    return 365 * x / (360 - 91 * x) * 7 / 365


def book_inputs(pos):
    """Target shares of the whole capital: L3's w, and the always-long comparison a with each coin's average equal to L3's."""
    w = np.stack([pos[s]["size"].to_numpy() * BK.SHARE for s in LD.SYMS], 1)
    f = np.stack([pos[s]["full"].to_numpy() * BK.SHARE for s in LD.SYMS], 1)
    return w, f * (w.sum(0) / f.sum(0))


def real_fills(candles, mondays):
    """Fill prices at every Monday and at the final sale, one row more than mondays. Called by --read only."""
    ix = mondays.append(pd.DatetimeIndex([mondays[-1] + pd.Timedelta("7D")]))
    out = []
    for s in LD.SYMS:
        d = LD.daily(candles[s], ix[0], ix[-1]).reindex(ix)
        if not d["tradable"].all():
            raise InputDefect(f"{s}: a Monday without a usable fill")
        out.append(d["fill"].to_numpy())
    return np.stack(out, 1)


# --------------------------------------------------------------------------------------------------------- accounting
def weekly_excess(w, P, rf, cost):
    """Weekly return above cash. w [T, 2]: target shares at each fill; P [T+1, 2]: fill prices; cost: share of the traded amount.
    Returns the T excess returns and the amount traded (share of capital) at each fill, the final sale included."""
    R = P[1:] / P[:-1] - 1
    T = len(w)
    x, traded = np.empty(T), np.empty(T + 1)
    held = np.zeros(w.shape[1])                                   # shares of capital just before the trade
    for t in range(T):
        traded[t] = np.abs(w[t] - held).sum()
        cash = 1 - w[t].sum() - cost * traded[t]
        end = w[t] * (1 + R[t])
        total = end.sum() + cash * (1 + rf[t])
        held = end / total
        if t == T - 1:
            traded[T] = held.sum()
            total *= 1 - cost * traded[T]
        x[t] = total - 1 - rf[t]
    return x, traded


def ledger(w, P, rf, cost):
    """The same book kept in dollars and coins, written separately: final value of $1 (used by the gate only)."""
    cash, coins = 1.0, [0.0] * w.shape[1]
    for t in range(len(w)):
        value = cash + sum(q * p for q, p in zip(coins, P[t]))
        for i, p in enumerate(P[t]):
            buy = w[t, i] * value - coins[i] * p
            cash -= buy + cost * abs(buy)
            coins[i] += buy / p
        cash *= 1 + rf[t]
    return cash + sum(q * p * (1 - cost) for q, p in zip(coins, P[-1]))


# ---------------------------------------------------------------------------------------------------------- inference
def boot_index(T, draws, block, seed):
    """Stationary bootstrap (Politis-Romano) indices, draws x T: a new block starts with probability 1/block."""
    rng = np.random.default_rng(seed)
    idx = np.empty((draws, T), dtype=np.int64)
    idx[:, 0] = rng.integers(T, size=draws)
    for t in range(1, T):
        new = rng.random(draws) < 1.0 / block
        idx[:, t] = np.where(new, rng.integers(T, size=draws), (idx[:, t - 1] + 1) % T)
    return idx


def interval(x, idx):
    """Annual mean and the outer ends of the Newey-West and bootstrap 95% intervals."""
    x = np.asarray(x, float)
    T, m = len(x), x.mean()
    e = x - m
    v = e @ e / T
    for j in range(1, LAG + 1):
        v += 2 * (1 - j / (LAG + 1)) * (e[j:] @ e[:-j]) / T
    h = Z * np.sqrt(v / T)
    b = np.quantile(x[idx].mean(axis=1), [0.025, 0.975])
    return {"mean": m * YEAR, "low": min(m - h, b[0]) * YEAR, "high": max(m + h, b[1]) * YEAR,
            "newey_west": [(m - h) * YEAR, (m + h) * YEAR], "bootstrap": [b[0] * YEAR, b[1] * YEAR]}


def verdict(excess_live, excess_stress, timing_stress):
    if excess_live["high"] < 0:
        return "stop"
    if excess_stress["low"] > 0 and timing_stress["low"] > 0:
        return "propose"
    return "measurement only"


def describe(x):
    c = np.cumprod(1 + x)
    peak = np.maximum.accumulate(np.r_[1.0, c])[1:]
    sd = x.std(ddof=1) * np.sqrt(YEAR)
    return {"weeks": len(x), "annual_excess": x.mean() * YEAR, "volatility": sd,
            "sharpe": x.mean() * YEAR / sd if sd > 0 else None, "worst_drawdown": float((c / peak - 1).min())}


def analyse(w, a, P, rf, live, stress, idx, mondays=None):
    """Everything the read reports. Costs as fractions per side."""
    if not (np.isfinite(P).all() and (P > 0).all() and len(P) == len(w) + 1 == len(rf) + 1):
        raise InputDefect("fill prices missing, not positive or not one more than the weeks")
    xl, tr = weekly_excess(w, P, rf, live)
    xs, _ = weekly_excess(w, P, rf, stress)
    al, tra = weekly_excess(a, P, rf, live)
    as_, _ = weekly_excess(a, P, rf, stress)
    main = {"excess_live": interval(xl, idx), "excess_stress": interval(xs, idx),
            "timing_live": interval(xl - al, idx), "timing_stress": interval(xs - as_, idx)}
    res = {"verdict": verdict(main["excess_live"], main["excess_stress"], main["timing_stress"]), "main": main,
           "traded_per_year": {"L3": tr.sum() / len(w) * YEAR, "always_long": tra.sum() / len(w) * YEAR}}
    if mondays is not None:
        sec = {"L3": describe(xl), "always_long_same_room": describe(al), "timing_difference_live": describe(xl - al)}
        for i, s in enumerate(LD.SYMS):
            only = np.zeros_like(w)
            only[:, i] = w[:, i]
            sec[f"L3 {s} alone (share of whole capital)"] = describe(weekly_excess(only, P, rf, live)[0])
        late = np.asarray(mondays >= pd.Timestamp("2019-01-01", tz="UTC"))
        sec["from_2019"] = {"L3": describe(xl[late]), "timing_difference_live": describe((xl - al)[late])}
        yr = np.asarray(mondays.year)
        sec["by_year"] = {str(y): {"weeks": int((yr == y).sum()), "L3_sum_of_excess": float(xl[yr == y].sum()),
                                   "always_long_sum_of_excess": float(al[yr == y].sum())} for y in np.unique(yr)}
        res["secondary_no_decision"] = sec
        res["weekly"] = {"monday": [str(m.date()) for m in mondays], "L3_excess_live": xl.tolist(),
                         "always_long_excess_live": al.tolist()}
    return res


# ------------------------------------------------------------------------------------------------- dry run: simulation
SCENARIOS = {"no drift": (0.0, 0.0), "crypto rises, no timing": (0.6, 0.6), "rises only when on": (1.0, 0.0),
             "falls when on": (-1.2, 0.0)}


def simulated_fills(rng, on, vol, drift, rho=0.83, df=4):
    """Fill prices from random weekly returns: fat tails, the measured past volatility, drift (a year) by on / off."""
    T = len(on)
    z = rng.standard_normal((T, 2)) / np.sqrt(rng.chisquare(df, (T, 1)) / df) * np.sqrt((df - 2) / df)
    z[:, 1] = rho * z[:, 0] + np.sqrt(1 - rho ** 2) * z[:, 1]
    r = np.where(on, drift[0], drift[1]) / YEAR + z * vol / np.sqrt(YEAR)
    return np.r_[np.ones((1, 2)), np.cumprod(1 + np.maximum(r, -0.9), axis=0)]


def _sim(job):
    seed, drift, w, a, on, vol, rf, live, stress = job
    idx = boot_index(len(w), 1000, BLOCK, SEED)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(100):
        r = analyse(w, a, simulated_fills(rng, on, vol, drift), rf, live, stress, idx)
        out.append((r["verdict"], r["main"]["excess_stress"]["low"] > 0, r["main"]["timing_stress"]["low"] > 0))
    return out


def load():
    costs = json.load(open(REP / "L3_COSTS.json"))
    if not costs["passed"]:
        raise InputDefect("cost measurement did not pass")
    with ProcessPoolExecutor(4) as pool:
        candles = {s: LD.load(s, pool=pool) for s in LD.SYMS}
    pos, R = BK.positions(candles)
    rec = json.load(open(REP / "L3_BOOK.json"))
    live, stress = costs["h_L_round_trip_bp"] / 2, costs["h_R_round_trip_bp"] / 2
    now = json.loads(json.dumps(BK.summary(pos, R, live, stress)))
    diff = [k for k in now if now[k] != rec[k]]
    if diff:
        raise InputDefect(f"positions differ from L3_BOOK.json: {diff}")
    return candles, pos, live / 1e4, stress / 1e4


def dry():
    t0 = time.time()
    _, pos, live, stress = load()
    mon = pos[LD.SYMS[0]].index
    w, a = book_inputs(pos)
    rf = bill_weekly(mon)
    on = np.stack([pos[s]["on"].to_numpy() for s in LD.SYMS], 1)
    vol = np.stack([pos[s]["vol"].to_numpy() for s in LD.SYMS], 1)
    res = {"note": "simulated prices only; the real fill prices were not used", "weeks": len(mon), "scenarios": {}}
    jobs = [(1000 * i + b, d, w, a, on, vol, rf, live, stress) for i, d in enumerate(SCENARIOS.values()) for b in range(10)]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(_sim, jobs))
    for i, name in enumerate(SCENARIOS):
        r = [x for g in got[10 * i:10 * i + 10] for x in g]
        res["scenarios"][name] = {"runs": len(r), "drift_on_off": SCENARIOS[name], **{
            v: round(sum(x[0] == v for x in r) / len(r), 3) for v in ("stop", "propose", "measurement only")},
            "excess condition met": round(sum(x[1] for x in r) / len(r), 3),
            "timing condition met": round(sum(x[2] for x in r) / len(r), 3)}
    P = simulated_fills(np.random.default_rng(7), on, vol, (0.6, 0.6))
    full = analyse(w, a, P, rf, live, stress, boot_index(len(w), DRAWS, BLOCK, SEED), mon)
    res["gate_on_one_simulated_run"] = gate(full, w, a, P, rf, live, stress)
    res["code_sha256"], res["seconds"] = sha(__file__), round(time.time() - t0, 1)
    (REP / "L3_READ_DRY.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(1 if res["gate_on_one_simulated_run"] else 0)


# ------------------------------------------------------------------------------------------------------ lock and read
def gate(res, w, a, P, rf, live, stress):
    """Reasons to distrust the record (empty if none). Rule 9: checked after saving."""
    bad = []
    if len(w) != WEEKS:
        bad.append(f"{len(w)} weeks, expected {WEEKS}")
    for name, x, c in (("L3", w, live), ("always-long", a, live), ("L3 stress", w, stress)):
        got = np.prod(1 + weekly_excess(x, P, rf, c)[0] + rf)
        if abs(ledger(x, P, rf, c) / got - 1) > 1e-9:
            bad.append(f"{name}: the dollar ledger disagrees with the weekly returns")
    if np.abs(w.mean(0) - a.mean(0)).max() > 1e-12:
        bad.append("the comparison does not have L3's average position")
    m = res["main"]
    if not all(np.isfinite([v["low"], v["mean"], v["high"]]).all() and v["low"] < v["mean"] < v["high"] for v in m.values()):
        bad.append("an interval is not finite or does not contain its mean")
    if not (m["excess_stress"]["mean"] < m["excess_live"]["mean"]):
        bad.append("stress costs do not lower the result")
    return bad


def check_lock(lock_path=LOCK, root=ROOT):
    if not lock_path.exists():
        raise SystemExit(f"{lock_path.name} does not exist: the read runs only after the owner's lock")
    lock = json.loads(lock_path.read_text())
    if not str(lock.get("owner_signoff", "")).strip():
        raise SystemExit("the lock has no owner sign-off")
    bad = [f for f in LOCKED_FILES if lock.get("files", {}).get(f) != sha(root / f)]
    if bad:
        raise SystemExit(f"lock mismatch: {bad} changed since the lock. The read does not run.")
    return lock


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def write_lock(signoff):
    if LOCK.exists():
        raise SystemExit("LOCK_L3.json exists; a lock is not overwritten")
    if not signoff.strip():
        raise SystemExit("the owner's sign-off is required")
    if git("status", "--porcelain", "--", *LOCKED_FILES):
        raise SystemExit("a file to lock is not committed")
    LOCK.write_text(json.dumps({"read": "L3, long-flat weekly momentum on BTC and ETH, 2017-09-18 - 2026-10-26 (PREREG_L3.md)",
                                "locked_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "locked_at_commit": git("rev-parse", "HEAD"), "owner_signoff": signoff, "counts_in_N": False,
                                "N": 97, "files": {f: sha(ROOT / f) for f in LOCKED_FILES}}, indent=1) + "\n")
    print(LOCK.read_text())


def commit_push(paths, message):
    trailer = os.environ.get("L3_COMMIT_TRAILER", "")
    git("add", *map(str, paths))
    git("commit", "-q", "-m", message + ("\n\n" + trailer if trailer else ""))
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    for i in range(4):
        if subprocess.run(["git", "push", "-q", "-u", "origin", branch], cwd=ROOT).returncode == 0:
            return
        time.sleep(2 ** (i + 1))
    raise SystemExit("push failed after 4 tries: the record is committed locally only")


def note(res):
    pc = lambda v: f"{100 * v:+.1f}%"
    m = res["main"]
    L = ["# L3: result of the read", "", f"Verdict by the locked rule: **{res['verdict']}**. Quality gate: "
         f"{'passed' if not res['gate_failures'] else 'FAILED: ' + '; '.join(res['gate_failures'])}.", "",
         "| a year | mean | 95% interval |", "|---|---|---|"]
    for k, lab in (("excess_live", "L3 above cash, live cost"), ("excess_stress", "L3 above cash, stress cost"),
                   ("timing_live", "L3 minus always-long, live cost"), ("timing_stress", "L3 minus always-long, stress cost")):
        L.append(f"| {lab} | {pc(m[k]['mean'])} | {pc(m[k]['low'])} to {pc(m[k]['high'])} |")
    return "\n".join(L + ["", "Written by `l3_read.py --read`; all numbers in `L3_READ.json`."]) + "\n"


def read():
    lock = check_lock()
    if OUT.exists():
        raise SystemExit("L3_READ.json exists: the read was already run")
    if git("status", "--porcelain"):
        raise SystemExit("the working tree is not clean")
    candles, pos, live, stress = load()
    mon = pos[LD.SYMS[0]].index
    w, a = book_inputs(pos)
    rf = bill_weekly(mon)
    P = real_fills(candles, mon)
    res = analyse(w, a, P, rf, live, stress, boot_index(len(w), DRAWS, BLOCK, SEED), mon)
    res["gate_failures"] = gate(res, w, a, P, rf, live, stress)
    res["cost_per_side"] = {"live": live, "stress": stress}
    res["lock_sha256"], res["locked_at_commit"] = sha(LOCK), lock["locked_at_commit"]
    res["read_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    NOTE.write_text(note(res))
    commit_push([OUT, NOTE], f"Crypto lab L3: locked read, verdict {res['verdict']}")
    print(note(res))
    sys.exit(1 if res["gate_failures"] else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--read", action="store_true")
    g.add_argument("--lock", metavar="SIGNOFF")
    o = ap.parse_args()
    dry() if o.dry else read() if o.read else write_lock(o.lock)
