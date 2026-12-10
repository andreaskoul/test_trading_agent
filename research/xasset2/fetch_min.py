"""xa-2 §2.1: Binance 1-minute spot klines for the hourly bars of the point-in-time universe.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/fetch_min.py [--plan]

Needed (symbol, month) pairs: every symbol of the universe of month m (universe_<last>.json) in months m-2 and m-1
(60 days of feature history), m, and m+1 (targets that cross the month end), up to window.last_month() (2024-12 before
the lock). Nothing here reads a price.

Expected (CLAUDE.md rule 3) = the needed pairs that Binance's archive lists. A listed zip already on disk is verified
against its recorded sha256 (a mismatch is a failure, never a silent re-download); a listed zip not on disk is fetched
and verified against Binance's .CHECKSUM (fetch_binance.one). A needed month that the listing does not show is
recorded as not_listed (before the listing, after the delisting, or an exchange gap): absence of data, counted and
reported, not a failure. The manifest <ROOT>/xasset2/min_manifest_<last>.json is written first; the run then exits 1
on any failure (rule 9).
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_daily as FD  # noqa: E402
import window as W  # noqa: E402

FB = FD.FB


def needed(universe, last):
    """{symbol: sorted months} from {month: [symbols]}: months m-2 .. m+1 of each universe month, capped at last."""
    out = {}
    for m, syms in universe.items():
        p = pd.Period(m, "M")
        ms = [str(p + d) for d in (-2, -1, 0, 1) if str(p + d) <= last]
        for s in syms:
            out.setdefault(s, set()).update(ms)
    return {s: sorted(v) for s, v in sorted(out.items())}


def listed(sym, first, last):
    pre = f"data/spot/monthly/klines/{sym}/1m/"
    out = {}
    for k, size in FD.keys(pre):
        mm = re.fullmatch(re.escape(pre) + re.escape(sym) + r"-1m-(\d{4}-\d{2})\.zip", k)
        if mm and first <= mm.group(1) <= last:
            out[mm.group(1)] = (k, size)
    return out


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def verify_or_fetch(root, sym, url):
    rel = url[len(FB.BASE) + 1:]
    dst = os.path.join(root, "binance", rel)
    if os.path.exists(dst):
        if not os.path.exists(dst + ".sha256"):
            return {"rel": rel, "status": "on_disk_without_sha256"}
        rec = open(dst + ".sha256").read().strip()
        h = sha256(dst)
        return {"rel": rel, "status": "have", "sha256": h} if h == rec else \
            {"rel": rel, "status": "differs_from_recorded_sha256", "sha256": h}
    return FB.one(root, "spot_klines_1m", sym, url)


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    uni = json.load(open(os.path.join(root, "xasset2", f"universe_{last}.json")))
    need = needed(uni["universe"], last)
    first = min(m for ms in need.values() for m in ms)
    with cf.ThreadPoolExecutor(8) as ex:
        lists = dict(zip(need, ex.map(lambda s: listed(s, first, last), need)))
    todo, not_listed, size_new, n_new = [], {}, 0, 0
    for s, ms in need.items():
        for m in ms:
            if m in lists[s]:
                k, size = lists[s][m]
                todo.append((s, f"{FB.BASE}/{k[len('data/'):]}"))
                if not os.path.exists(os.path.join(root, "binance", k[len("data/"):])):
                    size_new += size
                    n_new += 1
            else:
                not_listed.setdefault(s, []).append(m)
    n_need = sum(len(v) for v in need.values())
    print(f"symbols {len(need)}; needed pairs {n_need}; listed {len(todo)} (to fetch {n_new}, "
          f"{size_new / 1e9:.2f} GB); not listed {n_need - len(todo)}", flush=True)
    if "--plan" in sys.argv[1:]:
        return
    done = 0

    def run(t):
        nonlocal done
        r = verify_or_fetch(root, *t)
        done += 1
        if done % 500 == 0:
            print(f"{done}/{len(todo)} zips", flush=True)
        return r

    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(run, todo))
    man = {"source": FB.BASE, "listing": FD.LIST, "universe": f"universe_{last}.json", "range": [first, last],
           "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "needed": need, "not_listed": not_listed, "expected": len(todo), "files": {r["rel"]: r for r in res}}
    out = os.path.join(root, "xasset2", f"min_manifest_{last}.json")
    with open(out, "w") as f:
        json.dump(man, f, indent=0, sort_keys=True)
    bad = [r for r in res if r["status"] not in ("ok", "have")]
    print(f"expected {len(todo)}, ok/have {len(res) - len(bad)}, not ok {len(bad)}; manifest {out}", flush=True)
    for r in bad[:30]:
        print("  ", r["status"], r["rel"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
