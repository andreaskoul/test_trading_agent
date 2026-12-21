"""xa-1: fit every model for one refit, and evaluate every cell (§7) on a set of forecast rows.

Used by dev.py (one refit, inner evaluation span), and by read.py (quarterly refits; the dry run on 2021 and the locked
read on 2022–24). Forecast rows are only ever predicted by models fitted on decisions <= refit time - 24 h.
"""
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

import evalx as EV
import models as MD
import panel as PN

HZ = PN.HZ
H_L, H_R = 0.0007, 0.0010          # cost per side (§7.1)
Z_PROG = 3.105                     # one-sided z for alpha = 0.10 / 105


def ew_by_time(D, H):
    """EW mean of the scored coins' log and simple next-H returns per decision index k."""
    ok = D[f"ok{H}"]
    df = pd.DataFrame({"k": D["k"][ok], "R": D[f"R{H}"][ok], "r": np.expm1(D[f"R{H}"][ok])})
    g = df.groupby("k")
    return g["R"].mean(), g["r"].mean()


# ---------------------------------------------------------------- one refit

def fit_predict(D, tau, ev_idx, cfg, B, seeds_d=5, seeds_ab=3, sub=2, log=print, gbm=True, ablations=True,
                d_models=None):
    dec = pd.DatetimeIndex(D["dec"])
    tr = EV.train_mask(dec, tau, PN.DEC_START)
    tr_idx = np.where(tr)[0]
    fit_b, stop_b = EV.es_split(dec[tr_idx])
    fit_rows, stop_rows = tr_idx[fit_b], tr_idx[stop_b]
    fitm = np.zeros(len(dec), bool)
    stopm = np.zeros(len(dec), bool)
    fitm[fit_rows], stopm[stop_rows] = True, True
    bk = MD.assign_buckets(B, D["S"])
    out, meta = {}, {"tau": str(tau), "train_rows": int(tr.sum()), "fit_rows": int(len(fit_rows)),
                     "stop_rows": int(len(stop_rows))}
    # V0 and B-vol
    out["V0"], out["Bvol"] = {}, {}
    for H in HZ:
        m = MD.fit_har(D, tr, H)
        _, out["V0"][f"F{H}"] = MD.pred_har(m, D, ev_idx)
        mb = MD.fit_har(D, tr, H, buckets=bk)
        _, out["Bvol"][f"F{H}"] = MD.pred_har(mb, D, ev_idx, bk[ev_idx])
    # B-ret: bucket means of the next-H EW return, from training decisions
    out["Bret"] = {}
    kb = pd.Series(bk, index=D["k"]).groupby(level=0).first()
    ev_k = np.unique(D["k"][ev_idx])
    for H in HZ:
        R, _ = ew_by_time(D, H)
        k_tr = np.unique(D["k"][tr])
        Rt = R.reindex(k_tr).dropna()
        means = Rt.groupby(kb.reindex(Rt.index).values).mean()
        f0 = float(Rt.mean())
        f1 = kb.reindex(ev_k).map(means).fillna(f0).values
        out["Bret"][f"f1_{H}"], out["Bret"][f"f0_{H}"] = pd.Series(f1, index=ev_k), pd.Series(f0, index=ev_k)
        out["Bret"][f"means_{H}"] = means.to_dict()
    # ridge and LightGBM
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
    # D and its ablations
    variants = [("D", cfg, False, seeds_d)]
    if ablations:
        variants += [("DnoNews", cfg, True, seeds_ab), ("DnoX", dict(cfg, L=0), False, seeds_ab)]
    meta["d"] = {}
    for name, c, nn_, ns in variants:
        mods = (d_models or {}).get(name) or []
        for s in range(len(mods), ns):
            log(f"{name} {c} seed {s} (tau {tau.date()})")
            mods.append(MD.fit_d(D, fit_rows, stop_rows, c, seed=s, no_news=nn_, sub=sub))
        out[name] = d_forecasts(mods, D, ev_idx, stop_rows)
        meta["d"][name] = {"cfg": c, "seeds": ns, "epochs": [m["epochs"] for m in mods],
                           "stop_loss": [m["stop_loss"] for m in mods]}
    return out, meta


