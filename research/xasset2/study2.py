"""xa-2: fit every model for one refit, and evaluate the cells of PREREG §7 on a set of forecast rows.

Used by dev2.py (annual refits on the inner span 2022–24) and read2.py (quarterly refits: the dry run on 2024 and the
locked test). Forecast rows are only predicted by models fitted on decisions <= refit time - 24 h (xa-1's purge,
evalx.train_mask). Statistics, books and the bucket model are xa-1's (evalx, models), unchanged.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import evalx as EV  # noqa: E402  (xa-1)
import models as MD  # noqa: E402  (xa-1)
import models2 as M2  # noqa: E402
import study as SX  # noqa: E402  (xa-1: ew_by_time, rebalance_k, periods, book_stats, year_split, vol_target)

HZ = M2.HZ
H_L, H_R = SX.H_L, SX.H_R
N_STAR = 112
Z_PROG = 3.1237                          # one-sided z for alpha = 0.10 / 112
START_2020 = pd.Timestamp("2020-02-01", tz="UTC")
ARMS = {                                 # name: (arm inputs, L override, seeds key, first training decision)
    "D-P": ("P", None, "main", None),
    "D-PN": ("PN", None, "main", None),
    "D-PnoX": ("P", 0, "arm", None),
    "D-PN-pca": ("PNpca", None, "arm", None),
    "D-PN-noCC": ("PNnocc", None, "arm", None),
    "D-P-2020": ("P", None, "arm", START_2020),
}
PRIMARY = ["P-vol-1", "P-vol-4", "P-vol-24", "B-vol-1", "B-vol-4", "B-vol-24", "P-ret-4", "P-ret-24", "B-ret-4",
           "B-ret-24", "N-vol-1", "N-vol-4", "N-vol-24", "N-ret-4", "N-ret-24"]


# ---------------------------------------------------------------- one refit

def split(dec, tr_idx):
    fit_b, stop_b = EV.es_split(dec[tr_idx])
    return tr_idx[fit_b], tr_idx[stop_b]


def fit_predict(D, tau, ev_idx, cfg, B, dec_start, arms=tuple(ARMS), seeds=(5, 3), log=print, gbm=True,
                d_models=None):
    """Every model of §5 fitted for the refit at tau, forecasting ev_idx. d_models: already fitted networks to reuse
    ({arm: [models]}, e.g. the development seeds)."""
    dec = pd.DatetimeIndex(D["dec"])
    tr = EV.train_mask(dec, tau, dec_start)
    tr_idx = np.where(tr)[0]
    fit_rows, stop_rows = split(dec, tr_idx)
    fitm = np.zeros(len(dec), bool)
    stopm = np.zeros(len(dec), bool)
    fitm[fit_rows], stopm[stop_rows] = True, True
    bk = MD.assign_buckets(B, D["S"])
    out, meta = {}, {"tau": str(tau), "train_rows": int(tr.sum()), "fit_rows": int(len(fit_rows)),
                     "stop_rows": int(len(stop_rows))}
    out["V0"], out["Bvol"] = {}, {}
    for H in HZ:
        m = M2.fit_har(D, tr, H)
        _, out["V0"][f"F{H}"] = M2.pred_har(m, D, ev_idx)
        mb = M2.fit_har(D, tr, H, buckets=bk)
        _, out["Bvol"][f"F{H}"] = M2.pred_har(mb, D, ev_idx, bk[ev_idx])
    out["Bret"] = {}
    kb = pd.Series(bk, index=D["k"]).groupby(level=0).first()
    ev_k = np.unique(D["k"][ev_idx])
    for H in HZ:
        R, _ = SX.ew_by_time(D, H)
        Rt = R.reindex(np.unique(D["k"][tr])).dropna()
        means = Rt.groupby(kb.reindex(Rt.index).values).mean()
        f0 = float(Rt.mean())
        f1 = kb.reindex(ev_k).map(means).fillna(f0).values
        out["Bret"][f"f1_{H}"], out["Bret"][f"f0_{H}"] = pd.Series(f1, index=ev_k), pd.Series(f0, index=ev_k)
        out["Bret"][f"means_{H}"] = means.to_dict()
    out["ridge"], out["gbm"], meta["ridge_alpha"], meta["gbm_rounds"] = {}, {}, {}, {}
    for t in MD.TASKS:
        H = int(t[3:])
        mr = MD.fit_ridge(D, tr, fitm, stopm, t)
        p = MD.pred_ridge(mr, D, ev_idx)
        out["ridge"][t] = MD.vol_forecast(p, mr["smear"], H, D["sig30"][ev_idx]) if t.startswith("vol") else p
        meta["ridge_alpha"][t] = mr["alpha"]
        if gbm:
            mg = MD.fit_lgbm(D, tr, fitm, stopm, t)
            p = MD.pred_lgbm(mg, D, ev_idx)
            out["gbm"][t] = MD.vol_forecast(p, mg["smear"], H, D["sig30"][ev_idx]) if t.startswith("vol") else p
            meta["gbm_rounds"][t] = mg["rounds"]
    meta["d"] = {}
    for name in arms:
        arm, L, sk, first = ARMS[name]
        c = dict(cfg) if L is None else dict(cfg, L=L)
        ns = seeds[0] if sk == "main" else seeds[1]
        if first is None:
            f_rows, s_rows = fit_rows, stop_rows
        else:
            f_rows, s_rows = split(dec, tr_idx[dec[tr_idx] >= first])
        mods = list((d_models or {}).get(name) or [])
        for s in range(len(mods), ns):
            log(f"{name} {c} seed {s} (tau {tau.date()})")
            mods.append(M2.fit_d(D, f_rows, s_rows, c, seed=s, arm=arm))
        out[name] = d_forecasts(mods, D, ev_idx, s_rows)
        meta["d"][name] = {"cfg": c, "seeds": ns, "epochs": [m["epochs"] for m in mods],
                           "stop_loss": [m["stop_loss"] for m in mods], "fit_rows": int(len(f_rows))}
    return out, meta


def d_forecasts(mods, D, ev_idx, stop_rows):
    """xa-1's ensemble: mean of standardised outputs; volatility smeared with the ensemble's stop-span residuals."""
    o_ev = np.mean([M2.pred_d(m, D, ev_idx) for m in mods], axis=0)
    o_st = np.mean([M2.pred_d(m, D, stop_rows) for m in mods], axis=0)
    m0 = mods[0]
    res = {}
    for t in MD.TASKS:
        H = int(t[3:])
        if t.startswith("vol"):
            ok = D[f"ok{H}"][stop_rows]
            ys = M2.destd(m0, o_st, t)[ok]
            smear = float(np.mean(np.exp(D[f"y{H}"][stop_rows][ok] - ys)))
            res[t] = MD.vol_forecast(M2.destd(m0, o_ev, t), smear, H, D["sig30"][ev_idx])
        else:
            res[t] = M2.destd(m0, o_ev, t)
    return res


concat_preds = SX.concat_preds


# ---------------------------------------------------------------- evaluation

def years_of(kdec, d):
    return SX.year_split(kdec.reindex(d.index).values, d.values)


def vol_cell(D, rows, F, Fb, H, kdec):
    st, d = EV.vol_stat(D[f"RV{H}"][rows], F, Fb, D["k"][rows], H)
    st["years"] = years_of(kdec, d)
    return st


def evaluate(D, ev_idx, preds, B, P=None):
    """The cells of §7 on the forecast rows ev_idx (aligned with preds). Returns (primary, secondary)."""
    kdec = pd.Series(D["dec"], index=D["k"]).groupby(level=0).first()
    cov_k = pd.Series(D["news_on"] > 0, index=D["k"]).groupby(level=0).first() if "news_on" in D else None
    prim, sec = {}, {}
    have = [a for a in ARMS if a in preds and preds[a]]
    for H in HZ:
        ok = D[f"ok{H}"][ev_idx]
        rows = ev_idx[ok]
        V0 = preds["V0"][f"F{H}"][ok]
        Fp = preds["D-P"][f"vol{H}"][ok]
        prim[f"P-vol-{H}"] = vol_cell(D, rows, Fp, V0, H, kdec)
        prim[f"B-vol-{H}"] = vol_cell(D, rows, preds["Bvol"][f"F{H}"][ok], V0, H, kdec)
        if "D-PN" in have:
            cv = cov_k.reindex(D["k"][rows]).fillna(False).to_numpy(bool)
            prim[f"N-vol-{H}"] = vol_cell(D, rows[cv], preds["D-PN"][f"vol{H}"][ok][cv], Fp[cv], H, kdec)
            prim[f"N-vol-{H}"]["covered_rows"] = int(cv.sum())
        for other in ("ridge", "gbm"):
            if preds.get(other):
                sec[f"S1 vol-{H} D-P vs {other}"] = vol_cell(D, rows, Fp, preds[other][f"vol{H}"][ok], H, kdec)
        for a, b, fam in (("D-P", "D-PnoX", "S2"), ("D-PN", "D-PN-pca", "S3"), ("D-P", "D-P-2020", "S8")):
            if a in have and b in have:
                sec[f"{fam} vol-{H} {a} vs {b}"] = vol_cell(D, rows, preds[a][f"vol{H}"][ok], preds[b][f"vol{H}"][ok],
                                                            H, kdec)
        if "D-PN-noCC" in have:
            s4 = pd.DatetimeIndex(D["dec"][rows]) <= pd.Timestamp("2025-08-27 23:59:59", tz="UTC")
            if s4.any():
                sec[f"S4 vol-{H} D-PN-noCC vs D-P"] = vol_cell(D, rows[s4], preds["D-PN-noCC"][f"vol{H}"][ok][s4],
                                                               Fp[s4], H, kdec)
        btc_eth = np.isin(D["j"][rows], [0, 1])
        for lab, m in (("BTC/ETH", btc_eth), ("alts", ~btc_eth)):
            if m.any():
                sec[f"S6 vol-{H} D-P vs V0 {lab}"] = vol_cell(D, rows[m], Fp[m], V0[m], H, kdec)
        bk = MD.assign_buckets(B, D["S"][rows])
        for b in range(len(B["C"])):
            m = bk == b
            if m.sum() > 1000:
                sec[f"S6 vol-{H} D-P vs V0 bucket {b}"] = vol_cell(D, rows[m], Fp[m], V0[m], H, kdec)
    # ---- return books
    for H in HZ:
        ok = D[f"ok{H}"][ev_idx]
        rows = ev_idx[ok]
        ks = SX.rebalance_k(D, ev_idx, H)
        series = {}
        for name in ["D-P", "D-PN", "ridge", "gbm"] + [a for a in have if a not in ("D-P", "D-PN")]:
            if not preds.get(name):
                continue
            p = preds[name][f"ret{H}"]
            ic, _ = EV.rank_ic(p[ok], D[f"res{H}"][rows], D["k"][rows], H)
            bs = SX.book_stats(SX.periods(D, ev_idx, p, H, ks))
            ser = bs["hL"]["series"]
            cell = {"ic": ic, "book": {c: {k: v for k, v in bs[c].items() if k != "series"} for c in bs},
                    "years_hL": SX.year_split(kdec.reindex(ser["t"]).values, ser["net"].values)}
            series[name] = (bs["hL"]["series"], bs["hR"]["series"])
            if name == "D-P" and H in (4, 24):
                prim[f"P-ret-{H}"] = cell
            else:
                sec[f"S1/S7 {name}-ret-{H}"] = cell
        if "D-PN" in series and H in (4, 24):
            prim[f"N-ret-{H}"] = n_ret_cell(series["D-PN"], series["D-P"], cov_k, kdec)
        for a, b, fam in (("D-P", "D-PnoX", "S2"), ("D-PN", "D-PN-pca", "S3"), ("D-P", "D-P-2020", "S8")):
            if a in series and b in series and H in (4, 24):
                dd = series[a][0]["net"].values - series[b][0]["net"].values
                sec[f"{fam} book-{H} {a} minus {b} (hL)"] = EV.nw(dd, 5)
    # ---- B-ret
    for H in HZ:
        cell = bret_cell(D, ev_idx, preds, H, kdec)
        if H in (4, 24):
            prim[f"B-ret-{H}"] = cell
        else:
            sec[f"S B-ret-{H}"] = cell
    if P is not None:
        sec["S5 vol-target D-P"] = SX.vol_target(D, P, ev_idx, preds["D-P"]["vol24"])
        sec["S5 vol-target V0"] = SX.vol_target(D, P, ev_idx, preds["V0"]["F24"])
    return prim, sec


def n_ret_cell(pn, p, cov_k, kdec):
    """§7.2 N-ret: per-period difference of the E1 nets (D-PN minus D-P) at covered rebalance times; both books run over
    every rebalance time (their holdings carry over). "hR": the same difference at h_R, for the precision rule (A7)."""
    (pn_L, pn_R), (p_L, p_R) = pn, p
    t = pn_L["t"].values
    cv = cov_k.reindex(t).fillna(False).to_numpy(bool)
    dd = pn_L["net"].values - p_L["net"].values
    out = EV.nw(dd[cv], 5)
    out["hR"] = EV.nw(pn_R["net"].values[cv] - p_R["net"].values[cv], 5)
    out["pn_net_hR"] = float(pn_R["net"].values[cv].mean()) if cv.any() else np.nan
    out["years"] = SX.year_split(kdec.reindex(t[cv]).values, dd[cv])
    out["periods"] = int(cv.sum())
    return out


def bret_cell(D, ev_idx, preds, H, kdec):
    R, r = SX.ew_by_time(D, H)
    f1 = preds["Bret"][f"f1_{H}"]
    ks = f1.index.values
    f0v = preds["Bret"][f"f0_{H}"].reindex(ks).values
    y = R.reindex(ks).values
    good = np.isfinite(y)
    cw = EV.clark_west(y[good], f0v[good], f1.values[good], ks[good], H)
    cw["years_r2"] = {}
    for yy, g in pd.Series(np.arange(len(ks))[good], index=kdec.reindex(ks[good]).values).groupby(lambda t: t.year):
        gi = g.values
        cw["years_r2"][int(yy)] = float(1 - np.sum((y[gi] - f1.values[gi]) ** 2) / np.sum((y[gi] - f0v[gi]) ** 2))
    rb = SX.rebalance_k(D, ev_idx, H)
    pos = np.sign(f1.reindex(rb).values)
    pos[pos == 0] = 1.0
    rr = r.reindex(rb).values
    g2 = np.isfinite(rr)
    books = {}
    for c, cn in ((H_L, "hL"), (H_R, "hR")):
        tb = EV.timing_book(pos[g2], rr[g2], c)
        lb = EV.timing_book(np.ones(g2.sum()), rr[g2], c)
        books[cn] = {"timing_net": float(tb["net"].mean()), "long_net": float(lb["net"].mean()),
                     "timing_minus_long": EV.nw(tb["net"].values - lb["net"].values, 5)}
    return {"cw": cw, "books": books, "n_dec": int(good.sum())}


# ---------------------------------------------------------------- decisions on the primary cells

def primary_p(prim):
    p = {}
    for c in PRIMARY:
        x = prim[c]
        if "-vol-" in c:
            p[c] = x["p"]
        elif c.startswith("P-ret"):
            p[c] = x["book"]["hL"]["p"]
        elif c.startswith("N-ret"):
            p[c] = x["p"]
        else:
            p[c] = x["cw"]["p"]
    return p


def conditions(prim, years):
    """§7.2 further conditions; `years` are the calendar years of the span (2025 and 2026 in the test)."""
    def all_years(d):
        return all(d.get(y, -np.inf) > 0 for y in years)
    out = {}
    for c in PRIMARY:
        x = prim[c]
        if "-vol-" in c:
            out[c] = {"ratio<=0.99": x["ratio"] <= 0.99, "every_year": all_years(x["years"])}
        elif c.startswith("P-ret"):
            out[c] = {"net_hR>=0": x["book"]["hR"]["mean_net"] >= 0, "every_year": all_years(x["years_hL"]),
                      "ic>0": x["ic"]["mean"] > 0}
        elif c.startswith("N-ret"):
            out[c] = {"pn_net_hR>=0": x["pn_net_hR"] >= 0, "every_year": all_years(x["years"])}
        else:
            out[c] = {"timing_beats_long_hR": x["books"]["hR"]["timing_net"] > x["books"]["hR"]["long_net"],
                      "every_year": all_years(x["cw"]["years_r2"])}
    return out


def stat_and_se(prim, c):
    """(statistic, NW standard error, number of time points) of a primary cell's registered test."""
    x = prim[c]
    if "-vol-" in c or c.startswith("N-ret"):
        return x["mean"], x["se"], x["n"]
    if c.startswith("P-ret"):
        b = x["book"]["hL"]
        return b["mean_net"], b["se"], b["n"]
    return x["cw"]["mean"], x["cw"]["se"], x["cw"]["n"]


def decide(prim, years, confirmatory):
    """Holm over the fifteen, the programme bar, the further conditions; only confirmatory cells can pass."""
    p = primary_p(prim)
    adj = dict(zip(PRIMARY, EV.holm([p[c] for c in PRIMARY])))
    cond = conditions(prim, years)
    bar = float(1 - stats.norm.cdf(Z_PROG))
    out = {}
    for c in PRIMARY:
        ok = adj[c] <= 0.05 and p[c] <= bar and all(cond[c].values())
        out[c] = {"p": p[c], "holm": adj[c], "bar": bar, "conditions": cond[c], "confirmatory": c in confirmatory,
                  "pass": bool(ok and c in confirmatory)}
    return out
