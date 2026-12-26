"""Read M-1 (reports/research/multiasset/PREREG_M1.md): one trend book on 14 markets, 1976-01 - 2026-11.

    python3 -I -W ignore research/multiasset/read_m1.py --dry    # action 16: positions and costs 1976-01 - 1978-12
    python3 -I -W ignore research/multiasset/read_m1.py --read   # the read, once; refuses without a matching lock

--read runs only if LOCK_M1.json exists and the sha256 of every file it names still matches (code, data manifest,
data record and the pre-registration). The lock also fixes what the pre-registration leaves to the lock: the mode
(pass/fail or precision estimate, from the power table recomputed before the lock), h_L and h_R, the L cost per ETF
and the ETFs that are not easy to borrow (long-flat). Nothing here reads a window return before that.

--dry slices the panel at 1978-12 before the engine runs, and writes targets, holdings, turnover and costs, never a
return. The tests (test_read.py) use synthetic panels only.

The read saves RESULTS_M1.json, commits and pushes it, and only then exits 1 if an input contract failed (CLAUDE.md
rule 9). A condition A1-A4 that fails is a result, and the job exits 0.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import book  # noqa: E402
import data_m1  # noqa: E402

REPORTS = ROOT / "reports" / "research" / "multiasset"
PREREG = REPORTS / "PREREG_M1.md"
LOCK = REPORTS / "LOCK_M1.json"
RESULTS = REPORTS / "RESULTS_M1.json"
DRY = REPORTS / "DRY_M1.json"
DATA_RECORD = HERE / "data_m1.json"
LOCKED_FILES = ["research/multiasset/read_m1.py", "research/multiasset/book.py", "research/multiasset/data_m1.py",
                "research/multiasset/data_m1.json", "research/multiasset/data/m1_20261215/manifest.json",
                "reports/research/multiasset/PREREG_M1.md", "research/multiasset/power_m1.py",
                "research/multiasset/power_m1.json", "reports/research/multiasset/ALPACA_M1.json"]
POWER = "research/multiasset/power_m1.json"   # its lock_row holds the h_L and h_R the lock must copy (section 10)
ALPACA = "reports/research/multiasset/ALPACA_M1.json"   # its long_flat ETFs fix the lock's long_flat (2026-12-26)
PHI = NormalDist()

# ---------------------------------------------------------------- registered constants (PREREG sections 2, 4-7)
MARKETS = [m[0] for m in data_m1.MARKETS]                 # registered order (section 3 table)
CLASS = {m[0]: m[1] for m in data_m1.MARKETS}
ETF = {m[0]: m[2] for m in data_m1.MARKETS}
LOOKBACKS = (1, 3, 12)
HISTORY = 12                  # a market joins once it has 12 months of returns
COM = 12                      # EWMA centre of mass, months
OWN_MIN_BACK = 12             # own-time placebo: a shift back of at least the longest lookback (section 6, 2026-12-26)
OWN_MIN_FWD = 13              # and, wrapped forward, past the month the score trades (no look-ahead)
RHO = {"equity": 0.37, "bond": 0.38, "currency": 0.10, "commodity": 0.07}   # P1, within class
RHO_X = 0.14                  # P1, across classes
BUDGET = 0.015                # D3: 1.5% a year ex ante
BORROW_FEE = 0.005            # a year, on every short
BORROW_SPREAD = 0.01          # borrowing pays bills + 1%
WINDOW = ("1976-01", "2026-11")
A4_END = "2026-10"            # French daily file ends 2026-10-30 (change log 2026-12-15)
N_DECISIONS, ALPHA = 98, 0.10
P_BAR = ALPHA / N_DECISIONS   # 0.00102
NW_LAG = 5                    # floor(4 (611/100)^(2/9))
BLOCK, DRAWS, SEED = 12, 20000, 20261214
THIRDS = [("1976-01", "1992-12"), ("1993-01", "2009-12"), ("2010-01", "2026-11")]
SINCE_P1 = ("2013-01", "2026-11")
S9_WINDOW = ("2007-04", "2026-11")
GROSS_ROOM = 0.36             # S11
DRY_END = "1978-12"
# S12 carry (PREREG section 11, written 2026-12-15 before any carry signal was computed)
BONDS = [m for m in MARKETS if CLASS[m] == "bond"]
CURRENCIES = [m for m in MARKETS if CLASS[m] == "currency"]
CARRY_LAGS = (1, 2, 3)        # a currency's gap uses month t-1; if its foreign rate is missing, t-2, then t-3


class InputDefect(Exception):
    pass


def r_cost(l_cost):
    """R (economic condition A2) = the larger of 5 bp and 2 x L, per ETF."""
    return {k: max(0.0005, 2 * v) for k, v in l_cost.items()}


def draft_l_cost():
    """L per ETF as in power_m1.py (spreads of 2026-12-11; 5 bp where unread). Used by the dry run; the read uses
    the lock's table, recomputed before the lock (PREREG section 13, item 5)."""
    import power_m1
    return {ETF[m]: power_m1.l_cost(ETF[m]) for m in MARKETS}


