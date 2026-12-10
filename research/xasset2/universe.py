"""xa-2 §2.3: the point-in-time universe from Binance's daily klines of every USDT pair (typed by the registry).

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/universe.py

Reads the manifest of fetch_daily.py (its last month is window.last_month()), the verified 1d zips, and writes
<ROOT>/xasset2/universe_<last>.json and reports/research/xasset2/DEV_UNIVERSE.md (§6.1). No minute data, no target.

At the start of month m, a symbol is eligible if (PREREG §2.3):
  1. registry quoteAsset USDT (the manifest's usdt_pairs);
  5. history restarts after any gap of >= GAP_DAYS days in its daily bars (ticker reuse);
  2. its first daily bar since the restart is >= 60 days before m, and it has bars on >= 27 of the 30 days before m;
  3. the sd of its daily log returns over the 60 days before m is >= PEG x BTC's over the same days;
  4. |corr| of its daily log returns with every higher-volume symbol meeting 1-3 (and 5) is < RHO, over those 60 days
     (pairs with >= MIN_COMMON common returns);
  6. it is in the top TOP by median daily quote volume over the 30 days before m, among symbols meeting 1-5.
Daily log returns use consecutive calendar days only. A month with fewer than MIN_ELIG eligible symbols has no decisions.
"""
import glob
import io
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import window as W  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
TOP, PEG, RHO, GAP_DAYS, MIN_COMMON, MIN_ELIG = 30, 0.25, 0.97, 7, 40, 10
HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 27, 60


DROPPED = []                                                     # zero-trade rows (A3), recorded in the output


