"""Binance 1-minute spot klines for the coins the news archives tag often (research only; for the altcoin extension).

    python -I research/news_buckets/fetch_binance_alts.py [data_dir]   # default $CRYPTO_DATA or ~/crypto_data
    python -I research/news_buckets/fetch_binance_alts.py --plan [data_dir]   # universe and expected size only

Nothing here reads a price: the universe comes from news tags and from Binance's own archive listing, and files are
checked by Binance's checksums. Content checks of the bars are a separate step.

Universe (typed fields only, CLAUDE.md rule 1; frozen in the manifest at first run):
  1. A coin code qualifies if, in some calendar year 2020..2024, at least MIN_PER_YEAR unique headlines (normalised
     title) carry it in an archive's own coin field:
       cryptocompare `categories`, kept only where the token is a code in CryptoPanic's typed currency list;
       cryptopanic `currencies` (social-site rows excluded, as in news_load);
       cryptovision `Coin Type`, through the fixed table CV below (names the table lacks are recorded as unmapped).
     BTC, ETH (already held in crypto_binance) and the stablecoins in STABLE are excluded.
  2. Its symbol is <code>USDT, kept only if Binance's archive listing (the S3 bucket behind data.binance.vision) holds
     monthly 1m zips for it; codes without one are recorded as `no_listing`. The listing includes delisted symbols.
  Ticker reuse is NOT resolved here: LUNAUSDT is the old Terra chain until 2022-05 and the new chain from 2022-05-28,
  and LUNC is the renamed old chain. A dated alias table belongs to the altcoin pre-registration.
Files: every monthly 1m zip the listing shows for a kept symbol in FIRST..LAST (2019-07..2024-12; no 2025 file is
fetched: 2025 is reserved), each verified against Binance's .CHECKSUM (sha256) before it is kept.
Coverage (rule 3): expected = the listed zips in range. A listed zip that is not fetched and verified is a failure;
months missing between a symbol's first and last listed month are recorded as gaps, not failures (a symbol can be
delisted and relisted). The manifest is written first; the run then exits 1 if any listed zip failed (rule 9).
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

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import fetch_binance as FB  # noqa: E402

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
FIRST, LAST = "2019-07", "2024-12"
MIN_PER_YEAR = 260
YEARS = range(2020, 2025)
STABLE = {"USDT", "USDC", "DAI", "BUSD", "TUSD", "USDP", "FDUSD", "UST", "PYUSD", "USDD", "GUSD", "PAX", "EUR", "USD"}
CV = {"Solana": "SOL", "Ripple": "XRP", "XRP": "XRP", "Polygon": "MATIC", "Dogecoin": "DOGE", "Cardano": "ADA",
      "Terra": "LUNA", "Avalanche": "AVAX", "Litecoin": "LTC", "Uniswap": "UNI", "Chainlink": "LINK",
      "Polkadot": "DOT", "Shiba Inu": "SHIB", "Binance Coin": "BNB", "VeChain": "VET", "Bitcoin": "BTC",
      "Ethereum": "ETH"}
MANIFEST = "binance_alts_manifest.json"


def key(t):
    return hashlib.sha1(re.sub(r"\s+", " ", str(t)).strip().lower().encode()).hexdigest()


def tag_counts(raw):
    """Unique headlines per (coin code, year), 2020..2024, from the archives' typed coin fields."""
    codes = set(pd.read_csv(os.path.join(raw, "cryptopanic_x", "currency.csv"))["code"].dropna().str.upper())
    parts = []
    c = pd.read_csv(os.path.join(raw, "cryptocompare", "coindesk-crypto-news-2020-2025.csv"),
                    usecols=["published_on", "title", "categories"])
    parts.append(pd.DataFrame({
        "t": pd.to_datetime(c["published_on"], unit="s", utc=True, errors="coerce"), "title": c["title"],
        "coins": c["categories"].fillna("").str.upper().str.split("|").map(lambda s: [x for x in s if x in codes])}))
    p = pd.read_csv(os.path.join(raw, "cryptopanic_x", "news_currencies_source_joinedResult.csv"),
                    usecols=["title", "sourceDomain", "newsDatetime", "currencies"])
    p = p[~p["sourceDomain"].isin(("twitter.com", "reddit.com", "x.com"))]
    parts.append(pd.DataFrame({
        "t": pd.to_datetime(p["newsDatetime"], errors="coerce").dt.tz_localize("UTC"), "title": p["title"],
        "coins": p["currencies"].fillna("").str.upper().str.split(",").map(
            lambda s: [x.strip() for x in s if x.strip()])}))
    v = pd.read_csv(os.path.join(raw, "cryptovision", "raw.csv"), usecols=["Date Time", "Title", "URL", "Coin Type"])
    v = v[v["URL"].fillna("").str.extract(r"https?://(?:www\.)?([^/]+)")[0] != "cryptopanic.com"]
    unmapped = sorted(set(v["Coin Type"].dropna()) - set(CV))
    parts.append(pd.DataFrame({
        "t": pd.to_datetime(v["Date Time"], utc=True, errors="coerce", format="mixed"), "title": v["Title"],
        "coins": v["Coin Type"].map(lambda x: [CV[x]] if x in CV else [])}))
    d = pd.concat(parts, ignore_index=True).dropna(subset=["t"])
    d = d[(d["t"] >= "2020-01-01") & (d["t"] < "2025-01-01")]
    d["key"] = d["title"].map(key)
    e = d.explode("coins").dropna(subset=["coins"]).drop_duplicates(["coins", "key"])
    per = e.groupby(["coins", e["t"].dt.year]).size().unstack(fill_value=0)
    return per.reindex(columns=list(YEARS), fill_value=0), unmapped


