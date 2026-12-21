"""Load the crypto headline archives into one typed frame (research only).

Typed fields only (CLAUDE.md rule 1): each archive's documented columns, no guessing by position.
    cryptocompare  published_on (unix s, UTC), title, source, categories ("|"-separated tickers)
    cryptovision   Date Time (ISO, UTC offset), Title, URL, Coin Type
    katelabs       published_at, ingested_at (UTC), headline, source, coins (list)
    cryptopanic    newsDatetime (naive; UTC: 6,308 of 6,548 titles shared with outlet-stamped UTC rows agree to the
                   second), title, sourceDomain, currencies (","-separated tickers); from the joined CSV
Exclusions (typed fields, registered):
    cryptopanic rows whose sourceDomain is a social site (twitter.com, reddit.com, x.com): posts, not news
    cryptovision rows whose URL domain is cryptopanic.com: stamped 6 h late against CryptoPanic's UTC time
                   (366 of 418 matches); CryptoPanic's own rows replace them
Output columns: archive, published_utc, available_utc (ingested_at where the archive records it, else NaT),
source, title, btc, eth (bool tags from the archive's own coin field), coins (frozenset of the archive's typed coin
tickers; CryptoVision's 17 names mapped by CV_TICKER), key (sha1 of the normalised title).
Amendment H1 (reports/research/headline_quality/PLAN_H1_reruns.md): when $CRYPTO_DATA/HQ.json exists, load_all keeps
only the titles the frozen hq-1 filter marks informative (scores sha256-checked; a scoreable title without a score is
an input_defect), and SUFFIX = "_hq" names the records directories. Without HQ.json nothing changes.
"""
import hashlib
import json
import os
import re

import pandas as pd

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
RAW = os.path.join(ROOT, "raw")
HQ_FILE = os.path.join(ROOT, "HQ.json")
HQ = json.load(open(HQ_FILE)) if os.path.exists(HQ_FILE) else None
SUFFIX = "_hq" if HQ else ""
CV_TICKER = {"bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL", "ripple": "XRP", "xrp": "XRP", "polygon": "MATIC",
             "dogecoin": "DOGE", "cardano": "ADA", "terra": "LUNA", "avalanche": "AVAX", "litecoin": "LTC",
             "uniswap": "UNI", "chainlink": "LINK", "polkadot": "DOT", "shiba inu": "SHIB", "binance coin": "BNB",
             "vechain": "VET"}


def norm(t):
    return re.sub(r"\s+", " ", str(t)).strip()


def key(t):
    return hashlib.sha1(norm(t).lower().encode()).hexdigest()


def cryptocompare():
    d = pd.read_csv(os.path.join(RAW, "cryptocompare", "coindesk-crypto-news-2020-2025.csv"),
                    usecols=["published_on", "title", "source", "categories"])
    cat = d["categories"].fillna("").str.upper().str.split("|")
    return pd.DataFrame({"archive": "cryptocompare",
                         "published_utc": pd.to_datetime(d["published_on"], unit="s", utc=True, errors="coerce"),
                         "available_utc": pd.NaT, "source": d["source"], "title": d["title"].map(norm),
                         "btc": cat.map(lambda c: "BTC" in c), "eth": cat.map(lambda c: "ETH" in c),
                         "coins": cat.map(lambda c: frozenset(x.strip() for x in c if x.strip()))})


SOCIAL = ("twitter.com", "reddit.com", "x.com")


def cryptovision():
    d = pd.read_csv(os.path.join(RAW, "cryptovision", "raw.csv"))
    dom = d["URL"].fillna("").str.extract(r"https?://(?:www\.)?([^/]+)")[0]
    d, dom = d[dom != "cryptopanic.com"], dom[dom != "cryptopanic.com"]
    coin = d["Coin Type"].fillna("").str.lower()
    return pd.DataFrame({"archive": "cryptovision",
                         "published_utc": pd.to_datetime(d["Date Time"], utc=True, errors="coerce", format="mixed"),
                         "available_utc": pd.NaT, "source": dom, "title": d["Title"].map(norm),
                         "btc": coin.str.contains("bitcoin"), "eth": coin.str.contains("ethereum"),
                         "coins": coin.str.strip().map(lambda c: frozenset([CV_TICKER[c]]) if c in CV_TICKER
                                                       else frozenset())})


def cryptopanic():
    d = pd.read_csv(os.path.join(RAW, "cryptopanic_x", "news_currencies_source_joinedResult.csv"),
                    usecols=["title", "sourceDomain", "newsDatetime", "currencies"])
    d = d[~d["sourceDomain"].isin(SOCIAL)]
    cur = d["currencies"].fillna("").str.upper().str.split(",")
    return pd.DataFrame({"archive": "cryptopanic",
                         "published_utc": pd.to_datetime(d["newsDatetime"], errors="coerce").dt.tz_localize("UTC"),
                         "available_utc": pd.NaT, "source": d["sourceDomain"], "title": d["title"].map(norm),
                         "btc": cur.map(lambda c: "BTC" in c), "eth": cur.map(lambda c: "ETH" in c),
                         "coins": cur.map(lambda c: frozenset(x.strip() for x in c if x.strip()))})


def katelabs():
    d = pd.read_parquet(os.path.join(RAW, "katelabs", "headlines_2026-02_2026-04.parquet"))
    coins = d["coins"].map(lambda c: set(c) if c is not None else set())
    return pd.DataFrame({"archive": "katelabs", "published_utc": d["published_at"], "available_utc": d["ingested_at"],
                         "source": d["source"], "title": d["headline"].map(norm),
                         "btc": coins.map(lambda c: "BTC" in c), "eth": coins.map(lambda c: "ETH" in c),
                         "coins": coins.map(lambda c: frozenset(str(x).upper() for x in c))})


def load_all():
    parts = [cryptocompare(), cryptovision(), cryptopanic(), katelabs()]
    for p in parts:
        for c in ("published_utc", "available_utc"):
            p[c] = pd.to_datetime(p[c], utc=True).astype("datetime64[ns, UTC]")
    out = pd.concat(parts, ignore_index=True)
    out["key"] = out["title"].map(key)
    return hq_filter(out) if HQ else out


def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def hq_filter(out, hq=None):
    """H1: keep the titles hq-1 marks informative. Scoreable titles (publication time, >= 15 characters: the embedded
    set) must all have a score; the rest are dropped, as stream() drops them."""
    hq = hq or HQ
    p = os.path.join(ROOT, hq["scores"]) if not os.path.isabs(hq["scores"]) else hq["scores"]
    if _sha256(p) != hq["scores_sha256"]:
        raise RuntimeError("input_defect: hq-1 scores differ from HQ.json")
    sc = pd.read_parquet(p, columns=["key", "informative"]).set_index("key")["informative"]
    flag = out["key"].map(sc)
    scoreable = out["published_utc"].notna() & (out["title"].str.len() >= 15)
    missing = scoreable & flag.isna()
    if missing.any():
        raise RuntimeError(f"input_defect: {int(missing.sum())} scoreable titles have no hq-1 score")
    return out[scoreable & flag.fillna(False).astype(bool)].reset_index(drop=True)
