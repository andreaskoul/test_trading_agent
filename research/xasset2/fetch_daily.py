"""xa-2 §2.1: Binance's symbol registry and 1-day spot klines of every USDT-quoted pair, for the point-in-time universe.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/fetch_daily.py [--plan]

Nothing here reads a price. Steps:
  1. Registry (typed fields, CLAUDE.md rule 1). Binance's exchangeInfo from data-api.binance.vision (the market-data
     host; api.binance.com refuses this location). It lists delisted pairs with status BREAK, with typed baseAsset and
     quoteAsset. Frozen at first use: <ROOT>/xasset2/registry/exchangeInfo.json and its sha256; a later run verifies
     the file and never fetches it again. Content contract: >= 3,000 symbols, each with symbol, status, baseAsset and
     quoteAsset; >= 100 USDT-quoted pairs with status BREAK (so delisted pairs are present).
  2. Archive listing. Every symbol folder under data/spot/monthly/klines/ in Binance's bucket. A folder whose name is
     not a registry symbol is recorded as `untyped` and not used (its quote asset is not known from a typed field).
  3. USDT pairs = registry symbols with quoteAsset == "USDT" that have a folder. Every monthly 1d zip the listing shows
     from 2017-08 to window.last_month() (2024-12 before xa-2's lock) is fetched and verified against Binance's
     .CHECKSUM (sha256) before it is kept.
Coverage (rule 3): expected = the listed zips in range. A listed zip not fetched and verified is a failure. The
manifest <ROOT>/xasset2/daily_manifest_<last month>.json is written first; the run then exits 1 on any failure (rule 9).
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import window as W  # noqa: E402

sys.path.insert(1, os.path.join(os.path.dirname(HERE), "crypto_news"))
import fetch_binance as FB  # noqa: E402

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
REGISTRY_URL = "https://data-api.binance.vision/api/v3/exchangeInfo"
FIRST = "2017-08"


def registry(root):
    d = os.path.join(root, "xasset2", "registry")
    p = os.path.join(d, "exchangeInfo.json")
    if os.path.exists(p):
        body = open(p, "rb").read()
        h = hashlib.sha256(body).hexdigest()
        if h != open(p + ".sha256").read().strip():
            raise SystemExit(f"input_defect: {p} differs from its recorded sha256")
        fetched = False
    else:
        body = FB.get(REGISTRY_URL)
        if body is None:
            raise SystemExit(f"input_defect: {REGISTRY_URL} did not answer")
        h = hashlib.sha256(body).hexdigest()
        fetched = True
    reg = json.loads(body)
    sy = reg.get("symbols", [])
    bad = [s for s in sy if not all(k in s for k in ("symbol", "status", "baseAsset", "quoteAsset"))]
    usdt_break = [s for s in sy if s.get("quoteAsset") == "USDT" and s.get("status") == "BREAK"]
    if len(sy) < 3000 or bad or len(usdt_break) < 100:
        raise SystemExit(f"input_defect: registry contract failed: {len(sy)} symbols, {len(bad)} without typed "
                         f"fields, {len(usdt_break)} delisted USDT pairs")
    if fetched:
        os.makedirs(d, exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
        with open(p + ".sha256", "w") as f:
            f.write(h)
    return {s["symbol"]: s for s in sy}, h, fetched


def folders(prefix):
    """Symbol folder names directly under prefix (paginated S3 listing with delimiter)."""
    out, marker = [], ""
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "delimiter": "/", "marker": marker})
        body = FB.get(f"{LIST}?{q}")
        if body is None:
            raise SystemExit(f"input_defect: listing refused: {prefix}")
        root = ET.fromstring(body)
        got = [c.find("s3:Prefix", NS).text for c in root.findall("s3:CommonPrefixes", NS)]
        out += [g[len(prefix):].rstrip("/") for g in got]
        nxt = root.find("s3:NextMarker", NS)
        if root.find("s3:IsTruncated", NS).text != "true" or not got:
            return out
        marker = nxt.text if nxt is not None else got[-1]


def keys(prefix):
    out, marker = [], ""
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "marker": marker})
        body = FB.get(f"{LIST}?{q}")
        if body is None:
            raise SystemExit(f"input_defect: listing refused: {prefix}")
        root = ET.fromstring(body)
        got = [(c.find("s3:Key", NS).text, int(c.find("s3:Size", NS).text)) for c in root.findall("s3:Contents", NS)]
        out += got
        if root.find("s3:IsTruncated", NS).text != "true" or not got:
            return out
        marker = got[-1][0]


def daily_files(sym, last):
    pre = f"data/spot/monthly/klines/{sym}/1d/"
    out = {}
    for k, size in keys(pre):
        m = re.fullmatch(re.escape(pre) + re.escape(sym) + r"-1d-(\d{4}-\d{2})\.zip", k)
        if m and FIRST <= m.group(1) <= last:
            out[m.group(1)] = (k, size)
    return out


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    reg, reg_sha, fetched = registry(root)
    print(f"registry {'fetched' if fetched else 'verified'}: {len(reg)} symbols, sha256 {reg_sha[:12]}", flush=True)
    names = folders("data/spot/monthly/klines/")
    untyped = sorted(n for n in names if n not in reg)
    usdt = sorted(n for n in names if n in reg and reg[n]["quoteAsset"] == "USDT")
    print(f"{len(names)} archive folders; {len(untyped)} untyped; {len(usdt)} USDT-quoted pairs (typed)", flush=True)
    with cf.ThreadPoolExecutor(8) as ex:
        lists = dict(zip(usdt, ex.map(lambda s: daily_files(s, last), usdt)))
    todo = [("spot_klines_1d", s, f"{FB.BASE}/{k[len('data/'):]}") for s in usdt for k, _ in lists[s].values()]
    in_range = {s: sorted(v) for s, v in lists.items() if v}
    print(f"months {FIRST}..{last}: {len(in_range)} pairs with files, {len(todo)} zips", flush=True)
    if "--plan" in sys.argv[1:]:
        by_year = {}
        for s, ms in in_range.items():
            for y in sorted({m[:4] for m in ms}):
                by_year[y] = by_year.get(y, 0) + 1
        print("pairs with any 1d file, by year:", dict(sorted(by_year.items())))
        return
    done = 0

    def run(t):
        nonlocal done
        r = FB.one(root, *t)
        done += 1
        if done % 2000 == 0:
            print(f"{done}/{len(todo)} zips", flush=True)
        return r

    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(run, todo))
    man = {"source": FB.BASE, "listing": LIST, "registry_url": REGISTRY_URL, "registry_sha256": reg_sha,
           "range": [FIRST, last], "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "archive_folders": len(names), "untyped": untyped,
           "usdt_pairs": {s: {"status": reg[s]["status"], "base": reg[s]["baseAsset"], "months": in_range.get(s, [])}
                          for s in usdt},
           "expected": len(todo), "files": {r["rel"]: r for r in res}}
    os.makedirs(os.path.join(root, "xasset2"), exist_ok=True)
    out = os.path.join(root, "xasset2", f"daily_manifest_{last}.json")
    with open(out, "w") as f:
        json.dump(man, f, indent=0, sort_keys=True)
    bad = [r for r in res if r["status"] not in ("ok", "have")]
    print(f"expected {len(todo)}, ok/have {len(res) - len(bad)}, not ok {len(bad)}; manifest {out}", flush=True)
    for r in bad[:30]:
        print("  ", r["status"], r["rel"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
