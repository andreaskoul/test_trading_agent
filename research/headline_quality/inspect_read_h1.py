"""Content inspection of the headlines feeding an H1 read (CLAUDE.md rule 11).

Loads the informative headlines through news_load (the clean root's HQ.json), draws a fixed-seed sample from each
year of the window, and counts titles matching a price-report pattern. Prints markdown; writes nothing.
Usage: CRYPTO_DATA=/home/user/crypto_data_hq python3 -I research/headline_quality/inspect_read_h1.py 2022 2024
"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "crypto_news"))
import news_load as NL
import pandas as pd

if not NL.HQ:
    sys.exit("HQ.json missing: this is not the clean root")
PRICE = re.compile(r"\b(price|prices|drops?|dips?|falls?|plunges?|slides?|surges?|soars?|jumps?|rallies|rally|rises?|"
                   r"climbs?|gains?|tumbles?|sinks?|spikes?|crash(es)?)\b[^.]{0,40}?\d+(\.\d+)?\s?%", re.I)
y0, y1 = int(sys.argv[1]), int(sys.argv[2])
d = NL.load_all()
t = d["available_utc"].fillna(d["published_utc"])  # cryptocompare has no ingest time
d = d.assign(when=t)
print(f"| year | informative headline rows | unique titles | price-report matches |\n|---|---:|---:|---:|")
for y in range(y0, y1 + 1):
    s = d[t.dt.year == y]
    print(f"| {y} | {len(s):,} | {s['key'].nunique():,} | {int(s['title'].astype(str).str.contains(PRICE).sum())} |")
for y in range(y0, y1 + 1):
    s = d[t.dt.year == y].sample(8, random_state=20261210).sort_values("when")
    print(f"\n**{y}, 8 drawn with seed 20261210**\n\n| time (UTC) | archive | title |\n|---|---|---|")
    for _, r in s.iterrows():
        print(f"| {r['when']:%Y-%m-%d %H:%M} | {r['archive']} | {NL.norm(r['title']).replace('|', '/')} |")
