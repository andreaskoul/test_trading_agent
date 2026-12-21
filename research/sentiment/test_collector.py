"""Contract tests for the crypto headline collector, on fixed RSS and Atom fixtures (CLAUDE.md rule 12).
Run: ~/.fund-runner/venv-vol/bin/python -I research/sentiment/test_collector.py"""
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collector as C  # noqa: E402

NOW = datetime(2026, 11, 28, 18, 0, tzinfo=timezone.utc)
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>Bitcoin climbs above $95,000 as ETF inflows return</title><link>https://ex.com/a</link>
<guid>ex-a</guid><pubDate>Sat, 28 Nov 2026 15:00:00 GMT</pubDate><description>&lt;p&gt;Text &amp; more&lt;/p&gt;</description></item>
<item><title>Short</title><link>https://ex.com/b</link><pubDate>Sat, 28 Nov 2026 15:00:00 GMT</pubDate></item>
<item><title>Ether falls after a large unlock hits the market today</title><link>https://ex.com/c</link>
<pubDate>Mon, 30 Nov 2026 15:00:00 GMT</pubDate></item>
<item><title>Old story about a token listing that is long gone</title><link>https://ex.com/d</link>
<pubDate>Mon, 01 Jun 2026 15:00:00 GMT</pubDate></item>
<item><title>Solana validators patch a bug in the vote program</title><link>ftp://ex.com/e</link>
<pubDate>Sat, 28 Nov 2026 15:00:00 GMT</pubDate></item>
</channel></rss>"""
ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>y</title>
<entry><title>Stablecoin issuer publishes its monthly reserve attestation</title><link href="https://ex.org/1"/>
<id>tag:ex.org,1</id><updated>2026-11-28T12:00:00Z</updated><summary>Reserves</summary></entry></feed>"""


def test_rss_typed_fields_and_contract():
    rows, bad = C.normalise(C.parse_feed(RSS), "t", NOW)
    assert [r["headline"] for r in rows] == ["Bitcoin climbs above $95,000 as ETF inflows return"]
    assert bad == 4                                                # short, future, stale (> 30 days), non-http
    assert rows[0]["summary"] == "Text & more"                    # markup and entities removed
    assert rows[0]["published_utc"].startswith("2026-11-28T15:00:00")


def test_atom_entries():
    rows, bad = C.normalise(C.parse_feed(ATOM), "t", NOW)
    assert len(rows) == 1 and rows[0]["url"] == "https://ex.org/1" and bad == 0


def test_store_is_append_only_and_dedupes():
    d = tempfile.mkdtemp(prefix="newscol_")
    try:
        rows, _ = C.normalise(C.parse_feed(RSS), "t", NOW)
        st = {k: {"status": "ok", "valid": 1, "rejected": 0} for k in C.FEEDS}
        n1, p1, _ = C.store(d, rows, st, NOW)
        n2, p2, _ = C.store(d, rows, st, NOW + timedelta(hours=6))     # same items again
        assert n1 == 1 and p1 and n2 == 0 and p2 is None               # nothing is written twice
        assert len(pd.read_parquet(os.path.join(d, "crypto", "index.parquet"))) == 1
        lines = open(os.path.join(d, "crypto", "manifest.jsonl")).read().strip().split("\n")
        assert len(lines) == 2 and json.loads(lines[1])["new_items"] == 0
    finally:
        shutil.rmtree(d)


def test_gate_fails_on_thin_runs():
    st = {k: {"status": "ok" if i < 4 else "http 403"} for i, k in enumerate(C.FEEDS)}
    assert not C.gate(st, 200)["pass"]                              # only 4 feeds ok
    st = {k: {"status": "ok"} for k in C.FEEDS}
    assert not C.gate(st, 20)["pass"]                               # too few items
    assert C.gate(st, 120)["pass"]


def test_time_formats():
    assert C.parse_time("20261128T151500Z") == datetime(2026, 11, 28, 15, 15, tzinfo=timezone.utc)   # GDELT seendate
    assert C.parse_time("2026-11-28T12:00:00Z").hour == 12
    assert C.parse_time("not a date") is None


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("ok  ", name)
        except Exception as e:                                       # noqa: BLE001
            fails += 1
            print("FAIL", name, repr(e)[:200])
    sys.exit(1 if fails else 0)