# ------------------------------------------------------------------------------------------------------ the panel
def month_index(months):
    return pd.DatetimeIndex([pd.Timestamp(m + "-01") + pd.offsets.MonthEnd(0) for m in months])


def frame(months, r, rf):
    """Returns (DataFrame months x markets in registered order, Series rf), indexed by month-end."""
    idx = month_index(months)
    R = pd.DataFrame({m: [r[m].get(x, np.nan) for x in months] for m in MARKETS}, index=idx)
    RF = pd.Series([rf[x] for x in months], index=idx)
    return R, RF


def check_panel(meta, record):
    """The panel must be the one recorded in data_m1.json: status ok, the same coverage, and each market's splice
    month (the ETF's first full month) and first month as recorded. A splice that moved since is a defect."""
    if record.get("status") != "ok":
        raise InputDefect(f"data_m1.json status {record.get('status')}: {record.get('defects')}")
    rec = record["panel"]
    if meta["_coverage"] != rec["coverage"]:
        raise InputDefect(f"coverage {meta['_coverage']} differs from the record {rec['coverage']}")
    for m in MARKETS:
        for key in ("etf_first_month", "first_month"):
            if meta[m][key] != rec["markets"][m][key]:
                raise InputDefect(f"{m}: {key} {meta[m][key]} differs from the record {rec['markets'][m][key]}")


# ----------------------------------------------------------------------------------------------------- the signal
def excess(R, RF):
    return R.sub(RF, axis=0)


def scores(X, lookbacks=LOOKBACKS):
    """score at month-end t = mean over k of sign(sum of x over the last k months, through t). NaN until a market
    has HISTORY months of returns. sign(0) = 0."""
    eligible = X.notna().cumsum() >= HISTORY
    trends = [np.sign(X.rolling(k, min_periods=k).sum()) for k in lookbacks]
    s = sum(trends) / len(lookbacks)
    return s.where(eligible)


def vols(X):
    return book.ewma_vol(X, com=COM, min_periods=HISTORY, periods_per_year=12)


def weights(S, V, present=None, budget=BUDGET, long_flat=()):
    """w_i = score_i x scale x r_c / sigma_i, equal risk per class present and per market within its class.

    present: markets counted in the budgets (default: those with a score). A market present but with no score
    (a placebo partner not yet in the book) gets weight 0 and still counts. Rows with no market present are NaN."""
    present = S.notna() & V.notna() & (V > 0) if present is None else present
    W = pd.DataFrame(0.0, index=S.index, columns=S.columns)
    for t in S.index:
        p = [m for m in S.columns if bool(present.at[t, m])]
        if not p:
            W.loc[t] = np.nan
            continue
        classes = sorted({CLASS[m] for m in p})
        C = len(classes)
        scale = budget / math.sqrt(C + C * (C - 1) * RHO_X)
        for c in classes:
            ms = [m for m in p if CLASS[m] == c]
            n = len(ms)
            rc = 1.0 / math.sqrt(n * (1 + (n - 1) * RHO[c]))
            for m in ms:
                s = S.at[t, m]
                W.at[t, m] = 0.0 if not np.isfinite(s) else s * scale * rc / V.at[t, m]
    for m in long_flat:
        W[m] = W[m].clip(lower=0.0)
    return W


