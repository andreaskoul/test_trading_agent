"""Desk 9 · Performance and attribution (PROTOCOL_fund.md).

Scores every finished week (Thursday -> next Thursday close) for every book,
with costs on turnover against the same book's previous week, and the
pre-registered stage tests. -> fund_state/<mode>/performance/*
"""

import glob
import io
import json
import os
import urllib.request

import numpy as np
import pandas as pd
import yfinance as yf

from common import MODE, P7_START, STATE, fred_series
from lifecycle_rules import P7B
import ops_stats

base = os.path.join(STATE, MODE)
OUT = os.path.join(base, "performance")
os.makedirs(OUT, exist_ok=True)
now = pd.Timestamp.now(tz="UTC").tz_localize(None)
FXT = {"EUR": ("EURUSD=X", True, "EZ"), "JPY": ("JPY=X", False, "JP"), "GBP": ("GBPUSD=X", True, "GB"),
       "CHF": ("CHF=X", False, "CH"), "AUD": ("AUDUSD=X", True, "AU"), "NZD": ("NZDUSD=X", True, "NZ"),
       "CAD": ("CAD=X", False, "CA"), "SEK": ("SEK=X", False, "SE"), "NOK": ("NOK=X", False, "NO"),
       "MXN": ("MXN=X", False, "MX"), "ZAR": ("ZAR=X", False, "ZA"), "PLN": ("PLN=X", False, "PL"),
       "HUF": ("HUF=X", False, "HU"), "CZK": ("CZK=X", False, "CZ"), "KRW": ("KRW=X", False, "KR"),
       "ILS": ("ILS=X", False, "IL"), "CLP": ("CLP=X", False, "CL")}
FX_COST = {**{c: 1e-4 for c in "EUR JPY GBP CHF AUD NZD CAD SEK NOK".split()},
           **{c: 3e-4 for c in "MXN PLN HUF CZK ILS KRW".split()}, "ZAR": 6e-4, "CLP": 6e-4}


def fred(fid):
    return fred_series(fid)                         # retried and content-checked (common.py)


def at(frame, day):
    return frame.reindex(pd.date_range(frame.index.min(), day)).ffill(limit=3).loc[day]


def nw_t(x, L=2):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 3 or x.std() == 0:
        return np.nan
    e = x - x.mean(); s = e @ e / len(x)
    for k in range(1, min(L, len(x) - 1) + 1):
        s += 2 * (1 - k / (L + 1)) * (e[k:] @ e[:-k]) / len(x)
    return x.mean() / np.sqrt(s / len(x))


FACTORS = ["rev1w", "mom12_1", "lowvol"]      # from the screen's z-scores (Amendment 2 attribution)
STOCK_BOOKS = ("fund", "analyst", "quant", "core20", "random", "c1_wedclose", "c1_thuopen",
               "c2_selfconsistency", "c3_textonly", "c4_volscaled", "c5_reversal", "c7_noreview",
               "c8_informed", "c9_ranker", "c10_lifecycle", "c0_weekly")
CHALLENGERS = ("c0_weekly", "c1_wedclose", "c1_thuopen", "c2_selfconsistency", "c3_textonly", "c4_volscaled", "c5_reversal", "c7_noreview",
               "c8_informed", "c9_ranker", "c10_lifecycle")
# C10 (Amendment 7) is a NAV-based book: positions with their own horizons, exits mid-week (fund/lifecycle.py)
_lc = os.path.join(base, "lifecycle", "state.json")
LC = pd.DataFrame(json.load(open(_lc))["rows"]).assign(date=lambda d: pd.to_datetime(d["date"])).set_index("date") \
    if os.path.exists(_lc) and json.load(open(_lc)).get("rows") else pd.DataFrame()
