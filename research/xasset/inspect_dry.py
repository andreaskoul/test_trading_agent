"""xa-1 dry-run content inspection (CLAUDE.md rule 11): outputs opened next to their sources.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/inspect_dry.py

Reads the dry run's cached refits and the development panel; writes reports/research/xasset/INSPECT_dry.md.
1. Source: random coin-hours of 2021 recomputed from the raw 1-minute zip files by a separate implementation (no code
   from hourly.py) and compared with the hourly files the panel uses.
2. Universe: the 30 coins of three months, with their median daily quote volume.
3. Forecasts: random scored rows, D's and V0's variance forecasts next to the realised variance from the raw bars.
4. Book: the first rebalances of the D-ret-24 book, with coins, ranks and realised returns.
5. Buckets and S4 leverage: frequencies and ranges.
"""
import functools
import io
import json
import os
import pickle
import sys
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read as RD  # noqa: E402  (first: hourly.py puts research/crypto_news, which has its own read.py, first on the path)
if os.path.dirname(os.path.abspath(RD.__file__)) != HERE:
    raise SystemExit(f"wrong read module: {RD.__file__}")
import evalx as EV  # noqa: E402
import models as MD  # noqa: E402
import panel as PN  # noqa: E402
import study as SD  # noqa: E402

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
RNG = np.random.default_rng(20261210)


