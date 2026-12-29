"""Crypto lab, step 2b: content contract for the saved D-vol-24 / V0 forecasts, and L1's daily variance forecasts.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/lab_forecasts.py    # writes LAB_FORECASTS.json

Input: reports/research/crypto_lab/dvol_forecasts_btc_eth_2022_2024.npz, written by dvol_check.py from the refits that
xa-1's locked read scored. A row's forecast is the variance of the coin's 1-minute log returns over the next 1 h (D_vol1,
V0_F1) or 24 h (D_vol24, V0_F24) after decision_utc_s, from data up to that second. Not annualised.

L1 uses the 00:00 UTC rows of D_vol24 and V0_F24, and trailing30(): the mean daily variance of the 30 days before the
decision, from the same 1-minute returns, so that all three are in the same units.

timing(): the forecasts are matched to volatility rebuilt here from the candles, with the candles moved by -3 .. +3 h.
If a row's label were wrong by an hour, the best match would not be at 0. Each forecast must also match its own coin
better than the other one, or the coin labels are swapped. It uses volatility only, no strategy return.
"""
import hashlib
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
_s = importlib.util.spec_from_file_location("lab_data", HERE / "lab_data.py")
LD = importlib.util.module_from_spec(_s)
sys.modules["lab_data"] = LD
_s.loader.exec_module(LD)
InputDefect = LD.InputDefect

FILE = REPO / "reports" / "research" / "crypto_lab" / "dvol_forecasts_btc_eth_2022_2024.npz"
SHA256 = "74a75715644be2edbe4c4e4d67dfe9780f2af867e3d15b828b60c0bf595af0c5"
OUT = REPO / "reports" / "research" / "crypto_lab" / "LAB_FORECASTS.json"
FC = ("D_vol1", "D_vol24", "V0_F1", "V0_F24")
START, END = "2022-01-01 00:00", "2024-12-31 23:00"
KNOWN_ABSENT = ["2023-03-24 14:00"]             # the hour after the exchange outage of 2023-03-24, both coins
VOL_RANGE = {"24": (0.05, 6.0), "1": (0.02, 10.0)}   # annualised volatility a 24 h / 1 h forecast may imply
RATIO_24_1 = (0.7, 1.5)                         # median 24 h forecast over 24 x the 1 h forecast
RATIO_30D = (1 / 20, 20)                        # midnight forecast over the trailing 30-day variance
SHIFTS = range(-3, 4)


def need(ok, what):
    if not ok:
        raise InputDefect(f"forecasts: {what}")


def read(path=None, sha=None):
    """All rows through the contract: one frame per coin, indexed by decision time (UTC)."""
    blob = Path(FILE if path is None else path).read_bytes()
    need(hashlib.sha256(blob).hexdigest() == (SHA256 if sha is None else sha), "sha256 differs from the pinned file")
    z = np.load(FILE if path is None else path, allow_pickle=False)
    need(sorted(z.files) == sorted(FC + ("decision_utc_s", "symbol")), f"arrays {sorted(z.files)}")
    t, s = z["decision_utc_s"], z["symbol"]
    need(t.dtype == np.int64 and all(z[k].dtype == np.float64 for k in FC), "wrong number types")
    need(all(z[k].shape == t.shape for k in FC) and s.shape == t.shape, "arrays of different length")
    need(set(np.unique(s)) == set(LD.SYMS), f"coins {sorted(set(s))}")
    want = pd.date_range(START, END, freq="h", tz="UTC").difference(pd.to_datetime(KNOWN_ABSENT, utc=True))
    out = {}
    for sym in LD.SYMS:
        m = s == sym
        d = pd.DataFrame({k: z[k][m] for k in FC}, index=pd.to_datetime(t[m], unit="s", utc=True))
        need(d.index.is_monotonic_increasing and d.index.is_unique, f"{sym}: hours repeated or out of order")
        need(len(d) == len(want) and (d.index == want).all(), f"{sym}: hours differ from the expected {len(want)}")
        v = d.to_numpy()
        need(np.isfinite(v).all() and (v > 0).all(), f"{sym}: a forecast is missing, zero or negative")
        for k in FC:
            h = "24" if k.endswith("24") else "1"
            a = np.sqrt(d[k] * 8760 / int(h))
            need(a.between(*VOL_RANGE[h]).all(), f"{sym} {k}: implied volatility {a.min():.3f} .. {a.max():.3f}")
        for a, b in (("D_vol24", "D_vol1"), ("V0_F24", "V0_F1")):
            r = float((d[a] / (24 * d[b])).median())
            need(RATIO_24_1[0] <= r <= RATIO_24_1[1], f"{sym}: {a} is {r:.2f} times 24 x {b}")
        out[sym] = d
    return out


def returns2(k):
    """Squared 1-minute log returns between bars exactly one minute apart, and the time each bar ended (ms)."""
    ok = np.diff(k["open_ms"]) == LD.MIN
    r = np.diff(np.log(k["close"]))
    return k["open_ms"][1:][ok] + LD.MIN, r[ok] ** 2