def carry_scores(rates, idx):
    """S12 score at month-end t (PREREG section 11); NaN where a market has no carry score.

    bond: sign(DGS10 - DTB3) on month t's last session (both daily closes, bond-equivalent).
    currency: sign(foreign rate - US rate) for month q, the first of t-1, t-2, t-3 with a foreign value; the US rate
    is the mean of q's daily DTB3 bond-equivalent yields, so both legs are averages of the same month.
    Equities and gold: NaN."""
    S = pd.DataFrame(np.nan, index=idx, columns=MARKETS)
    for t in idx:
        m = t.strftime("%Y-%m")
        if m in rates["us10y_end"] and m in rates["us3m_end"]:
            for b in BONDS:
                S.at[t, b] = np.sign(rates["us10y_end"][m] - rates["us3m_end"][m])
        back, q = [], m
        for _ in CARRY_LAGS:
            q = data_m1.prev_month(q)
            back.append(q)
        for c in CURRENCIES:
            f = rates.get(c, {})
            for q in back:
                if q in f and q in rates["us3m_avg"]:
                    S.at[t, c] = np.sign(f[q] - rates["us3m_avg"][q])
                    break
    return S


def placebo_scores(S, k):
    """Cross-wired placebo k (S13 from 2026-12-26): market i trades the score of market (i + k) mod K."""
    K = len(MARKETS)
    return pd.DataFrame({MARKETS[i]: S[MARKETS[(i + k) % K]] for i in range(K)}, index=S.index)


def own_time_scores(S, k):
    """Own-time placebo k (A3, section 6 as amended 2026-12-26). Each market's own scores on its n scored months, in
    order, shifted cyclically by d_k = floor(k n / K): the placebo score at its j-th scored month is s[(j - d_k) mod n].
    Months without a score keep none. A shift under OWN_MIN_BACK months back, or under OWN_MIN_FWD wrapped forward,
    is an input defect."""
    K = len(MARKETS)
    P = pd.DataFrame(np.nan, index=S.index, columns=S.columns)
    for m in S.columns:
        s = S[m].dropna()
        n = len(s)
        if n == 0:
            continue
        d = (k * n) // K
        if d < OWN_MIN_BACK or n - d < OWN_MIN_FWD:
            raise InputDefect(f"own-time placebo {k} for {m}: shift {d} of {n} scored months is under "
                              f"{OWN_MIN_BACK} back or {OWN_MIN_FWD} forward")
        P.loc[s.index, m] = np.roll(s.to_numpy(), d)
    return P


# ------------------------------------------------------------------------------------------------------- the book
def run_book(R, RF, W, cost, borrow_fee=BORROW_FEE, max_gross=None):
    """book.run at month-end, lag 0, every month, all instruments funded, band 0. Returns the engine's Book."""
    cols = list(R.columns)
    return book.run(R, RF, W, {m: "funded" for m in cols}, cost={m: cost[ETF[m]] for m in cols},
                    band={m: 0.0 for m in cols}, lag=0, rebalance="daily", borrow_spread=BORROW_SPREAD,
                    borrow_fee={m: borrow_fee for m in cols}, rebate=0.0, max_gross=max_gross, periods_per_year=12)


def net_excess(bk, RF, window=WINDOW):
    """Monthly return minus bills over the window. The rows before the window (the first trade at 1975-12) carry
    only costs; they are added to the window's first month, so no cost is lost."""
    ret = bk.daily["ret"]
    a, b = month_index(window)
    pre = ret.loc[:a - pd.Timedelta(days=1)]
    x = (ret - RF.reindex(ret.index)).loc[a:b].copy()
    if len(pre):
        x.iloc[0] += float(pre.sum())
    return x


# ------------------------------------------------------------------------------------------------------ inference
def newey_west(x, lag=NW_LAG):
    """One-sided p of mean > 0 with a Newey-West (Bartlett) long-run variance."""
    x = np.asarray(x, dtype=float)
    T = len(x)
    e = x - x.mean()
    lrv = e @ e / T
    for j in range(1, lag + 1):
        lrv += 2 * (1 - j / (lag + 1)) * (e[j:] @ e[:-j]) / T
    t = x.mean() / math.sqrt(lrv / T)
    return {"t": t, "p": 1 - PHI.cdf(t), "lag": lag}


