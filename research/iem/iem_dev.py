"""Implied earnings move · DEVELOPMENT ONLY (PREREG_IEM.md, Amendments 1-2). Nothing after 2025-12-31 is read.

    python research/iem/iem_dev.py RAW_DIR SPY_DAILY DTB3_CSV CENSUS_V2

Fit (a, b, g) on development events with report sessions 2024-03-01..2025-06-30, evaluate the frozen candidate on the
inner holdout 2025-07-01..2025-12-31, and compute power for the confirmation window from the census's 2026 covered
event counts (counts only). Writes research/iem/DEV_RESULT.json.
"""
import gzip
import glob
import json
import math
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "research", "eventrisk"))
sys.path.insert(0, os.path.join(ROOT, "research", "p8"))
import study as ER  # noqa: E402

SEAL = pd.Timestamp("2025-12-31")
FIT_END, HOLD = pd.Timestamp("2025-06-30"), (pd.Timestamp("2025-07-01"), pd.Timestamp("2025-12-31"))
NY = ZoneInfo("America/New_York")
Z = 3.084227          # one admission cell at N = 98
K = 5


def bs(S, K_, T, r, vol, call):
    if vol <= 0 or T <= 0:
        return max(0.0, (S - K_) if call else (K_ - S))
    d1 = (math.log(S / K_) + (r + 0.5 * vol * vol) * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    if call:
        return S * norm.cdf(d1) - K_ * math.exp(-r * T) * norm.cdf(d2)
    return K_ * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def iv(price, S, K_, T, r, call):
    lo, hi = bs(S, K_, T, r, 1e-4, call), bs(S, K_, T, r, 5.0, call)
    if not (lo < price < hi):
        return None
    return brentq(lambda v: bs(S, K_, T, r, v, call) - price, 1e-4, 5.0, xtol=1e-7)


def nw(x, lags=4):
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = d @ d / n
    for l in range(1, lags + 1):
        v += 2 * (1 - l / (lags + 1)) * (d[l:] @ d[:-l]) / n
    return float(x.mean()), math.sqrt(v), n            # mean, long-run SD, n


def main(raw, spy_daily, dtb3, census):
    D = ER.build()
    S, e, sd_d = D["S"], D["e"], D["sd_d"]
    cs = pd.DataFrame(D["cs"], index=S, columns=e.columns)
    assert S[-1] <= SEAL
    # the baseline's market beta and market variance, exactly as in study.load()
    import prices as PX
    A = PX.panel()
    A = A[A.index <= SEAL]
    r = A.pct_change(fill_method=None)
    rm = r["SPY"]
    names = list(e.columns)
    rr = r[names]
    lo, hi = np.minimum(-2 * rm, 4 * rm), np.maximum(-2 * rm, 4 * rm)
    w = rr.clip(lower=lo, upper=hi, axis=0)
    ols = w.rolling(252, min_periods=200).cov(rm).div(rm.rolling(252, min_periods=200).var(), axis=0)
    beta = (2 / 3 * ols + 1 / 3).shift(1)
    vm = ER.sigma(rm.to_frame()).iloc[:, 0] ** 2
    cal = pd.DatetimeIndex(sorted(pd.to_datetime(pd.read_parquet(spy_daily, columns=["close"]).index)))
    rate = pd.read_csv(dtb3, parse_dates=["date"]).set_index("date")["v"].astype(float).div(100)

    rows, drops = [], {"no_column": 0, "not_session": 0, "reaction_mismatch": 0, "no_iv": 0, "nan_baseline": 0}
    for p in sorted(glob.glob(os.path.join(raw, "*.json.gz"))):
        R = json.load(gzip.open(p, "rt"))
        ev = R["event"]
        tk, win, rea = ev["ticker"], pd.Timestamp(ev["window"]), pd.Timestamp(ev["reaction"])
        assert rea <= SEAL, "sealed event in development input"
        if tk not in e.columns:
            drops["no_column"] += 1
            continue
        if win not in S:
            drops["not_session"] += 1
            continue
        t = S.get_loc(win)
        if t + 1 >= len(S) or S[t + 1] != rea:
            drops["reaction_mismatch"] += 1
            continue
        F0 = float(cs.loc[win, tk] * sd_d.loc[win, tk] ** 2)
        e1 = float(e.loc[rea, tk])
        b, sm, sdd = float(beta.loc[rea, tk]), float(vm.loc[win]), float(sd_d.loc[win, tk] ** 2)
        if not all(np.isfinite([F0, e1, b, sm, sdd])) or F0 <= 0:
            drops["nan_baseline"] += 1
            continue
        exp = pd.Timestamp(R["expiry"])
        n = int(((cal > win) & (cal <= exp)).sum())
        rt = float(rate.asof(win))
        px = {}
        for bar in R["stock_bars"]:
            px[bar["t"][:16]] = bar.get("vw") or bar["c"]
        ivs, wts, bad = [], [], 0
        for sym, trades in R["option_trades"].items():
            call = sym[-9] == "C"
            for tr in trades:
                ts = pd.Timestamp(tr["t"]).tz_convert("UTC")
                s_px = px.get(ts.strftime("%Y-%m-%dT%H:%M"))
                if s_px is None:
                    bad += 1
                    continue
                ny = ts.tz_convert(NY)
                f = max(0.0, (16 * 60 - (ny.hour * 60 + ny.minute + ny.second / 60)) / 390)
                v = iv(float(tr["p"]), float(s_px), float(R["strike"]), (n + f) / 252, rt, call)
                if v is None:
                    bad += 1
                    continue
                ivs.append(v)
                wts.append(float(tr["s"]))
        if not ivs:
            drops["no_iv"] += 1
            continue
        siv = float(np.average(ivs, weights=wts))
        V = siv ** 2 * n / 252
        I = V - n * b * b * sm - (n - 1) * sdd
        rows.append(dict(ticker=tk, window=win, reaction=rea, n=n, F0=F0, I=I, e2=e1 * e1, iv=siv, dropped_trades=bad,
                         used_trades=len(ivs), timing=ev["timing"]))
    X = pd.DataFrame(rows)
    X["pos"] = X.I > 0
    fit = X[(X.reaction <= FIT_END) & X.pos]

    def loss(th):
        a, bb, g = th
        F1 = np.exp(a + bb * np.log(fit.F0) + g * np.log(fit.I))
        return float(np.mean(fit.e2 / F1 + np.log(F1)))

    th = minimize(loss, x0=[0.0, 1.0, 0.0], method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-9, maxiter=4000)).x
    X["F1"] = np.where(X.pos, np.exp(th[0] + th[1] * np.log(X.F0) + th[2] * np.log(X.I.clip(lower=1e-12))), X.F0)
    X["D"] = X.e2 / X.F0 - X.e2 / X.F1 + np.log(X.F0 / X.F1)
    H = X[(X.reaction >= HOLD[0]) & (X.reaction <= HOLD[1])].copy()
    H["week"] = H.reaction.dt.to_period("W-FRI")
    wk = H.groupby("week").D.agg(["mean", "size"])
    wk = wk[wk["size"] >= 10]
    m, lr, nweeks = nw(wk["mean"].values)
    C = pd.DataFrame([json.loads(l) for l in open(census)])
    C = C[(C.v2 == "ok") & (C.reaction > "2025-12-31") & (C.days_to_expiry.fillna(0) <= 35)]
    near = C[["n_atm_call", "n_atm_put"]].min(axis=1) >= K
    second = C[["n_2nd_call", "n_2nd_put"]].min(axis=1) >= K
    C = C[near | second]
    cw = pd.to_datetime(C.reaction).dt.to_period("W-FRI").value_counts()
    n_conf = int((cw >= 10).sum())
    delta = 0.5 * m
    se = lr / math.sqrt(max(n_conf, 1))
    power = float(norm.cdf(delta / se - Z)) if se > 0 else float("nan")
    out = dict(
        written_utc=datetime.now(timezone.utc).isoformat(), sealed_after=str(SEAL.date()),
        events_used=int(len(X)), drops=drops, positive_I=int(X.pos.sum()), fallback_to_baseline=int((~X.pos).sum()),
        trades_used=int(X.used_trades.sum()), trades_dropped=int(X.dropped_trades.sum()),
        fit=dict(window=f"..{FIT_END.date()}", events=int(len(fit)), a=float(th[0]), b=float(th[1]), g=float(th[2])),
        holdout=dict(window=f"{HOLD[0].date()}..{HOLD[1].date()}", events=int(len(H)), weeks_ge10=nweeks,
                     mean_event_D=float(H.D.mean()), weekly_mean_D=m, weekly_longrun_sd=lr,
                     t_nw=m / (lr / math.sqrt(nweeks)) if lr > 0 else float("nan"),
                     qlike_ratio=float((H.e2 / H.F1 - np.log(H.e2.clip(lower=1e-300) / H.F1) - 1).mean()
                                       / (H.e2 / H.F0 - np.log(H.e2.clip(lower=1e-300) / H.F0) - 1).mean()),
                     realised_over_forecast_F0=float(H.e2.sum() / H.F0.sum()),
                     realised_over_forecast_F1=float(H.e2.sum() / H.F1.sum())),
        power=dict(z=Z, delta_half_holdout=delta, confirmation_weeks_ge10=n_conf,
                   confirmation_covered_events=int(len(C)), se=se, power=power,
                   rule="P >= 0.5 to read as an admission test (aim 0.8); below 0.5: measurement only"),
    )
    if os.environ.get("IEM_DUMP"):                     # private per-event development rows (design analysis only)
        X.to_parquet(os.environ["IEM_DUMP"])
    json.dump(out, open(os.path.join(HERE, "DEV_RESULT.json"), "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:5])