@functools.lru_cache(maxsize=16)
def raw_minutes(sym, month):
    """Independent reader: the month's zip, Binance's documented kline columns, open time in ms."""
    p = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m", f"{sym}-1m-{month}.zip")
    with zipfile.ZipFile(p) as z:
        raw = z.read(z.namelist()[0])
    d = pd.read_csv(io.BytesIO(raw), header=None)
    if str(d.iloc[0, 0]).startswith("open"):
        d = d.iloc[1:].astype(float)
    d = d.iloc[:, :11].astype(float)
    d.columns = ["ot", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb", "tq"]
    d["t"] = pd.to_datetime(d["ot"].astype("int64"), unit="ms", utc=True)
    return d.drop_duplicates("t").set_index("t").sort_index()


def raw_hour(sym, h):
    """Minutes, close, rv and n_ret of the hour starting at h, from the raw minutes (previous month read if needed)."""
    m = raw_minutes(sym, h.strftime("%Y-%m"))
    if h.day == 1 and h.hour == 0:
        prev = (h - pd.Timedelta("1min")).strftime("%Y-%m")
        try:
            m = pd.concat([raw_minutes(sym, prev).iloc[-5:], m])
        except FileNotFoundError:
            pass
    w = m[(m.index >= h - pd.Timedelta("1min")) & (m.index < h + pd.Timedelta("1h"))]
    rets = []
    for i in range(1, len(w)):
        if (w.index[i] - w.index[i - 1]) == pd.Timedelta("1min") and w.index[i] >= h:
            rets.append(np.log(w["c"].iloc[i] / w["c"].iloc[i - 1]))
    inh = w[w.index >= h]
    return {"minutes": len(inh), "close": float(inh["c"].iloc[-1]) if len(inh) else np.nan,
            "rv": float(np.sum(np.square(rets))), "n_ret": len(rets), "qvol": float(inh["qv"].sum())}


def main():
    out = ["# xa-1 dry run: content inspection", "",
           "Written by `research/xasset/inspect_dry.py` from the dry run's cached refits (2021, open window). Each "
           "section opens outputs next to their source.", ""]
    rec = json.load(open(os.path.join(RD.REP, "READ_dry.json")))
    P = PN.build(str(PN.DEC_START.date()), "2021-12-31")
    D = MD.assemble(P)
    A, hours, syms = P["A"], P["hours"], P["syms"]
    # 1. source
    out += ["## 1. Hourly bars against the raw 1-minute files", "",
            "| coin | hour (UTC) | minutes file / raw | close file / raw | rv file / raw | n_ret file / raw | quote vol file / raw |",
            "|---|---|---|---|---|---|---|"]
    k21 = np.where((hours >= pd.Timestamp("2021-01-01", tz="UTC")) & (hours < pd.Timestamp("2022-01-01", tz="UTC")))[0]
    picks, bad = [], 0
    while len(picks) < 8:
        k = int(RNG.choice(k21))
        j = int(RNG.integers(len(syms)))
        if A["minutes"][k, j] > 0:                 # hours without bars hold zeros (missing by the coverage rules)
            picks.append((k, j))
    picks.append((int(np.where(hours == pd.Timestamp("2021-04-25 04:00", tz="UTC"))[0][0]), syms.index("BTCUSDT")))
    for k, j in picks:
        r = raw_hour(syms[j], hours[k])
        f = {"minutes": A["minutes"][k, j], "close": A["close"][k, j], "rv": A["rv"][k, j], "n_ret": A["n_ret"][k, j],
             "qvol": A["qvol"][k, j]}
        same = all(np.isclose(np.nan_to_num(f[c], nan=-1), np.nan_to_num(r[c], nan=-1), rtol=1e-9, atol=1e-12)
                   for c in f)
        bad += not same
        out.append(f"| {syms[j]} | {hours[k]:%Y-%m-%d %H:%M} | {int(np.nan_to_num(f['minutes']))} / {r['minutes']} | "
                   f"{f['close']:.6g} / {r['close']:.6g} | {f['rv']:.4g} / {r['rv']:.4g} | "
                   f"{int(np.nan_to_num(f['n_ret']))} / {r['n_ret']} | {f['qvol']:.6g} / {r['qvol']:.6g} |")
    out += ["", f"Rows that differ: {bad} of {len(picks)}. The last row is inside the 2021-04-25 exchange outage "
            "(A1).", ""]
    # 2. universe
    out += ["## 2. Universe (point in time)", ""]
    for m in ("2021-01", "2021-06", "2021-12"):
        coins = P["table"][m]
        out.append(f"* {m} ({len(coins)}): " + ", ".join(c.replace("USDT", "") for c in coins))
    out.append("")
    # 3. forecasts
    cache = os.path.join(PN.XDIR, f"read_dry_{rec['code_sha256'][:12]}")
    parts = []
    for t in rec["refits"]:
        idx, o, _ = pickle.load(open(os.path.join(cache, f"refit_{pd.Timestamp(t).date()}.pkl"), "rb"))
        parts.append((idx, o))
    idx, preds = SD.concat_preds(parts)
    ok = D["ok24"][idx]
    rows = np.where(ok)[0]
    sample = RNG.choice(rows, 8, replace=False)
    out += ["## 3. Variance forecasts at 24 h against the realised variance from raw minutes", "",
            "| coin | decision (UTC) | 24·σ30 (naive) | V0 | D | ridge | realised (file) | realised (raw) |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    for i in sample:
        r_ = idx[i]
        k, j = D["k"][r_], D["j"][r_]
        dec = P["dec"][k]
        raw = sum(raw_hour(syms[j], dec + pd.Timedelta(hours=h))["rv"] for h in range(24))
        out.append(f"| {syms[j]} | {dec:%Y-%m-%d %H:%M} | {24 * D['sig30'][r_]:.3g} | {preds['V0']['F24'][i]:.3g} | "
                   f"{preds['D']['vol24'][i]:.3g} | {preds['ridge']['vol24'][i]:.3g} | {D['RV24'][r_]:.3g} | "
                   f"{raw:.3g} |")
    out += ["", "QLIKE means over all scored 24 h rows of 2021 (lower is better):", ""]
    RV = D["RV24"][idx][ok]
    for name, F in (("V0", preds["V0"]["F24"]), ("B-vol", preds["Bvol"]["F24"]), ("ridge", preds["ridge"]["vol24"]),
                    ("gbm", preds["gbm"]["vol24"]), ("D", preds["D"]["vol24"]), ("D-noNews", preds["DnoNews"]["vol24"]),
                    ("D-noX", preds["DnoX"]["vol24"])):
        out.append(f"* {name}: {np.mean(EV.qlike(RV, F[ok])):.4f}; forecast/realised median "
                   f"{np.median(F[ok] / RV):.3f}")
    out.append("")
    # 4. book
    H = 24
    ks = SD.rebalance_k(D, idx, H)
    per = SD.periods(D, idx, preds["D"][f"ret{H}"], H, ks)
    b = EV.ls_book(per, SD.H_L)
    out += ["## 4. The D-ret-24 book: first three rebalances", ""]
    for (k, coins, p, r), (_, row) in zip(per[:3], b.head(3).iterrows()):
        order = np.argsort(-p)
        top = ", ".join(f"{syms[coins[i]].replace('USDT', '')} {r[i] * 100:+.1f}%" for i in order[:6])
        bot = ", ".join(f"{syms[coins[i]].replace('USDT', '')} {r[i] * 100:+.1f}%" for i in order[-6:])
        out.append(f"* {P['dec'][k]:%Y-%m-%d %H:%M}: {len(coins)} coins; predicted top 6: {top}; bottom 6: {bot}; "
                   f"book: {int(row['n_long'])} long, {int(row['n_short'])} short, gross {row['gross'] * 1e4:+.1f} bp, "
                   f"turnover {row['turnover']:.2f}")
    out += ["", f"Over 2021: {len(b)} rebalances; longs {b['n_long'].mean():.1f} and shorts {b['n_short'].mean():.1f} "
            f"on average; turnover {b['turnover'].mean():.2f} per rebalance.", ""]
    # 4b. realised 24 h returns of the first rebalance, recomputed from raw minutes (close at dec + 24 h / close at dec)
    k0, coins0, p0, r0 = per[0]
    dec0 = P["dec"][k0]
    out += [f"Realised 24 h returns at {dec0:%Y-%m-%d %H:%M}, panel against raw minutes (last close before the decision "
            "and before decision + 24 h):", "", "| coin | panel | raw |", "|---|---:|---:|"]
    mism = 0
    for i in np.argsort(-p0)[:3].tolist() + np.argsort(-p0)[-3:].tolist():
        sym = syms[coins0[i]]
        m0 = raw_minutes(sym, (dec0 - pd.Timedelta("1min")).strftime("%Y-%m"))
        m1 = raw_minutes(sym, (dec0 + pd.Timedelta("1439min")).strftime("%Y-%m"))
        c0 = m0[m0.index < dec0]["c"].iloc[-1]
        c1 = m1[m1.index < dec0 + pd.Timedelta("24h")]["c"].iloc[-1]
        raw_r = c1 / c0 - 1
        mism += not np.isclose(raw_r, r0[i], rtol=1e-6, atol=1e-9)
        out.append(f"| {sym} | {r0[i] * 100:+.3f}% | {raw_r * 100:+.3f}% |")
    bad += mism
    out += ["", f"Rows that differ: {mism} of 6.", ""]
    # 4c. where the 2021 book result comes from, and what D's 24 h forecast resembles
    bq = b.assign(q=pd.DatetimeIndex(P["dec"][b["t"].values]).quarter)
    out += ["D-ret-24 book by quarter of 2021 (mean net at 7 bp per day, refit at the quarter's start): " +
            ", ".join(f"Q{q}: {g['net'].mean() * 1e4:+.1f} bp" for q, g in bq.groupby("q")), ""]
    from scipy import stats as _st
    rho_mom, rho_rev = [], []
    lc = P["f"]["lc"]
    for k, coins, p, r in per:
        past = lc[k, coins] - lc[k - 24, coins]
        rho_mom.append(_st.spearmanr(p, past)[0])
        rho_rev.append(_st.spearmanr(past, r)[0])
    out += [f"Mean rank correlation of D's 24 h forecast with the coin's past 24 h return: {np.nanmean(rho_mom):+.3f}; "
            f"of the past 24 h return with the next 24 h return (2021 momentum if > 0): {np.nanmean(rho_rev):+.3f}.", ""]
    # 5. buckets and S4
    B = {k: np.array(v) for k, v in rec["buckets"].items()}
    kk = np.unique(D["k"][idx])
    lab = MD.assign_buckets(B, P["f"]["S"][kk])
    freq = np.bincount(lab, minlength=len(B["C"])) / len(lab)
    out += ["## 5. Buckets and S4", "", "Bucket shares of 2021 decision hours: " +
            ", ".join(f"{i}: {v:.3f}" for i, v in enumerate(freq)), ""]
    s4 = rec["secondary"]
    for k in ("S4 vol-target D", "S4 vol-target V0"):
        if k in s4:
            out.append(f"* {k}: mean leverage {s4[k]['scaled']['mean_leverage']:.2f}; annualised volatility scaled "
                       f"{s4[k]['scaled']['ann_vol']:.2f}, unscaled {s4[k]['unscaled']['ann_vol']:.2f} (target 0.60)")
    open(os.path.join(RD.REP, "INSPECT_dry.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
