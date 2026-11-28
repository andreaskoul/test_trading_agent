"""Crypto headline collector (owner, 2026-11-28: "ok on runner"). Research only; nothing under fund/ reads it.

Stock headlines are already archived nightly by fund/archive.py (every S&P 500 member's Finnhub company news, a
private Hugging Face dataset). This job adds what is missing: crypto news, from keyless public sources, stockpiled
forward because no free historical crypto headline archive was found (research/sentiment/BENCH_EMBED.md).

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/collector.py <data_dir>        # one run: fetch, keep new items, write, gate

Sources (fixed list; typed fields only: RSS 2.0 item/{title,link,guid,pubDate,description}, Atom
entry/{title,link@href,id,updated,summary}, GDELT DOC artlist JSON {url,title,seendate,domain,language}):
  five crypto newsrooms' RSS, three Google News RSS queries, one GDELT article list (1 request a run).
Records (append-only, point in time; data_dir is a checkout of the `research-news-data` branch):
  crypto/runs/YYYY-MM-DD/HHMMSSZ.parquet   only items never seen before, with fetched_utc
  crypto/index.parquet                     every (id, first_seen_utc) ever stored; only grows
  crypto/manifest.jsonl                    one line per run: per-source status and counts, gate verdict
Content contract per item: headline of at least 15 characters after removing markup; an http(s) link; a
publication time that parses, is not more than 2 hours after the fetch and not more than 30 days before it.
Quality gate (CLAUDE.md rule 9): records are written first; then the run exits 2 if fewer than 5 of the 8 feeds
returned a valid item or fewer than 50 valid items were read in total (GDELT's frequent 429 is recorded, not fatal).
"""
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import pandas as pd

UA = {"User-Agent": "Mozilla/5.0 (research client)"}
FEEDS = {
    "coindesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "cointelegraph": "https://cointelegraph.com/rss",
    "decrypt": "https://decrypt.co/feed",
    "bitcoinmagazine": "https://bitcoinmagazine.com/.rss/full/",
    "theblock": "https://www.theblock.co/rss.xml",
    "gnews_bitcoin": "https://news.google.com/rss/search?q=bitcoin&hl=en-US&gl=US&ceid=US:en",
    "gnews_ethereum": "https://news.google.com/rss/search?q=ethereum&hl=en-US&gl=US&ceid=US:en",
    "gnews_crypto": "https://news.google.com/rss/search?q=cryptocurrency&hl=en-US&gl=US&ceid=US:en",
}
GDELT = ("https://api.gdeltproject.org/api/v2/doc/doc?query=(bitcoin%20OR%20ethereum%20OR%20cryptocurrency)"
         "%20sourcelang:english&mode=artlist&maxrecords=250&format=json&timespan=8h")
MIN_FEEDS_OK, MIN_ITEMS = 5, 50
COLS = ["id", "source", "url", "headline", "summary", "published_utc", "fetched_utc", "domain", "headline_key"]
TAG = re.compile(r"<[^>]+>")
WS = re.compile(r"\s+")


def clean(s, n=None):
    s = WS.sub(" ", TAG.sub(" ", html.unescape(s or ""))).strip()
    return s[:n] if n else s


def parse_time(s):
    if not s:
        return None
    s = s.strip()
    for f in (lambda x: parsedate_to_datetime(x),
              lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")),
              lambda x: datetime.strptime(x, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)):
        try:
            t = f(s)
            return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
        except Exception:                                           # noqa: BLE001
            continue
    return None


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_feed(xml_bytes):
    """Typed fields of RSS 2.0 items and Atom entries -> [{headline, url, guid, published, summary}]."""
    root = ET.fromstring(xml_bytes)
    out = []
    for el in root.iter():
        name = _local(el.tag)
        if name not in ("item", "entry"):
            continue
        f = {_local(c.tag): c for c in el}
        if name == "item":
            link = (f.get("link").text if f.get("link") is not None else "") or ""
            pub = f.get("pubDate").text if f.get("pubDate") is not None else None
            guid = f.get("guid").text if f.get("guid") is not None else None
            desc = f.get("description").text if f.get("description") is not None else ""
        else:
            lk = f.get("link")
            link = lk.get("href", "") if lk is not None else ""
            pub = (f.get("updated") if f.get("updated") is not None else f.get("published"))
            pub = pub.text if pub is not None else None
            guid = f.get("id").text if f.get("id") is not None else None
            sm = f.get("summary") if f.get("summary") is not None else f.get("content")
            desc = sm.text if sm is not None else ""
        title = f.get("title").text if f.get("title") is not None else ""
        out.append({"headline": title or "", "url": (link or "").strip(), "guid": guid, "published": pub,
                    "summary": desc or ""})
    return out


