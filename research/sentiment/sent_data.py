"""Crypto sentiment, attention and positioning proxies (PREREG_SENT.md), free sources, frozen at first use.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/sent_data.py fetch      # resumable; every file frozen with its sha256
    $PY -I research/sentiment/sent_data.py build      # -> .cache/sentiment/proxies_daily.parquet (no statistic)

Sources (keyless):
  fng       alternative.me Crypto Fear & Greed, daily from 2018-02
  wiki      Wikimedia pageviews (user agent, all access), daily from 2015-07: each coin's article + "Cryptocurrency";
            canonical titles resolved through the MediaWiki API's redirects (typed field), never guessed
  gdelt     GDELT DOC timelines (tone and raw volume), daily, from 2017-01, one query a year at a time, 1 request per 10 s
  dvol      Deribit DVOL (30-day implied volatility index) for BTC and ETH, daily from 2021-03-24
  funding   Binance USD-M futures funding rates, monthly bulk zips (sha256 checked against Binance's .CHECKSUM)
  metrics   Binance USD-M futures daily metrics (open interest, top-trader and taker long/short ratios), 5-minute rows,
            daily bulk zips (sha256 checked); BTC from 2020-09, the other coins from 2021-12
"""
import concurrent.futures as cf
import hashlib
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(ROOT, ".cache", "sentiment", "proxies")
MANIFEST = os.path.join(HERE, "SENT_MANIFEST.json")
END = "2026-11-27"
UA = {"User-Agent": "research-client/1.0 (volatility study)"}
COINS = {"BTCUSDT": "Bitcoin", "ETHUSDT": "Ethereum", "BNBUSDT": "Binance Coin", "LTCUSDT": "Litecoin",
         "ADAUSDT": "Cardano (blockchain platform)", "XRPUSDT": "XRP Ledger", "DOGEUSDT": "Dogecoin",
         "SOLUSDT": "Solana (blockchain platform)"}
WIKI_MARKET = "Cryptocurrency"
GDELT_Q = {"crypto": "(bitcoin OR ethereum OR cryptocurrency)", "bitcoin": "bitcoin", "ethereum": "ethereum"}
os.makedirs(CACHE, exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def man():
    return json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"files": {}, "status": {}}


def save(m):
    m["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(m, open(MANIFEST, "w"), indent=1, sort_keys=True)


def get(url, tries=6, pause=5, raw=False):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(60 if e.code == 429 else pause * (k + 1))
        except Exception:                                            # noqa: BLE001
            time.sleep(pause * (k + 1))
    raise RuntimeError(f"fetch failed: {url}")


def freeze(name, payload_bytes, m):
    p = os.path.join(CACHE, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        if m["files"].get(name) not in (None, sha(p)):
            raise SystemExit(f"{name}: sha256 differs from the manifest")
        return p
    tmp = p + ".part"
    open(tmp, "wb").write(payload_bytes)
    os.replace(tmp, p)
    m["files"][name] = sha(p)
    return p


# ===================================================================================== fetchers
def f_fng(m):
    if "fng.json" in m["files"]:
        return
    b = get("https://api.alternative.me/fng/?limit=0&format=json", raw=True)
    freeze("fng.json", b, m)
    m["status"]["fng"] = "ok"


def resolve_title(t):
    q = urllib.parse.urlencode({"action": "query", "titles": t, "redirects": 1, "format": "json"})
    time.sleep(3)
    r = get("https://en.wikipedia.org/w/api.php?" + q)
    page = next(iter(r["query"]["pages"].values()))
    return None if "missing" in page else page["title"]


def f_wiki(m):
    titles = dict(COINS, MARKET=WIKI_MARKET)
    for key, t in titles.items():
        name = f"wiki/{key}.json"
        if name in m["files"]:
            continue
        canon = resolve_title(t)
        if canon is None:
            m["status"][f"wiki_{key}"] = f"no article for {t!r} (typed defect)"
            continue
        art = urllib.parse.quote(canon.replace(" ", "_"), safe="")
        time.sleep(3)
        b = get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
                f"{art}/daily/20150701/{END.replace('-', '')}", raw=True)
        if b is None:
            m["status"][f"wiki_{key}"] = f"no pageviews for {canon!r}"
            continue
        freeze(name, b, m)
        m["status"][f"wiki_{key}"] = f"ok: {canon}"
        save(m)


def f_gdelt(m):
    for key, q in GDELT_Q.items():
        for mode in ("timelinetone", "timelinevolraw"):
            for y in range(2017, int(END[:4]) + 1):
                name = f"gdelt/{key}_{mode}_{y}.json"
                if name in m["files"]:
                    continue
                e = f"{y}1231235959" if y < int(END[:4]) else END.replace("-", "") + "235959"
                url = ("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
                    {"query": q, "mode": mode, "format": "json", "startdatetime": f"{y}0101000000",
                     "enddatetime": e}))
                b = None
                for k in range(6):                                     # a plain-text reply / 429 is GDELT's rate limit
                    time.sleep(int(os.environ.get("GDELT_PACE", "10")) * (1 + k))
                    try:
                        b = get(url, tries=3, pause=30, raw=True)
                    except RuntimeError:
                        b = None
                    if b and b.strip().startswith(b"{"):
                        break
                if not b or not b.strip().startswith(b"{"):
                    m["status"][name] = f"not served after retries: {(b or b'')[:80]!r}"
                    continue
                freeze(name, b, m)
                save(m)
        m["status"][f"gdelt_{key}"] = "fetched"