def trailing(k, T, minutes):
    """Variance over the `minutes` before each T (ms), scaled for missing minutes. Uses bars that had ended by T."""
    end, r2 = returns2(k)
    c = np.r_[0.0, np.cumsum(r2)]
    hi = np.searchsorted(end, T, side="right")
    lo = np.searchsorted(end, T - minutes * LD.MIN, side="right")
    n = hi - lo
    if (n < 0.9 * minutes).any() and minutes > 1440:
        raise InputDefect(f"less than 90% of the last {minutes} minutes present")
    return np.maximum(c[hi] - c[lo], 0) * minutes / np.maximum(n, 1), n


def to_ms(ix):
    return np.array([int(x.timestamp()) * 1000 for x in ix], dtype="int64")


def l1_daily(fc, candles):
    """L1's three variance forecasts for the next 24 h at each 00:00 UTC of 2022-01-01 .. 2024-12-31."""
    out = {}
    days = pd.date_range("2022-01-01", "2024-12-31", freq="D", tz="UTC")
    for sym in LD.SYMS:
        d = fc[sym].reindex(days)[["D_vol24", "V0_F24"]]
        need(not d.isna().any().any(), f"{sym}: a midnight forecast is missing")
        d["trail30"] = trailing(candles[sym], to_ms(days), 30 * 1440)[0] / 30
        for k in ("D_vol24", "V0_F24"):
            r = d[k] / d["trail30"]
            need(r.between(*RATIO_30D).all(), f"{sym} {k}: {r.min():.2f} .. {r.max():.2f} times the trailing variance")
        out[sym] = d
    return out


def fit_r2(y, X, q):
    """R² of y on X fitted within each quarter (each quarter had its own model), pooled."""
    e = s = 0.0
    for v in np.unique(q):
        m = q == v
        b, *_ = np.linalg.lstsq(X[m], y[m], rcond=None)
        e += ((y[m] - X[m] @ b) ** 2).sum()
        s += ((y[m] - y[m].mean()) ** 2).sum()
    return 1 - e / s


def timing(fc, candles):
    """R² of each 24 h forecast on past volatility rebuilt from the candles, by shift of the candles in hours; and on
    the other coin's candles at shift 0."""
    res = {}
    for sym in LD.SYMS:
        d = fc[sym]
        t = d.index[(d.index >= pd.Timestamp("2022-01-01 03:00", tz="UTC")) & (d.index <= pd.Timestamp("2024-12-31 20:00", tz="UTC"))]
        q = (t.year * 10 + t.quarter).to_numpy()
        cal = np.c_[np.eye(24)[t.hour], np.eye(7)[t.dayofweek][:, 1:]]
        res[sym] = {"D_vol24": {}, "V0_F24": {}}
        other = next(s for s in LD.SYMS if s != sym)
        for h, src in [(h, sym) for h in SHIFTS] + [("other coin", other)]:
            T = to_ms(t) + (0 if src == other else h) * 60 * LD.MIN
            v = [trailing(candles[src], T, 60 * w) for w in (1, 4, 24, 168, 720)]
            keep = np.all([n > 0 for _, n in v], axis=0)
            X = np.c_[cal, np.log(np.maximum(np.stack([a for a, _ in v], 1), 1e-12))]
            for k in res[sym]:
                res[sym][k][h] = round(float(fit_r2(np.log(d.loc[t, k].to_numpy())[keep], X[keep], q[keep])), 5)
        for k, r in res[sym].items():
            best = max(SHIFTS, key=r.get)
            need(best == 0, f"{sym} {k}: matches the candles best at {best:+d} h, not at its own time")
            need(r[0] > r["other coin"], f"{sym} {k}: matches {other} better than its own candles")
    return res


def load_candles(pool=None):
    return {s: LD.load(s, "2021-11", "2024-12", pool=pool) for s in LD.SYMS}


def main():
    res, fails = {}, []
    try:
        fc = read()
        with ProcessPoolExecutor(4) as pool:
            candles = load_candles(pool)
        res["timing_r2_by_shift_hours"] = timing(fc, candles)
        day = l1_daily(fc, candles)
        for sym, d in day.items():
            w = np.sqrt(0.20 ** 2 / (365 * d))              # position for a 20% volatility target, before any cap
            res[sym] = {"hours": len(fc[sym]), "midnights": len(d), "position_at_20pct_target": {
                k: {"mean": round(float(w[k].mean()), 4), "max": round(float(w[k].max()), 3),
                    "days_above_1": int((w[k] > 1).sum()), "traded_per_year": round(float(w[k].diff().abs().sum() / 3), 2)}
                for k in d},
                "mean_position_vs_V0": {k: round(float(w[k].mean() / w["V0_F24"].mean()), 4) for k in d}}
    except InputDefect as e:
        fails.append(str(e))
    res["file_sha256"], res["code_sha256"] = SHA256, hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    res["failures"], res["passed"] = fails, not fails
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