def boot_index(T, draws, block, seed):
    """Stationary bootstrap (Politis-Romano) indices, draws x T: a new block starts with probability 1/block."""
    rng = np.random.default_rng(seed)
    idx = np.empty((draws, T), dtype=np.int64)
    idx[:, 0] = rng.integers(T, size=draws)
    for t in range(1, T):
        new = rng.random(draws) < 1.0 / block
        idx[:, t] = np.where(new, rng.integers(T, size=draws), (idx[:, t - 1] + 1) % T)
    return idx


def bootstrap_p(x, idx):
    """One-sided p: the share of centred bootstrap means at or above the observed mean."""
    x = np.asarray(x, dtype=float)
    centred = x[idx].mean(axis=1) - x.mean()
    return float(np.mean(centred >= x.mean()))


def sharpe_ci(x, idx):
    """Percentile 95% interval of the annual Sharpe ratio over the same bootstrap draws (section 10)."""
    x = np.asarray(x, dtype=float)
    xs = x[idx]
    sr = xs.mean(axis=1) / xs.std(axis=1, ddof=1) * math.sqrt(12)
    return [float(np.quantile(sr, 0.025)), float(np.quantile(sr, 0.975))]


def stats(x):
    x = pd.Series(x).dropna()
    sd = x.std(ddof=1)
    return {"months": int(len(x)), "mean_month": float(x.mean()), "mean_year": float(12 * x.mean()),
            "vol_year": float(sd * math.sqrt(12)), "sharpe": float(x.mean() / sd * math.sqrt(12)) if sd > 0 else None}


def deflated_sharpe(x, n_trials=N_DECISIONS):
    """S10 diagnostic: Bailey and Lopez de Prado's deflated Sharpe ratio, monthly units, with the null variance of
    the trials' Sharpe ratios taken as 1/T."""
    x = np.asarray(x, dtype=float)
    T = len(x)
    sr = x.mean() / x.std(ddof=1)
    g = 0.5772156649
    sr0 = math.sqrt(1 / T) * ((1 - g) * PHI.inv_cdf(1 - 1 / n_trials) + g * PHI.inv_cdf(1 - 1 / (n_trials * math.e)))
    z = (x - x.mean()) / x.std(ddof=0)
    skew, kurt = float(np.mean(z ** 3)), float(np.mean(z ** 4))
    den = math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)
    return {"sr_month": sr, "sr0_month": sr0, "dsr": PHI.cdf((sr - sr0) * math.sqrt(T - 1) / den)}


# ------------------------------------------------------------------------------------------------------- the core
def core_monthly_excess(daily):
    """P3 of research/exposure (1.3x the US market above its 200-session average, else 0.7x), through the engine
    exactly as check_exposure.py runs it, compounded to calendar months, minus the month's compounded bills."""
    import check_exposure
    d = pd.DataFrame(daily, index=["mkt", "rf"]).T
    d.index = pd.to_datetime(d.index)
    w = check_exposure.targets(d.mkt)["P3"]
    ret = check_exposure.engine(d.mkt, d.rf, w)
    rf = d.rf.reindex(ret.index)
    g = lambda s: (1 + s).groupby(s.index.to_period("M")).prod() - 1  # noqa: E731
    x = g(ret) - g(rf)
    x.index = x.index.to_timestamp(how="end").normalize()
    return x


def alpha_on_core(sleeve, core):
    """A4: OLS intercept of the sleeve's monthly excess return on the core's, with a Newey-West t (lag 5)."""
    df = pd.concat([sleeve.rename("y"), core.rename("x")], axis=1).dropna()
    X = np.column_stack([np.ones(len(df)), df.x.to_numpy()])
    y = df.y.to_numpy()
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    T = len(y)
    S = (X * u[:, None]).T @ (X * u[:, None]) / T
    for j in range(1, NW_LAG + 1):
        G = (X[j:] * u[j:, None]).T @ (X[:-j] * u[:-j, None]) / T
        S += (1 - j / (NW_LAG + 1)) * (G + G.T)
    Q = np.linalg.inv(X.T @ X / T)
    V = Q @ S @ Q / T
    return {"alpha_month": float(beta[0]), "alpha_year": float(12 * beta[0]), "beta": float(beta[1]),
            "t_alpha_nw": float(beta[0] / math.sqrt(V[0, 0])), "months": T,
            "first": str(df.index[0].date())[:7], "last": str(df.index[-1].date())[:7]}


