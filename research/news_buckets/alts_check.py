"""Content check of the altcoin 1-minute klines fetched by fetch_binance_alts.py (no return is computed or summarised).

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/alts_check.py            # writes ALTS_CHECK.md / .json
    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/alts_check.py --control  # planted faults must be caught

Per symbol, from the checksum-verified zips (column order as Binance documents it; binance_load.read_zip):
  * failures (exit 1, after the report is written):
      - a listed zip the manifest does not record as ok/have;
      - an unreadable zip;
      - an open time off the 1-minute grid, or the same minute twice with different values;
      - a bar whose high is below max(open, close) or whose low is above min(open, close), or a price <= 0;
      - taker-buy volume above volume;
  * records (rule 3, coverage against what was expected): minutes present / minutes expected per month, where the
    expected span of the first and last listed month runs from the first to the last bar of that month; months below
    99%; gaps over 60 minutes.
Control: one real symbol is loaded and four faults are planted in memory (a high below the close, a negative low, an
open time 7 seconds off the grid, a duplicated minute with another close); each must be counted, and the clean frame
must count none.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import binance_load as BL  # noqa: E402

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "news_buckets")
MAN = os.path.join(ROOT, "binance_alts_manifest.json")


def load(sym):
    base = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m")
    parts, bad = [], []
    for f in sorted(os.listdir(base)):
        if f.endswith(".zip"):
            try:
                parts.append(BL.read_zip(os.path.join(base, f))[0])
            except Exception as e:  # noqa: BLE001  an unreadable zip is a recorded failure
                bad.append(f"{f}: {e}")
    return pd.concat(parts, ignore_index=True), bad


def faults(d):
    t = d["open_time"]
    dup = d[t.duplicated(keep=False)]
    conflicting = int(dup.groupby("open_time")[["open", "high", "low", "close", "volume"]].nunique().gt(1)
                      .any(axis=1).sum()) if len(dup) else 0
    return {"off_grid": int((t.dt.floor("min") != t).sum()),
            "conflicting_duplicates": conflicting,
            "high_below_body": int((d["high"] < d[["open", "close"]].max(axis=1)).sum()),
            "low_above_body": int((d["low"] > d[["open", "close"]].min(axis=1)).sum()),
            "nonpositive_price": int((d[["open", "high", "low", "close"]] <= 0).any(axis=1).sum()),
            "taker_gt_volume": int((d["taker_buy_base"] > d["volume"] * (1 + 1e-9)).sum())}


def coverage(d):
    t = pd.DatetimeIndex(d["open_time"].drop_duplicates()).sort_values()
    m = t.tz_localize(None).to_period("M")
    have = pd.Series(1, index=m).groupby(level=0).sum()
    exp = {}
    for p in have.index:
        lo, hi = p.start_time, p.end_time.floor("min")
        if p == have.index[0]:
            lo = t[m == p].min().tz_localize(None)
        if p == have.index[-1]:
            hi = t[m == p].max().tz_localize(None)
        exp[p] = int((hi - lo) / pd.Timedelta(minutes=1)) + 1
    cov = have / pd.Series(exp)
    gaps = t.to_series().diff().dt.total_seconds().div(60)
    return {"rows": int(len(t)), "span": [str(t.min()), str(t.max())],
            "coverage_min": round(float(cov.min()), 4),
            "months_below_99pct": {str(p): round(float(v), 4) for p, v in cov.items() if v < 0.99},
            "gaps_over_60min": int((gaps > 60).sum()),
            "largest_gaps_min": {str(k): float(v) for k, v in gaps.nlargest(5).items() if v > 60}}


def control():
    man = json.load(open(MAN))
    sym = sorted(u["symbol"] for u in man["universe"].values())[0]
    d, _ = load(sym)
    clean = faults(d)
    x = d.copy()
    x.loc[x.index[10], "high"] = x.loc[x.index[10], "close"] * 0.5
    x.loc[x.index[20], "low"] = -1.0
    x.loc[x.index[40], "open_time"] = x.loc[x.index[40], "open_time"] + pd.Timedelta(seconds=7)
    row = x.iloc[[30]].copy()
    row["close"] = row["close"] * 1.01
    x = pd.concat([x, row], ignore_index=True)
    got = faults(x)
    ok = (sum(clean.values()) == 0 and got["high_below_body"] >= 1 and got["nonpositive_price"] >= 1
          and got["conflicting_duplicates"] >= 1 and got["off_grid"] >= 1)
    print(f"control on {sym}: clean {clean}; planted {got}")
    if not ok:
        raise SystemExit("control failed: a planted fault was not counted, or the clean frame has faults")
    print("control passed: all four planted faults counted; the clean frame counts none")


def main():
    man = json.load(open(MAN))
    st = pd.Series([v["status"] for v in man["files"].values()]).value_counts().to_dict()
    not_ok = sorted(k for k, v in man["files"].items() if v["status"] not in ("ok", "have"))
    out = {"_files": {"expected": man["expected"], "status": st, "not_ok": not_ok[:50]}, "symbols": {}}
    fail = [f"manifest: {len(not_ok)} listed zips not ok"] if not_ok else []
    for c, u in sorted(man["universe"].items()):
        sym = u["symbol"]
        d, bad = load(sym)
        f = faults(d)
        r = {"code": c, **coverage(d), "faults": f, "unreadable": bad, "listed_gaps": u["gaps"]}
        out["symbols"][sym] = r
        if bad or any(f.values()):
            fail.append(f"{sym}: unreadable {len(bad)}, faults {f}")
        print(f"{sym:12s} rows {r['rows']:>9,} cov_min {r['coverage_min']:.4f} months<99% "
              f"{len(r['months_below_99pct']):2d} gaps>60m {r['gaps_over_60min']:3d} faults {sum(f.values())}",
              flush=True)
    out["failures"] = fail
    os.makedirs(REP, exist_ok=True)
    json.dump(out, open(os.path.join(REP, "ALTS_CHECK.json"), "w"), indent=1)
    S = out["symbols"]
    low = {s: r["coverage_min"] for s, r in S.items() if r["months_below_99pct"]}
    L = ["# Altcoin 1-minute klines: content check (no return read)", "",
         f"Written by `research/news_buckets/alts_check.py` from `{os.path.basename(MAN)}`.", "",
         f"* Files: {st} of {man['expected']} listed zips. Not ok: {not_ok[:10] or 'none'}.",
         f"* Symbols: {len(S)}; rows {sum(r['rows'] for r in S.values()):,}.",
         f"* Failures (grid, conflicting duplicates, bar consistency, prices, taker volume, unreadable zips): "
         f"{fail or 'none'}.",
         f"* Symbols with any month below 99% of expected minutes: {len(low)}. Lowest monthly coverage by symbol: "
         f"{dict(sorted(low.items(), key=lambda x: x[1])[:15]) or 'none'}.",
         f"* Gaps over 60 minutes, total: {sum(r['gaps_over_60min'] for r in S.values())}.",
         f"* Codes without a Binance listing: {man['no_listing']}.", "",
         "| symbol | rows | span | lowest month | months < 99% | gaps > 60 min |", "|---|---:|---|---:|---:|---:|"]
    for s, r in sorted(S.items()):
        L.append(f"| {s} | {r['rows']:,} | {r['span'][0][:10]} – {r['span'][1][:10]} | {r['coverage_min']:.2%} | "
                 f"{len(r['months_below_99pct'])} | {r['gaps_over_60min']} |")
    open(os.path.join(REP, "ALTS_CHECK.md"), "w").write("\n".join(L) + "\n")
    print(f"written ALTS_CHECK.md / .json; failures: {len(fail)}")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    control() if "--control" in sys.argv[1:] else main()