rf = fred("DTB3")                                   # 3-month T-bill, for returns in excess of cash (Amendment 3)
rows, prev, ideas_rows, xs_rows, fac_rows, rt_rows, mon_rows, ic_rows = [], {}, [], [], [], [], [], []
for wd in sorted(glob.glob(os.path.join(base, "20*"))):
    asof = pd.Timestamp(os.path.basename(wd))
    if now < asof + pd.Timedelta(days=8, hours=23) or not os.path.exists(os.path.join(wd, "book.json")):
        continue
    book = json.load(open(os.path.join(wd, "book.json")))
    if book.get("status") not in ("ok", "degraded_hold"):   # missed deadline: the week is flat, so every book sells out
        for k in [k for k in prev if k in STOCK_BOOKS]:
            rows.append(dict(asof=str(asof.date()), book=k, gross=0.0, cost=float(prev[k].abs().sum() * 5e-4),
                             net=-float(prev[k].abs().sum() * 5e-4), excess=-float(prev[k].abs().sum() * 5e-4), n_missing=0))
            prev[k] = pd.Series(dtype=float)
        continue
    fx = json.load(open(os.path.join(wd, "fx.json"))) if os.path.exists(os.path.join(wd, "fx.json")) else {"books": {}}
    screen = pd.DataFrame(json.load(open(os.path.join(wd, "screen.json")))["rows"]).set_index("ticker")
    names = sorted(set(screen.index) | {t for b in book.get("books", {}).values() for t in b})
    shadow_p = os.path.join(wd, "shadow_book.json")
    shadow = json.load(open(shadow_p))["books"] if os.path.exists(shadow_p) else {}
    names = sorted(set(names) | {t for b in shadow.values() for t in b})
    px_all = yf.download([n.replace(".", "-") for n in names], start=asof - pd.Timedelta(days=7), end=asof + pd.Timedelta(days=14),
                         progress=False, auto_adjust=True, threads=True)
    p, po = px_all["Close"], px_all["Open"]
    for f_ in (p, po):
        f_.rename(columns=lambda c: c.replace("-", "."), inplace=True); f_.index = pd.to_datetime(f_.index).tz_localize(None)
    # entry at the close of the first trading day after the as-of Wednesday (the execution day),
    # exit at the first close on or after the next Thursday: holidays move both, never backwards
    if p.index.max() < asof + pd.Timedelta(days=8):
        continue
    t0, t1 = p.index[p.index > asof][0], p.index[p.index >= asof + pd.Timedelta(days=8)][0]
    ret = p.loc[t1] / p.loc[t0] - 1
    rf_w = float(rf.asof(t0)) * (t1 - t0).days / 360
    # C1 timing books (Amendment 4): the fund's weights entered at the as-of Wednesday close (notional,
    # not tradable after the decision) and at the execution day's open, each held one week
    w1 = p.index[p.index >= asof + pd.Timedelta(days=7)][0]
    ret_wed = p.loc[w1] / p.loc[asof] - 1 if asof in p.index else ret * np.nan
    ret_open = po.loc[t1] / po.loc[t0] - 1
    # a halted week is flat for the fund whatever the book said (Amendment 4: halt semantics)
    ex_p = os.path.join(wd, "execution.json")
    halted_wk = os.path.exists(ex_p) and str(json.load(open(ex_p)).get("reason") or "").startswith("HALT")
    fund_w = {} if halted_wk else book.get("books", {}).get("fund", {})
    p7 = t0 >= P7_START                             # Protocol 7: the lifecycle book is the fund, the weekly book c0_weekly
    fxn = sorted({c for b in fx.get("books", {}).values() for c in b})
    if fxn:
        raw = yf.download([FXT[c][0] for c in fxn], start=t0 - pd.Timedelta(days=7), end=t1 + pd.Timedelta(days=1),
                          progress=False, auto_adjust=False)["Close"]
        raw.index = pd.to_datetime(raw.index).tz_localize(None)
        s = pd.DataFrame({c: raw[FXT[c][0]] if FXT[c][1] else 1 / raw[FXT[c][0]] for c in fxn})
        usd = fred("IR3TIB01USM156N")
        acc = pd.Series({c: (fred(f"IR3TIB01{FXT[c][2]}M156N").asof(t1) - usd.asof(t1)) / 52 for c in fxn})
        fret = np.log(at(s, t1) / at(s, t0)) + acc
    c5bp = pd.Series(5e-4, index=ret.index)
    allbooks = {**{("c0_weekly" if (k == "fund" and p7) else k): (fund_w if k == "fund" else v, ret, c5bp)
                   for k, v in book.get("books", {}).items()},
                **{k: (v, ret, c5bp) for k, v in shadow.items()},
                "c1_wedclose": (fund_w, ret_wed, c5bp), "c1_thuopen": (fund_w, ret_open, c5bp),
                **{k: (v, fret, pd.Series(FX_COST)) for k, v in fx.get("books", {}).items() if fxn}}
    for k, (w, r, c) in allbooks.items():
        w = pd.Series(w, dtype=float)
        wp = prev.get(k, pd.Series(dtype=float))
        idx = w.index.union(wp.index)
        to = (w.reindex(idx, fill_value=0) - wp.reindex(idx, fill_value=0)).abs()
        gross = float((w * r.reindex(w.index).fillna(0)).sum()) if len(w) else 0.0
        cost = float((to * c.reindex(idx).fillna(c.mean())).sum())
        rows.append(dict(asof=str(asof.date()), book=k, gross=gross, cost=cost, net=gross - cost,
                         excess=gross - cost - (rf_w * float(w.sum()) if k in STOCK_BOOKS else 0.0),
                         n_missing=int(r.reindex(w.index).isna().sum()) if len(w) else 0))
        prev[k] = w
    # C10: the week's return from its daily NAV, on the same Thursday-close boundaries as every book
    if len(LC) and t0 in LC.index and t1 in LC.index:
        seg = LC.loc[(LC.index > t0) & (LC.index <= t1)]
        net_ = float(LC.loc[t1, "nav"] / LC.loc[t0, "nav"] - 1)
        rows.append(dict(asof=str(asof.date()), book="fund" if p7 else "c10_lifecycle", gross=float((1 + seg["r_gross"]).prod() - 1),
                         cost=float(seg["r_cost"].sum()), net=net_, excess=net_ - rf_w, n_missing=0))
    # Amendment 6: does C8 rank next week's returns better than the analysts do? (rank IC, a monitor)
    si_p = os.path.join(wd, "shadow_info.json")
    if os.path.exists(si_p):
        si = json.load(open(si_p))
        c8s = pd.Series({t: m["memo"]["score"] for t, m in si.get("c8", {}).items() if m.get("status") == "ok"}, dtype=float)
        an = pd.Series(book.get("scores", {}).get("analyst", {}), dtype=float)
        common_ = c8s.index.intersection(an.index).intersection(ret.dropna().index)
        if len(common_) > 5:
            ic8 = float(c8s[common_].corr(ret[common_], method="spearman"))
            ica = float(an[common_].corr(ret[common_], method="spearman"))
            mon_ic = dict(asof=str(asof.date()), n=len(common_), ic_c8=ic8, ic_analyst=ica, ic_diff=ic8 - ica)
            ic_rows.append(mon_ic)
    # Amendment 5: the daily review can change the fund's weights mid-week. The fund is then scored
    # piecewise between review closes (5 bp/side on each change); c7_noreview keeps the weekly book
    # untouched for the whole week, so fund - c7_noreview is what the reviews added.
    revs = [] if p7 else [json.load(open(f)) for f in sorted(glob.glob(os.path.join(wd, "reviews", "*.json")))]
    revs = [r_ for r_ in revs if r_.get("status") == "submitted" and t0 < pd.Timestamp(r_["day"]) < t1]
    frow = next((x for x in rows[::-1] if x["asof"] == str(asof.date()) and x["book"] == "fund"), None)
    if frow is not None and not p7:
        rows.append({**frow, "book": "c7_noreview"})
        if revs and fund_w:
            wk_ = pd.Series(fund_w, dtype=float)
            pts = [t0] + [pd.Timestamp(r_["day"]) for r_ in revs] + [t1]
            g_, c_ = 0.0, frow["cost"]
            for j in range(len(pts) - 1):
                seg = p.loc[pts[j + 1]] / p.loc[pts[j]] - 1
                g_ += float((wk_ * seg.reindex(wk_.index).fillna(0)).sum())
                if j < len(revs):                       # apply review j's changes at its close
                    new = wk_.copy()
                    for t_, d_ in revs[j]["decisions"].items():
                        if d_.get("final") in ("exit", "reduce", "increase"):
                            new[t_] = float(revs[j]["target_weights"].get(t_, 0.0))
                    new["SPY"] = float(revs[j]["target_weights"].get("SPY", new.get("SPY", 0.0)))
                    idx_ = new.index.union(wk_.index)
                    c_ += float((new.reindex(idx_, fill_value=0) - wk_.reindex(idx_, fill_value=0)).abs().sum() * 5e-4)
                    wk_ = new
            frow.update(gross=g_, cost=c_, net=g_ - c_, excess=g_ - c_ - rf_w * float(wk_.sum()))
            prev["fund"] = wk_
        prev["c7_noreview"] = pd.Series(fund_w, dtype=float)
    # monitors (Amendment 4): coverage, score dispersion, zero share, failures, serving provider
    am = json.load(open(os.path.join(wd, "analysts.json")))["memos"] if os.path.exists(os.path.join(wd, "analysts.json")) else {}
    sc_ok = [m["memo"]["score"] for m in am.values() if m.get("status") == "ok"]
    mon_rows.append(dict(asof=str(asof.date()), status=book.get("status"), covered=len(am), memo_ok=len(sc_ok),
                         zero_share=float(np.mean([s_ == 0 for s_ in sc_ok])) if sc_ok else np.nan,
                         score_sd=float(np.std(sc_ok)) if sc_ok else np.nan,
                         fund_names=sum(k != "SPY" for k in fund_w), fund_stock_gross=float(sum(abs(v) for k, v in fund_w.items() if k != "SPY")),
                         spy_hedge=float(fund_w.get("SPY", 0.0)), halted=halted_wk,
                         providers="|".join(sorted({str((m.get("meta") or {}).get("provider")) for m in am.values() if m.get("meta")}))))
    # ideation: do nominated names move more, and in the hypothesised direction?
    idea = json.load(open(os.path.join(wd, "ideation.json")))
    side = {x["ticker"]: +1 for x in (idea.get("llm") or {}).get("long_ideas", [])}
    side.update({x["ticker"]: -1 for x in (idea.get("llm") or {}).get("short_ideas", [])})
    xr = ret.reindex(screen.index) - ret.reindex(screen.index).mean()
    nom = xr.index.isin(list(side))
    ideas_rows.append(dict(asof=str(asof.date()), n_nom=int(nom.sum()),
                           abs_nom=float(xr[nom].abs().mean()) if nom.any() else np.nan, abs_rest=float(xr[~nom].abs().mean()),
                           signed_nom=float(np.mean([side[t] * xr.get(t, np.nan) for t in side if t in xr.index])) if side else np.nan))
    # factor returns over the S&P members: equal-weight market, and rank-weighted long-short
    # (sum |w| = 2) on each screen signal. The attribution regresses each book on these.
    rm = ret.reindex(screen.index).dropna()
    fr = {"asof": str(asof.date()), "mkt": float(rm.mean()), "spy": float(ret.get("SPY", np.nan))}
    for f in FACTORS:
        if f in screen:
            z = screen[f].reindex(rm.index).rank(); z = z - z.mean()
            fr[f] = float((z / z.abs().sum() * 2 * rm).sum())
    fac_rows.append(fr)
    # red team calibration: did upheld views do better than weakened ones (in the analyst's direction)?
    rp = os.path.join(wd, "redteam.json")
    if os.path.exists(rp):
        rt = json.load(open(rp)); memos = json.load(open(os.path.join(wd, "analysts.json")))["memos"]
        for t, v in rt.get("reviews", {}).items():
            if v.get("status") == "ok" and t in xr.index and not np.isnan(xr.get(t, np.nan)):
                s0 = memos[t]["memo"]["score"]
                rt_rows.append(dict(asof=str(asof.date()), ticker=t, score=s0, verdict=v["review"]["verdict"],
                                    flaw=v["review"].get("flaw"), adjusted=v["review"]["adjusted_score"],
                                    signed_xret=float(np.sign(s0) * xr[t])))
    # cross-section over covered S&P names: return on (ridge rank, analyst score)
    sc = pd.Series(book.get("scores", {}).get("analyst", {}), dtype=float)
    x = pd.DataFrame({"r": ret.reindex(sc.index), "ridge": screen["ridge_bp"].reindex(sc.index), "a": sc}).dropna()
    if len(x) > 5:
        X = np.column_stack([np.ones(len(x)), (x.ridge.rank() - 1) / (len(x) - 1) - 0.5, x.a])
        b = np.linalg.lstsq(X, x.r.to_numpy(), rcond=None)[0]
        # Amendment 4: the score slope controlling for last week's return, hedge beta and sector
        z_ = pd.DataFrame({"r": ret.reindex(sc.index), "a": sc, "r1w": screen["ret_1w_pct"].reindex(sc.index),
                           "b": screen.get("beta_hedge", screen["beta60"]).reindex(sc.index),
                           "sec": screen["GICS Sector"].reindex(sc.index)}).dropna()
        b_adj = np.nan
        if len(z_) > 12:
            D = pd.get_dummies(z_["sec"], drop_first=True, dtype=float)
            X2 = np.column_stack([np.ones(len(z_)), z_.a, z_.r1w, z_.b, D.to_numpy()])
            b_adj = np.linalg.lstsq(X2, z_.r.to_numpy(), rcond=None)[0][1]
        xs_rows.append(dict(asof=str(asof.date()), n=len(x), b_ridge=b[1], b_analyst=b[2], b_analyst_adj=b_adj))