# --------------------------------------------------------------------------------------------------- the decision
def a5_flag(x):
    """Raised if dropping any one third turns the full-sample mean <= 0."""
    out = {}
    for a, b in THIRDS:
        keep = x[(x.index < month_index([a])[0]) | (x.index > month_index([b])[0])]
        out[f"without {a}..{b}"] = float(keep.mean())
    return {"means_without_each_third": out, "flag": any(v <= 0 for v in out.values())}


def decide(mode, a1_p, a2_mean, a3_diff, a4_alpha, interval_L=None, interval_R=None, h_L=None, h_R=None):
    if mode == "pass_fail":
        cond = {"A1": a1_p <= P_BAR, "A2": a2_mean > 0, "A3": a3_diff > 0, "A4": a4_alpha > 0}
        return {"mode": mode, "conditions": cond, "admit": all(cond.values()), "p_bar": P_BAR}
    if mode == "precision":
        # section 10 as amended 2026-12-26: realized net returns against zero; h_L and h_R are recorded only
        verdict = ("stop the line" if interval_L[1] < 0.0 else
                   "propose a powered read on new data" if interval_R[0] > 0.0 else "measurement only")
        return {"mode": mode, "sharpe_interval_95_L": interval_L, "sharpe_interval_95_R": interval_R,
                "h_L_recorded": h_L, "h_R_recorded": h_R, "verdict": verdict, "counts_in_N": False}
    raise InputDefect(f"lock mode {mode!r}: expected pass_fail or precision")


# ------------------------------------------------------------------------------------------------------- analyses
def analyse(R, RF, l_cost, long_flat=(), core=None, draws=DRAWS, seed=SEED, mode="pass_fail", h_L=None, h_R=None,
            secondaries=True, rates=None):
    """Everything the read reports, from a panel. Used by --read and by the tests (on synthetic panels)."""
    X = excess(R, RF)
    S, V = scores(X), vols(X)
    present = S.notna() & V.notna() & (V > 0)
    W = weights(S, V, present, long_flat=long_flat)
    rc = r_cost(l_cost)
    bk = run_book(R, RF, W, l_cost)
    x = net_excess(bk, RF)
    idx = boot_index(len(x), draws, BLOCK, seed)
    nw = newey_west(x)
    bp = bootstrap_p(x, idx)
    a1_p = max(nw["p"], bp)
    xr = net_excess(run_book(R, RF, W, rc), RF)
    placebo, cross = [], []
    for k in range(1, len(MARKETS)):
        Wp = weights(own_time_scores(S, k), V, present, long_flat=long_flat)
        placebo.append(net_excess(run_book(R, RF, Wp, l_cost), RF))
        Wc = weights(placebo_scores(S, k), V, present, long_flat=long_flat)
        cross.append(net_excess(run_book(R, RF, Wc, l_cost), RF))
    pl = pd.concat(placebo, axis=1).mean(axis=1)          # A3: own-time placebo
    plx = pd.concat(cross, axis=1).mean(axis=1)           # S13: cross-wired placebo
    a4 = alpha_on_core(x.loc[:month_index([A4_END])[0]], core) if core is not None else None
    res = {"window": list(WINDOW), "months": int(len(x)),
           "A1": {"L": stats(x), "newey_west": nw, "bootstrap_p": bp, "p": a1_p, "p_bar": P_BAR,
                  "draws": draws, "block": BLOCK, "seed": seed},
           "A2": {"R": stats(xr)},
           "A3": {"book_minus_placebo_month": float((x - pl).mean()), "placebo": stats(pl),
                  "construction": "own-time (section 6, amended 2026-12-26)"},
           "A4": a4, "A5": a5_flag(x),
           "book": {"mean_gross": float(bk.daily["gross"].mean()), "max_gross": float(bk.daily["gross"].max()),
                    "turnover_month": float(bk.daily["turnover"].mean()),
                    "cost_year": float(12 * bk.daily["cost"].mean())}}
    res["decision"] = decide(mode, a1_p, xr.mean(), (x - pl).mean(), a4["alpha_month"] if a4 else float("nan"),
                             sharpe_ci(x, idx) if mode == "precision" else None,
                             sharpe_ci(xr, idx) if mode == "precision" else None, h_L, h_R)
    if secondaries:
        res["secondary"] = secondary(R, RF, X, S, V, present, W, bk, x, pl, l_cost, long_flat, core, rates, plx)
    return res, x


