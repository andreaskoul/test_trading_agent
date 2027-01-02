"""Crypto lab L3: the forward record, no capital (reports/research/crypto_lab/PREREG_L3_FORWARD.md).

    python3 -I research/crypto_lab/l3_forward.py --record       every Monday, 00:10 - 24:00 UTC; standard library only, no key
    python3 -I research/crypto_lab/l3_forward.py --status       which Mondays are recorded or missed; shows no return
    python3 -I -W ignore research/crypto_lab/l3_forward.py --review      once a year from January 2028 (numpy, pandas, scipy)

Each record holds the positions and prices of one Monday, is written once, names the sha256 of the record before it, and is committed
and pushed before any failure is reported. A Monday not recorded by 24:00 UTC is missed and is never filled in later: the book then
simply holds its coins until the next record. L3_COMMIT_TRAILER, if set, ends the commit message.

Two places can write (Amendment 1): the Mac runner keeps the records on `research-data`, this repository's research branch keeps a copy.
    --folder PATH        write there and leave git to the caller (the runner)
    --also BRANCH:PATH   first copy the records that only the other place has, so that both continue one chain
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REP = ROOT / "reports" / "research" / "crypto_lab"
DIR, LOCK = REP / "l3_forward", REP / "L3_FORWARD_LOCK.json"
LOCKED_FILES = ["research/crypto_lab/l3_forward.py", "research/crypto_lab/l3_read.py", "research/crypto_lab/l3_book.py",
                "reports/research/crypto_lab/L3_COSTS.json", "reports/research/crypto_lab/PREREG_L3_FORWARD.md"]
API = "https://data.alpaca.markets/v1beta3/crypto/us/"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
PAIRS = {"BTCUSDT": "BTC/USD", "ETHUSDT": "ETH/USD"}                 # the locked book's names -> Alpaca's
FIRST, FIRST_REVIEW = dt.date(2027, 1, 4), 2028
VOL_H, LOOKBACK_H, TARGET, CAP, MIN_FRESH, MAX_JUMP, MAX_FILL_MIN = 720, 28 * 24, 0.20, 1.0, 0.9, 0.35, 60
READY_MIN, QUOTE_S, BILL_MAX_AGE = 10, 120, 7
UTC, H = dt.timezone.utc, dt.timedelta(hours=1)


class InputDefect(Exception):
    pass


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------- download
def fetch(url):
    """FRED never answers a client named "research-client" (seen 2027-01-02) and accepts Python's own name, so none is set."""
    for k in range(4):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return r.read().decode()
        except Exception as e:  # noqa: BLE001  retried, then raised
            err = e
            time.sleep(2 ** k)
    raise InputDefect(f"{url.split('?')[0]}: {err}")


def pages(path, key, pair, **q):
    out = []
    while True:
        r = json.loads(fetch(API + path + "?" + urllib.parse.urlencode({**q, "symbols": pair, "limit": 10000, "sort": "asc"})))
        out += r[key].get(pair, [])
        if not r.get("next_page_token"):
            return out
        q["page_token"] = r["next_page_token"]


def download(T):
    """Everything one record needs, as the sources returned it (bars and quotes cut to the fields used)."""
    raw = {}
    for s, pair in PAIRS.items():
        h = pages("bars", "bars", pair, timeframe="1Hour", start=iso(T - (VOL_H + 1) * H), end=iso(T - H))
        m = pages("bars", "bars", pair, timeframe="1Min", start=iso(T), end=iso(T + dt.timedelta(minutes=READY_MIN - 2)))
        raw[s] = {"hour": [[b["t"], b["c"]] for b in h], "minute": [[b["t"], b["c"], b["n"]] for b in m]}
        try:
            before = json.loads(fetch(API + "quotes?" + urllib.parse.urlencode(
                {"symbols": pair, "start": iso(T - H / 2), "end": iso(T - dt.timedelta(seconds=1)), "limit": 1, "sort": "desc"})))
            q = before["quotes"].get(pair, []) + pages("quotes", "quotes", pair, start=iso(T), end=iso(T + dt.timedelta(seconds=QUOTE_S)))
            raw[s]["quotes"] = [[x["t"], x["bp"], x["ap"]] for x in q]
        except (InputDefect, KeyError) as e:
            raw[s]["quotes"] = f"failed: {e}"
    try:
        raw["DTB3"] = fetch(FRED + "?id=DTB3&cosd=" + str((T - dt.timedelta(days=30)).date()))
    except InputDefect as e:
        raw["DTB3"] = f"failed: {e}"
    return raw


# ------------------------------------------------------------------------------------------------------------- the rule
def when(text):
    return dt.datetime.fromisoformat(text.split(".")[0].rstrip("Z") + "+00:00")