def d_forecasts(mods, D, ev_idx, stop_rows):
    """Ensemble mean of standardised outputs; volatility smeared with the stop-span residuals of the ensemble."""
    o_ev = np.mean([MD.pred_d(m, D, ev_idx) for m in mods], axis=0)
    o_st = np.mean([MD.pred_d(m, D, stop_rows) for m in mods], axis=0)
    m0 = mods[0]
    res = {}
    for t in MD.TASKS:
        H = int(t[3:])
        if t.startswith("vol"):
            ok = D[f"ok{H}"][stop_rows]
            ys = MD.destd(m0, o_st, t)[ok]
            smear = float(np.mean(np.exp(D[f"y{H}"][stop_rows][ok] - ys)))
            res[t] = MD.vol_forecast(MD.destd(m0, o_ev, t), smear, H, D["sig30"][ev_idx])
        else:
            res[t] = MD.destd(m0, o_ev, t)
    return res


def concat_preds(parts):
    """Concatenate per-refit outputs (each over its own ev_idx) in the order given."""
    out = {}
    for name in parts[0][1]:
        out[name] = {}
        for key in parts[0][1][name]:
            v0 = parts[0][1][name][key]
            if isinstance(v0, np.ndarray):
                out[name][key] = np.concatenate([p[1][name][key] for p in parts])
            elif isinstance(v0, pd.Series):
                out[name][key] = pd.concat([p[1][name][key] for p in parts])
            else:
                out[name][key] = [p[1][name][key] for p in parts]
    idx = np.concatenate([p[0] for p in parts])
    return idx, out


# ---------------------------------------------------------------- evaluation

def rebalance_k(D, ev_idx, H):
    dec = pd.DatetimeIndex(D["dec"][ev_idx])
    sel = (dec.hour % H == 0) if H < 24 else (dec.hour == 0)
    return np.unique(D["k"][ev_idx][sel])


def periods(D, ev_idx, pred, H, ks):
    """(t, coins, pred, simple return) per rebalance k, over rows with a defined H target."""
    kk, jj = D["k"][ev_idx], D["j"][ev_idx]
    ok = D[f"ok{H}"][ev_idx]
    R = D[f"R{H}"][ev_idx]
    df = pd.DataFrame({"k": kk, "j": jj, "p": pred, "r": np.expm1(R), "ok": ok})
    df = df[df["ok"] & df["k"].isin(set(ks))]
    return [(k, g["j"].values, g["p"].values, g["r"].values) for k, g in df.groupby("k", sort=True)]


def book_stats(per, label=""):
    out = {}
    for c, cname in ((H_L, "hL"), (H_R, "hR")):
        b = EV.ls_book(per, c)
        s = EV.nw(b["net"].values, 5)
        out[cname] = {"mean_net": s["mean"], "se": s["se"], "t": s["t"], "p": s["p"], "n": s["n"],
                      "mean_gross": float(b["gross"].mean()), "turnover": float(b["turnover"].mean())}
        out[cname]["series"] = b
    return out


def year_split(series_index_dec, values):
    s = pd.Series(np.asarray(values), index=pd.DatetimeIndex(series_index_dec))
    return {int(y): float(v.mean()) for y, v in s.groupby(s.index.year)}


