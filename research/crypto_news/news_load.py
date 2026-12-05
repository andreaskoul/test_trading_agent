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
source, title, btc, eth (bool tags from the archive's own coin field), key (sha1 of the normalised title).
"""
import hashlib
import os
import re

import pandas as pd

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
RAW = os.path.join(ROOT, "raw")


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
                         "btc": cat.map(lambda c: "BTC" in c), "eth": cat.map(lambda c: "ETH" in c)})


SOCIAL = ("twitter.com", "reddit.com", "x.com")


def cryptovision():
    d = pd.read_csv(os.path.join(RAW, "cryptovision", "raw.csv"))
    dom = d["URL"].fillna("").str.extract(r"https?://(?:www\.)?([^/]+)")[0]
    d, dom = d[dom != "cryptopanic.com"], dom[dom != "cryptopanic.com"]
    coin = d["Coin Type"].fillna("").str.lower()
    return pd.DataFrame({"archive": "cryptovision",
                         "published_utc": pd.to_datetime(d["Date Time"], utc=True, errors="coerce", format="mixed"),
                         "available_utc": pd.NaT, "source": dom, "title": d["Title"].map(norm),
                         "btc": coin.str.contains("bitcoin"), "eth": coin.str.contains("ethereum")})


def cryptopanic():
    d = pd.read_csv(os.path.join(RAW, "cryptopanic_x", "news_currencies_source_joinedResult.csv"),
                    usecols=["title", "sourceDomain", "newsDatetime", "currencies"])
    d = d[~d["sourceDomain"].isin(SOCIAL)]
    cur = d["currencies"].fillna("").str.upper().str.split(",")
    return pd.DataFrame({"archive": "cryptopanic",
                         "published_utc": pd.to_datetime(d["newsDatetime"], errors="coerce").dt.tz_localize("UTC"),
                         "available_utc": pd.NaT, "source": d["sourceDomain"], "title": d["title"].map(norm),
                         "btc": cur.map(lambda c: "BTC" in c), "eth": cur.map(lambda c: "ETH" in c)})


def katelabs():
    d = pd.read_parquet(os.path.join(RAW, "katelabs", "headlines_2026-02_2026-04.parquet"))
    coins = d["coins"].map(lambda c: set(c) if c is not None else set())
    return pd.DataFrame({"archive": "katelabs", "published_utc": d["published_at"], "available_utc": d["ingested_at"],
                         "source": d["source"], "title": d["headline"].map(norm),
                         "btc": coins.map(lambda c: "BTC" in c), "eth": coins.map(lambda c: "ETH" in c)})


def load_all():
    parts = [cryptocompare(), cryptovision(), cryptopanic(), katelabs()]
    for p in parts:
        for c in ("published_utc", "available_utc"):
            p[c] = pd.to_datetime(p[c], utc=True).astype("datetime64[ns, UTC]")
    out = pd.concat(parts, ignore_index=True)
    out["key"] = out["title"].map(key)
    return out