R = pd.DataFrame(rows); I = pd.DataFrame(ideas_rows); X = pd.DataFrame(xs_rows)
F = pd.DataFrame(fac_rows); RT = pd.DataFrame(rt_rows)
pd.DataFrame(mon_rows).to_csv(os.path.join(OUT, "monitor.csv"), index=False)
F.to_csv(os.path.join(OUT, "factors.csv"), index=False)
RT.to_csv(os.path.join(OUT, "redteam.csv"), index=False)
R.to_csv(os.path.join(OUT, "weekly_books.csv"), index=False)
I.to_csv(os.path.join(OUT, "ideation.csv"), index=False)
X.to_csv(os.path.join(OUT, "cross_section.csv"), index=False)
IC = pd.DataFrame(ic_rows)
IC.to_csv(os.path.join(OUT, "rank_ic.csv"), index=False)
lines = [f"# Fund performance ({MODE}), {R['asof'].nunique() if len(R) else 0} scored weeks",
         "", "Formal read at 52 weeks, decision at 104 (PROTOCOL_fund.md). Anything earlier is not evidence.", ""]
if len(R):
    P = R.pivot_table(index="asof", columns="book", values="net")
    lines += ["| book | weeks | mean net %/wk | cum % |", "|---|---:|---:|---:|"]
    lines += [f"| {k} | {P[k].count()} | {P[k].mean() * 100:.3f} | {((1 + P[k].fillna(0)).prod() - 1) * 100:.2f} |" for k in P]
    lines += ["", "| test | weeks | mean diff %/wk | NW t |", "|---|---:|---:|---:|"]
    for a, b in (("fund", "quant"), ("analyst", "quant"), ("fund", "analyst"), ("fx", "fx_quant")):
        if a in P and b in P:
            dlt = (P[a] - P[b]).dropna()
            lines.append(f"| {a} − {b} | {len(dlt)} | {dlt.mean() * 100:.3f} | {nw_t(dlt):.2f} |")
