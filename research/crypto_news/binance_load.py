"""Load Binance spot 1-minute klines (BTCUSDT, ETHUSDT) from the checked zips; coverage check (rule 3).

    python -I research/crypto_news/binance_load.py      # writes reports/research/crypto_news/BINANCE_CHECK.md, .json

Kline columns are Binance's documented order: open_time, open, high, low, close, volume, close_time, quote_volume,
trades, taker_buy_base, taker_buy_quote, ignore. Binance switched spot timestamps from milliseconds to microseconds
on 2025-01-01; the unit is read per file from the magnitude (> 1e14 means microseconds), never from the file name.
The check counts present minutes against expected minutes per month and lists gaps over 5 minutes. No return is
computed or summarised.
"""
import io
import json
import os
import zipfile

import numpy as np
import pandas as pd

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
REP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                   "reports", "research", "crypto_news")
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades",
        "taker_buy_base", "taker_buy_quote", "ignore"]


def to_utc(x):
    x = np.asarray(x, dtype="int64")
    unit = "us" if x.max() > 1e14 else "ms"
    return pd.to_datetime(x, unit=unit, utc=True), unit


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    first = raw.split(b"\n", 1)[0]
    header = 0 if first.startswith(b"open_time") else None
    d = pd.read_csv(io.BytesIO(raw), header=header, names=None if header == 0 else COLS)
    d.columns = COLS
    d["open_time"], unit = to_utc(d["open_time"])
    return d, unit


def klines(sym):
    base = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m")
    parts, units = [], {}
    for f in sorted(os.listdir(base)):
        if f.endswith(".zip"):
            d, u = read_zip(os.path.join(base, f))
            parts.append(d)
            units[f] = u
    d = pd.concat(parts, ignore_index=True).drop_duplicates("open_time").set_index("open_time").sort_index()
    return d, units


def check():
    out = {}
    for sym in ("BTCUSDT", "ETHUSDT"):
        d, units = klines(sym)
        t = d.index
        per_month = t.tz_localize(None).to_period("M").value_counts().sort_index()
        exp = pd.Series({p: p.days_in_month * 1440 for p in per_month.index})
        gaps = t.to_series().diff().dt.total_seconds().div(60)
        big = gaps[gaps > 5]
        out[sym] = {"rows": int(len(d)), "span": [str(t.min()), str(t.max())],
                    "units": {u: sum(1 for v in units.values() if v == u) for u in set(units.values())},
                    "first_us_file": min((f for f, u in units.items() if u == "us"), default=None),
                    "coverage_min": round(float((per_month / exp).min()), 4),
                    "months_below_99pct": {str(p): round(float(v), 4) for p, v in (per_month / exp).items() if v < 0.99},
                    "gaps_over_5min": int(len(big)), "largest_gaps_min": {str(k): float(v) for k, v in big.nlargest(8).items()},
                    "nonpositive_close": int((d["close"] <= 0).sum()),
                    "taker_gt_volume": int((d["taker_buy_base"] > d["volume"] * (1 + 1e-9)).sum())}
    man = json.load(open(os.path.join(ROOT, "binance_manifest.json")))
    st = pd.Series([v["status"] for v in man["files"].values()]).value_counts().to_dict()
    out["_files"] = {"expected": man["expected"], "status": st,
                     "missing": sorted(k for k, v in man["files"].items() if v["status"] not in ("ok", "have"))[:50]}
    os.makedirs(REP, exist_ok=True)
    json.dump(out, open(os.path.join(REP, "BINANCE_CHECK.json"), "w"), indent=1)
    L = ["# Binance market data: coverage check (no returns read)", "", f"Files: {out['_files']['status']} of "
         f"{out['_files']['expected']} expected. Not ok: {out['_files']['missing'] or 'none'}", ""]
    for sym in ("BTCUSDT", "ETHUSDT"):
        r = out[sym]
        L += [f"## {sym} spot 1-minute klines", "", f"* rows {r['rows']:,}; span {r['span'][0]} .. {r['span'][1]}",
              f"* timestamp units by file: {r['units']}; first microsecond file {r['first_us_file']}",
              f"* lowest monthly coverage {r['coverage_min']:.2%}; months below 99%: {r['months_below_99pct'] or 'none'}",
              f"* gaps over 5 minutes: {r['gaps_over_5min']}; largest: {r['largest_gaps_min']}",
              f"* non-positive closes {r['nonpositive_close']}; taker volume above volume {r['taker_gt_volume']}", ""]
    open(os.path.join(REP, "BINANCE_CHECK.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    check()