def position(hour, T):
    """Signal, volatility and size of one coin from hourly closes. The price at an hour is the close of the bar that ended then,
    or the last earlier one if that hour is missing."""
    close = {}
    for t, c in hour:
        e = when(t) + H
        if when(t).minute or when(t).second or e in close or not (isinstance(c, (int, float)) and c > 0 and math.isfinite(c)):
            raise InputDefect(f"hourly bar {t}: off the hour, twice or without a price")
        if e > T:
            raise InputDefect(f"hourly bar {t} ends after the decision")
        close[e] = float(c)
    grid = [T - H * (VOL_H - i) for i in range(VOL_H + 1)]
    fresh = sum(g in close for g in grid) / len(grid)
    if fresh < MIN_FRESH:
        raise InputDefect(f"only {fresh:.1%} of the hours have a price")
    if T not in close and T - H not in close:
        raise InputDefect("no price in the last two hours before the decision")
    then = T - LOOKBACK_H * H
    if then not in close and then - H not in close:
        raise InputDefect("no price 28 days before the decision")
    p, last = [], close.get(grid[0], close[min(close)])
    for g in grid:
        last = close.get(g, last)
        p.append(last)
    r = [math.log(b / a) for a, b in zip(p, p[1:])]
    if max(map(abs, r)) > MAX_JUMP:
        raise InputDefect(f"an hourly move of {max(map(abs, r)):.0%}")
    vol = math.sqrt(sum(x * x for x in r) * 365 * 24 / VOL_H)
    if not vol > 0:
        raise InputDefect("prices do not move")
    now, old = p[-1], p[-1 - LOOKBACK_H]
    full = min(CAP, TARGET / vol)
    return {"decision_price": now, "price_28d_earlier": old, "on": now > old, "vol": vol, "full": full,
            "size": full if now > old else 0.0, "fresh_hours": round(fresh, 4)}


def fill(minute, T):
    """Close of the first minute bar opened at or after T."""
    if not minute or not T <= when(minute[0][0]) <= T + dt.timedelta(minutes=MAX_FILL_MIN) or not minute[0][1] > 0:
        raise InputDefect("no minute bar after the decision")
    return {"fill_price": float(minute[0][1]), "fill_bar": minute[0][0]}


def half_spread(quotes, T):
    """Time-weighted half-spread in bp of the middle over the first two minutes, or None under 60 s of valid quotes."""
    if isinstance(quotes, str):
        return None
    end = T + dt.timedelta(seconds=QUOTE_S)
    sec = lambda t: max(0.0, (when(t) - T).total_seconds() + float("0." + (t.rstrip("Z").split(".") + ["0"])[1]))
    t = [0.0 if when(x[0]) < T else sec(x[0]) for x in quotes] + [(end - T).total_seconds()]
    tot = dur = 0.0
    for (_, b, a), t0, t1 in zip(quotes, t, t[1:]):
        if b > 0 and a >= b and t1 > t0:
            tot, dur = tot + (a - b) / (a + b) * 1e4 * (t1 - t0), dur + t1 - t0
    return round(tot / dur, 3) if dur >= QUOTE_S / 2 else None


