"""xa-2 §2.3: the point-in-time universe from Binance's daily klines of every USDT pair (typed by the registry).

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/universe.py

Reads the manifest of fetch_daily.py (its last month is window.last_month()), the verified 1d zips, and writes
<ROOT>/xasset2/universe_<last>.json and reports/research/xasset2/DEV_UNIVERSE.md (§6.1). No minute data, no target.

At the start of month m, a symbol is eligible if (PREREG §2.3 as amended by A4 and A6):
  1. registry quoteAsset USDT (the manifest's usdt_pairs), and its typed permissionSets does not contain LEVERAGED;
  5. history restarts after any gap of >= GAP_DAYS days in its daily bars (ticker reuse);
  2. its first daily bar since the restart is >= 60 days before m, and it has bars on >= 27 of the 30 days before m,
     the last of them included (A6: a symbol that stopped trading before m is not eligible);
  3. the sd of its daily log returns over the 60 days before m is >= PEG x BTC's over the same days, and this test did
     not fail at any of the PEG_MEMORY previous month starts after its restart (only failures of the test count);
  4. taken in decreasing order of median daily quote volume, it is not, against any higher-volume symbol o already
     kept, over those 60 days on >= MIN_COMMON common days:
       a. a claim on o: range of log(C_s / C_o) <= RANGE_MAX and its median quote volume <= VOL_GUARD x o's;
       b. an inverse product of o: corr of daily log returns <= INV_RHO;
       c. a leveraged product of o: corr >= LEV_RHO and beta on o's returns >= LEV_BETA;
  6. it is in the top TOP by median daily quote volume over the 30 days before m, among symbols meeting 1-5.
Daily log returns use consecutive calendar days only. A month with fewer than MIN_ELIG eligible symbols has no decisions.
"""
import glob
import hashlib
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
TOP, PEG, GAP_DAYS, MIN_COMMON, MIN_ELIG = 30, 0.25, 7, 40, 10
HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 27, 60
RANGE_MAX, VOL_GUARD, INV_RHO, LEV_RHO, LEV_BETA, PEG_MEMORY = 0.03, 0.05, -0.80, 0.95, 2.0, 12      # A4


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


def typed_leveraged(root, man):
    """Rule 1 (A4): the USDT pairs whose registry permissionSets contains LEVERAGED. The registry is the frozen file
    whose sha256 the daily manifest recorded; a pair without the typed field is an input_defect (CLAUDE.md rule 1)."""
    raw = open(os.path.join(root, "xasset2", "registry", "exchangeInfo.json"), "rb").read()
    if hashlib.sha256(raw).hexdigest() != man["registry_sha256"]:
        raise SystemExit("input_defect: the registry differs from the one the daily manifest recorded")
    reg = {x["symbol"]: x for x in json.loads(raw)["symbols"]}
    lev = set()
    for s, v in man["usdt_pairs"].items():
        if not v["months"]:
            continue
        ps = reg.get(s, {}).get("permissionSets")
        if not isinstance(ps, list) or not all(isinstance(p, list) for p in ps):
            raise SystemExit(f"input_defect: {s} has no typed permissionSets in the registry")
        if "LEVERAGED" in {p for g in ps for p in g}:
            lev.add(s)
    return frozenset(lev)


def pair_stats(x, Y):
    """Pairwise-complete n, correlation and beta of vector x on each column of Y."""
    f = np.isfinite(Y) & np.isfinite(x)[:, None]
    n = f.sum(axis=0)
    with np.errstate(all="ignore"):
        xm = np.where(f, x[:, None], 0.0).sum(axis=0) / n
        ym = np.where(f, Y, 0.0).sum(axis=0) / n
        dx = np.where(f, x[:, None] - xm, 0.0)
        dy = np.where(f, Y - ym, 0.0)
        cov = (dx * dy).sum(axis=0)
        corr = cov / np.sqrt((dx ** 2).sum(axis=0) * (dy ** 2).sum(axis=0))
        beta = cov / (dy ** 2).sum(axis=0)
    return n, corr, beta