def evaluate(D, ev_idx, preds, B, P=None):
    """Every cell of §7 on the forecast rows ev_idx. Returns (primary, secondary)."""
    dec_all = pd.DatetimeIndex(D["dec"])
    kdec = pd.Series(D["dec"], index=D["k"]).groupby(level=0).first()
    prim, sec = {}, {}
    # ---- volatility cells
    for H in HZ:
        ok = D[f"ok{H}"][ev_idx]
        rows = ev_idx[ok]
        RV = D[f"RV{H}"][rows]
        kk = D["k"][rows]
        V0 = preds["V0"][f"F{H}"][ok]
        for name, F in (("D", preds["D"][f"vol{H}"][ok]), ("B", preds["Bvol"][f"F{H}"][ok])):
            st, d = EV.vol_stat(RV, F, V0, kk, H)
            st["years"] = year_split(kdec.reindex(d.index).values, d.values)
            prim[f"{name}-vol-{H}"] = st
        Fd = preds["D"][f"vol{H}"][ok]
        for other in ("ridge", "gbm", "DnoNews", "DnoX"):
            if other in preds and preds[other]:
                Fo = preds[other][f"vol{H}"][ok]
                st, _ = EV.vol_stat(RV, Fd, Fo, kk, H)
                sec[f"vol-{H} D vs {other}"] = st
        for other in ("ridge", "gbm"):
            if other in preds and preds[other]:
                st, _ = EV.vol_stat(RV, preds[other][f"vol{H}"][ok], V0, kk, H)
                sec[f"vol-{H} {other} vs V0"] = st
        # S5 breakdowns of D vs V0
        btc_eth = np.isin(D["j"][rows], [0, 1])
        for lab, m in (("BTC/ETH", btc_eth), ("alts", ~btc_eth)):
            st, _ = EV.vol_stat(RV[m], Fd[m], V0[m], kk[m], H)
            sec[f"S5 vol-{H} D vs V0 {lab}"] = st
        bk = MD.assign_buckets(B, D["S"][rows])
        for b in range(len(B["C"])):
            m = bk == b
            if m.sum() > 1000:
                st, _ = EV.vol_stat(RV[m], Fd[m], V0[m], kk[m], H)
                sec[f"S5 vol-{H} D vs V0 bucket {b}"] = st
    # ---- return cells: D-ret (E1), IC; secondary books
    for H in HZ:
        ok = D[f"ok{H}"][ev_idx]
        rows = ev_idx[ok]
        ks = rebalance_k(D, ev_idx, H)
        for name in ("D", "ridge", "gbm", "DnoNews", "DnoX"):
            if name not in preds or not preds[name]:
                continue
            p = preds[name][f"ret{H}"]
            ic, _ = EV.rank_ic(p[ok], D[f"res{H}"][rows], D["k"][rows], H)
            bs = book_stats(periods(D, ev_idx, p, H, ks))
            key = f"{name}-ret-{H}"
            cell = {"ic": ic, "book": {c: {k: v for k, v in bs[c].items() if k != "series"} for c in bs}}
            ser = bs["hL"]["series"]
            cell["years_hL"] = year_split(kdec.reindex(ser["t"]).values, ser["net"].values)
            if name == "D" and H in (4, 24):
                prim[f"D-ret-{H}"] = cell
            else:
                sec[f"S1/S6 {key}"] = cell
            if name == "D":
                prim_series = ser
            if name in ("DnoNews", "DnoX") and H in (4, 24):
                dd = prim_series["net"].values - ser["net"].values
                sec[f"book-{H} D minus {name} (hL)"] = EV.nw(dd, 5)
    # ---- B-ret cells
    for H in HZ:
        R, r = ew_by_time(D, H)
        f1 = preds["Bret"][f"f1_{H}"]
        ks = f1.index.values
        f0v = preds["Bret"][f"f0_{H}"].reindex(ks).values
        y = R.reindex(ks).values
        good = np.isfinite(y)
        cw = EV.clark_west(y[good], f0v[good], f1.values[good], ks[good], H)
        cw["years_r2"] = {}
        for yy, g in pd.Series(np.arange(len(ks))[good], index=kdec.reindex(ks[good]).values).groupby(
                lambda t: t.year):
            gi = g.values
            cw["years_r2"][int(yy)] = float(1 - np.sum((y[gi] - f1.values[gi]) ** 2) / np.sum((y[gi] - f0v[gi]) ** 2))
        rb = rebalance_k(D, ev_idx, H)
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
        cell = {"cw": cw, "books": books, "n_dec": int(good.sum())}
        if H in (4, 24):
            prim[f"B-ret-{H}"] = cell
        else:
            sec[f"S B-ret-{H}"] = cell
    if P is not None:
        sec["S4 vol-target D"] = vol_target(D, P, ev_idx, preds["D"]["vol24"])
        sec["S4 vol-target V0"] = vol_target(D, P, ev_idx, preds["V0"]["F24"])
        sec["S7 coin groups"] = coin_groups(D, P, ev_idx)
    return prim, sec


# ---------------------------------------------------------------- S4 and S7 (need the panel's hourly returns)

def _corr(R):
    mu = np.nanmean(R, 0)
    Z = np.where(np.isfinite(R), R - mu, 0.0)
    sd = np.sqrt((Z ** 2).sum(0))
    sd[sd <= 0] = np.inf
    C = (Z.T @ Z) / np.outer(sd, sd)
    np.fill_diagonal(C, 1.0)
    return C