def secondary(R, RF, X, S, V, present, W, bk, x, pl, l_cost, long_flat, core, rates=None, plx=None):
    out = {}
    run = lambda W_, cost=l_cost, **kw: net_excess(run_book(R, RF, W_, cost, **kw), RF)  # noqa: E731
    out["S1_class_alone"] = {c: stats(run(weights(S[[m for m in MARKETS if CLASS[m] == c]].reindex(columns=MARKETS),
                                                   V, present & pd.DataFrame({m: CLASS[m] == c for m in MARKETS},
                                                                             index=S.index), long_flat=long_flat)))
                             for c in RHO}
    out["S2_lookback_alone"] = {str(k): stats(run(weights(scores(X, (k,)), V, present, long_flat=long_flat)))
                                for k in LOOKBACKS}
    out["S3_subperiods"] = {f"{a}..{b}": stats(x.loc[month_index([a])[0]:month_index([b])[0]])
                            for a, b in THIRDS + [SINCE_P1]}
    rc = r_cost(l_cost)
    out["S4_costs"] = {"R": stats(run(W, rc)), "2R": stats(run(W, {k: 2 * v for k, v in rc.items()}))}
    out["S5_borrow_fee"] = {"0%": stats(run(W, borrow_fee=0.0)), "2%": stats(run(W, borrow_fee=0.02))}
    out["S6_levered_financing"] = stats(levered(x, bk))
    noUS = present.copy()
    noUS["US"] = False
    out["S7_without_US"] = stats(run(weights(S, V, noUS, long_flat=long_flat)))
    out["S8_long_flat"] = stats(run(W.clip(lower=0.0)))
    out["S9_daily_lag1"] = "computed by s9() at the read, on daily ETF closes"
    out["S10_deflated_sharpe"] = deflated_sharpe(x)
    out["S11_gross_capped"] = stats(run(W, max_gross=GROSS_ROOM))
    out["S12_carry"] = s12(R, RF, V, W, x, l_cost, long_flat, rates) if rates is not None else "not run: no rates"
    out["S13"] = {"placebo": stats(pl),
                  "cross_wired_placebo": stats(plx) if plx is not None else None,
                  "book_minus_cross_wired_month": float((x - plx).mean()) if plx is not None else None,
                  "corr_with_core": float(pd.concat([x, core], axis=1).dropna().corr().iloc[0, 1])
                  if core is not None else None}
    out["S14_commodity"] = "not run: D7 bought no commodity history"
    return out


def carry_weights(C, V, long_flat=()):
    """S12 targets: present = a carry score and a volatility; the trend book's weights function otherwise."""
    present = C.notna() & V.notna() & (V > 0)
    return present, weights(C, V, present, long_flat=long_flat)


def s12(R, RF, V, W, x, l_cost, long_flat, rates):
    """S12 (PREREG section 11): the trend book's construction with carry scores. A market is present when it has a
    carry score and a volatility. Measurement only."""
    C = carry_scores(rates, R.index)
    present, Wc = carry_weights(C, V, long_flat)
    bk = run_book(R, RF, Wc, l_cost)
    xc = net_excess(bk, RF)
    out = {"S12a_carry": stats(xc)}
    out["S12b_alone"] = {}
    for c in ("bond", "currency"):
        pc = present & pd.DataFrame({m: CLASS[m] == c for m in MARKETS}, index=C.index)
        out["S12b_alone"][c] = stats(net_excess(run_book(R, RF, weights(C, V, pc, long_flat=long_flat), l_cost), RF))
    out["S12c_corr_with_trend"] = float(pd.concat([x, xc], axis=1).dropna().corr().iloc[0, 1])
    out["S12d_50_50"] = stats(net_excess(run_book(R, RF, 0.5 * W.add(Wc, fill_value=0.0), l_cost), RF))
    a = month_index([WINDOW[0]])[0]
    out["months_scored"] = {m: int(C.loc[a:, m].notna().sum()) for m in BONDS + CURRENCIES}
    out["book"] = {"mean_gross": float(bk.daily["gross"].mean()), "turnover_month": float(bk.daily["turnover"].mean()),
                   "cost_year": float(12 * bk.daily["cost"].mean())}
    return out


