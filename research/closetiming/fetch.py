"""30-minute SIP bars -> the 15:00, 15:30 and 16:00 prices of each stock-day (PREREG.md). Needs the Alpaca keys.
    python research/closetiming/fetch.py NAME START END SYMBOLS_FILE     # -> ~/.fund-data/cache/closetiming/NAME.parquet
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

OUT = os.path.expanduser("~/.fund-data/cache/closetiming")
KEEP = {"14:30": "p1500", "15:00": "p1530", "15:30": "p1600"}
H = {"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"], "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}


def get(q):
    for k in range(8):
        try:
            r = urllib.request.Request("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q), headers=H)
            return json.load(urllib.request.urlopen(r, timeout=90))
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise SystemExit(f"HTTP {e.code}: {e.read()[:200]}")
        except OSError:
            pass
        time.sleep(3 * (k + 1))
    raise SystemExit("no answer after 8 tries")


def main(name, start, end, path):
    syms, rows = sorted(set(open(path).read().split()) | {"SPY"}), []
    for i in range(0, len(syms), 25):
        q = {"symbols": ",".join(syms[i:i + 25]), "timeframe": "30Min", "feed": "sip", "adjustment": "split",
             "start": f"{start}T14:00:00Z", "end": f"{end}T21:00:00Z", "limit": 10000}
        while True:
            d = get(q)
            for s, bars in (d.get("bars") or {}).items():
                rows += [(s, b["t"], b["c"], b["v"] * b["vw"]) for b in bars]
            if not d.get("next_page_token"):
                break
            q["page_token"] = d["next_page_token"]
        print(i + len(syms[i:i + 25]), "of", len(syms), len(rows), flush=True)
    x = pd.DataFrame(rows, columns=["sym", "t", "c", "dv"])
    ny = pd.to_datetime(x["t"], utc=True).dt.tz_convert("America/New_York")
    x["day"], x["hm"] = ny.dt.strftime("%Y-%m-%d"), ny.dt.strftime("%H:%M")
    x = x[(x["hm"] >= "09:30") & (x["hm"] < "16:00")]
    p = x[x["hm"].isin(KEEP)].pivot(index=["sym", "day"], columns="hm", values="c").rename(columns=KEEP)
    p["dv"] = x.groupby(["sym", "day"])["dv"].sum()
    os.makedirs(OUT, exist_ok=True)
    p.reset_index().to_parquet(os.path.join(OUT, f"{name}.parquet"))
    print(name, p.shape, x["day"].min(), x["day"].max())


if __name__ == "__main__":
    main(*sys.argv[1:])
