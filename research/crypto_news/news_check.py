"""Content contract and coverage of the headline archives (rules 2, 3, 11). Touches no price or return.

    python -I research/crypto_news/news_check.py      # writes reports/research/crypto_news/NEWS_CHECK.md, .json

Per archive: rows, parse failures, empty or too-short titles, exact duplicates, timestamp precision (share of
times on a whole minute / whole hour, which reveals rounding), the span, headlines per UTC year, headlines per
15-minute candle (mean, share of empty candles, quantiles) for all, BTC-tagged and ETH-tagged headlines, the top
sources, and a seeded random sample of 25 titles per archive for reading.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_load as NL  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                   "reports", "research", "crypto_news")


def candles(ts):
    c = ts.dt.floor("15min").value_counts()
    full = pd.date_range(ts.min().floor("15min"), ts.max().floor("15min"), freq="15min")
    c = c.reindex(full, fill_value=0)
    return {"candles": int(len(c)), "mean": round(float(c.mean()), 3), "share_empty": round(float((c == 0).mean()), 3),
            "p50": int(c.quantile(0.5)), "p90": int(c.quantile(0.9)), "p99": int(c.quantile(0.99))}


def check(d):
    ts = d["published_utc"]
    ok = ts.notna() & (d["title"].str.len() >= 15)
    v = d[ok]
    t = v["published_utc"]
    r = {"rows": int(len(d)), "bad_time": int(ts.isna().sum()), "short_title": int((d["title"].str.len() < 15).sum()),
         "dup_title": int(v["key"].duplicated().sum()),
         "span": [str(t.min()), str(t.max())],
         "share_whole_minute": round(float((t.dt.second == 0).mean()), 3),
         "share_whole_hour": round(float(((t.dt.second == 0) & (t.dt.minute == 0)).mean()), 3),
         "per_year": {int(k): int(n) for k, n in t.dt.year.value_counts().sort_index().items()},
         "btc_share": round(float(v["btc"].mean()), 3), "eth_share": round(float(v["eth"].mean()), 3),
         "top_sources": {str(k): int(n) for k, n in v["source"].value_counts().head(12).items()}}
    u = v.drop_duplicates("key")
    r["per_candle"] = {}
    for y in sorted(u["published_utc"].dt.year.unique()):
        s = u[u["published_utc"].dt.year == y]
        r["per_candle"][int(y)] = {"all": candles(s["published_utc"]),
                                  "btc": candles(s.loc[s["btc"], "published_utc"]) if s["btc"].any() else None,
                                  "eth": candles(s.loc[s["eth"], "published_utc"]) if s["eth"].any() else None}
    if v["available_utc"].notna().any():
        lag = (v["available_utc"] - v["published_utc"]).dt.total_seconds() / 60
        r["lag_min"] = {q: round(float(lag.quantile(q)), 1) for q in (0.1, 0.5, 0.9, 0.99)}
        r["lag_negative_share"] = round(float((lag < 0).mean()), 4)
    r["sample"] = [f"{a} | {b} | {c}" for a, b, c in
                   v.sample(25, random_state=20261205)[["published_utc", "source", "title"]].astype(str).values]
    return r


def main():
    d = NL.load_all()
    res = {a: check(g) for a, g in d.groupby("archive")}
    allu = d[d["published_utc"].notna()].drop_duplicates("key")
    res["_overlap"] = {"unique_titles_all": int(len(allu)),
                       "titles_in_2plus_archives": int((d.drop_duplicates(["archive", "key"])["key"]
                                                       .value_counts() > 1).sum())}
    os.makedirs(REP, exist_ok=True)
    with open(os.path.join(REP, "NEWS_CHECK.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    L = ["# Crypto headline archives: content and coverage check (no prices or returns read)", ""]
    for a, r in res.items():
        if a.startswith("_"):
            continue
        L += [f"## {a}", "",
              f"* rows {r['rows']:,}; unparseable time {r['bad_time']}; title < 15 chars {r['short_title']}; "
              f"duplicate titles {r['dup_title']:,}",
              f"* span {r['span'][0]} .. {r['span'][1]}",
              f"* timestamp precision: on a whole minute {r['share_whole_minute']:.1%}, on a whole hour "
              f"{r['share_whole_hour']:.1%} (≈1.7% and ≈0.03% expected if seconds are real)",
              f"* tagged BTC {r['btc_share']:.1%}, ETH {r['eth_share']:.1%}",
              f"* per year: {r['per_year']}", f"* top sources: {r['top_sources']}"]
        if "lag_min" in r:
            L.append(f"* availability lag (ingested − published), minutes: {r['lag_min']}; negative "
                     f"{r['lag_negative_share']:.2%}")
        L += ["", "| year | all: mean/candle | all: empty | BTC: mean | BTC: empty | ETH: mean | ETH: empty |",
              "|---|---:|---:|---:|---:|---:|---:|"]
        for y, c in r["per_candle"].items():
            f = lambda x, k: "—" if x is None else (f"{x[k]:.2f}" if k == "mean" else f"{x[k]:.0%}")
            L.append(f"| {y} | {f(c['all'], 'mean')} | {f(c['all'], 'share_empty')} | {f(c['btc'], 'mean')} | "
                     f"{f(c['btc'], 'share_empty')} | {f(c['eth'], 'mean')} | {f(c['eth'], 'share_empty')} |")
        L += ["", "Sample (seeded):", ""] + [f"* {s}" for s in r["sample"]] + [""]
    L += [f"Overlap: {res['_overlap']}"]
    with open(os.path.join(REP, "NEWS_CHECK.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