def levered(x, bk):
    """S6: every long is financed at bills + 1%, as in an account already borrowing for the core: the base net
    excess return less 1%/12 on the long gross held over the month (holdings at the previous month-end)."""
    longs = bk.holdings.clip(lower=0.0).sum(axis=1).shift(1).reindex(x.index).fillna(0.0)
    return x - longs * 0.01 / 12


def s9(l_cost, W, long_flat=()):
    """S9: the ETF era on daily closes. Month-end targets W (from the monthly panel) filled at the month's last
    session (lag 0) or the next session (lag 1); daily ETF returns, bills spread evenly over the month's sessions.
    Returns the monthly net excess at both lags, same months."""
    a, b = S9_WINDOW
    px = pd.DataFrame({m: pd.Series(data_m1.etf(ETF[m])) for m in MARKETS})
    px.index = pd.to_datetime(px.index)
    spy_days = pd.to_datetime(sorted(data_m1.etf("SPY")))
    px = px.reindex(spy_days).ffill()
    start = month_index([a])[0] - pd.offsets.MonthEnd(1)
    px = px.loc[start - pd.Timedelta(days=10):month_index([b])[0]]
    r = px.pct_change().iloc[1:]
    ms, _, rf_m, _ = data_m1.load_panel()
    rfm = pd.Series({month_index([m])[0]: v for m, v in rf_m.items()})
    per = r.index.to_period("M")
    counts = pd.Series(per).value_counts()
    rf_d = pd.Series([rfm[p.to_timestamp(how="end").normalize()] / counts[p] for p in per], index=r.index)
    last = r.groupby(per).apply(lambda s: s.index[-1])
    T = pd.DataFrame(np.nan, index=r.index, columns=MARKETS)
    for p, d in last.items():
        me = p.to_timestamp(how="end").normalize()
        if me in W.index and me >= start:
            T.loc[d] = W.loc[me].fillna(0.0).to_numpy()
    out = {}
    for lag in (0, 1):
        bk = book.run(r, rf_d, T, {m: "funded" for m in MARKETS}, cost={m: l_cost[ETF[m]] for m in MARKETS},
                      band={m: 0.0 for m in MARKETS}, lag=lag, rebalance="daily", borrow_spread=BORROW_SPREAD,
                      borrow_fee={m: BORROW_FEE for m in MARKETS}, rebate=0.0)
        d = bk.daily["ret"] - rf_d.reindex(bk.daily.index)
        mx = (1 + d).groupby(d.index.to_period("M")).prod() - 1
        mx.index = mx.index.to_timestamp(how="end").normalize()
        out[f"lag{lag}"] = mx.loc[month_index([a])[0]:month_index([b])[0]]
    return {k: stats(v) for k, v in out.items()}


# ------------------------------------------------------------------------------------------------------- the lock
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_lock(lock_path=LOCK, root=ROOT):
    if not lock_path.exists():
        raise SystemExit(f"{lock_path.name} does not exist: the read runs only after the lock (action 17).")
    lock = json.loads(lock_path.read_text())
    bad = [f for f in LOCKED_FILES if lock.get("files", {}).get(f) != sha(root / f)]
    if bad:
        raise SystemExit(f"lock mismatch: {bad} changed since the lock. The read does not run.")
    for key in ("mode", "cost_L", "long_flat", "h_L", "h_R", "owner_signoff"):
        if key not in lock:
            raise SystemExit(f"lock lacks {key!r}")
    row = json.loads((root / POWER).read_text())["lock_row"]
    if abs(lock["h_L"] - row["h_L"]) > 1e-12 or abs(lock["h_R"] - row["h_R"]) > 1e-12:
        raise SystemExit(f"lock h_L {lock['h_L']}, h_R {lock['h_R']} differ from {POWER} lock_row {row}")
    alp = json.loads((root / ALPACA).read_text())
    if alp.get("status") != "ok":
        raise SystemExit(f"{ALPACA} status is {alp.get('status')!r}, not ok: the owner decides (section 13, item 4)")
    want = [m for m in MARKETS if ETF[m] in alp["long_flat"]]
    if list(lock["long_flat"]) != want:
        raise SystemExit(f"lock long_flat {lock['long_flat']} differs from {ALPACA}: {want}")
    return lock