def vol_target(D, P, ev_idx, F24, target=0.60, cap=2.0):
    """§7.4 S4: the EW basket of the scored coins, scaled each day at 00:00 to `target` annualised volatility with the
    1-day variance forecasts and the trailing 168 h correlation; cost h_R on the change of leverage."""
    rh = P["f"]["ch"]["rh"]
    ok = D["ok24"][ev_idx]
    df = pd.DataFrame({"k": D["k"][ev_idx], "j": D["j"][ev_idx], "F": F24, "r": np.expm1(D["R24"][ev_idx]), "ok": ok})
    ks = set(rebalance_k(D, ev_idx, 24))
    df = df[df["ok"] & df["k"].isin(ks)]
    lev, rb = [], []
    for k, g in df.groupby("k", sort=True):
        j = g["j"].values
        C = _corr(rh[k - 167:k + 1, j])
        sg = np.sqrt(g["F"].values)
        w = np.full(len(j), 1.0 / len(j))
        vp = w @ (sg[:, None] * C * sg[None, :]) @ w
        lev.append(min(cap, target / np.sqrt(365.0) / np.sqrt(vp)) if vp > 0 else 1.0)
        rb.append(g["r"].mean())
    lev, rb = np.array(lev), np.array(rb)
    out = {}
    for name, L_ in (("scaled", lev), ("unscaled", np.ones_like(lev))):
        net = L_ * rb - H_R * np.abs(np.diff(np.r_[0.0, L_]))
        out[name] = {"ann_return": float(net.mean() * 365), "ann_vol": float(net.std() * np.sqrt(365)),
                     "sharpe": float(net.mean() / net.std() * np.sqrt(365)), "mean_leverage": float(L_.mean()),
                     "days": int(len(net))}
    return out


def coin_groups(D, P, ev_idx, n_groups=5):
    """§7.4 S7: daily at 00:00, 5 groups by average linkage on the trailing 30-day correlation of hourly returns;
    signal = -(coin's past 24 h return - its group's mean); the E1 book on that signal."""
    rh, lc = P["f"]["ch"]["rh"], P["f"]["lc"]
    ok = D["ok24"][ev_idx]
    df = pd.DataFrame({"k": D["k"][ev_idx], "j": D["j"][ev_idx], "r": np.expm1(D["R24"][ev_idx]), "ok": ok})
    ks = set(rebalance_k(D, ev_idx, 24))
    df = df[df["ok"] & df["k"].isin(ks)]
    per = []
    for k, g in df.groupby("k", sort=True):
        j = g["j"].values
        C = _corr(rh[k - 719:k + 1, j])
        dist = np.clip(1.0 - C, 0.0, 2.0)
        np.fill_diagonal(dist, 0.0)
        lab = fcluster(linkage(squareform(dist, checks=False), "average"), n_groups, "maxclust")
        past = lc[k, j] - lc[k - 24, j]
        gm = pd.Series(past).groupby(lab).transform("mean").values
        per.append((k, j, -(past - gm), g["r"].values))
    bs = book_stats(per)
    return {c: {k: v for k, v in bs[c].items() if k != "series"} for c in bs}


# ---------------------------------------------------------------- decisions on the primary cells

PRIMARY = ["D-vol-1", "D-vol-4", "D-vol-24", "B-vol-1", "B-vol-4", "B-vol-24", "D-ret-4", "D-ret-24", "B-ret-4",
           "B-ret-24"]


def primary_p(prim):
    """One-sided p of each primary cell's registered test."""
    p = {}
    for c in PRIMARY:
        x = prim[c]
        if "-vol-" in c:
            p[c] = x["p"]
        elif c.startswith("D-ret"):
            p[c] = x["book"]["hL"]["p"]
        else:
            p[c] = x["cw"]["p"]
    return p


def conditions(prim):
    """§7.2 further conditions per cell (True/False)."""
    out = {}
    for c in PRIMARY:
        x = prim[c]
        if "-vol-" in c:
            out[c] = {"ratio<=0.99": x["ratio"] <= 0.99,
                      "2of3years": sum(v > 0 for v in x["years"].values()) >= 2}
        elif c.startswith("D-ret"):
            out[c] = {"net_hR>=0": x["book"]["hR"]["mean_net"] >= 0,
                      "2of3years": sum(v > 0 for v in x["years_hL"].values()) >= 2,
                      "ic>0": x["ic"]["mean"] > 0}
        else:
            out[c] = {"timing_beats_long_hR": x["books"]["hR"]["timing_net"] > x["books"]["hR"]["long_net"],
                      "2of3years": sum(v > 0 for v in x["cw"]["years_r2"].values()) >= 2}
    return out


def stat_and_se(prim, c):
    """(statistic, NW standard error, number of time points) of the registered test of a primary cell."""
    x = prim[c]
    if "-vol-" in c:
        return x["mean"], x["se"], x["n"]
    if c.startswith("D-ret"):
        b = x["book"]["hL"]
        return b["mean_net"], b["se"], b["n"]
    return x["cw"]["mean"], x["cw"]["se"], x["cw"]["n"]