def normalise(raw, source, fetched):
    """Content contract; returns (rows, n_rejected)."""
    rows, bad = [], 0
    for r in raw:
        head = clean(r.get("headline"))
        url = (r.get("url") or "").strip()
        pub = parse_time(r.get("published"))
        if len(head) < 15 or not url.startswith(("http://", "https://")) or pub is None \
                or pub > fetched + timedelta(hours=2) or pub < fetched - timedelta(days=30):
            bad += 1
            continue
        key = re.sub(r"[^a-z0-9]+", " ", head.lower()).strip()
        ident = hashlib.sha1((r.get("guid") or url).strip().encode()).hexdigest()
        dom = re.sub(r"^https?://([^/]+).*$", r"\1", url).lower()
        rows.append({"id": ident, "source": source, "url": url, "headline": head, "summary": clean(r.get("summary"), 1000),
                     "published_utc": pub.isoformat(), "fetched_utc": fetched.isoformat(), "domain": dom,
                     "headline_key": key})
    return rows, bad


def get(url, tries=3):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = e.code
            if e.code == 429:
                return 429, b""
        except Exception:                                            # noqa: BLE001
            last = "error"
        time.sleep(3 * (k + 1))
    return last, b""


def fetch_all(now):
    rows, status = [], {}
    for name, url in FEEDS.items():
        code, body = get(url)
        if code != 200 or not body:
            status[name] = {"status": f"http {code}", "valid": 0, "rejected": 0}
            continue
        try:
            raw = parse_feed(body)
        except ET.ParseError as e:
            status[name] = {"status": f"parse error: {str(e)[:80]}", "valid": 0, "rejected": 0}
            continue
        r, bad = normalise(raw, name, now)
        rows += r
        status[name] = {"status": "ok" if r else "no valid item", "valid": len(r), "rejected": bad, "raw": len(raw)}
        time.sleep(1)
    code, body = get(GDELT, tries=1)
    if code == 200 and body:
        try:
            arts = json.loads(body).get("articles", [])
            raw = [{"headline": a.get("title"), "url": a.get("url"), "guid": a.get("url"), "published": a.get("seendate"),
                    "summary": ""} for a in arts]
            r, bad = normalise(raw, "gdelt", now)
            rows += r
            status["gdelt"] = {"status": "ok", "valid": len(r), "rejected": bad, "raw": len(raw)}
        except Exception as e:                                       # noqa: BLE001
            status["gdelt"] = {"status": f"parse error: {str(e)[:80]}", "valid": 0, "rejected": 0}
    else:
        status["gdelt"] = {"status": f"http {code}" + (" (rate limited, not fatal)" if code == 429 else ""),
                           "valid": 0, "rejected": 0}
    return rows, status


def gate(status, n_valid):
    ok = sum(1 for k, v in status.items() if k in FEEDS and v["status"] == "ok")
    return {"feeds_ok": ok, "items_valid": n_valid,
            "pass": ok >= MIN_FEEDS_OK and n_valid >= MIN_ITEMS,
            "rule": f">= {MIN_FEEDS_OK} of {len(FEEDS)} feeds with a valid item and >= {MIN_ITEMS} valid items"}


def store(data_dir, rows, status, now):
    """Append-only write: new items only, the grown index, one manifest line. Returns (n_new, path or None)."""
    d = os.path.join(data_dir, "crypto")
    os.makedirs(d, exist_ok=True)
    ip = os.path.join(d, "index.parquet")
    idx = pd.read_parquet(ip) if os.path.exists(ip) else pd.DataFrame({"id": [], "first_seen_utc": []})
    seen = set(idx["id"])
    df = pd.DataFrame(rows, columns=COLS).drop_duplicates("id")
    new = df[~df["id"].isin(seen)]
    path = None
    if len(new):
        rd = os.path.join(d, "runs", now.strftime("%Y-%m-%d"))
        os.makedirs(rd, exist_ok=True)
        path = os.path.join(rd, now.strftime("%H%M%SZ") + ".parquet")
        if os.path.exists(path):                                     # never overwrite a record
            raise SystemExit(f"{path} exists")
        new.to_parquet(path, index=False)
        idx = pd.concat([idx, pd.DataFrame({"id": new["id"], "first_seen_utc": now.isoformat()})], ignore_index=True)
        tmp = ip + ".part"
        idx.to_parquet(tmp, index=False)
        os.replace(tmp, ip)
    g = gate(status, len(df))
    with open(os.path.join(d, "manifest.jsonl"), "a") as f:
        f.write(json.dumps({"run_utc": now.isoformat(), "new_items": int(len(new)), "read_valid": int(len(df)),
                            "sources": status, "gate": g}) + "\n")
    return int(len(new)), path, g


def main(data_dir):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    rows, status = fetch_all(now)
    n_new, path, g = store(data_dir, rows, status, now)
    print(json.dumps({"run_utc": now.isoformat(), "new": n_new, "file": path, "gate": g,
                      "sources": {k: v["status"] for k, v in status.items()}}))
    return 0 if g["pass"] else 2                                   # records are already written (rule 9)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