def listing(prefix):
    """Every key under prefix in Binance's archive bucket (paginated S3 listing)."""
    keys, marker = [], ""
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "marker": marker})
        body = FB.get(f"{LIST}?{q}")
        if body is None:
            raise RuntimeError(f"listing refused: {prefix}")
        root = ET.fromstring(body)
        got = [(c.find("s3:Key", NS).text, int(c.find("s3:Size", NS).text)) for c in root.findall("s3:Contents", NS)]
        keys += got
        if root.find("s3:IsTruncated", NS).text != "true" or not got:
            return keys
        marker = got[-1][0]


def symbol_files(sym):
    pre = f"data/spot/monthly/klines/{sym}/1m/"
    out = {}
    for k, size in listing(pre):
        m = re.fullmatch(re.escape(pre) + re.escape(sym) + r"-1m-(\d{4}-\d{2})\.zip", k)
        if m and FIRST <= m.group(1) <= LAST:
            out[m.group(1)] = (k, size)
    return out


def gaps(months):
    if not months:
        return []
    have, out = set(months), []
    y, m = map(int, min(months).split("-"))
    while f"{y:04d}-{m:02d}" <= max(months):
        if f"{y:04d}-{m:02d}" not in have:
            out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def main():
    args = [a for a in sys.argv[1:] if a != "--plan"]
    root = args[0] if args else os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    per, unmapped = tag_counts(os.path.join(root, "raw"))
    qual = per[(per.max(axis=1) >= MIN_PER_YEAR) & ~per.index.isin(STABLE | {"BTC", "ETH"})]
    print(f"{len(qual)} codes with >= {MIN_PER_YEAR} tagged headlines in some year 2020..2024", flush=True)
    with cf.ThreadPoolExecutor(8) as ex:
        lists = dict(zip(qual.index, ex.map(lambda c: symbol_files(f"{c}USDT"), qual.index)))
    universe = {c: {"symbol": f"{c}USDT", "headlines_by_year": {str(y): int(qual.at[c, y]) for y in YEARS},
                    "months": sorted(lists[c]), "gaps": gaps(sorted(lists[c])),
                    "listed_bytes": sum(s for _, s in lists[c].values())}
                for c in qual.index if lists[c]}
    no_listing = sorted(c for c in qual.index if not lists[c])
    todo = [("spot_klines_1m", c, f"{FB.BASE}/{k[len('data/'):]}") for c in universe for k, _ in lists[c].values()]
    size = sum(u["listed_bytes"] for u in universe.values())
    print(f"{len(universe)} symbols listed, {len(no_listing)} codes without a listing; {len(todo)} zips, "
          f"{size / 1e9:.2f} GB", flush=True)
    if "--plan" in sys.argv[1:]:
        for c, u in sorted(universe.items(), key=lambda x: -x[1]["listed_bytes"]):
            print(f"  {u['symbol']:12s} {u['months'][0]}..{u['months'][-1]} {len(u['months']):3d} months, "
                  f"gaps {len(u['gaps'])}, {u['listed_bytes'] / 1e6:7.1f} MB, headlines {u['headlines_by_year']}")
        print("no listing:", no_listing)
        return
    done = 0

    def run(t):
        nonlocal done
        r = FB.one(root, *t)
        done += 1
        if done % 250 == 0:
            print(f"{done}/{len(todo)} zips", flush=True)
        return r

    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(run, todo))
    man = {"source": FB.BASE, "listing": LIST, "range": [FIRST, LAST], "min_per_year": MIN_PER_YEAR,
           "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "universe": universe, "no_listing": no_listing, "cryptovision_unmapped": unmapped,
           "expected": len(todo), "files": {r["rel"]: r for r in res}}
    with open(os.path.join(root, MANIFEST), "w") as f:
        json.dump(man, f, indent=0, sort_keys=True)
    bad = [r for r in res if r["status"] not in ("ok", "have")]
    print(f"expected {len(todo)}, ok/have {len(res) - len(bad)}, not ok {len(bad)}; manifest {MANIFEST}", flush=True)
    for r in bad[:30]:
        print("  ", r["status"], r["rel"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
