"""Noise: analysis and prediction (PREREG_VOL.md Amendment 2). Measurement family, computed in the same single read
as the forecasts; nothing here changes a model or the primary test.

A. Measurement noise of the variance proxy
   A1 sampling error of realised variance: Var(RV - IV) ~ 2 IQ / n (Barndorff-Nielsen-Shephard 2002), IQ estimated by
      the realised quarticity RQ; for the daily squared-return proxy Var(r^2) ~ 2 sigma^4. Per asset: the share of the
      target's variance that is measurement noise, and the implied ceiling 1 - share on the Mincer-Zarnowitz R^2,
      against the R^2 the forecasts actually reach.
   A2 microstructure noise: the two-frequency estimator omega^2 = (RV_fast - RV_slow) / (2 (n_fast - n_slow)), from
      E[RV_n] = IV + 2 n omega^2 under i.i.d. noise (Bandi-Russell 2008; Hansen-Lunde 2006); the noise share of RV_fast,
      2 n_fast omega^2 / RV_fast; a signature plot (mean RV by sampling interval); first-order autocorrelation of
      intraday returns (negative under bid-ask bounce); for stocks, the rank correlation with dollar volume.
B. Predicting noise
   B1 measurement noise is forecastable: a pooled HAR on log(2 RQ / n) (lags 1/5/22), retrained each January, against
      a no-change forecast; and the HAR-vs-HARQ loss gap by quintile of today's relative noise RQ / RV^2 (HARQ's
      attenuation is a bet that this noise is predictable).
   B2 forecast noise is forecastable: the size of the primary combination's log error e = log(y / yhat) is predicted
      from information at the origin only: the dispersion of the component forecasts, the asset's recent scored
      errors (targets closed before the origin) and today's relative measurement noise. Evaluated by rank correlation
      with |e|, prediction-interval coverage (80%, 95%) and the interval score against constant-width intervals, and
      for stocks the stop-hit rate by predicted-noise quintile.
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as DATA  # noqa: E402
import features as FE  # noqa: E402
import models as M  # noqa: E402

SEED = 20261128
Z80, Z95 = stats.norm.ppf(0.90), stats.norm.ppf(0.975)
ERR_WIN = 63                                       # past scored errors per asset in the error-scale predictor
FAST_SLOW = {"crypto": (5, 30), "etf": (5, 30), "stock": (15, 30)}
SIGNATURE = {"crypto": (5, 10, 15, 30, 60), "etf": (5, 10, 15, 30, 65), "stock": (15, 30)}


# ===================================================================================== A2 helpers (pure)
def aggregate(R, k):
    """Sum consecutive intraday log returns in blocks of k (rows = days); a block with any missing slot is missing."""
    T, n = R.shape
    m = n // k
    A = R[:, :m * k].reshape(T, m, k)
    s = A.sum(2)
    s[np.isnan(A).any(2)] = np.nan
    return s


def two_freq_noise(R, step, fast, slow):
    """Per day: RV at the fast and slow intervals, their observation counts, omega^2, the noise share of RV_fast and
    the first-order autocorrelation of the fast returns. R: (days, slots) intraday log returns at `step` minutes."""
    Rf = aggregate(R, fast // step) if fast != step else R
    Rs = aggregate(R, slow // step)
    nf, ns = np.isfinite(Rf).sum(1), np.isfinite(Rs).sum(1)
    rvf, rvs = np.nansum(Rf ** 2, 1), np.nansum(Rs ** 2, 1)
    ok = (nf >= 0.9 * Rf.shape[1]) & (ns >= 0.9 * Rs.shape[1])
    om = np.where(ok, (rvf - rvs) / (2 * (nf - ns)), np.nan)
    share = np.where(ok & (rvf > 0), 2 * nf * om / rvf, np.nan)
    a, b = Rf[:, 1:], Rf[:, :-1]
    good = np.isfinite(a) & np.isfinite(b)
    num = np.where(good, a * b, 0).sum(1)
    den = np.sqrt(np.where(good, a ** 2, 0).sum(1) * np.where(good, b ** 2, 0).sum(1))
    ac1 = np.where(ok & (den > 0), num / den, np.nan)
    return pd.DataFrame({"rv_fast": np.where(ok, rvf, np.nan), "rv_slow": np.where(ok, rvs, np.nan),
                         "n_fast": nf, "n_slow": ns, "omega2": om, "noise_share": share, "ac1": ac1})


def interval_score(y, lo, hi, alpha):
    """Gneiting-Raftery (2007) interval score of the central (1 - alpha) interval [lo, hi]."""
    return (hi - lo) + (2 / alpha) * (lo - y) * (y < lo) + (2 / alpha) * (y - hi) * (y > hi)


# ===================================================================================== intraday slot matrices
def _crypto_days(sym):
    """5-minute log returns per UTC day (288 slots) from the frozen Binance zips."""
    d = os.path.join(DATA.CACHE, "binance", sym)
    B = pd.concat([DATA._read_kline_zip(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".zip")])
    B = B.drop_duplicates("ts").sort_values("ts").set_index("ts")
    B = B[B.index < pd.Timestamp(DATA.END) + pd.Timedelta(days=1)]
    r = np.log(B["c"]).diff()
    slot = ((B.index - B.index.floor("D")).total_seconds() // 300).astype(int)
    day = B.index.floor("D")
    T = pd.DataFrame({"day": day, "slot": slot, "r": r.values}).dropna()
    T = T[T["slot"] < 288]
    W = T.pivot_table(index="day", columns="slot", values="r", aggfunc="first").reindex(columns=range(288))
    return W


def intraday_noise(cls, P=None):
    """A2 per asset-day for one intraday class, plus signature-plot RVs. Stocks use residual returns with the fund's
    beta (the panel's `beta`) against SPY's 5-minute returns aggregated to 15 minutes, exactly as features.py."""
    fast, slow = FAST_SLOW[cls]
    out = []
    if cls == "crypto":
        for sym in DATA.CRYPTO:
            W = _crypto_days(sym)
            R = W.values
            X = two_freq_noise(R, 5, fast, slow)
            for k in SIGNATURE[cls]:
                Rk = aggregate(R, k // 5) if k != 5 else R
                X[f"sig{k}"] = np.where(np.isfinite(Rk).sum(1) >= 0.9 * Rk.shape[1], np.nansum(Rk ** 2, 1), np.nan)
            X.index = pd.MultiIndex.from_product([[sym], W.index], names=["asset", "date"])
            out.append(X)
    elif cls == "etf":
        for sym in DATA.ETFS:
            D = FE.load_daily(f"alpaca/{sym}.parquet")
            R = FE.intraday(D, 5).values
            X = two_freq_noise(R, 5, fast, slow)
            for k in SIGNATURE[cls]:
                Rk = aggregate(R, k // 5) if k != 5 else R
                X[f"sig{k}"] = np.where(np.isfinite(Rk).sum(1) >= 0.9 * Rk.shape[1], np.nansum(Rk ** 2, 1), np.nan)
            X.index = pd.MultiIndex.from_product([[sym], D.index], names=["asset", "date"])
            out.append(X)
    elif cls == "stock":
        S, RS5 = FE._spy_slots()
        RS = FE.to15(RS5).values
        beta = P["beta"]
        for sym in P.index.get_level_values("asset").unique():
            D = FE.load_daily(f"alpaca/{sym}.parquet").reindex(S.index)
            b = beta.loc[sym].reindex(S.index).values
            E = FE.intraday(D, 15).values - b[:, None] * RS
            X = two_freq_noise(E, 15, fast, slow)
            for k in SIGNATURE[cls]:
                Ek = aggregate(E, k // 15) if k != 15 else E
                X[f"sig{k}"] = np.where(np.isfinite(Ek).sum(1) >= 0.9 * Ek.shape[1], np.nansum(Ek ** 2, 1), np.nan)
            X.index = pd.MultiIndex.from_product([[sym], S.index], names=["asset", "date"])
            out.append(X)
    return pd.concat(out)


# ===================================================================================== A: measurement-noise analysis
def _meas_var_daily(P, cls):
    """Per-day measurement variance of the daily proxy: 2 RQ / n for realised variance (intraday classes), 2 rv^2 for
    a squared daily return (indices; Gaussian approximation)."""
    if cls == "index":
        return 2 * P["rv_d"].astype(float) ** 2
    n = {"crypto": 288, "etf": 78, "stock": 26}[cls]
    return 2 * P["rq_d"].astype(float) / n


def measurement_share(P, cls, H, F, rows, models=("S0", "C1")):
    """A1 per asset over the window rows: share of the target's variance that is measurement noise, the implied
    ceiling on the Mincer-Zarnowitz R^2, and the R^2 the models reach. Medians and quartiles across assets."""
    mv = _meas_var_daily(P, cls)
    v = mv.groupby(level="asset", group_keys=False).apply(lambda s: s.shift(-1)[::-1].rolling(H, min_periods=1).sum()[::-1])
    rec = []
    for a, idx in pd.Series(np.arange(len(rows)), index=rows).groupby(level="asset"):
        rr = rows[idx.values]
        y = P.loc[rr, f"y{H}"].astype(float).values
        if len(y) < 60 or np.var(y) <= 0:
            continue
        share = float(np.nanmean(v.reindex(rr).values) / np.var(y))
        r2 = {}
        for m in models:
            f = F.loc[rr, m].values
            r2[m] = float(np.corrcoef(f, y)[0, 1] ** 2)
        rec.append({"asset": a, "share": share, **{f"r2_{m}": r2[m] for m in models}})
    D = pd.DataFrame(rec)
    if D.empty:
        return None
    q = lambda s: [float(s.quantile(x)) for x in (0.25, 0.5, 0.75)]           # noqa: E731
    out = {"assets": int(len(D)), "noise_share_q25_q50_q75": q(D["share"]),
           "r2_ceiling_median": float(1 - D["share"].clip(upper=1).median())}
    for m in models:
        out[f"mz_r2_{m}_q25_q50_q75"] = q(D[f"r2_{m}"])
        out[f"share_of_explainable_captured_{m}_median"] = float((D[f"r2_{m}"] / (1 - D["share"].clip(upper=0.99))).median())
    return out


def microstructure_summary(N, rows, P=None):
    """A2 on the window's asset-days."""
    X = N.reindex(rows)
    q = lambda s: [float(s.quantile(x)) for x in (0.25, 0.5, 0.75)]           # noqa: E731
    out = {"days": int(X["omega2"].notna().sum()), "noise_share_fast_q25_q50_q75": q(X["noise_share"]),
           "omega2_q25_q50_q75": q(X["omega2"]), "ac1_mean": float(X["ac1"].mean())}
    sig = [c for c in X.columns if c.startswith("sig")]
    base = X[sig[-1]].mean()
    out["signature_mean_rv_relative_to_slowest"] = {c[3:] + "min": float(X[c].mean() / base) for c in sig}
    years = X.index.get_level_values("date").year
    out["noise_share_median_by_year"] = {int(y): float(v) for y, v in X["noise_share"].groupby(years).median().items()}
    if P is not None and "ldvol" in P:
        a = X.groupby(level="asset")["noise_share"].median()
        lv = P["ldvol"].reindex(rows).groupby(level="asset").median()
        j = pd.concat([a, lv], axis=1).dropna()
        if len(j) > 10:
            rho = stats.spearmanr(j.iloc[:, 0], j.iloc[:, 1])
            out["rank_corr_noise_share_vs_dollar_volume"] = {"rho": float(rho.statistic), "p": float(rho.pvalue),
                                                             "assets": int(len(j))}
    return out


# ===================================================================================== B1: predicting measurement noise
def measurement_predictability(P, cls, rows_window, until):
    """Pooled HAR on log(2 RQ / n), lags 1/5/22, retrained each January on rows whose next-day value is known before
    1 January; out-of-sample R^2 against no change (today's value), over the window's rows."""
    if cls == "index":
        return None
    n = {"crypto": 288, "etf": 78, "stock": 26}[cls]
    z = np.log(2 * P["rq_d"].astype(float) / n).replace([np.inf, -np.inf], np.nan)
    g = z.groupby(level="asset", group_keys=False)
    wk, mo = FE.LAGS_BY_CLASS[cls]
    X = pd.DataFrame({"d": z, "w": g.apply(lambda s: s.rolling(wk, min_periods=2).mean()),
                      "m": g.apply(lambda s: s.rolling(mo, min_periods=5).mean())})
    y = g.apply(lambda s: s.shift(-1))
    dates = P.index.get_level_values("date")
    nxt = pd.Series(dates, index=P.index).groupby(level="asset").shift(-1)
    pred = pd.Series(np.nan, index=P.index)
    for Y in range(dates.min().year + 1, pd.Timestamp(until).year + 1):
        cut = pd.Timestamp(f"{Y}-01-01")
        tr = (nxt < cut).values & X.notna().all(1).values & y.notna().values
        te = (dates >= cut) & (dates < pd.Timestamp(f"{Y + 1}-01-01")) & (dates <= pd.Timestamp(until))
        if tr.sum() < 500 or not te.any():
            continue
        A = np.column_stack([np.ones(tr.sum()), X.values[tr]])
        b = np.linalg.lstsq(A, y.values[tr], rcond=None)[0]
        pred[te] = np.column_stack([np.ones(te.sum()), X.values[te]]) @ b
    w = pred.reindex(rows_window).notna() & y.reindex(rows_window).notna() & X["d"].reindex(rows_window).notna()
    yy, pp, nc = y.reindex(rows_window)[w], pred.reindex(rows_window)[w], X["d"].reindex(rows_window)[w]
    sse, sse0 = float(((yy - pp) ** 2).sum()), float(((yy - nc) ** 2).sum())
    return {"rows": int(w.sum()), "oos_r2_vs_no_change": 1 - sse / sse0,
            "corr_pred_actual": float(np.corrcoef(pp, yy)[0, 1])}


def harq_gain_by_noise(P, F, Y, rows, cls):
    """Mean QLIKE gap HAR (S3) - HARQ (S4) by quintile of today's relative measurement noise RQ / RV^2 (known at t)."""
    if "S4" not in F or "S3" not in F:
        return None
    rel = (P["rq_d"].astype(float) / P["rv_d"].astype(float) ** 2).reindex(rows)
    y = Y.reindex(rows).values
    ok = np.isfinite(rel.values) & (y > 0)
    q = pd.qcut(rel[ok], 5, labels=False)
    d = (y[ok] / F.loc[rows, "S3"].values[ok] - np.log(y[ok] / F.loc[rows, "S3"].values[ok])) - \
        (y[ok] / F.loc[rows, "S4"].values[ok] - np.log(y[ok] / F.loc[rows, "S4"].values[ok]))
    return {int(k): float(v) for k, v in pd.Series(d).groupby(q.values).mean().items()}


# ===================================================================================== B2: predicting forecast noise
def past_mean_sq_error(e, endv, win=ERR_WIN):
    """Per asset and origin t: mean e^2 over the last `win` rows whose targets closed strictly before t (known at the
    close of t-1 or earlier); NaN with fewer than 10 such rows. e, endv: Series on the same (asset, date) index."""
    out = pd.Series(np.nan, index=e.index)
    for a, idx in pd.Series(np.arange(len(e)), index=e.index).groupby(level="asset"):
        ii = idx.values
        ea = e.values[ii]
        en = pd.to_datetime(endv.values[ii]).values
        dt = e.index.get_level_values("date").values[ii].astype("datetime64[ns]")
        ok = np.isfinite(ea) & ~pd.isna(en)
        order = np.argsort(en[ok])
        ens = en[ok][order].astype("datetime64[ns]")
        c = np.r_[0.0, np.cumsum(ea[ok][order] ** 2)]
        k = np.searchsorted(ens, dt, side="left")                                  # scored strictly before t
        lo = np.maximum(0, k - win)
        cnt = k - lo
        out.iloc[ii] = np.where(cnt >= 10, (c[k] - c[lo]) / np.maximum(cnt, 1), np.nan)
    return out


def error_scale(P, F, Y, end, cls, H, until):
    """Predicted size s_t of the primary combination's log error, from information at the origin only:
      x1 log dispersion of the component log forecasts at t;
      x2 log mean squared past error of the asset over its last 63 rows whose targets closed before t;
      x3 log relative measurement noise RQ/RV^2 at t (intraday classes);
      x4 log forecast level.
    log|e| on x, pooled OLS retrained each January on rows with end_H before 1 January; s = exp(fit) x c with c the
    training ratio sqrt(mean e^2 / mean exp(2 fit)). Also returns the constant-scale benchmark (training rms of e)."""
    comps = M.COMBO[cls]
    lf = np.log(F[comps].where(F[comps] > 0))
    x1 = np.log(lf.std(axis=1) + 1e-6)
    yv = Y.reindex(F.index).astype(float)
    e = np.log(yv / F["C1"]).where((yv > 0) & (F["C1"] > 0))
    endv = end.reindex(F.index)
    x2 = np.log(past_mean_sq_error(e, endv))
    cols = {"disp": x1, "past": x2, "level": np.log(F["C1"] / H)}
    if cls != "index":
        cols["meas"] = np.log((P["rq_d"].astype(float) / P["rv_d"].astype(float) ** 2).reindex(F.index))
    X = pd.DataFrame(cols).replace([np.inf, -np.inf], np.nan)
    la = np.log(np.abs(e)).replace([np.inf, -np.inf], np.nan)
    dates = F.index.get_level_values("date")
    endd = pd.to_datetime(endv)
    s_hat = pd.Series(np.nan, index=F.index)
    s_const = pd.Series(np.nan, index=F.index)
    coefs = {}
    for Y_ in range(dates.min().year + 1, pd.Timestamp(until).year + 1):
        cut = pd.Timestamp(f"{Y_}-01-01")
        tr = (endd < cut).values & X.notna().all(1).values & la.notna().values
        te = (dates >= cut) & (dates < pd.Timestamp(f"{Y_ + 1}-01-01")) & (dates <= pd.Timestamp(until)) & \
            X.notna().all(1).values
        if tr.sum() < 500 or not te.any():
            continue
        A = np.column_stack([np.ones(tr.sum()), X.values[tr]])
        b = np.linalg.lstsq(A, la.values[tr], rcond=None)[0]
        fit_tr = A @ b
        cfac = math.sqrt(np.mean(e.values[tr] ** 2) / np.mean(np.exp(2 * fit_tr)))
        s_hat[te] = np.exp(np.column_stack([np.ones(te.sum()), X.values[te]]) @ b) * cfac
        s_const[te] = math.sqrt(np.mean(e.values[tr] ** 2))
        coefs[Y_] = dict(zip(["const"] + list(X.columns), [float(x) for x in b]))
    return s_hat, s_const, e, coefs


def block_bootstrap_spearman(s, ae, dates, B=1000, block=20, seed=SEED):
    """Pooled Spearman rank correlation of predicted scale and |error|, with a moving-block bootstrap over dates."""
    rho = stats.spearmanr(s, ae).statistic
    ud = np.unique(dates)
    by = pd.Series(np.arange(len(dates))).groupby(dates).indices
    rng = np.random.default_rng(seed)
    nb = int(math.ceil(len(ud) / block))
    rs = []
    for _ in range(B):
        starts = rng.integers(0, max(1, len(ud) - block + 1), nb)
        pick = np.concatenate([np.concatenate([by[ud[j]] for j in range(st, min(st + block, len(ud)))]) for st in starts])
        rs.append(stats.spearmanr(s[pick], ae[pick]).statistic)
    lo, hi = np.percentile(rs, [5, 95])
    return {"rho": float(rho), "ci90": [float(lo), float(hi)], "B": B, "block_days": block}


def forecast_noise_eval(F, Y, rows, s_hat, s_const, e, H, P=None, cls=None):
    """B2 on the window's rows: ranking, coverage and interval score (predicted vs constant scale)."""
    ok = s_hat.reindex(rows).notna() & s_const.reindex(rows).notna() & e.reindex(rows).notna()
    rr = rows[ok.values]
    if len(rr) < 200:
        return None
    s, s0, ee = s_hat.reindex(rr).values, s_const.reindex(rr).values, e.reindex(rr).values
    y, f = Y.reindex(rr).values, F.loc[rr, "C1"].values
    dates = rr.get_level_values("date").values
    out = {"rows": int(len(rr)), "rank_corr_pred_scale_vs_abs_error": block_bootstrap_spearman(s, np.abs(ee), dates)}
    for name, z, al in (("80", Z80, 0.2), ("95", Z95, 0.05)):
        res = {}
        for tag, sc in (("predicted", s), ("constant", s0)):
            lo, hi = f * np.exp(-z * sc), f * np.exp(z * sc)
            cov = float(np.mean((y >= lo) & (y <= hi)))
            isc = interval_score(y, lo, hi, al) / f                        # scale-free: in units of the forecast
            res[tag] = {"coverage": cov, "mean_interval_score": float(isc.mean())}
            res[f"{tag}_daily"] = pd.Series(isc).groupby(dates).mean()
        d = (res["constant_daily"] - res["predicted_daily"]).dropna()
        lag = max(2 * H, math.ceil(len(d) ** (1 / 3)))
        import evaluate as EV
        se = EV.nw_se(d.values, lag)
        res["interval_score_gain"] = {"mean": float(d.mean()), "t": float(d.mean() / se) if se > 0 else None,
                                      "ratio_predicted_to_constant": res["predicted"]["mean_interval_score"] /
                                      res["constant"]["mean_interval_score"]}
        res.pop("predicted_daily")
        res.pop("constant_daily")
        out[f"interval_{name}"] = res
    q = pd.qcut(s, 5, labels=False, duplicates="drop")
    out["mean_abs_error_by_pred_quintile"] = {int(k): float(v) for k, v in pd.Series(np.abs(ee)).groupby(q).mean().items()}
    if cls == "stock" and H == 22 and P is not None:
        import evaluate as EV
        rates = {}
        for k in sorted(set(q)):
            sel = rr[q == k]
            hits, theory = EV.stop_hits(P, F.loc[sel], H, ["C1"], sel)
            rates[int(k)] = hits["C1"]
        out["stop_hit_C1_by_pred_quintile"] = {"rates": rates, "theory": theory}
    return out


# ===================================================================================== cache for A2 (frozen)
def build(classes=("crypto", "etf", "stock")):
    """Build the A2 caches from the FULL inputs (a day's measures use that day's intraday data and the lagged beta
    only, so no window matters), before the development read; frozen with their sha256."""
    for cls in classes:
        P = None
        if cls == "stock":
            p = os.path.join(DATA.CACHE, "panel_stock.parquet")
            if DATA.load_manifest().get("panels", {}).get("stock") != DATA.sha(p):
                raise SystemExit("panel_stock.parquet does not match the manifest")
            P = pd.read_parquet(p, columns=["beta"])
        N = intraday_noise(cls, P)
        out = os.path.join(DATA.CACHE, f"noise_{cls}.parquet")
        N.to_parquet(out)
        m = DATA.load_manifest()
        m.setdefault("noise", {})[cls] = DATA.sha(out)
        DATA.save_manifest(m)
        print(f"noise_{cls}: {len(N):,} asset-days")


def intraday_noise_cached(cls):
    p = os.path.join(DATA.CACHE, f"noise_{cls}.parquet")
    m = DATA.load_manifest()
    if not os.path.exists(p) or m.get("noise", {}).get(cls) != DATA.sha(p):
        raise SystemExit(f"noise_{cls}.parquet missing or not the manifest's (run: noise.py build)")
    return pd.read_parquet(p)


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("crypto", "etf", "stock"))