def month_universe(C, Q, R, m, lev=frozenset(), peg_hist=None):
    """The universe of month m. peg_hist (symbol -> month starts at which the 60-day peg test failed) is read for
    rule 3's memory and extended with this month's failures; universe_months passes it from month to month."""
    peg_hist = {} if peg_hist is None else peg_hist
    start = pd.Timestamp(m + "-01", tz="UTC")
    w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index < start)
    w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index < start)
    rec = {"month": m, "restart": {}, "thin": [], "pegged": {}, "peg_memory": {}, "duplicate": {},
           "typed_leveraged": [], "no_last_day": []}
    elig = []
    for s in C.columns:
        if s in lev:                                                # rule 1 (A4): typed LEVERAGED
            if C[s][C.index < start].notna().any():
                rec["typed_leveraged"].append(s)
            continue
        pres = C[s].notna()
        if not pres[C.index < start].any():
            continue
        r0 = restart_day(pres, start)
        first_any = pres.index[pres.values][0]
        if r0 is not None and r0 > first_any:
            rec["restart"][s] = str(r0.date())
        if r0 is None or r0 > start - pd.Timedelta(days=HIST_DAYS) or pres[w30].sum() < COVER_MIN:
            continue
        if not bool(pres.get(start - pd.Timedelta(days=1), False)):   # rule 2' (A6): a bar on the day before m
            rec["no_last_day"].append(s)
            continue
        elig.append((s, r0))
    rec["eligible_1_2"] = len(elig)
    if "BTCUSDT" not in [s for s, _ in elig]:
        return rec, []
    # 60-day daily returns of the eligible symbols, NaN before each symbol's restart (rule 5)
    Rw = R.loc[w60, [s for s, _ in elig]].copy()
    Lw = np.log(C.loc[w60, [s for s, _ in elig]])
    for s, r0 in elig:
        Rw.loc[Rw.index <= r0, s] = np.nan                          # returns need both days in the history
        Lw.loc[Lw.index < r0, s] = np.nan
    n_ret = Rw.notna().sum()
    sd = Rw.std()
    btc = sd["BTCUSDT"]
    mon = start.to_period("M")
    ok = []
    for s, r0 in elig:
        if n_ret[s] < MIN_COMMON:
            rec["thin"].append(s)
        elif sd[s] < PEG * btc:
            rec["pegged"][s] = round(float(sd[s] / btc), 4)
            peg_hist.setdefault(s, []).append(start)
        else:
            mem = [p for p in peg_hist.get(s, []) if p > r0 and 1 <= (mon - p.to_period("M")).n <= PEG_MEMORY]
            if mem:                                                 # rule 3 (A4): failed the test within 12 months
                rec["peg_memory"][s] = [str(mem[-1].to_period("M")), round(float(sd[s] / btc), 4),
                                        float(Q[s][w30].median())]
            else:
                ok.append(s)
    vol = {s: float(Q[s][w30].median()) for s in ok}
    order = sorted(ok, key=lambda x: -vol[x])
    X, LX = Rw[order].values, Lw[order].values
    kept, ki = [], []
    for i, s in enumerate(order):                                   # rule 4 (A4)
        cmp_idx = ki                                                # compared with the symbols kept so far
        if cmp_idx:
            cmp = [order[k] for k in cmp_idx]
            n, corr, beta = pair_stats(X[:, i], X[:, cmp_idx])
            D = LX[:, cmp_idx] - LX[:, [i]]                         # log(C_o / C_s) on common days
            nd = np.isfinite(D).sum(axis=0)
            Dn = np.where(np.isfinite(D), D, np.nan)
            with np.errstate(all="ignore"):
                rng = np.nanmax(Dn, axis=0) - np.nanmin(Dn, axis=0)
            vr = vol[s] / np.array([vol[o] for o in cmp])
            claim = (nd >= MIN_COMMON) & (rng <= RANGE_MAX) & (vr <= VOL_GUARD)
            inverse = (n >= MIN_COMMON) & (corr <= INV_RHO)
            levered = (n >= MIN_COMMON) & (corr >= LEV_RHO) & (beta >= LEV_BETA)
            hit = np.where(claim | inverse | levered)[0]
            if len(hit):
                j = hit[0]
                kind = "claim" if claim[j] else ("inverse" if inverse[j] else "leveraged")
                stat = rng[j] if kind == "claim" else (corr[j] if kind == "inverse" else beta[j])
                rec["duplicate"][s] = [cmp[j], kind, round(float(stat), 4), round(float(corr[j]), 4)]
                continue
        kept.append(s)
        ki.append(i)
    top = kept[:TOP]
    rec["eligible_1_5"] = len(kept)
    rec["median_qv"] = {s: vol[s] for s in top}
    start_of = dict(elig)
    rec["hist_start"] = {s: str(start_of[s].date()) for s in top}     # rule 5's restart: the age feature's origin
    return rec, top


def universe_months(C, Q, R, months, lev=frozenset()):
    """Every month in order, rule 3's memory carried from month to month."""
    peg_hist, out, recs = {}, {}, []
    for m in months:
        rec, top = month_universe(C, Q, R, m, lev, peg_hist)
        recs.append(rec)
        if len(top) >= MIN_ELIG:
            out[m] = top
    return out, recs


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    man = json.load(open(os.path.join(root, "xasset2", f"daily_manifest_{last}.json")))
    bad = [r for r in man["files"].values() if r["status"] not in ("ok", "have")]
    if bad:
        raise SystemExit(f"input_defect: {len(bad)} daily files not verified in the manifest")
    lev = typed_leveraged(root, man)
    C, Q = panel(root, man)
    lc = np.log(C)
    R = lc - lc.shift(1)                                         # NaN unless both consecutive days exist
    months = [str(p) for p in pd.period_range("2017-10", last, freq="M")]
    out, recs = universe_months(C, Q, R, months, lev)
    for rec in recs:
        print(rec["month"], len(out.get(rec["month"], [])), "eligible 1-5:", rec.get("eligible_1_5", 0), "pegged",
              len(rec["pegged"]), "peg memory", len(rec["peg_memory"]), "dup", len(rec["duplicate"]), flush=True)
    res = {"rules": {"top": TOP, "peg": PEG, "peg_memory_months": PEG_MEMORY, "claim_range": RANGE_MAX,
                     "claim_volume_ratio": VOL_GUARD, "inverse_rho": INV_RHO, "leveraged_rho": LEV_RHO,
                     "leveraged_beta": LEV_BETA, "gap_days": GAP_DAYS, "min_common": MIN_COMMON,
                     "min_eligible": MIN_ELIG, "hist_days": HIST_DAYS, "cover": [COVER_MIN, COVER_DAYS],
                     "ret_days": RET_DAYS, "last_day_bar": True, "amendment": "A6"},
           "typed_leveraged": sorted(lev),
           "manifest": f"daily_manifest_{last}.json", "registry_sha256": man["registry_sha256"],
           "dropped_zero_trade_rows": DROPPED,
           "universe": out, "months": recs}
    p = os.path.join(root, "xasset2", f"universe_{last}.json")
    with open(p, "w") as f:
        json.dump(res, f, indent=0, sort_keys=True)
    print("written", p, "decision months", len(out), "first", min(out) if out else None, flush=True)


if __name__ == "__main__":
    main()
