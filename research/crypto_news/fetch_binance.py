"""Binance public market data for the crypto-news study (research only; nothing under fund/ reads it).

    python -I research/crypto_news/fetch_binance.py [data_dir]      # default $CRYPTO_DATA or ~/crypto_data

Source: https://data.binance.vision (keyless). Every zip is checked against Binance's own .CHECKSUM file (sha256)
before it is kept; a mismatch or a missing file is recorded in the manifest, never silently skipped.

Fixed list (typed paths, no discovery by name):
  spot 1m klines, monthly, BTCUSDT and ETHUSDT, 2017-08 .. 2026-10
  USD-M futures metrics (5-min open interest, long/short, taker ratio), daily, to 2026-11-30, from the first posted
    day: BTCUSDT 2020-09-01, ETHUSDT 2021-12-01 (earlier days return 404; probed 2026-12-06). Until 2026-12-06 the
    list began at 2021-12-01 for both by an unchecked assumption, which PREREG §4 repeated; corrected in PREREG A6.
  USD-M futures funding rate, monthly, 2020-01 .. 2026-10
Coverage is checked against what was expected (CLAUDE.md rule 3): the run exits 1, after writing the manifest,
if any expected file is missing for a period after the symbol's listing.
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://data.binance.vision/data"
SYMS = ("BTCUSDT", "ETHUSDT")
METRICS_FIRST = {"BTCUSDT": dt.date(2020, 9, 1), "ETHUSDT": dt.date(2021, 12, 1)}
LAST_MONTH = (2026, 10)          # monthly files appear some days after month end; 2026-11 not yet posted on 2026-12-05


def months(a, b):
    y, m = a
    while (y, m) <= b:
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def days(a, b):
    d = a
    while d <= b:
        yield d.isoformat()
        d += dt.timedelta(days=1)


def expected():
    out = []
    for s in SYMS:
        for m in months((2017, 8), LAST_MONTH):
            out.append(("spot_klines_1m", s, f"{BASE}/spot/monthly/klines/{s}/1m/{s}-1m-{m}.zip"))
        for m in months((2020, 1), LAST_MONTH):                    # Binance's monthly funding files start 2020-01
            out.append(("um_fundingRate", s, f"{BASE}/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"))
        for d in days(METRICS_FIRST[s], dt.date(2026, 11, 30)):
            out.append(("um_metrics", s, f"{BASE}/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"))
    return out


def get(url, tries=4):
    # Percent-encode the path only: Binance lists pairs with non-ASCII names (e.g. a 2025 listing), which urllib cannot
    # send. The query (bucket listings) is already encoded and is left as it is; an ASCII path is unchanged.
    sp = urllib.parse.urlsplit(url)
    wire = urllib.parse.urlunsplit(sp._replace(path=urllib.parse.quote(sp.path, safe="/%")))
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(wire, headers={"User-Agent": "research-client"}),
                                        timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # noqa: BLE001  network errors are retried, then reported
            err = e
        time.sleep(2 ** k)
    raise RuntimeError(f"{url}: {err}")


def one(root, kind, sym, url):
    rel = url[len(BASE) + 1:]
    dst = os.path.join(root, "binance", rel)
    if os.path.exists(dst) and os.path.exists(dst + ".sha256"):
        return {"rel": rel, "status": "have", "sha256": open(dst + ".sha256").read().strip()}
    body = get(url)
    if body is None:
        return {"rel": rel, "status": "missing"}
    chk = get(url + ".CHECKSUM")
    h = hashlib.sha256(body).hexdigest()
    if chk is None or chk.decode().split()[0] != h:
        return {"rel": rel, "status": "checksum_mismatch" if chk else "no_checksum", "sha256": h}
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as f:
        f.write(body)
    with open(dst + ".sha256", "w") as f:
        f.write(h)
    return {"rel": rel, "status": "ok", "sha256": h, "bytes": len(body)}


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    todo = expected()
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda t: one(root, *t), todo))
    man = {"source": BASE, "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "expected": len(todo), "files": {r["rel"]: r for r in res}}
    with open(os.path.join(root, "binance_manifest.json"), "w") as f:
        json.dump(man, f, indent=0, sort_keys=True)
    bad = [r for r in res if r["status"] not in ("ok", "have")]
    print(f"expected {len(todo)}, ok/have {len(res) - len(bad)}, not ok {len(bad)}")
    for r in bad[:30]:
        print("  ", r["status"], r["rel"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