def f_dvol(m):
    for c in ("BTC", "ETH"):
        name = f"dvol/{c}.json"
        if name in m["files"]:
            continue
        rows, t1 = [], int(pd.Timestamp(END).value // 10 ** 6) + 86_400_000
        t0 = int(pd.Timestamp("2021-03-01").value // 10 ** 6)
        while True:
            r = get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={c}"
                    f"&start_timestamp={t0}&end_timestamp={t1}&resolution=86400")
            d = (r or {}).get("result", {}).get("data", [])
            rows += d
            cont = (r or {}).get("result", {}).get("continuation")
            if not cont or not d:
                break
            t1 = int(cont)
            time.sleep(1)
        freeze(name, json.dumps(sorted({tuple(x) for x in rows})).encode(), m)
        m["status"][f"dvol_{c}"] = f"ok: {len(rows)} days"
        save(m)


def _bv(kind, sym, stamp, period):
    url = f"https://data.binance.vision/data/futures/um/{period}/{kind}/{sym}/{sym}-{kind}-{stamp}.zip"
    name = f"binance/{kind}/{sym}/{sym}-{kind}-{stamp}.zip"
    return url, name


def _one_zip(args):
    url, name, done = args
    if done:
        return name, "cached", None
    z = get(url, tries=4, pause=3, raw=True)
    if z is None:
        return name, "absent", None
    chk = get(url + ".CHECKSUM", tries=4, pause=3, raw=True)
    want = chk.decode().split()[0] if chk else None
    if want != hashlib.sha256(z).hexdigest():
        return name, "checksum_mismatch", None
    return name, "fetched", z


def f_binance(m, kind):
    jobs = []
    for sym in COINS:
        if kind == "fundingRate":
            for p in pd.period_range("2020-01", str(pd.Period(END, "M") - 1), freq="M"):
                jobs.append(_bv(kind, sym, str(p), "monthly"))
            for d in pd.date_range(str(pd.Period(END, "M").start_time.date()), END):
                jobs.append(_bv(kind, sym, str(d.date()), "daily"))
        else:
            start = "2020-09-01" if sym == "BTCUSDT" else "2021-12-01"
            for d in pd.date_range(start, END):
                jobs.append(_bv(kind, sym, str(d.date()), "daily"))
    args = [(u, n, n in m["files"]) for u, n in jobs]
    bad = []
    with cf.ThreadPoolExecutor(8) as ex:
        for i, (name, st, z) in enumerate(ex.map(_one_zip, args)):
            if st == "fetched":
                freeze(name, z, m)
            elif st == "checksum_mismatch":
                bad.append(name)
            if i % 500 == 0:
                save(m)
    m["status"][f"binance_{kind}"] = f"{sum(1 for k in m['files'] if f'/{kind}/' in k)} files; {len(bad)} checksum failures"
    save(m)
    if bad:
        raise SystemExit(f"{kind}: {len(bad)} files failed their checksum, e.g. {bad[:3]}")


def fetch():
    m = man()
    for fn in (f_fng, f_dvol, f_wiki, lambda mm: f_binance(mm, "fundingRate"), lambda mm: f_binance(mm, "metrics"),
               f_gdelt):
        fn(m)
        save(m)
        print(json.dumps(m["status"], indent=0)[-600:], flush=True)


if __name__ == "__main__":
    {"fetch": fetch}[sys.argv[1]]()
