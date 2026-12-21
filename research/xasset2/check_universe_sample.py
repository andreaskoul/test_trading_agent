"""xa-2 §6.1 inspection (CLAUDE.md rule 11): recompute a sample of universe_<last>.json from the raw 1d zip files with an
independent reader (csv module, no pandas, no code from universe.py), and compare.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/check_universe_sample.py [universe json]

Checks, each printed with both values and exits non-zero on any mismatch:
  1. the median daily quote volume of every universe member in a sample of months (30 days before m);
  2. the statistic recorded for every rule-4' exclusion (log ratio range, correlation or beta), and for every rule-3'
     memory exclusion (sd ratio to BTC), recomputed on the 60 days before m;
  3. that no member of any month's universe has a zero-trade day in the 30 days before m counted as a bar;
  4. that every member of every month's universe has a traded daily bar on the day before m (rule 2', A6).
"""
import csv
import io
import json
import math
import os
import statistics
import sys
import zipfile
from datetime import datetime, timedelta, timezone

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
SAMPLE_MONTHS = ["2018-11", "2020-04", "2021-05", "2022-06", "2023-09", "2024-12"]
_cache = {}


def month_list(a, b):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def bars(sym, months):
    """day (date) -> (close, quote volume) for rows with at least one trade."""
    out = {}
    for m in months:
        key = (sym, m)
        if key not in _cache:
            p = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1d", f"{sym}-1d-{m}.zip")
            rows = {}
            if os.path.exists(p):
                with zipfile.ZipFile(p) as z:
                    text = z.read(z.namelist()[0]).decode()
                for r in csv.reader(io.StringIO(text)):
                    if int(r[8]) == 0:
                        continue
                    t = int(r[0])
                    t = t // 1000 if t > 10 ** 14 else t
                    rows[datetime.fromtimestamp(t / 1000, tz=timezone.utc).date()] = (float(r[4]), float(r[7]))
            _cache[key] = rows
        out.update(_cache[key])
    return out


def window(start, days):
    return [start - timedelta(days=k) for k in range(days, 0, -1)]


def series(sym, start, days, since=None):
    d0 = start - timedelta(days=days)
    b = bars(sym, month_list(f"{d0.year:04d}-{d0.month:02d}", f"{start.year:04d}-{start.month:02d}"))
    return {d: v for d, v in b.items() if d0 <= d < start and (since is None or d >= since)}


def logret(s, since=None):
    days = sorted(s)
    return {d: math.log(s[d][0] / s[p][0]) for p, d in zip(days, days[1:])
            if (d - p).days == 1 and (since is None or p >= since)}


def corr_beta(a, b):
    k = sorted(set(a) & set(b))
    x, y = [a[d] for d in k], [b[d] for d in k]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
    sxx = sum((u - mx) ** 2 for u in x)
    syy = sum((v - my) ** 2 for v in y)
    return sxy / math.sqrt(sxx * syy), sxy / syy, len(k)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "xasset2", "universe_2024-12.json")
    u = json.load(open(path))
    recs = {r["month"]: r for r in u["months"]}
    bad, n = [], 0
    for m in SAMPLE_MONTHS:                                          # 1. median quote volumes
        start = datetime.strptime(m + "-01", "%Y-%m-%d").date()
        for s in u["universe"][m]:
            q = [v[1] for v in series(s, start, 30).values()]
            got, want = statistics.median(q), recs[m]["median_qv"][s]
            n += 1
            if abs(got - want) > 1e-9 * max(1.0, abs(want)):
                bad.append(f"{m} {s} median qv {got} vs {want}")
    print(f"1. median quote volume: {n} member-months recomputed, {len(bad)} mismatches")
    k = len(bad)
    for m, r in sorted(recs.items()):                                # 2. recorded statistics of the exclusions
        start = datetime.strptime(m + "-01", "%Y-%m-%d").date()
        for s, (o, kind, stat, c) in r["duplicate"].items():
            if kind == "claim":                                      # closes on the 60 days before m
                a, b = series(s, start, 60), series(o, start, 60)
                days = sorted(set(a) & set(b))
                lr = [math.log(a[d][0] / b[d][0]) for d in days]
                got = max(lr) - min(lr)
            else:                                                    # returns dated on the 60 days (61 closes)
                cc, be, _ = corr_beta(logret(series(s, start, 61)), logret(series(o, start, 61)))
                got = cc if kind == "inverse" else be
            n += 1
            if abs(got - stat) > 6e-5:                               # the record rounds to 4 decimals
                bad.append(f"{m} {s} {kind} on {o}: {got:.5f} vs {stat}")
        for s, (last_fail, ratio, qv) in r["peg_memory"].items():
            a, b = logret(series(s, start, 61)), logret(series("BTCUSDT", start, 61))
            got = statistics.stdev(a.values()) / statistics.stdev(b.values())
            n += 1
            if abs(got - ratio) > 6e-5:
                bad.append(f"{m} {s} peg memory sd ratio {got:.5f} vs {ratio}")
    print(f"2. exclusion statistics: recomputed, {len(bad) - k} mismatches")
    k = len(bad)
    zero, nolast = 0, 0                                              # 3. zero-trade rows never counted
    for m, members in u["universe"].items():                         # 4. a traded bar on the day before m (A6)
        start = datetime.strptime(m + "-01", "%Y-%m-%d").date()
        for s in members:
            d0 = start - timedelta(days=30)
            last_ok = False
            for mm in month_list(f"{d0.year:04d}-{d0.month:02d}", m):
                p = os.path.join(ROOT, "binance", "spot", "monthly", "klines", s, "1d", f"{s}-1d-{mm}.zip")
                if not os.path.exists(p):
                    continue
                with zipfile.ZipFile(p) as z:
                    for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
                        t = int(r[0])
                        t = t // 1000 if t > 10 ** 14 else t
                        dd = datetime.fromtimestamp(t / 1000, tz=timezone.utc).date()
                        if d0 <= dd < start and int(r[8]) == 0:
                            zero += 1
                            bad.append(f"{m} {s} zero-trade day {dd} inside the coverage window")
                        if dd == start - timedelta(days=1) and int(r[8]) >= 1:
                            last_ok = True
            n += 1
            if not last_ok:
                nolast += 1
                bad.append(f"{m} {s} no traded bar on {start - timedelta(days=1)}")
    print(f"3. zero-trade days inside a member's coverage window: {zero}")
    print(f"4. members without a traded bar on the day before their month: {nolast}")
    for b in bad[:20]:
        print("  MISMATCH", b)
    print("RESULT", "PASS" if not bad else f"FAIL ({len(bad)})", "| checks", n)
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