if len(X):
    lines += ["", f"Cross-section: mean analyst-score slope {X.b_analyst.mean() * 1e4:.1f} bp/point, NW t {nw_t(X.b_analyst):.2f} ({len(X)} weeks)"]
if len(IC):
    lines += [f"C8 vs analyst rank IC (monitor, Amendment 6): mean diff {IC.ic_diff.mean():+.3f}, NW t {nw_t(IC.ic_diff):.2f} ({len(IC)} weeks)"]
if len(I):
    lines += [f"Ideation: nominated |excess ret| {I.abs_nom.mean() * 100:.2f}% vs rest {I.abs_rest.mean() * 100:.2f}%; "
              f"signed (hypothesis direction) {I.signed_nom.mean() * 100:.2f}%/wk"]
if len(RT):
    g = RT.groupby("verdict").signed_xret.agg(["count", "mean"])
    lines += ["Red team (signed excess return in the analyst's direction): " + "; ".join(
        f"{v} n={int(r['count'])} {r['mean'] * 100:+.2f}%" for v, r in g.iterrows())
        + ". Weakening is right when weakened names do worse than upheld ones."]
# Attribution (Amendment 2): book net return on market and factor returns; the intercept is
# what the news desk adds beyond the exposures the quant signals already explain.
if len(R) and len(F) >= 8:
    Fi = F.set_index("asof")
    lines += ["", "| book | weeks | alpha %/wk | NW t | beta mkt | " + " | ".join(FACTORS) + " |",
              "|---|---:|---:|---:|---:|" + "---:|" * len(FACTORS)]
    for k in ("fund", "analyst", "quant", "random"):
        if k not in P:
            continue
        d = pd.concat([P[k], Fi], axis=1, join="inner").dropna()
        if len(d) < 8:
            continue
        X_ = np.column_stack([np.ones(len(d))] + [d[c] for c in ["mkt"] + FACTORS])
        b, *_ = np.linalg.lstsq(X_, d[k].to_numpy(), rcond=None)
        resid = d[k].to_numpy() - X_[:, 1:] @ b[1:]            # alpha + noise: NW t on its mean
        lines.append(f"| {k} | {len(d)} | {b[0] * 100:.3f} | {nw_t(resid):.2f} | " + " | ".join(f"{x:.2f}" for x in b[1:]) + " |")
