"""Content check of the Binance USD-M futures files for M+ (PREREG A6). Research only.

    CRYPTO_DATA=... python -I research/crypto_news/futures_check.py

Files are chosen from binance_manifest.json (typed paths written by fetch_binance.py), never by globbing.
Counts (rows, duplicates, missing 5-minute stamps) are reported for every year; values (levels, jumps, blanks,
non-positive entries) only for the development window 2020-09-01 .. 2021-12-31, so no validation-window value is
examined before the lock. Writes reports/research/crypto_news/FUTURES_CHECK.json and .md.
"""
import io
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "crypto_news")
DATA = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
DEV_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
METRIC_COLS = ["sum_open_interest", "sum_open_interest_value", "count_toptrader_long_short_ratio",
               "sum_toptrader_long_short_ratio", "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]


def files(kind, sym):
    man = json.load(open(os.path.join(DATA, "binance_manifest.json")))["files"]
    out = sorted(r for r, v in man.items() if f"/{kind}/{sym}/" in r and v["status"] in ("ok", "have"))
    return [os.path.join(DATA, "binance", r) for r in out]


def read_zip(p):
    z = zipfile.ZipFile(p)
    names = [n for n in z.namelist() if n.endswith(".csv")]
    if len(names) != 1:
        raise SystemExit(f"input_defect: {p} holds {len(names)} csv files")
    return pd.read_csv(io.TextIOWrapper(z.open(names[0])))


def metrics(sym="BTCUSDT"):
    """All 5-minute metrics rows, with the file each came from; exact duplicates are kept here (counted below)."""
    out = []
    for p in files("metrics", sym):
        d = read_zip(p)
        missing = [c for c in ["create_time", "symbol"] + METRIC_COLS if c not in d.columns]
        if missing:
            raise SystemExit(f"input_defect: {p} lacks {missing}")
        d["file_day"] = os.path.basename(p)[-14:-4]
        out.append(d)
    m = pd.concat(out, ignore_index=True)
    m["t"] = pd.to_datetime(m["create_time"], utc=True)
    return m


def funding(sym="BTCUSDT"):
    f = pd.concat([read_zip(p) for p in files("fundingRate", sym)], ignore_index=True)
    for c in ("calc_time", "funding_interval_hours", "last_funding_rate"):
        if c not in f.columns:
            raise SystemExit(f"input_defect: funding lacks {c}")
    f["t"] = pd.to_datetime(f["calc_time"], unit="ms", utc=True)
    return f


def main():
    m = metrics()
    res = {"symbol": "BTCUSDT", "metrics_files": int(m["file_day"].nunique()),
           "first_day": str(m["file_day"].min()), "last_day": str(m["file_day"].max())}
    dup = m.duplicated(["t"], keep=False)
    conflicting = int(m[dup].groupby("t")[METRIC_COLS].nunique(dropna=False).gt(1).any(axis=1).sum())
    res["rows"], res["distinct_stamps"] = int(len(m)), int(m["t"].nunique())
    res["stamps_with_duplicates"], res["stamps_with_conflicting_duplicates"] = int(m[dup]["t"].nunique()), conflicting
    res["rows_outside_their_file_day"] = int((m["t"].dt.strftime("%Y-%m-%d") != m["file_day"]).sum())
    u = m.drop_duplicates(["t"]).set_index("t").sort_index()
    g = pd.date_range(u.index.min().floor("D"), pd.Timestamp(res["last_day"], tz="UTC") + pd.Timedelta("23h55min"),
                      freq="5min")
    res["off_grid_stamps"] = int((~u.index.isin(g)).sum())
    miss = g[~g.isin(u.index)]
    res["missing_stamps_by_year"] = {str(y): int(n) for y, n in pd.Series(1, index=miss).groupby(miss.year).size().items()}
    res["expected_stamps_by_year"] = {str(y): int(n) for y, n in pd.Series(1, index=g).groupby(g.year).size().items()}
    # values: development window only
    v = u.loc[u.index <= DEV_END, METRIC_COLS]
    res["dev_blank"] = {c: int(v[c].isna().sum()) for c in METRIC_COLS}
    res["dev_nonpositive"] = {c: int((v[c] <= 0).sum()) for c in METRIC_COLS}
    res["dev_nonpositive_span"] = [str(v.index[(v <= 0).any(axis=1)].min()), str(v.index[(v <= 0).any(axis=1)].max())]
    dm = v.where(v > 0).resample("D").median()
    r = dm / dm.shift(1)
    res["dev_daily_median_day_over_day"] = {c: {"min": round(float(r[c].min()), 3), "min_day": str(r[c].idxmin().date()),
                                                "max": round(float(r[c].max()), 3), "max_day": str(r[c].idxmax().date())}
                                            for c in METRIC_COLS}
    res["dev_daily_medians_2021_11_25_to_12_06"] = {
        str(k.date()): {c: round(float(x), 4) for c, x in row.items()}
        for k, row in dm.loc["2021-11-25":"2021-12-06"].iterrows()}
    f = funding()
    res["funding_rows"], res["funding_duplicates"] = int(len(f)), int(f["t"].duplicated().sum())
    iv = (f["t"].sort_values().diff().dt.total_seconds() / 3600).dropna()
    res["funding_intervals_hours"] = {str(k): int(n) for k, n in iv.round(2).value_counts().items()}
    res["funding_interval_column"] = {str(k): int(n) for k, n in f["funding_interval_hours"].value_counts().items()}
    res["funding_hours_of_day"] = {str(k): int(n) for k, n in f["t"].dt.hour.value_counts().sort_index().items()}
    fd = f[f["t"] <= DEV_END]
    res["dev_funding_range"] = [float(fd["last_funding_rate"].min()), float(fd["last_funding_rate"].max())]
    json.dump(res, open(os.path.join(REP, "FUTURES_CHECK.json"), "w"), indent=1)
    L = ["# Binance USD-M futures files for M+ (BTCUSDT): content check", "",
         "Written by `research/crypto_news/futures_check.py`. Counts cover every year; values cover only the development "
         "window 2020-09-01 .. 2021-12-31 (no validation-window value is examined before the lock).", "",
         f"* Metrics files: {res['metrics_files']} days, {res['first_day']} .. {res['last_day']} (first posted day; earlier "
         "days return 404). ETHUSDT metrics start 2021-12-01.",
         f"* Rows {res['rows']:,}; distinct 5-minute stamps {res['distinct_stamps']:,}; stamps with duplicate rows "
         f"{res['stamps_with_duplicates']:,}, of which with conflicting values {res['stamps_with_conflicting_duplicates']}. "
         f"Rows outside their file's day: {res['rows_outside_their_file_day']}. Off-grid stamps: {res['off_grid_stamps']}.",
         f"* Missing 5-minute stamps by year: {res['missing_stamps_by_year']} (of {res['expected_stamps_by_year']}).",
         f"* Development blanks: {res['dev_blank']}.",
         f"* Development non-positive values: {res['dev_nonpositive']} (span {res['dev_nonpositive_span'][0]} .. "
         f"{res['dev_nonpositive_span'][1]}).",
         "* Largest day-over-day change of daily medians (development):"]
    for c, x in res["dev_daily_median_day_over_day"].items():
        L.append(f"  * {c}: ×{x['min']} on {x['min_day']}, ×{x['max']} on {x['max_day']}")
    L += ["* The account long/short ratios (`count_*`) were 3.5–5.4 from 2021-11-25 to 2021-12-03 and fell after the "
          "2021-12-04 crash; the value 4.15 on 2021-12-01 is not a level break. Daily medians, 2021-11-25 .. 12-06, are "
          "in the JSON.",
          f"* Funding: {res['funding_rows']:,} settlements, duplicates {res['funding_duplicates']}, intervals (hours) "
          f"{res['funding_intervals_hours']}, interval column {res['funding_interval_column']}, hours of day "
          f"{res['funding_hours_of_day']}. Development range {res['dev_funding_range']}.", ""]
    open(os.path.join(REP, "FUTURES_CHECK.md"), "w").write("\n".join(L))
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