def commit_push(paths, message):
    subprocess.run(["git", "add", *map(str, paths)], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=ROOT, check=True)
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, check=True,
                            capture_output=True, text=True).stdout.strip()
    for i in range(4):
        if subprocess.run(["git", "push", "-q", "-u", "origin", branch], cwd=ROOT).returncode == 0:
            return
        subprocess.run(["sleep", str(2 ** (i + 1))])
    raise SystemExit("push failed after 4 tries: the results are committed locally only")


# ------------------------------------------------------------------------------------------------------------ main
def load(record=None):
    months, r, rf, meta = data_m1.load_panel()
    check_panel(meta, record if record is not None else json.loads(DATA_RECORD.read_text()))
    R, RF = frame(months, r, rf)
    return R, RF


def load_rates(record=None):
    """S12's rates, checked against the coverage recorded in data_m1.json."""
    rates, meta = data_m1.load_rates()
    rec = (record if record is not None else json.loads(DATA_RECORD.read_text())).get("rates")
    if meta != rec:
        raise InputDefect(f"rates coverage {meta} differs from the record {rec}")
    return rates


def dry():
    """Action 16: positions and costs only, 1976-01 - 1978-12. The panel is cut at 1978-12 before anything runs."""
    R, RF = load()
    cut = month_index([DRY_END])[0]
    R, RF = R.loc[:cut], RF.loc[:cut]
    X = excess(R, RF)
    S, V = scores(X), vols(X)
    W = weights(S, V)
    bk = run_book(R, RF, W, draft_l_cost())
    keep = ["cost", "turnover", "gross", "net", "cash"]

    def tab(df, nd):
        df = df.loc["1975-12":].round(nd).astype(object)
        df = df.where(df.notna(), None)
        df.index = [str(t.date())[:7] for t in df.index]
        return df.to_dict(orient="index")

    out = {"note": "positions and costs only; no return is written (PREREG section 13, item 7)",
           "costs": "draft L (power_m1.l_cost); the lock fixes the final table",
           "cost_L": draft_l_cost(),
           "score": tab(S, 4), "vol": tab(V, 6), "target": tab(W, 6),
           "holdings_after_trade": tab(bk.holdings, 6), "book": tab(bk.daily[keep], 8)}
    out["months"] = sorted(out["target"])
    DRY.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"wrote {DRY.relative_to(ROOT)}: {len(out['months'])} months of targets, holdings and costs")


def read():
    lock = check_lock()
    defect = None
    try:
        R, RF = load()
        core = core_monthly_excess(data_m1.french_daily_us())
        res, x = analyse(R, RF, lock["cost_L"], tuple(lock["long_flat"]), core, mode=lock["mode"],
                         h_L=lock["h_L"], h_R=lock["h_R"], rates=load_rates())
        X = excess(R, RF)
        S, V = scores(X), vols(X)
        res["secondary"]["S9_daily"] = s9(lock["cost_L"], weights(S, V, long_flat=tuple(lock["long_flat"])),
                                          tuple(lock["long_flat"]))
        res["status"] = "ok"
    except (InputDefect, data_m1.InputDefect, book.InputDefect) as e:
        res, defect = {"status": "input_defect", "defect": str(e)}, e
    res["lock_sha256"] = sha(LOCK)
    RESULTS.write_text(json.dumps(res, indent=1, default=float) + "\n")       # saved first
    commit_push([RESULTS], "M-1 read: results (read_m1.py --read)")
    print(json.dumps(res.get("decision", res), indent=1, default=float))
    if defect is not None:
        sys.exit(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--read", action="store_true")
    a = ap.parse_args()
    dry() if a.dry else read()
