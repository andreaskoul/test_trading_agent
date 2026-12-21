"""xa-2 dry-run content inspection (CLAUDE.md rule 11): outputs opened next to their sources, and the gate's failure
controls.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/inspect_dry2.py

Reads the dry run's record (READ2_dry.json) and cached refits (read2_dry_<code>), rebuilds the panel as read2.py does,
and writes reports/research/xasset2/INSPECT_dry2.md:
1. Hourly bars against the raw 1-minute zip files, read by a separate implementation (no code from hourly.py): random
   coin-hours of 2024 and of 2018-19 (the long history), and an hour inside the 2019-11-13 exchange outage.
2. Universe (point in time): the coins of five months.
3. News inputs: sampled rows' coin and market blocks in the panel against the news run's files, read by (t, symbol).
4. Variance forecasts at 24 h next to the realised variance from raw minutes; QLIKE means of 2024 by model.
5. The P-ret-24 book (D-P): first rebalances, and realised 24 h returns recomputed from raw minutes.
6. Gate failure controls: read2.gate itself, on the dry run's own inputs, once clean and once per planted fault
   (coverage loss, non-finite forecast, constant forecasts in a refit, a thin month, a changed frozen reference, an
   unplaced headline). The clean call must pass and every fault must fail with its own message.
Exits 1 if a recomputed value differs, a control does not behave, or the clean gate fails; the last line is
"RESULT PASS" or "RESULT FAIL: ...".
"""
import copy
import functools
import io
import json
import os
import pickle
import shutil
import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import read2 as RD  # noqa: E402
import evalx as EV  # noqa: E402  (xa-1)
import models2 as M2  # noqa: E402
import panel2 as P2  # noqa: E402
import study2 as S2  # noqa: E402

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
RNG = np.random.default_rng(20261211)