def read_daily(root, sym, months):
    """Daily bars (typed columns: open_time 0, close 4, close_time 6, quote volume 7, number of trades 8).
    A3: a row is a bar only if it has at least one trade; zero-trade rows are dropped and recorded in DROPPED.
    Stamps are milliseconds before 2025; from the 2025-01 file on, Binance's documented microseconds are accepted
    (told apart by magnitude). On the bars, a microsecond stamp in a pre-2025 file, a close time before the open time,
    or a day outside the file's month is an input_defect."""
    parts = []
    for m in months:
        p = os.path.join(root, "binance", "spot", "monthly", "klines", sym, "1d", f"{sym}-1d-{m}.zip")
        with zipfile.ZipFile(p) as z:
            raw = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(raw), header=None, usecols=[0, 4, 6, 7, 8])
        zero = d[8].astype(np.int64) == 0
        for _, r in d[zero].iterrows():
            DROPPED.append({"symbol": sym, "month": m, "open_time": int(r[0]), "quote_volume": float(r[7])})
        d = d[~zero]
        t, ct = d[0].astype(np.int64).to_numpy(), d[6].astype(np.int64).to_numpy()
        us_t, us_c = t > 10 ** 14, ct > 10 ** 14
        if m < "2025-01" and (us_t.any() or us_c.any()):
            raise SystemExit(f"input_defect: {sym} {m} has microsecond stamps before 2025")
        t, ct = np.where(us_t, t // 1000, t), np.where(us_c, ct // 1000, ct)
        if (ct < t).any():
            raise SystemExit(f"input_defect: {sym} {m} has a close time before its open time")
        day = pd.to_datetime(t, unit="ms", utc=True).floor("D")
        if (day.strftime("%Y-%m") != m).any():
            raise SystemExit(f"input_defect: {sym} {m} has a row outside its file's month")
        parts.append(pd.DataFrame({"close": d[4].astype(float).values, "qv": d[7].astype(float).values}, index=day))
    out = pd.concat(parts)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    if (out["close"] <= 0).any():
        raise SystemExit(f"input_defect: {sym} has a non-positive close")
    return out


def panel(root, man):
    pairs = {s: v["months"] for s, v in man["usdt_pairs"].items() if v["months"]}
    closes, qvs = {}, {}
    for s, ms in pairs.items():
        d = read_daily(root, s, ms)
        closes[s], qvs[s] = d["close"], d["qv"]
    C = pd.DataFrame(closes).sort_index()
    Q = pd.DataFrame(qvs).reindex(C.index)
    full = pd.date_range(C.index[0], C.index[-1], freq="D")
    return C.reindex(full), Q.reindex(full)


def restart_day(present, upto):
    """First day of the symbol's current history before `upto`: the day after its last gap of >= GAP_DAYS days."""
    days = present.index[present.values & (present.index < upto)]
    if len(days) == 0:
        return None
    gaps = np.diff(days.values).astype("timedelta64[D]").astype(int)
    big = np.where(gaps >= GAP_DAYS + 1)[0]                      # consecutive days differ by 1
    return days[big[-1] + 1] if len(big) else days[0]


def month_universe(C, Q, R, m):
    start = pd.Timestamp(m + "-01", tz="UTC")
    w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index < start)
    w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index < start)
    rec = {"month": m, "restart": {}, "thin": [], "pegged": {}, "duplicate": {}}
    elig = []
    for s in C.columns:
        pres = C[s].notna()
        if not pres[C.index < start].any():
            continue
        r0 = restart_day(pres, start)
        first_any = pres.index[pres.values][0]
        if r0 is not None and r0 > first_any:
            rec["restart"][s] = str(r0.date())
        if r0 is None or r0 > start - pd.Timedelta(days=HIST_DAYS) or pres[w30].sum() < COVER_MIN:
            continue
        elig.append((s, r0))
    rec["eligible_1_2"] = len(elig)
    if "BTCUSDT" not in [s for s, _ in elig]:
        return rec, []
    # 60-day daily returns of the eligible symbols, NaN before each symbol's restart (rule 5)
    Rw = R.loc[w60, [s for s, _ in elig]].copy()
    for s, r0 in elig:
        Rw.loc[Rw.index <= r0, s] = np.nan
    n_ret = Rw.notna().sum()
    sd = Rw.std()
    btc = sd["BTCUSDT"]
    ok = []
    for s, _ in elig:
        if n_ret[s] < MIN_COMMON:
            rec["thin"].append(s)
        elif sd[s] < PEG * btc:
            rec["pegged"][s] = round(float(sd[s] / btc), 4)
        else:
            ok.append(s)
    vol = {s: float(Q[s][w30].median()) for s in ok}
    order = sorted(ok, key=lambda x: -vol[x])
    corr = Rw[order].corr(min_periods=MIN_COMMON).abs().values      # pairwise-complete, after both restarts
    kept = []
    for i, s in enumerate(order):
        hit = np.where(corr[i, :i] >= RHO)[0]
        if len(hit):
            j = hit[0]
            rec["duplicate"][s] = (order[j], round(float(Rw[s].corr(Rw[order[j]])), 4))
            continue
        kept.append(s)
    top = kept[:TOP]
    rec["eligible_1_5"] = len(kept)
    rec["median_qv"] = {s: vol[s] for s in top}
    start_of = dict(elig)
    rec["hist_start"] = {s: str(start_of[s].date()) for s in top}     # rule 5's restart: the age feature's origin
    return rec, top


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    man = json.load(open(os.path.join(root, "xasset2", f"daily_manifest_{last}.json")))
    bad = [r for r in man["files"].values() if r["status"] not in ("ok", "have")]
    if bad:
        raise SystemExit(f"input_defect: {len(bad)} daily files not verified in the manifest")
    C, Q = panel(root, man)
    lc = np.log(C)
    R = lc - lc.shift(1)                                         # NaN unless both consecutive days exist
    months = [str(p) for p in pd.period_range("2017-10", last, freq="M")]
    out, recs = {}, []
    for m in months:
        rec, top = month_universe(C, Q, R, m)
        recs.append(rec)
        if len(top) >= MIN_ELIG:
            out[m] = top
        print(m, len(top), "eligible 1-5:", rec.get("eligible_1_5", 0), "pegged", len(rec["pegged"]),
              "dup", len(rec["duplicate"]), flush=True)
    res = {"rules": {"top": TOP, "peg": PEG, "rho": RHO, "gap_days": GAP_DAYS, "min_common": MIN_COMMON,
                     "min_eligible": MIN_ELIG, "hist_days": HIST_DAYS, "cover": [COVER_MIN, COVER_DAYS],
                     "ret_days": RET_DAYS},
           "manifest": f"daily_manifest_{last}.json", "registry_sha256": man["registry_sha256"],
           "dropped_zero_trade_rows": DROPPED,
           "universe": out, "months": recs}
    p = os.path.join(root, "xasset2", f"universe_{last}.json")
    with open(p, "w") as f:
        json.dump(res, f, indent=0, sort_keys=True)
    print("written", p, "decision months", len(out), "first", min(out) if out else None, flush=True)


if __name__ == "__main__":
    main()