open(os.path.join(OUT, "summary.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

# ---- Go-live gate (Amendment 3). Four pre-registered looks with O'Brien-Fleming boundaries
# (K = 4, two-sided alpha 0.05) on the NW t of the fund book's weekly return in excess of cash,
# after model costs. Between looks the verdict does not change, except for a risk halt.
LOOKS = {13: 4.049, 26: 2.863, 39: 2.337, 52: 2.024}


def obf(alpha, looks=(13, 26, 39, 52)):
    """O'Brien-Fleming boundaries for K equally spaced looks at two-sided alpha, by integrating the joint
    normal law of the look statistics (corr sqrt(t_j / t_k)) to the boundary c x sqrt(K / k)."""
    from scipy.optimize import brentq
    from scipy.stats import multivariate_normal
    K = len(looks); t_ = np.arange(1, K + 1) / K
    cov = np.minimum.outer(t_, t_) / np.sqrt(np.outer(t_, t_))
    shape = np.sqrt(K / np.arange(1, K + 1))
    mvn = multivariate_normal(mean=np.zeros(K), cov=cov)
    cross = lambda c: 1 - mvn.cdf(c * shape, lower_limit=-c * shape, rng=np.random.default_rng(0)) - alpha
    c = brentq(cross, 1.0, 8.0, xtol=1e-7)
    return {L: round(float(c * s_), 3) for L, s_ in zip(looks, shape)}


# the integration must reproduce the pre-registered champion boundaries before it sets the challengers'
assert all(abs(obf(0.05)[L] - v) <= 0.005 for L, v in LOOKS.items()), obf(0.05)
# every challenger ever scored counts: C1-C10 and, from Protocol 7, c0_weekly (m = 11), alpha 0.05/11 each
# (Amendments 6 and 7, Protocol 7; boundaries only ever tighten)
CH_LOOKS = obf(0.05 / 11)


def alpha_t(y, Fx, cols):
    """NW t of the intercept of y on factor columns (weeks aligned); nan if too short."""
    d = pd.concat([y.rename("y"), Fx[cols]], axis=1, join="inner").dropna()
    if len(d) < len(cols) + 4:
        return np.nan
    X_ = np.column_stack([np.ones(len(d))] + [d[c] for c in cols])
    b_ = np.linalg.lstsq(X_, d["y"].to_numpy(), rcond=None)[0]
    return nw_t(d["y"].to_numpy() - X_[:, 1:] @ b_[1:])
EXEC = os.path.join(base, "execution")
books_ok = {os.path.basename(d): json.load(open(os.path.join(d, "book.json"))).get("status") in ("ok", "degraded_hold")
            for d in sorted(glob.glob(os.path.join(base, "20*"))) if os.path.exists(os.path.join(d, "book.json"))}
first = min([a for a, ok in books_ok.items() if ok], default=None)
# Protocol 7 restarts the clock: the gate reads the fund from the first week traded as the lifecycle book
P7_FIRST = min([a for a in books_ok if pd.Timestamp(a) + pd.Timedelta(days=1) >= P7_START], default=None)
P6_LAST = max([a for a in books_ok if not P7_FIRST or a < P7_FIRST], default=None)
if P7_FIRST and (R["asof"] >= P7_FIRST).any() if len(R) else False:
    first = P7_FIRST
# Protocol 7B restarts the clock again (PROTOCOL_fund.md: "the evaluation clock restarts on 2026-10-28"), as Protocol 7
# did: the gate reads the fund from the first week held entirely under 7B, the as-of whose execution day is on or after
# P7B. The Protocol 7 weeks stay in weekly_books.csv.
P7B_FIRST = min([a for a in books_ok if pd.Timestamp(a) + pd.Timedelta(days=1) >= P7B], default=None)
P7_LAST = max([a for a in books_ok if P7_FIRST and P7_FIRST <= a and (not P7B_FIRST or a < P7B_FIRST)], default=None)
if P7B_FIRST and (R["asof"] >= P7B_FIRST).any() if len(R) else False:
    first = P7B_FIRST
Pe = R[R.book == "fund"].set_index("asof")["excess"].sort_index() if len(R) else pd.Series(dtype=float, index=pd.Index([], dtype=str))
Pe = Pe[Pe.index >= first] if first else Pe.iloc[:0]
n = len(Pe)
Z = nw_t(Pe) if n >= 3 else np.nan
Pn = R.pivot_table(index="asof", columns="book", values="net") if len(R) else pd.DataFrame()
dq = nw_t((Pn["fund"] - Pn["quant"]).dropna()) if {"fund", "quant"} <= set(Pn) else np.nan
xs_t = nw_t(X.b_analyst) if len(X) else np.nan
weeks = [a for a in books_ok if first and a >= first and pd.Timestamp(a) + pd.Timedelta(days=8, hours=23) <= now]
on_time = np.mean([books_ok[a] for a in weeks]) if weeks else np.nan
if P7_FIRST and first and first >= P7_FIRST:        # Protocol 7 (and 7B) trade every session: read the lifecycle live records
    executed, not_executed = ops_stats.executed_share(weeks, os.path.join(base, "lifecycle", "live"),
                                                      LC.index if len(LC) else [])
else:
    exs = {a: json.load(open(os.path.join(base, a, "execution.json"))) for a in weeks if os.path.exists(os.path.join(base, a, "execution.json"))}
    executed = np.mean([exs.get(a, {}).get("status") == "submitted" and (exs[a].get("reconciled") or {}).get("n_not_filled", 1) == 0
                        for a in weeks]) if weeks else np.nan
fills = pd.read_csv(os.path.join(EXEC, "fills.csv")) if os.path.exists(os.path.join(EXEC, "fills.csv")) else pd.DataFrame()
slip = float(fills.loc[fills["leg"] != "flatten", "slip_bp"].abs().median()) if len(fills) else np.nan
cost = ops_stats.cost_stats(fills) if len(fills) else ops_stats.cost_stats(pd.DataFrame(columns=["source"]))
halted = os.path.exists(os.path.join(base, "HALT"))
ops_ok = bool(on_time >= 0.9 and executed >= 0.9 and slip <= 10)
look = max([L for L in LOOKS if n >= L], default=None)
Fx = F.set_index("asof") if len(F) else pd.DataFrame(columns=["spy", "rev1w"])
Px = R.pivot_table(index="asof", columns="book", values="excess") if len(R) else pd.DataFrame()
promote = []
if look:                                            # the verdict uses exactly the first `look` weeks
    cut = Pe.index[look - 1]
    Z_l = nw_t(Pe.iloc[:look])
    A_l = alpha_t(Pe.iloc[:look], Fx, ["spy", "rev1w"])          # Amendment 4: alpha net of SPY and reversal
    dq_l = alpha_t((Pn["fund"] - Pn["quant"]).dropna().loc[:cut], Fx, ["rev1w"]) if {"fund", "quant"} <= set(Pn) else np.nan
    xs_l = nw_t(X.set_index("asof").b_analyst_adj.loc[:cut]) if len(X) and "b_analyst_adj" in X else np.nan
    mean_l = Pe.iloc[:look].mean()
    for k in CHALLENGERS:                           # promotion: challenger - champion at the challenger boundary
        if k in Px:
            t_k = nw_t((Px[k] - Px["fund"]).dropna().loc[first:cut])
            if t_k >= CH_LOOKS[look]:
                promote.append(f"{k} (t {t_k:.2f})")
if halted:
    verdict = ("HALTED: a risk stop fired (see fund_state/live/HALT). It ends by the trend re-entry (Protocol 12: "
               "5 flat sessions and SPY above its 200-session mean) or a resume by hand.")
elif look and min(Z_l, dq_l, xs_l) <= -2:
    verdict = f"STOP (look at {look} weeks): the fund is significantly worse than cash, than the quant book after reversal, or its scores predict the wrong way."
elif look and Z_l >= LOOKS[look] and A_l >= LOOKS[look] and ops_ok:
    verdict = f"GO (look at {look} weeks): t {Z_l:.2f} and alpha t {A_l:.2f} both cross {LOOKS[look]:.2f}, and operations pass."
elif look == 52:
    verdict = ("NO-GO at 52 weeks: no boundary crossed, so no real money. The paper record continues to the "
               "104-week decision of Protocol 6.")
elif look and ops_ok and mean_l > 0:
    verdict = f"GO-SMALL allowed (look at {look} weeks): operations pass, no stop, positive mean. Tuition capital only."
else:
    verdict = f"CONTINUE ({n} weeks scored; next look at {min([L for L in LOOKS if L > n], default='-')} weeks)."
# pre-registered paired test (Amendment 7): the lifecycle fund against the weekly book it replaced
d0 = (Px["fund"] - Px["c0_weekly"]).dropna() if {"fund", "c0_weekly"} <= set(Px) else pd.Series(dtype=float)
d0 = d0[d0.index.astype(str) >= first] if P7_FIRST and first and first >= P7_FIRST and len(d0) else d0.iloc[:0]   # from the clock; empty until c0_weekly has a scored week
lag0 = max(int(4 * (max(len(d0), 1) / 100) ** (2 / 9)), 4)        # >= the longest horizon (20 trading days) in weeks
paired = (f"{'Protocol 7B' if first == P7B_FIRST else 'Protocol 7'} vs the weekly book (c0_weekly): {len(d0)} weeks, mean {d0.mean() * 100 if len(d0) else float('nan'):+.3f}%/wk, "
          f"NW t (lag {lag0}) {nw_t(d0, L=lag0) if len(d0) >= 3 else float('nan'):.2f}")
g = [f"# Go-live gate ({MODE})", "", f"**{verdict}**", "",
     (f"Protocol 7B (lifecycle book with the 7B rules) from {first}: the clock restarted; the Protocol 6 record (2026-09-30 "
      f"to {P6_LAST}) and the Protocol 7 record ({P7_FIRST} to {P7_LAST}) stay in weekly_books.csv. " + paired) if P7B_FIRST and first == P7B_FIRST else
     (f"Protocol 7 (lifecycle book) from {P7_FIRST}: the clock restarted; the Protocol 6 record ({first if first != P7_FIRST else '2026-09-30'} "
      f"to {P6_LAST}) stays in weekly_books.csv. " + paired) if P7_FIRST and first == P7_FIRST else
     "Protocol 6 (weekly book). Protocol 7 starts trading on " + str(P7_START.date()) + ".", "",
     (f"At the {look}-week look: excess t {Z_l:.2f}, alpha t (SPY, rev1w) {A_l:.2f}, fund − quant alpha t (rev1w) {dq_l:.2f}, "
      f"adjusted score slope t {xs_l:.2f}. Challengers promoted: {', '.join(promote) or 'none'}. "
      "The rows below are running values; only a look changes the verdict." if look else
      "No look yet. The rows below are running values and change no decision."), "",
     "| item | value | rule |", "|---|---:|---|",
     f"| weeks scored since first live book ({first}) | {n} | looks at 13 / 26 / 39 / 52 |",
     f"| fund excess return, mean %/wk | {Pe.mean() * 100 if n else float('nan'):.3f} | after 5 bp/side and cash |",
     f"| NW t (lags 2) | {Z:.2f} | GO if ≥ {LOOKS[look] if look else LOOKS[13]:.2f} at this look; STOP if ≤ −2 |",
     f"| fund − quant NW t | {dq:.2f} | STOP if ≤ −2 |",
     f"| analyst-score slope NW t | {xs_t:.2f} | adjusted version: STOP if ≤ −2 |",
     f"| decisions on time | {on_time:.0%} | ≥ 90% |",
     f"| weeks fully executed | {executed:.0%} | ≥ 90% |",
     f"| median abs slippage vs close | {slip:.1f} bp | ≤ 10 bp |",
     f"| signed cost vs close, value-weighted (lifecycle fills: {cost['n']}, {cost['days']} sessions) | "
     f"{cost['mean_bp']:+.2f} bp (95% upper {cost['upper95_bp']:+.2f}) | reported; the registered model cost is 5 bp/side |",
     f"| risk halt | {'yes' if halted else 'no'} | 10% drawdown or 5% weekly loss on broker NAV |"]
nav_p = os.path.join(EXEC, "nav.csv")
if os.path.exists(nav_p) and n:
    N_ = pd.read_csv(nav_p)
    g += ["", f"Broker (paper) NAV {N_['equity'].iloc[-1]:,.0f} vs {N_['equity'].iloc[0]:,.0f} at the start of its history; "
          f"model fund net cumulative {((1 + Pn['fund'].fillna(0)).prod() - 1) * 100:.2f}%."]
# Amendment 8: the horizon-end review against its shadow, exiting every reviewed lot at its horizon (a monitor with a
# pre-registered switch: after 50 reviews the review stops if the closed extensions earned nothing after costs)
_st = json.load(open(_lc)) if os.path.exists(_lc) else {}
_rv, _xd = _st.get("reviews", []), _st.get("ext_done", [])
if _rv:
    _ext = [x for x in _rv if x["decision"] == "extend"]
    _pnl = sum(x["ext_pnl"] for x in _xd)
    _open = {L["id"]: L.get("ext_pnl") for L in _st.get("lots", []) if L.get("ext_pnl") is not None}
    by_rule = pd.Series([str(x["rule"]) for x in _rv if x["decision"] == "exit"]).value_counts().to_dict()
    g += ["", f"Horizon-end review (Amendment 8): {len(_rv)} reviews, {len(_ext)} extended, {len(_rv) - len(_ext)} exited "
          f"(exit rules {by_rule}). Closed extensions {len(_xd)}: P&L after the horizon ${_pnl:,.0f} vs $0 for exiting at it, "
          f"after costs; open extensions marked ${sum(_open.values()):,.0f}. "
          + ("SWITCHED OFF: 50 reviews without a gain over exiting at the horizon." if len(_rv) >= 50 and _pnl <= 0 else
             f"Switch-off test at 50 reviews ({len(_rv)} so far).")]
    pd.DataFrame(_rv).to_csv(os.path.join(OUT, "horizon_reviews.csv"), index=False)
# Protocol 9: the account against SPY and the risk-matched SPY, implementation fidelity and margin (no alpha verdict)
try:
    import core as _core
    _cs = os.path.join(base, "lifecycle", "core", "state.json")
    _S = json.load(open(_cs)) if os.path.exists(_cs) else {}
    _s = pd.Series({pd.Timestamp(d_): v["sleeve"] for d_, v in _S.items() if pd.Timestamp(d_) >= _core.P9_START}).sort_index()
    if len(_s) and os.path.exists(nav_p):
        _N = pd.read_csv(nav_p, parse_dates=["date"]).set_index("date")["equity"].astype(float)
        _R = pd.read_csv(os.path.join(base, "lifecycle", "returns.csv"), parse_dates=["date"])
        _rs = _R[_R.ticker == "SPY"].set_index("date")["ret"].sort_index()
        _m = pd.DataFrame(_st.get("rows", []))
        _m = _m.assign(date=pd.to_datetime(_m["date"])).set_index("date") if len(_m) else _m
        _rm = _m["nav"].pct_change() if len(_m) else pd.Series(dtype=float)
        _net, _halt = {}, {}
        for f_ in glob.glob(os.path.join(base, "lifecycle", "live", "20*.json")):
            if not f_.endswith(".plan.json"):
                r_ = json.load(open(f_))
                _net[pd.Timestamp(r_["day"])] = sum(L["w"] for L in r_.get("lots_after", [])) + (r_.get("hedge_w") or 0)
                _halt[pd.Timestamp(r_["day"])] = bool((r_.get("p9") or {}).get("halted"))
        # weights decided on trade day D earn the next session's return; after a halted decision the account is flat
        _h = pd.Series(_halt, dtype=bool).reindex(_s.index).fillna(False)
        _sh = _core.in_force(_s, _h)
        _lam = _core.in_force(pd.Series(_core.LAMBDA, index=_s.index), _h)
        _nh = _core.in_force(pd.Series(_net, dtype=float).reindex(_s.index).ffill().fillna(0), _h)
        _idx = _sh.dropna().index.intersection(_rs.index).intersection(_rm.dropna().index)
        _comp = _core.composite(_sh.reindex(_idx), _rs.reindex(_idx), _rm.reindex(_idx), _nh.reindex(_idx),
                                lam=_lam.reindex(_idx))
        _fid = _core.fidelity(_N.pct_change().dropna(), _comp)
        _y = _core.yardsticks(_N, _rs, _sh.dropna(), _sh.dropna().index[0] if _sh.notna().any() else _core.P9_START)
        _ok = all(abs(v) <= _core.FIDELITY_BP for v in _fid.values())
        _pp = lambda x: "—" if x is None or x.get("per_year") is None else f"{x['per_year'] * 100:+.1f}%/yr ({x['total'] * 100:+.2f}%)"
        g += ["", f"**Protocol 9 (from {_core.P9_START.date()}), {_y['sessions']} sessions.** Fidelity {'OK' if _ok else 'BREACH'} "
              f"(|account − model composite| ≤ {_core.FIDELITY_BP} bp a month). No alpha verdict on the core (PROTOCOL_fund.md).",
              "", "| line | return |", "|---|---:|", f"| account | {_pp(_y['account'])} |", f"| SPY buy-and-hold | {_pp(_y['spy'])} |",
              f"| risk-matched SPY ({_y['risk_matched']['weight']}×) | {_pp(_y['risk_matched'])} |",
              f"| fidelity by month, bp | {', '.join(f'{k} {v:+.0f}' for k, v in _fid.items()) or '—'} |"]
except Exception as exc:                              # reporting only: never fails the gate
    g += ["", f"Protocol 9 block unavailable: {exc!r}"]
open(os.path.join(OUT, "gate.md"), "w").write("\n".join(g) + "\n")
if len(Px):
    g += ["", "Challengers (shadow, never traded): excess return minus the fund's, %/wk, running",
          "| book | weeks | mean diff | NW t | promotion boundary at next look |", "|---|---:|---:|---:|---:|"]
    nxt = min([L for L in LOOKS if L > n], default=52)
    for k in CHALLENGERS:
        if k in Px:
            d_ = (Px[k] - Px["fund"]).dropna()
            d_ = d_[d_.index >= first] if first else d_
            g.append(f"| {k} | {len(d_)} | {d_.mean() * 100 if len(d_) else float('nan'):.3f} | {nw_t(d_):.2f} | {CH_LOOKS[nxt]:.2f} |")
json.dump({"verdict": verdict.split(" ")[0].rstrip(":"), "n": n, "t": Z, "look": look, "ops_ok": ops_ok, "promote": promote},
          open(os.path.join(OUT, "gate.json"), "w"), default=float)
print("\n".join(g))