@functools.lru_cache(maxsize=32)
def raw_minutes(sym, month):
    """Independent reader: the month's zip, Binance's documented kline columns; open time in ms (us from 2025)."""
    p = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m", f"{sym}-1m-{month}.zip")
    with zipfile.ZipFile(p) as z:
        raw = z.read(z.namelist()[0])
    d = pd.read_csv(io.BytesIO(raw), header=None)
    if str(d.iloc[0, 0]).startswith("open"):
        d = d.iloc[1:]
    d = d.iloc[:, :11].astype(float)
    d.columns = ["ot", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb", "tq"]
    # Every minute row is a bar, zero-trade rows included: xa-1 §2.2, adopted unchanged by xa-2 §2.2. (A3's zero-trade
    # drop is for daily rows. The first complete inspection, 2026-12-11, dropped them here and failed on ICXUSDT
    # 2019-03-16 00:00, whose 00:40 row has zero trades; that record is committed.)
    d["t"] = pd.to_datetime(d["ot"].astype("int64"), unit="ms", utc=True)
    return d.drop_duplicates("t").set_index("t").sort_index()


def raw_hour(sym, h):
    """Minutes, close, rv, n_ret and quote volume of the hour starting at h, from raw minutes."""
    m = raw_minutes(sym, h.strftime("%Y-%m"))
    if h.day == 1 and h.hour == 0:
        try:
            m = pd.concat([raw_minutes(sym, (h - pd.Timedelta("1min")).strftime("%Y-%m")).iloc[-5:], m])
        except FileNotFoundError:
            pass
    w = m[(m.index >= h - pd.Timedelta("1min")) & (m.index < h + pd.Timedelta("1h"))]
    rets = [np.log(w["c"].iloc[i] / w["c"].iloc[i - 1]) for i in range(1, len(w))
            if w.index[i] - w.index[i - 1] == pd.Timedelta("1min") and w.index[i] >= h]
    inh = w[w.index >= h]
    return {"minutes": len(inh), "close": float(inh["c"].iloc[-1]) if len(inh) else np.nan,
            "rv": float(np.sum(np.square(rets))), "n_ret": len(rets), "qvol": float(inh["qv"].sum())}


def close_before(sym, t):
    m = raw_minutes(sym, (t - pd.Timedelta("1min")).strftime("%Y-%m"))
    return float(m[m.index < t]["c"].iloc[-1])


def main():
    out = ["# xa-2 dry run: content inspection", "",
           "Written by `research/xasset2/inspect_dry2.py` from the dry run's record and cached refits (2024, open "
           "window). Each section opens outputs next to their source.", ""]
    fails = []
    rec = json.load(open(os.path.join(RD.REP, "READ2_dry.json")))
    if rec["code_sha256"] != RD.code_sha():
        fails.append("the dry run's code differs from the current code")
    L = RD.load_lock("dry")
    uni, _ = P2.load_universe()
    dec_start = pd.Timestamp(min(uni) + "-01", tz="UTC")
    P = P2.build(str(dec_start.date()), "2024-12-31")
    news = RD.news_for("dry")
    D = M2.assemble(P, dec_start, news)
    A, hours, syms = P["A"], P["hours"], list(P["syms"])
    # 1. source
    out += ["## 1. Hourly bars against the raw 1-minute files", "",
            "| coin | hour (UTC) | minutes file / raw | close file / raw | rv file / raw | n_ret file / raw | "
            "quote vol file / raw |", "|---|---|---|---|---|---|---|"]
    picks = []
    for lo, hi, n in (("2024-01-01", "2025-01-01", 6), ("2018-08-01", "2020-01-01", 3)):
        ks = np.where((hours >= pd.Timestamp(lo, tz="UTC")) & (hours < pd.Timestamp(hi, tz="UTC")))[0]
        got = 0
        while got < n:
            k, j = int(RNG.choice(ks)), int(RNG.integers(len(syms)))
            if A["minutes"][k, j] > 0:
                picks.append((k, j))
                got += 1
    k_out = int(np.where(hours == pd.Timestamp("2019-11-13 02:00", tz="UTC"))[0][0])
    picks.append((k_out, syms.index("BTCUSDT")))
    bad1 = 0
    for k, j in picks:
        r = raw_hour(syms[j], hours[k])
        f = {c: A[c][k, j] for c in ("minutes", "close", "rv", "n_ret", "qvol")}
        if f["minutes"] == 0:                                 # an hour without bars: the file holds no close
            f["close"] = np.nan
        same = all(np.isclose(np.nan_to_num(f[c], nan=-1), np.nan_to_num(r[c], nan=-1), rtol=1e-9, atol=1e-12)
                   for c in f)
        bad1 += not same
        out.append(f"| {syms[j]} | {hours[k]:%Y-%m-%d %H:%M} | {int(np.nan_to_num(f['minutes']))} / {r['minutes']} | "
                   f"{f['close']:.6g} / {r['close']:.6g} | {f['rv']:.4g} / {r['rv']:.4g} | "
                   f"{int(np.nan_to_num(f['n_ret']))} / {r['n_ret']} | {f['qvol']:.6g} / {r['qvol']:.6g} |")
    out += ["", f"Rows that differ: {bad1} of {len(picks)}. The last row is inside the 2019-11-13 exchange outage "
            "(no bars: minutes 0).", ""]
    if bad1:
        fails.append(f"{bad1} hourly rows differ from the raw files")
    # 2. universe
    out += ["## 2. Universe (point in time)", ""]
    for m in ("2018-08", "2020-03", "2022-05", "2024-01", "2024-12"):
        coins = P["table"][m]
        out.append(f"* {m} ({len(coins)}): " + ", ".join(c.replace("USDT", "") for c in coins))
    out.append("")
    # 3. news inputs against the files
    out += ["## 3. News inputs in the panel against the news run's files", ""]
    coin_f = pd.read_parquet(os.path.join(RD.NEWS["dev"], "coin_umap10.parquet")).set_index(["t", "symbol"])
    mkt_f = pd.concat([pd.read_parquet(os.path.join(RD.NEWS["dev"], "market_A2_umap10.parquet")),
                       pd.read_parquet(os.path.join(RD.NEWS["dev"], "market_A3_loose.parquet"))], axis=1)  # A2, then A3
    cols, mcols = list(coin_f.columns), list(mkt_f.columns)
    dec = pd.DatetimeIndex(D["dec"])
    ev = np.where(dec >= pd.Timestamp("2020-01-01 01:00", tz="UTC"))[0]
    bad3 = 0
    for i in RNG.choice(ev, 6, replace=False):
        t, s = dec[i], syms[D["j"][i]]
        fc = coin_f.loc[(t, s)].to_numpy(np.float32) if (t, s) in coin_f.index else np.full(len(cols), np.nan)
        fm = mkt_f.loc[t].to_numpy(np.float32)
        ok = np.allclose(D["XN_umap10"][i], fc, equal_nan=True) and np.allclose(D["MN_umap10"][i], fm, equal_nan=True)
        bad3 += not ok
        out.append(f"* {s} at {t:%Y-%m-%d %H:%M}: flag {D['on_umap10'][i]:.0f}; coin m24h_0 panel "
                   f"{D['XN_umap10'][i][cols.index('m24h_0')]:.5g} / file {fc[cols.index('m24h_0')]:.5g}; market "
                   f"m24h_0 {D['MN_umap10'][i][mcols.index('m24h_0')]:.5g} / {fm[mcols.index('m24h_0')]:.5g}; "
                   f"all {len(cols)} + {len(mcols)} values {'equal' if ok else 'DIFFER'}")
    out += ["", f"Rows that differ: {bad3} of 6. Rows with the union run's flag on: "
            f"{int((D['on_umap10'] > 0).sum()):,} of {len(dec):,}.", ""]
    if bad3:
        fails.append(f"{bad3} news rows differ from the files")
    # 4. forecasts
    cache = os.path.join(P2.XDIR, f"read2_dry_{rec['code_sha256'][:12]}")
    parts, ranges, pos = [], [], 0
    for t in rec["refits"]:
        idx_, o, _ = pickle.load(open(os.path.join(cache, f"refit_{pd.Timestamp(t).date()}.pkl"), "rb"))
        parts.append((idx_, o))
        ranges.append((pos, pos + len(idx_)))
        pos += len(idx_)
    idx, preds = S2.concat_preds(parts)
    ok24 = D["ok24"][idx]
    out += ["## 4. Variance forecasts at 24 h against the realised variance from raw minutes", "",
            "| coin | decision (UTC) | 24·σ30 (naive) | V0 | D-P | D-PN | ridge | realised (file) | realised (raw) |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    bad4 = 0
    for i in RNG.choice(np.where(ok24)[0], 6, replace=False):
        r_ = idx[i]
        k, j = D["k"][r_], D["j"][r_]
        t = P["dec"][k]
        raw = sum(raw_hour(syms[j], t + pd.Timedelta(hours=h))["rv"] for h in range(24))
        out.append(f"| {syms[j]} | {t:%Y-%m-%d %H:%M} | {24 * D['sig30'][r_]:.3g} | {preds['V0']['F24'][i]:.3g} | "
                   f"{preds['D-P']['vol24'][i]:.3g} | {preds['D-PN']['vol24'][i]:.3g} | "
                   f"{preds['ridge']['vol24'][i]:.3g} | {D['RV24'][r_]:.3g} | {raw:.3g} |")
        bad4 += not np.isclose(raw, D["RV24"][r_], rtol=1e-6, atol=1e-12)
    out += ["", f"Realised variances that differ from the raw files: {bad4} of 6."]
    if bad4:
        fails.append(f"{bad4} realised 24 h variances differ from the raw files")
    RV = D["RV24"][idx][ok24]
    out += ["", "QLIKE means over all scored 24 h rows of 2024 (lower is better):", ""]
    for name, F in (("V0", preds["V0"]["F24"]), ("B-vol", preds["Bvol"]["F24"]), ("ridge", preds["ridge"]["vol24"]),
                    ("gbm", preds["gbm"]["vol24"]), ("D-P", preds["D-P"]["vol24"]), ("D-PN", preds["D-PN"]["vol24"]),
                    ("D-PN-pca", preds["D-PN-pca"]["vol24"]), ("D-PN-noCC", preds["D-PN-noCC"]["vol24"])):
        out.append(f"* {name}: {np.mean(EV.qlike(RV, F[ok24])):.4f}; forecast/realised median "
                   f"{np.median(F[ok24] / RV):.3f}")
    out.append("")
    # 5. book
    H = 24
    ks = S2.SX.rebalance_k(D, idx, H)
    per = S2.SX.periods(D, idx, preds["D-P"][f"ret{H}"], H, ks)
    b = EV.ls_book(per, S2.H_L)
    out += ["## 5. The P-ret-24 book (D-P): first three rebalances", ""]
    for (k, coins, p, r), (_, row) in zip(per[:3], b.head(3).iterrows()):
        order = np.argsort(-p)
        top = ", ".join(f"{syms[coins[i]].replace('USDT', '')} {r[i] * 100:+.1f}%" for i in order[:5])
        bot = ", ".join(f"{syms[coins[i]].replace('USDT', '')} {r[i] * 100:+.1f}%" for i in order[-5:])
        out.append(f"* {P['dec'][k]:%Y-%m-%d %H:%M}: {len(coins)} coins; predicted top 5: {top}; bottom 5: {bot}; "
                   f"book {int(row['n_long'])} long, {int(row['n_short'])} short, gross {row['gross'] * 1e4:+.1f} bp, "
                   f"turnover {row['turnover']:.2f}")
    k0, coins0, p0, r0 = per[0]
    t0 = P["dec"][k0]
    out += ["", f"Over 2024: {len(b)} rebalances; net at 7 bp {b['net'].mean() * 1e4:+.2f} bp per rebalance.", "",
            f"Realised 24 h returns at {t0:%Y-%m-%d %H:%M}, panel against raw minutes (last close before t and before "
            "t + 24 h):", "", "| coin | panel | raw |", "|---|---:|---:|"]
    bad5 = 0
    for i in list(np.argsort(-p0)[:3]) + list(np.argsort(-p0)[-3:]):
        sym = syms[coins0[i]]
        raw_r = close_before(sym, t0 + pd.Timedelta("24h")) / close_before(sym, t0) - 1
        bad5 += not np.isclose(raw_r, r0[i], rtol=1e-6, atol=1e-9)
        out.append(f"| {sym} | {r0[i] * 100:+.3f}% | {raw_r * 100:+.3f}% |")
    out += ["", f"Rows that differ: {bad5} of 6.", ""]
    if bad5:
        fails.append(f"{bad5} realised returns differ from the raw files")
    # 6. gate failure controls
    out += ["## 6. Gate failure controls (read2.gate on the dry run's inputs)", ""]
    clean, _, _ = RD.gate(P, D, idx, preds, ranges, L, "dry")
    out.append(f"* Clean: {'passes' if not clean else 'FAILS: ' + '; '.join(clean)}")
    if clean:
        fails.append("the clean gate fails")
    controls = []
    ok_drop = P["tg"][24]["ok"].copy()
    y24 = (P["dec"].year == 2024)
    kk, jj = np.nonzero(ok_drop & P["elig"] & y24[:, None])
    drop = RNG.choice(len(kk), int(0.01 * len(kk)), replace=False)
    ok_drop[kk[drop], jj[drop]] = False
    controls.append(("1% of 2024's scored 24 h rows dropped", "A7 1a",
                     lambda: RD.gate(dict(P, tg={**P["tg"], 24: dict(P["tg"][24], ok=ok_drop)}), D, idx, preds, ranges,
                                     L, "dry")))
    pr = copy.deepcopy({"D-P": preds["D-P"]})
    first = int(np.where(ok24)[0][0])
    pr["D-P"]["vol24"][first] = np.nan
    controls.append(("one non-finite D-P forecast", "non-finite",
                     lambda: RD.gate(P, D, idx, {**preds, **pr}, ranges, L, "dry")))
    pc = copy.deepcopy({"ridge": preds["ridge"]})
    a0, b0 = ranges[1]
    pc["ridge"]["vol4"][a0:b0] = 1.0
    controls.append(("ridge's 4 h forecasts constant in the second refit", "constant",
                     lambda: RD.gate(P, D, idx, {**preds, **pc}, ranges, L, "dry")))
    tbl = dict(P["table"])
    tbl["2024-03"] = list(tbl["2024-03"])[:20]
    controls.append(("2024-03 with 20 eligible symbols", "A7 1c",
                     lambda: RD.gate(dict(P, table=tbl), D, idx, preds, ranges, L, "dry")))
    L2 = copy.deepcopy(L)
    L2["news_models"]["umap10"] = "0" * 64
    controls.append(("a frozen map's sha256 changed", "frozen",
                     lambda: RD.gate(P, D, idx, preds, ranges, L2, "dry")))
    tmp = tempfile.mkdtemp()
    runs0 = RD.runs
    try:
        dirs = []
        for d in (RD.NEWS["dev"], RD.NEWS["dev"] + "_nocc"):
            nd = os.path.join(tmp, os.path.basename(d))
            os.makedirs(nd)
            shutil.copy(os.path.join(d, "manifest.json"), nd)
            dirs.append(nd)
        m = json.load(open(os.path.join(dirs[1], "manifest.json")))
        m["unplaced"]["umap10"] = 1
        json.dump(m, open(os.path.join(dirs[1], "manifest.json"), "w"))

        def unplaced():
            RD.runs = lambda mode: [("dev", dirs[0], dirs[1])]
            try:
                return RD.gate(P, D, idx, preds, ranges, L, "dry")
            finally:
                RD.runs = runs0
        controls.append(("one unplaced headline in the noCC run's manifest", "A7 item 3", unplaced))
        for label, tag, fn in controls:
            f_, _, _ = fn()
            hit = [x for x in f_ if tag in x]
            good = bool(hit) and len(f_) == len(hit)
            out.append(f"* {label}: {'fails as it must' if good else 'DID NOT FAIL AS IT MUST'} ({'; '.join(f_)[:200]})")
            if not good:
                fails.append(f"control '{label}' did not fail by its own condition")
    finally:
        RD.runs = runs0
        shutil.rmtree(tmp, ignore_errors=True)
    out += ["", "RESULT PASS" if not fails else "RESULT FAIL: " + "; ".join(fails)]
    with open(os.path.join(RD.REP, "INSPECT_dry2.md"), "w") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out[-12:]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