def bill(text, T):
    """The last DTB3 rate published by now and dated before the Monday: [date, percent], or None."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or rows[0] != ["observation_date", "DTB3"]:
        return None
    ok = [(d, float(v)) for d, v in rows[1:] if v not in ("", ".") and d < str(T.date())]
    if not ok or (T.date() - dt.date.fromisoformat(ok[-1][0])).days > BILL_MAX_AGE or not -1 < ok[-1][1] < 20:
        return None
    return list(ok[-1])


def build(raw, T, now, prev):
    """The record and its problems. A missing price stops here (no record); a missing bill rate or spread does not."""
    rec = {"monday": str(T.date()), "written_utc": iso(now), "capital": 0, "source": "Alpaca public crypto bars (US), FRED DTB3",
           "coins": {s: {**position(raw[s]["hour"], T), **fill(raw[s]["minute"], T), "half_spread_bp": half_spread(raw[s]["quotes"], T)}
                     for s in PAIRS}, "bill": bill(raw["DTB3"], T), "previous_record_sha256": prev}
    rec["target_share_of_capital"] = {s: c["size"] / 2 for s, c in rec["coins"].items()}
    bad = [] if rec["bill"] else ["no usable bill rate"]
    bad += [f"{s}: no usable quotes" for s, c in rec["coins"].items() if c["half_spread_bp"] is None]
    rec["problems"] = bad
    return rec


# ------------------------------------------------------------------------------------------------------------- the files
def check_lock(lock=LOCK, root=ROOT):
    if not lock.exists():
        raise SystemExit("L3_FORWARD_LOCK.json is missing")
    d = json.loads(lock.read_text())
    bad = [f for f in LOCKED_FILES if d["files"].get(f) != sha(root / f)]
    if bad or not d.get("owner"):
        raise SystemExit(f"changed since the registration: {bad}. Nothing is recorded; a change needs a dated amendment.")
    return d


def other_place(spec, folder):
    """Copy into `folder` the records that only the other place has. Two different versions of one file stop the run."""
    branch, path = spec.split(":")
    r = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}"], cwd=ROOT, capture_output=True)
    if r.returncode == 2:
        return []                                                        # the branch does not exist
    if r.returncode:
        raise SystemExit(f"cannot reach {branch}: nothing is recorded, because it may hold a record already")
    shallow = ["--depth", "1"] if git("rev-parse", "--is-shallow-repository") == "true" else []
    git("fetch", "-q", *shallow, "origin", f"+refs/heads/{branch}:refs/l3/other")
    new = []
    for f in git("ls-tree", "-r", "--name-only", "refs/l3/other", "--", path + "/").split():
        data = subprocess.run(["git", "show", f"refs/l3/other:{f}"], cwd=ROOT, check=True, capture_output=True).stdout
        mine = folder / f[len(path) + 1:]
        if not mine.exists():
            mine.parent.mkdir(parents=True, exist_ok=True)
            mine.write_bytes(data)
            new.append(mine)
        elif mine.read_bytes() != data:
            raise SystemExit(f"{mine.name}: two different versions, here and on {branch}")
    return new


def records(folder=None):
    """All records in order, with the chain of hashes checked."""
    out, prev = [], None
    for f in sorted((folder or DIR).glob("20??-??-??.json")):
        r = json.loads(f.read_text())
        if r["monday"] != f.stem or r["previous_record_sha256"] != prev:
            raise SystemExit(f"{f.name}: the chain of records is broken")
        if dt.date.fromisoformat(f.stem).weekday() or r["written_utc"][:10] != f.stem:
            raise SystemExit(f"{f.name}: not written on its own Monday")
        prev = sha(f)
        out.append(r)
    return out, prev


def expected(today):
    return [FIRST + dt.timedelta(days=7 * i) for i in range(max(0, (today - FIRST).days // 7 + 1))]


def missed(recs, today):
    have = {r["monday"] for r in recs}
    return [str(d) for d in expected(today) if str(d) not in have and d < today]


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def commit_push(paths, message):
    trailer = os.environ.get("L3_COMMIT_TRAILER", "")
    if git("rev-parse", "--abbrev-ref", "HEAD") in ("main", "HEAD"):
        raise SystemExit("not on a research branch: nothing is committed (use --folder on main)")
    git("add", *map(str, paths))
    if git("diff", "--cached", "--name-only", "--", *map(str, paths)):
        git("commit", "-q", "-m", message + ("\n\n" + trailer if trailer else ""), "--", *map(str, paths))
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    for i in range(4):
        if subprocess.run(["git", "push", "-q", "-u", "origin", branch], cwd=ROOT).returncode == 0:
            return
        time.sleep(2 ** (i + 1))
    raise SystemExit("push failed after 4 tries: the record is committed locally only")


def line(rec):
    f = lambda s, n: f"{n} {'on' if rec['coins'][s]['on'] else 'off'}, {100 * rec['target_share_of_capital'][s]:.1f}% of capital"
    return f"{rec['monday']}: {f('BTCUSDT', 'BTC')}; {f('ETHUSDT', 'ETH')}"


def record(now=None, folder=None, also=None):
    now = now or dt.datetime.now(UTC)
    check_lock()
    T = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if T.weekday() or T.date() < FIRST or now < T + dt.timedelta(minutes=READY_MIN):
        raise SystemExit(f"{iso(now)}: a record is written only on a Monday from 00:{READY_MIN} UTC, first on {FIRST}")
    home = folder or DIR
    copied = other_place(also, home) if also else []
    recs, prev = records(home)
    out, rawf = home / f"{T.date()}.json", home / "raw" / f"{T.date()}.json.gz"
    if out.exists():
        rec = recs[-1]
        print("already recorded; nothing new is written")
    else:
        raw = download(T)
        rec = build(raw, T, dt.datetime.now(UTC), prev)
        if rec["written_utc"][:10] != rec["monday"]:
            raise SystemExit("the Monday ended before the record was ready: missed")
        rawf.parent.mkdir(parents=True, exist_ok=True)
        rawf.write_bytes(gzip.compress(json.dumps(raw, separators=(",", ":")).encode(), mtime=0))
        rec["raw_sha256"] = sha(rawf)
        out.write_text(json.dumps(rec, indent=1) + "\n")
    if not folder:
        commit_push([out, rawf, *copied], f"Crypto lab L3 forward record {T.date()} (no capital)")
    recs, _ = records(home)
    gone = missed(recs, T.date())
    print(line(rec))
    print(f"records: {len(recs)}; missed Mondays: {gone or 'none'}; problems: {rec['problems'] or 'none'}")
    sys.exit(1 if rec["problems"] else 0)


def status():
    check_lock()
    recs, _ = records()
    for r in recs[-5:]:
        print(line(r))
    print(f"records: {len(recs)}; missed Mondays: {missed(recs, dt.datetime.now(UTC).date()) or 'none'}")


# ------------------------------------------------------------------------------------------------------------- the review
def reader():
    import importlib.util
    spec = importlib.util.spec_from_file_location("l3_read", HERE / "l3_read.py")
    R = importlib.util.module_from_spec(spec)
    sys.modules["l3_read"] = R
    spec.loader.exec_module(R)
    return R


def review_inputs(recs, R):
    """One row per record but the last, whose fill only closes the book. A missed Monday makes a longer row: same coins, more cash days."""
    import numpy as np
    day = [dt.date.fromisoformat(r["monday"]) for r in recs]
    gap = np.array([(b - a).days / 7 for a, b in zip(day, day[1:])])
    g = lambda k: np.array([[r["coins"][s][k] for s in PAIRS] for r in recs], float)
    w, f, P = g("size")[:-1] / 2, g("full")[:-1] / 2, g("fill_price")
    a = f * np.divide(w.sum(0), f.sum(0))
    if any(r["bill"] is None for r in recs[:-1]):
        raise SystemExit("a record has no bill rate: add it by a dated amendment first")
    x = np.array([r["bill"][1] for r in recs[:-1]]) / 100
    rf = 365 * x / (360 - 91 * x) * 7 / 365 * gap
    R.YEAR = 365 / 7 * len(gap) / gap.sum()                             # rows a year, when some rows are longer than a week
    return w, a, P, rf, gap


def review(now=None):
    import numpy as np
    now = now or dt.datetime.now(UTC)
    check_lock()
    if now.year < FIRST_REVIEW:
        raise SystemExit(f"the first review is in January {FIRST_REVIEW}; no return is computed before it")
    out = REP / f"L3_FORWARD_REVIEW_{now.year}.json"
    if out.exists():
        raise SystemExit(f"{out.name} exists: one review a year")
    recs, last = records()
    R = reader()
    c = json.loads((REP / "L3_COSTS.json").read_text())
    live, stress = c["h_L_round_trip_bp"] / 2e4, c["h_R_round_trip_bp"] / 2e4
    w, a, P, rf, gap = review_inputs(recs, R)
    res = R.analyse(w, a, P, rf, live, stress, R.boot_index(len(w), R.DRAWS, R.BLOCK, R.SEED))
    res.pop("verdict")                                                   # a review describes; it has no verdict
    gone = missed(recs, now.date())
    hs = [r["coins"][s]["half_spread_bp"] for r in recs for s in PAIRS if r["coins"][s]["half_spread_bp"] is not None]
    bad = [n for n, x in (("L3", w), ("always-long", a)) if abs(R.ledger(x, P, rf, live) / np.prod(1 + R.weekly_excess(x, P, rf, live)[0] + rf) - 1) > 1e-9]
    res.update({"first": recs[0]["monday"], "last": recs[-1]["monday"], "weeks": float(gap.sum()), "records": len(recs),
                "missed_mondays": gone, "L3": R.describe(R.weekly_excess(w, P, rf, live)[0]), "mean_half_spread_bp": float(np.mean(hs)),
                "last_record_sha256": last, "gate_failures": [f"{n}: ledger disagrees" for n in bad]
                + ([f"{len(gone)} missed Mondays, over 5%"] if len(gone) > 0.05 * len(expected(now.date())) else [])})
    out.write_text(json.dumps(res, indent=1) + "\n")
    commit_push([out], f"Crypto lab L3 forward review {now.year}")
    print(json.dumps(res, indent=1))
    sys.exit(1 if res["gate_failures"] else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for k in ("record", "status", "review"):
        g.add_argument(f"--{k}", action="store_true")
    ap.add_argument("--folder", type=Path)
    ap.add_argument("--also", metavar="BRANCH:PATH")
    o = ap.parse_args()
    record(folder=o.folder and o.folder.resolve(), also=o.also) if o.record else review() if o.review else status()
