"""IN-SAMPLE replay of the draft regime/leverage rule (reports/research/regime_leverage/PREREG_regime_leverage.md,
DRAFT of 2026-12-07) on the windows that suggested it. Not evidence: the rule was chosen after seeing 2022–24
(POSTHOC_regimes.md). It shows what the rule would have done there and how large an effect a one-time read of 2025
could detect. Reads only forecasts already computed: the lock-1 read's cache (2022–24) and the development cache
(2021); nothing is refitted and nothing after 2024-12-31 is read.

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json CRYPTO_DATA=… python3 -I research/regime_leverage/insample.py

The rule (draft §3), on decision times t at 00, 04, 08, 12, 16, 20 UTC (candle closes), held for (t, t + 4 h]:
    f_t     the 4-hour forecast of M with ridge (lock 1's A4 choice of α), trained as in lock 1
    conf_t  rank of |f_t| among the forecaster's |f| over the previous 2,880 15-minute candles (at least 1,000),
            terciles low / mid / high
    vol_t   M's har_1d (log of the mean 15-minute realised variance over the last day) against the 2020–21 tercile
            cut points of POSTHOC_regimes.json: low / mid / high
    e_t     sign(f_t) × L_t, L_t = 0 if conf_t is low, else 2 if vol_t is high, else 1
P&L per period: e_t·(exp(y_t) − 1) − c·|e_t − e_{t−1}| − e_t·(funding settled in (t, t + 4 h]), c = 5 bp (10 bp
sensitivity); y_t is the BTC log return from entry at t to entry at t + 4 h (market.targets).
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CN = os.path.join(ROOT, "research", "crypto_news")
sys.path.insert(0, CN)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import mplus as MP  # noqa: E402
import read as RD  # noqa: E402

LOCKED_CODE = "c841f29c03e0"
OUT = os.path.join(ROOT, "reports", "research", "regime_leverage")


def hac_mean(x, lag):
    """Mean, Newey–West t (Bartlett, `lag`) and one-sided p for mean > 0."""
    x = np.asarray(x, float)
    u = x - x.mean()
    s = (u @ u) / len(x)
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / len(x)
    t = x.mean() / np.sqrt(s / len(x))
    return float(x.mean()), float(t), float(1 - norm.cdf(t))


def periods(f, har, y, fund, cuts, first, last):
    """One row per decision time in (first, last]: forecast, regimes, exposures and P&L of the rule and comparators."""
    rank = f.abs().rolling(2880, min_periods=1000).rank(pct=True)
    conf = pd.Series(np.where(rank.isna(), np.nan, np.searchsorted([1 / 3, 2 / 3], rank.values, side="right")), f.index)
    vol = pd.Series(np.where(har.isna(), np.nan, np.searchsorted(cuts, har.values, side="right")), f.index)
    T = f.index[(f.index > first) & (f.index <= last) & (f.index.minute == 0) & (f.index.hour % 4 == 0)]
    P = pd.DataFrame({"f": f.reindex(T), "conf": conf.reindex(T), "vol": vol.reindex(T), "y": y.reindex(T)}, index=T)
    P = P[P[["f", "conf", "vol", "y"]].notna().all(axis=1) & (P["f"] != 0)]
    # funding: settlements with time in (t, t + 4 h], summed
    ft = fund.index.values.astype("datetime64[ns]").astype(np.int64)
    t0 = P.index.values.astype("datetime64[ns]").astype(np.int64)
    c = np.concatenate([[0.0], np.cumsum(fund.values)])
    lo = np.searchsorted(ft, t0, side="right")
    hi = np.searchsorted(ft, t0 + np.int64(4 * 3600 * 10 ** 9), side="right")
    P["funding"] = c[hi] - c[lo]
    s = np.sign(P["f"])
    lev = np.where(P["conf"] == 0, 0.0, np.where(P["vol"] == 2, 2.0, 1.0))
    P["rule"] = s * lev
    P["rule_1x"] = s * np.minimum(lev, 1.0)                  # the regime filter without leverage
    P["sign_1x"] = s                                         # the forecaster on every period
    P["long_1x"] = 1.0                                       # always long
    return P


def pnl(P, col, c):
    e = P[col].values
    prev = np.concatenate([[0.0], e[:-1]])
    gap = np.concatenate([[False], np.diff(P.index.values).astype("timedelta64[h]").astype(int) != 4])
    prev[gap] = 0.0                                          # after a missing period the book starts flat
    return e * np.expm1(P["y"].values) - c * np.abs(e - prev) - e * P["funding"].values


def summary(P, col, c):
    r = pnl(P, col, c)
    m, t, p = hac_mean(r, 6)
    eq = np.cumsum(np.log1p(np.maximum(r, -0.999)))
    dd = float(np.max(np.maximum.accumulate(eq) - eq))
    inv = P[col].values != 0
    up = P["y"].values > 0
    hit = float(((P[col].values > 0) == up)[inv].mean()) if inv.any() else float("nan")
    return {"periods": int(len(r)), "invested_share": float(inv.mean()), "mean_bp": m * 1e4, "t": t, "p": p,
            "sharpe_ann": float(r.mean() / r.std() * np.sqrt(6 * 365)) if r.std() > 0 else float("nan"),
            "total_log": float(eq[-1]), "max_drawdown_log": dd, "hit_when_invested": hit,
            "turnover_per_period": float(np.abs(np.diff(np.concatenate([[0.0], P[col].values]))).mean()),
            "sd_bp": float(r.std() * 1e4)}


def funding_until(month):
    """BTCUSDT funding settlements from the monthly files up to `month` (YYYY-MM); later files are not opened."""
    import re
    import futures_check as FC
    paths = [p for p in FC.files("fundingRate", "BTCUSDT") if re.search(r"(\d{4}-\d{2})\.zip$", str(p)).group(1) <= month]
    f = pd.concat([FC.read_zip(p) for p in paths], ignore_index=True)
    f["t"] = pd.to_datetime(f["calc_time"], unit="ms", utc=True)
    return MP.clean_funding(f)


def main():
    cuts = json.load(open(os.path.join(RD.REP, "POSTHOC_regimes.json")))["cuts_2020_21"]["vol"]
    R = json.load(open(os.path.join(RD.REP, "READ_validation.json")))
    if R["code_sha256"][:12] != LOCKED_CODE:
        raise SystemExit("READ_validation.json is not the read this replay was written for")
    hp = RD.hp_of(R["a4"]["4h|A3:loose|ridge"]["hp_bench"])            # M's A4 choice at 4 h, ridge
    M, Y = BD.build_market("BTCUSDT", "2020-01-01", "2024-12-31 23:59:59")
    y = Y["4h"][0]
    fund = funding_until("2024-12")
    fc = RD.Forecasts.__new__(RD.Forecasts)
    fc.dir = os.path.join(RD.NL.ROOT, "feat", f"read_validation_{LOCKED_CODE}")
    f_val = pd.read_pickle(fc.path(("btc", "4h", "M", "BENCH", "ridge", hp, 0))).reindex(M.index)
    f_dev = pd.read_pickle(os.path.join(RD.NL.ROOT, "feat", "dev_oos_0.94", "4h_M_ridge.pkl"))[str(hp)].reindex(M.index)
    out = {"note": "IN-SAMPLE replay of the DRAFT rule on the windows that suggested it; not evidence", "alpha": hp,
           "vol_cuts_2020_21": cuts, "windows": {}}
    for name, f, first, last in (("2021 (development)", f_dev, "2021-01-01", "2021-12-31 23:59:59"),
                                 ("2022-24 (lock-1 validation; the rule was chosen here)", f_val, "2022-01-01",
                                  "2024-12-31 23:59:59")):
        P = periods(f, M["har_1d"], y, fund, cuts, RD.ts(first), RD.ts(last))
        w = {"regime_shares": {"conf_low": float((P["conf"] == 0).mean()), "vol_high": float((P["vol"] == 2).mean()),
                               "levered_2x": float((np.abs(P["rule"]) == 2).mean())},
             "funding_mean_bp_per_period": float(P["funding"].mean() * 1e4)}
        for c in (0.0, 0.0005, 0.0010):
            w[f"cost_{int(c * 1e4)}bp"] = {col: summary(P, col, c) for col in ("rule", "rule_1x", "sign_1x", "long_1x")}
            d1 = pnl(P, "rule", c) - pnl(P, "long_1x", c)
            d2 = pnl(P, "rule", c) - pnl(P, "sign_1x", c)
            w[f"cost_{int(c * 1e4)}bp"]["rule_minus_long"] = dict(zip(("mean_bp", "t", "p"), hac_mean(d1, 6)))
            w[f"cost_{int(c * 1e4)}bp"]["rule_minus_sign"] = dict(zip(("mean_bp", "t", "p"), hac_mean(d2, 6)))
            for k in ("rule_minus_long", "rule_minus_sign"):
                w[f"cost_{int(c * 1e4)}bp"][k]["mean_bp"] *= 1e4
        out["windows"][name] = w
        print(name, json.dumps(w["cost_5bp"]["rule"]), flush=True)
    # power of a one-time read of 2025-01-01 .. 2025-12-03 (6 periods a day), from the 2022-24 sd of the rule's P&L
    n25 = 6 * ((pd.Timestamp("2025-12-04") - pd.Timestamp("2025-01-01")).days)
    sd = out["windows"]["2022-24 (lock-1 validation; the rule was chosen here)"]["cost_5bp"]["rule"]["sd_bp"]
    mde = (norm.ppf(0.95) + norm.ppf(0.80)) * sd / np.sqrt(n25)
    m_in = out["windows"]["2022-24 (lock-1 validation; the rule was chosen here)"]["cost_5bp"]["rule"]["mean_bp"]
    out["power_2025"] = {"periods": n25, "sd_bp_2022_24": sd, "min_detectable_mean_bp_80pct": float(mde),
                         "power_if_true_mean_equals_in_sample": float(norm.cdf(m_in / (sd / np.sqrt(n25)) - norm.ppf(0.95)))}
    print("power", out["power_2025"])
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "INSAMPLE_draft_rule.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
