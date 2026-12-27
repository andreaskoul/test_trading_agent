"""Crypto lab, step 1: are D-vol-1's forecasts still on hand, and are they the ones xa-1's locked read scored?

    CRYPTO_DATA=/home/user/crypto_data CRYPTO_READ_LOCK=reports/research/xasset/LOCK.json \
        python3 -I -W ignore research/crypto_lab/dvol_check.py

CRYPTO_READ_LOCK names xa-1's committed lock, which is what lets xa-1's data guard load 2022–24; that window was read by
xa-1 under that lock, and nothing here goes beyond it or scores anything xa-1 did not publish.

No model weights were saved by xa-1 (models.fit_d keeps the best state in memory only); the read cached each quarterly
refit's forecasts in read_validation_<code sha>/refit_<quarter>.pkl. This script:

1. requires the xa-1 code hash to equal the one in READ_validation.json;
2. rebuilds the read's panel exactly as read.py does and loads the 12 cached refits, refusing any whose rows differ;
3. re-scores them with the read's own evaluate() and requires D-vol-1, D-vol-4 and D-vol-24 to match the recorded
   statistics to 1e-12 (relative), so the cache is shown to be what was read;
4. failure control: the same scoring on a copy with one quarter's D-vol-1 forecasts scaled by 1.05 must NOT match;
5. counts BTCUSDT and ETHUSDT forecast rows per year and checks they are finite and positive.

It computes no sizing result and no return of any strategy. It writes reports/research/crypto_lab/DVOL_CHECK.json and
exits non-zero if any check fails (after writing the record).
"""
import copy
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "research", "xasset"))
import read as R  # noqa: E402  (xa-1's read module; imported first so it is not shadowed)
import models as MD  # noqa: E402
import panel as PN  # noqa: E402
import study as SD  # noqa: E402

REC = os.path.join(REPO, "reports", "research", "xasset", "READ_validation.json")
OUT = os.path.join(REPO, "reports", "research", "crypto_lab", "DVOL_CHECK.json")
FC = os.path.join(REPO, "reports", "research", "crypto_lab", "dvol_forecasts_btc_eth_2022_2024.npz")
CELLS = ("D-vol-1", "D-vol-4", "D-vol-24")


def close(a, b, rel=1e-12):
    return abs(a - b) <= rel * max(1.0, abs(b))


def score(D, P, B, parts):
    idx, preds = SD.concat_preds(parts)
    prim, _ = SD.evaluate(D, idx, preds, B, P)
    return {c: {"mean": float(prim[c]["mean"]), "ratio": float(prim[c]["ratio"])} for c in CELLS}


def main():
    rec = json.load(open(REC))
    sha = R.code_sha()
    res = {"code_sha256": sha, "recorded_code_sha256": rec["code_sha256"], "checks": {}, "failures": []}
    if os.environ.get("CRYPTO_READ_LOCK") != "reports/research/xasset/LOCK.json":
        res["failures"].append("run with CRYPTO_READ_LOCK=reports/research/xasset/LOCK.json (xa-1's lock)")
        return finish(res)
    if sha != rec["code_sha256"]:
        res["failures"].append("xa-1 code hash differs from the read record")
        return finish(res)
    start, stop = rec["window"]
    P = PN.build(str(PN.DEC_START.date()), stop)
    D = MD.assemble(P)
    dec = pd.DatetimeIndex(D["dec"])
    B = {k: np.array(v) for k, v in rec["buckets"].items()}
    cache = os.path.join(PN.XDIR, f"read_validation_{sha[:12]}")
    taus = R.quarter_starts(start, stop)
    end_t = pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h")
    parts, files = [], []
    for i, tau in enumerate(taus):
        nxt = taus[i + 1] if i + 1 < len(taus) else end_t + pd.Timedelta("1h")
        ev_idx = np.where((dec >= tau) & (dec < nxt) & (dec <= end_t))[0]
        f = os.path.join(cache, f"refit_{tau.date()}.pkl")
        if not os.path.exists(f):
            res["failures"].append(f"missing {os.path.basename(f)}")
            continue
        idx, out, _ = pickle.load(open(f, "rb"))
        if not np.array_equal(idx, ev_idx):
            res["failures"].append(f"{os.path.basename(f)}: rows differ from the rebuilt panel")
            continue
        parts.append((idx, out))
        files.append(os.path.basename(f))
    res["refit_files"] = files
    if len(parts) != len(taus):
        return finish(res)

    got = score(D, P, B, parts)
    for c in CELLS:
        want = rec["primary"][c]
        ok = close(got[c]["mean"], want["mean"]) and close(got[c]["ratio"], want["ratio"])
        res["checks"][f"reproduces {c}"] = {"ok": ok, "got": got[c],
                                            "recorded": {"mean": want["mean"], "ratio": want["ratio"]}}
        if not ok:
            res["failures"].append(f"{c} does not reproduce the recorded statistic")

    bad = copy.deepcopy(parts)
    bad[-1][1]["D"]["vol1"] = np.asarray(bad[-1][1]["D"]["vol1"]) * 1.05
    got_bad = score(D, P, B, bad)
    caught = not close(got_bad["D-vol-1"]["mean"], rec["primary"]["D-vol-1"]["mean"])
    res["checks"]["failure control: one quarter's D-vol-1 x 1.05 must not match"] = {
        "ok": caught, "got": got_bad["D-vol-1"]["mean"]}
    if not caught:
        res["failures"].append("failure control not caught")

    syms = np.asarray(P["syms"])          # the panel's symbol list; D["j"] indexes it
    names = syms[np.asarray(D["j"])]
    idx_all, preds = SD.concat_preds(parts)
    cov = {}
    for sym in ("BTCUSDT", "ETHUSDT"):
        m = names[idx_all] == sym
        yrs = pd.DatetimeIndex(dec[idx_all[m]]).year
        row = {}
        for h in ("vol1", "vol24"):
            v = np.asarray(preds["D"][h])[m]
            row[h] = {str(y): {"rows": int((yrs == y).sum()),
                               "finite_positive": int((np.isfinite(v[yrs == y]) & (v[yrs == y] > 0)).sum())}
                      for y in sorted(set(yrs))}
        cov[sym] = row
        if not len(yrs):
            res["failures"].append(f"no {sym} rows in the read")
    res["btc_eth_rows"] = cov
    if not res["failures"]:                       # keep BTC/ETH forecasts only once the cache is shown to be the read's
        m = np.isin(names[idx_all], ["BTCUSDT", "ETHUSDT"])
        hours = pd.DatetimeIndex(dec[idx_all[m]]).values.astype("datetime64[s]").astype(np.int64)
        V0 = {h: np.asarray(preds["V0"][f"F{h}"])[m] for h in (1, 24)}
        np.savez_compressed(FC, decision_utc_s=hours, symbol=names[idx_all[m]].astype("U8"),
                            D_vol1=np.asarray(preds["D"]["vol1"])[m], D_vol24=np.asarray(preds["D"]["vol24"])[m],
                            V0_F1=V0[1], V0_F24=V0[24])
        res["saved_forecasts"] = {"file": os.path.relpath(FC, REPO), "rows": int(m.sum()),
                                  "note": "forecast values only: decision time, symbol, D vol1/vol24 and V0 F1/F24 "
                                          "as xa-1 stored them; no realized values or returns"}
    return finish(res)


def finish(res):
    res["passed"] = not res["failures"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1, default=float)
    print(json.dumps({"passed": res["passed"], "failures": res["failures"]}))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
