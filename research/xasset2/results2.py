"""xa-2 results: writes reports/research/xasset2/RESULTS_xa2.md and the results page's data files (page/*.json).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/results2.py
    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/results2.py --selftest

Every number is formatted from a named field of READ2_test.json (development values from DEV2.json, power from
LOCK.json, news coverage from the test news run's covered.parquet, members from universe_2026-11.json). The prose
states outcomes that are first asserted against those fields (`facts`), so the note cannot disagree with the record
silently: it stops instead, and writes nothing. --selftest plants faults in copies of the records and checks that each
one stops the note.

Data-disk inputs are checked before use (CLAUDE.md rule 2): covered.parquet against its run's manifest, the universe
file against the sha256 that TEST_UNIVERSE.md recorded.

The arithmetic labelled "power for a new read" uses DESIGN_RULES §3 (δ = ½ × the estimate; P = 0.5 at the bar) on
this read's own estimates and standard errors. It is arithmetic on the record, not a test.
"""
import copy
import hashlib
import json
import os
import sys
from statistics import NormalDist

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
PAGE = os.path.join(REP, "page")
ROOT = os.environ.get("CRYPTO_DATA", "/home/user/crypto_data")
XDIR = os.path.join(ROOT, "xasset2")
NEWS_UNION = os.path.join(XDIR, "news", "20241231_20261130")
NEWS_NOCC = os.path.join(XDIR, "news", "20241231_20261130_nocc")
UNIVERSE = os.path.join(XDIR, "universe_2026-11.json")
UNIVERSE_SHA = "e81dd906b8d124fa68089aea5613a530a762525e412754c4a199f2397fbb1f83"  # TEST_UNIVERSE.md
READ_COMMIT = "7a919078"  # the read's own commit of READ2_test.json / .md
N_BEFORE = 97  # DATA_USE.md: N after xa-1, unchanged by xa-2 (no confirmatory cell)
WINDOW_DAYS = 699  # 2025-01-01 – 2026-11-30 (DEV2.json covered_share.days)
N1_TOKENS = ("PAXG", "XAUT", "SNDKB", "SPCXB", "CRCLB", "SOXLB", "币安人生")  # PREREG note N1
VOL = [f"{q}-vol-{h}" for q in "PBN" for h in (1, 4, 24)]
RET = ["P-ret-4", "P-ret-24", "B-ret-4", "B-ret-24", "N-ret-4", "N-ret-24"]
CELLS = VOL[:6] + RET[:4] + VOL[6:] + RET[4:]
MODELS = ["D-P", "D-PN", "ridge", "gbm", "D-PnoX", "D-PN-pca", "D-PN-noCC", "D-P-2020"]
COMPARISON = {
    "P-vol": "D-P against V0 (QLIKE)", "B-vol": "B-vol against V0 (QLIKE)",
    "N-vol": "D-PN against D-P at covered hours (QLIKE)", "P-ret": "E1 book on D-P, net at 7 bp per side",
    "B-ret": "B-ret against the training mean (Clark–West)",
    "N-ret": "E1 on D-PN minus E1 on D-P, per covered period, net at 7 bp per side",
}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def bp(x, d=2):
    return f"{x * 1e4:+.{d}f} bp"


def load():
    r = json.load(open(os.path.join(REP, "READ2_test.json")))
    L = json.load(open(os.path.join(REP, "LOCK.json")))
    dv = json.load(open(os.path.join(REP, "DEV2.json")))
    cov = {}
    for tag, folder in (("union", NEWS_UNION), ("nocc", NEWS_NOCC)):
        man = json.load(open(os.path.join(folder, "manifest.json")))
        p = os.path.join(folder, "covered.parquet")
        if sha(p) != man["files"]["covered.parquet"]:
            raise SystemExit(f"input_defect: {p} differs from its run's manifest")
        cov[tag] = pd.read_parquet(p)["covered"].astype(bool)
    if sha(UNIVERSE) != UNIVERSE_SHA:
        raise SystemExit(f"input_defect: {UNIVERSE} is not the file TEST_UNIVERSE.md recorded")
    uni = json.load(open(UNIVERSE))["universe"]
    return r, L, dv, cov, uni


# ---------------------------------------------------------------- derived quantities (all from named fields)

def rule_of(c, d, pr):
    """xa-1 §7.3, A2 item 11 and A7 item 4, recomputed from the record's fields (independently of read2.decide)."""
    lo, hi = d[c]["ci95"]
    if c.startswith("P-ret"):
        h = pr[c]["book"]["hR"]
        lo_r = h["mean_net"] - 1.96 * h["se"]
    elif c.startswith("N-ret"):
        h = pr[c]["hR"]
        lo_r = h["mean"] - 1.96 * h["se"]
    if c.startswith(("P-ret", "N-ret")):
        return "stop" if hi < 0 else ("propose a powered read on new data" if lo_r > 0 else "measurement only")
    if c.startswith("B-ret"):
        hb = pr[c]["books"]["hR"]
        ok = lo > 0 and hb["timing_net"] > hb["long_net"]
        return "stop" if hi < 0 else ("propose a powered read on new data" if ok else "measurement only")
    return "stop" if hi < 0 else ("propose a powered read on new data" if lo > 0 else "measurement only")


def bucket_split(sec, H=1):
    """The S6 bucket cells partition the decision hours, and the statistic is a mean over hours of the coins' mean
    loss difference (evalx.vol_stat), so the hour-weighted bucket means reproduce the full statistic."""
    rows = []
    for b in range(6):
        x = sec[f"S6 vol-{H} D-P vs V0 bucket {b}"]
        rows.append({"bucket": b, "hours": x["n"], "mean": x["mean"]})
    tot = sum(x["hours"] for x in rows)
    for x in rows:
        x["contribution"] = x["hours"] * x["mean"] / tot
    return rows, tot


def z_bar(n_star):
    return NormalDist().inv_cdf(1 - 0.10 / n_star)


def years_needed(stat, se, n, per_year, z):
    """DESIGN_RULES §3 on this read's estimate: δ = stat/2; P = 0.5 needs SE = δ/z; SE falls as 1/√n."""
    n_need = n * (se * z / (stat / 2.0)) ** 2
    return n_need, n_need / per_year


# ---------------------------------------------------------------- facts: the prose's claims, checked first

def facts_of(r, L, dv, cov, uni):
    d, pr, sec = r["decisions"], r["primary"], r["secondary"]
    split, tot = bucket_split(sec)
    p1 = pr["P-vol-1"]["mean"]
    books24 = [pr["P-ret-24"]["book"]["hL"]] + [sec[f"S1/S7 {m}-ret-24"]["book"]["hL"] for m in MODELS[1:]]
    books1 = [sec[f"S1/S7 {m}-ret-1"]["book"]["hL"] for m in MODELS]
    s5 = sec["S5 vol-target D-P"], sec["S5 vol-target V0"]
    return {
        "gate passed": r["gate"]["passed"] is True and r["gate"]["failures"] == [],
        "code is the lock's": r["code_sha256"] == L["code_sha256"],
        "window is the lock's": r["window"] == L["window"],
        "fifteen cells": sorted(d) == sorted(CELLS),
        "no cell passes": not any(v["pass"] for v in d.values()),
        "no confirmatory cell": L["confirmatory"] == [] and not any(v["confirmatory"] for v in d.values()),
        "largest power is P-vol-24": max(L["power"], key=lambda c: L["power"][c]["power"]) == "P-vol-24",
        "smallest Holm p is P-vol-4": min(d, key=lambda c: d[c]["holm"]) == "P-vol-4",
        "recorded rules equal a recomputation": all(rule_of(c, d, pr) == d[c]["precision_rule"] for c in d),
        "stop: P-ret-4 and N-vol-4": sorted(c for c in d if d[c]["precision_rule"] == "stop") == ["N-vol-4",
                                                                                                  "P-ret-4"],
        "propose: N-ret-4 and P-vol-4": sorted(c for c in d if d[c]["precision_rule"].startswith("propose"))
        == ["N-ret-4", "P-vol-4"],
        "N-ret-4: table interval crosses 0, h_R bound above 0": d["N-ret-4"]["ci95"][0] < 0
        and pr["N-ret-4"]["hR"]["mean"] - 1.96 * pr["N-ret-4"]["hR"]["se"] > 0,
        "N-ret-4: D-PN's own book loses at h_R": pr["N-ret-4"]["pn_net_hR"] < 0,
        "P-vol-4 positive in both years, smaller in 2026": all(v > 0 for v in pr["P-vol-4"]["years"].values())
        and pr["P-vol-4"]["years"]["2026"] < pr["P-vol-4"]["years"]["2025"],
        "P-vol-24 worse than V0 in the test, better in development": pr["P-vol-24"]["ratio"] > 1
        and dv["primary"]["P-vol-24"]["ratio"] < 1,
        "P-vol-1's SE is over 10x the lock's projection": d["P-vol-1"]["se"] > 10 * L["power"]["P-vol-1"]["se_test"],
        "P-vol-1's interval includes 0": d["P-vol-1"]["ci95"][0] < 0 < d["P-vol-1"]["ci95"][1],
        "buckets reproduce P-vol-1": tot == pr["P-vol-1"]["n"] and abs(sum(x["contribution"] for x in split) - p1)
        < 1e-9,
        "bucket 5 carries most of P-vol-1": split[5]["contribution"] / p1 > 0.5 and split[5]["hours"] / tot < 0.05,
        "P-ret-4's interval is below 0": d["P-ret-4"]["ci95"][1] < 0,
        "P-ret-24: interval includes 0, smaller than development": d["P-ret-24"]["ci95"][0] < 0
        < d["P-ret-24"]["ci95"][1] and pr["P-ret-24"]["book"]["hL"]["mean_net"]
        < dv["primary"]["P-ret-24"]["book"]["hL"]["mean_net"],
        "every 24 h book positive at h_L, none with t >= 2": all(b["mean_net"] > 0 and b["t"] < 2 for b in books24),
        "every 1 h book loses at h_L": all(b["mean_net"] < 0 for b in books1),
        "every rank IC positive with t > 5": all(sec[f"S1/S7 {m}-ret-{h}"]["ic"]["t"] > 5 for m in MODELS[1:]
                                                 for h in (1, 4, 24)) and all(pr[c]["ic"]["t"] > 5 for c in
                                                                              ("P-ret-4", "P-ret-24")),
        "news worsens volatility at every horizon": all(pr[f"N-vol-{h}"]["ratio"] > 1 for h in (1, 4, 24)),
        "noCC news worse than D-P at every horizon": all(sec[f"S4 vol-{h} D-PN-noCC vs D-P"]["mean"] < 0
                                                         for h in (1, 4, 24)),
        "S4 span is 2025-01-01 – 2025-08-27": all(sec[f"S4 vol-{h} D-PN-noCC vs D-P"]["n"] == 239 * 24
                                                  for h in (1, 4, 24)),
        "cross-coin attention: no |t| >= 2": all(abs(sec[k]["t"]) < 2 for k in sec if k.startswith("S2 ")),
        "long history: no |t| >= 2": all(abs(sec[k]["t"]) < 2 for k in sec if k.startswith("S8 ")),
        "D-P matches R-gbm at 1 h (|t| < 1)": abs(sec["S1 vol-1 D-P vs gbm"]["t"]) < 1,
        "sizing lost, scaled and unscaled": all(x[s]["sharpe"] < 0 for x in s5 for s in ("scaled", "unscaled")),
        "30 symbols in each of 23 months": len(r["universe_sizes"]) == 23 and set(r["universe_sizes"].values())
        == {30},
        "coverage share >= 0.995": all(v["share"] >= 0.995 and v["unexplained"] == 0 for v in r["coverage"].values()),
        "covered hours equal the news run's flags": pr["N-vol-1"]["n"] == int(cov["union"].loc["2025-01-01":
                                                                                             "2026-11-30"].sum()),
        "no news coverage after 2026-05": not cov["union"].loc["2026-06-01":].any(),
        "S6 archive-period breakdown is absent from the record": not any(
            ("period" in k or "archive" in k or "katelabs" in k) for k in sec),
        "universe file has the record's months": sorted(m for m in uni if m >= "2025-01") == sorted(
            r["universe_sizes"]),
    }


# ---------------------------------------------------------------- page data (rows in the units the page prints)

def page_rows(r, L, dv, cov, uni):
    d, pr, sec = r["decisions"], r["primary"], r["secondary"]
    z_next = z_bar(N_BEFORE + 1)
    cells = []
    for c in CELLS:
        q, kind, h = c.split("-")
        x, p, dvp = d[c], pr[c], dv["primary"][c]
        row = {"cell": c, "question": q, "target": "volatility" if kind == "vol" else "return", "horizon_h": int(h),
               "comparison": COMPARISON[f"{q}-{kind}"], "t": round(x["stat"] / x["se"], 3),
               "t_lo": round(x["stat"] / x["se"] - 1.96, 3), "t_hi": round(x["stat"] / x["se"] + 1.96, 3),
               "p_one_sided": x["p"], "holm_p": x["holm"], "statistic": x["stat"], "ci95_lo": x["ci95"][0],
               "ci95_hi": x["ci95"][1], "rule": x["precision_rule"],
               "conditions": "; ".join(f"{k} {'yes' if v else 'no'}" for k, v in x["conditions"].items()),
               "power_in_lock": round(L["power"][c]["power"], 3), "confirmatory": x["confirmatory"],
               "passes": x["pass"],
               # details of the return cells, for the page; null where a field does not apply
               "periods": None, "diff_hR_bp": None, "diff_hR_t": None, "pn_net_hR_bp": None,
               "timing_net_hR_bp": None, "long_net_hR_bp": None, "r2_gain": None}
        if kind == "ret" and q == "P":
            row["periods"] = p["book"]["hL"]["n"]
        elif kind == "ret" and q == "B":
            row.update({"timing_net_hR_bp": round(p["books"]["hR"]["timing_net"] * 1e4, 2),
                        "long_net_hR_bp": round(p["books"]["hR"]["long_net"] * 1e4, 2),
                        "r2_gain": round(p["cw"]["r2_gain"], 5)})
        elif kind == "ret" and q == "N":
            row.update({"periods": p["n"], "diff_hR_bp": round(p["hR"]["mean"] * 1e4, 2),
                        "diff_hR_t": round(p["hR"]["t"], 2), "pn_net_hR_bp": round(p["pn_net_hR"] * 1e4, 2)})
        if kind == "vol":
            row.update({"value": round(p["ratio"], 4), "value_dev": round(dvp["ratio"], 4),
                        "unit": "QLIKE ratio (below 1: better)", "y2025": round(p["years"]["2025"], 5),
                        "y2026": round(p["years"]["2026"], 5),
                        "se_vs_projection": round(x["se"] / L["power"][c]["se_test"], 2)})
        elif q == "P":
            row.update({"value": round(p["book"]["hL"]["mean_net"] * 1e4, 2),
                        "value_dev": round(dvp["book"]["hL"]["mean_net"] * 1e4, 2),
                        "unit": "bp per period, net at 7 bp per side",
                        "y2025": round(p["years_hL"]["2025"] * 1e4, 2), "y2026": round(p["years_hL"]["2026"] * 1e4, 2),
                        "se_vs_projection": round(x["se"] / L["power"][c]["se_test"], 2)})
        elif q == "B":
            row.update({"value": round(p["cw"]["t"], 2), "value_dev": round(dvp["cw"]["t"], 2),
                        "unit": "Clark–West t", "y2025": round(p["cw"]["years_r2"]["2025"], 5),
                        "y2026": round(p["cw"]["years_r2"]["2026"], 5),
                        "se_vs_projection": round(x["se"] / L["power"][c]["se_test"], 2)})
        else:
            row.update({"value": round(p["mean"] * 1e4, 2), "value_dev": round(dvp["mean"] * 1e4, 2),
                        "unit": "bp per covered period, difference at 7 bp per side",
                        "y2025": round(p["years"]["2025"] * 1e4, 2), "y2026": round(p["years"]["2026"] * 1e4, 2),
                        "se_vs_projection": round(x["se"] / L["power"][c]["se_test"], 2)})
        cells.append(row)

    books = []
    for m in MODELS:
        for h in (1, 4, 24):
            if m == "D-P" and h in (4, 24):
                b, role = pr[f"P-ret-{h}"], "primary (P-ret)"
            else:
                b, role = sec[f"S1/S7 {m}-ret-{h}"], "secondary (S1/S7)"
            hl, hr = b["book"]["hL"], b["book"]["hR"]
            books.append({"model": m, "horizon_h": h, "role": role, "rank_ic": round(b["ic"]["mean"], 4),
                          "rank_ic_t": round(b["ic"]["t"], 2), "net7_bp": round(hl["mean_net"] * 1e4, 2),
                          "net7_se_bp": round(hl["se"] * 1e4, 2), "net7_t": round(hl["t"], 2),
                          "net10_bp": round(hr["mean_net"] * 1e4, 2), "gross_bp": round(hl["mean_gross"] * 1e4, 2),
                          "turnover": round(hl["turnover"], 2), "periods": hl["n"],
                          "net7_2025_bp": round(b["years_hL"]["2025"] * 1e4, 2),
                          "net7_2026_bp": round(b["years_hL"]["2026"] * 1e4, 2)})

    groups = []
    for h in (1, 4, 24):
        for g in ["BTC/ETH", "alts"] + [f"bucket {b}" for b in range(6)]:
            x = sec[f"S6 vol-{h} D-P vs V0 {g}"]
            groups.append({"horizon_h": h, "group": g, "statistic": round(x["mean"], 5), "t": round(x["t"], 2),
                           "ratio": round(x["ratio"], 4), "hours": x["n"], "y2025": round(x["years"]["2025"], 5),
                           "y2026": round(x["years"]["2026"], 5)})
    split, tot = bucket_split(sec)
    p1 = pr["P-vol-1"]["mean"]
    decomp = [{"bucket": f"bucket {x['bucket']}", "hours": x["hours"], "share_of_hours": round(x["hours"] / tot, 4),
               "bucket_mean": round(x["mean"], 5), "contribution": round(x["contribution"], 5),
               "share_of_statistic": round(x["contribution"] / p1, 3)} for x in split]

    contrasts = []
    names = {"S1": "depth", "S2": "cross-coin attention", "S3": "non-linear news map", "S4": "archive mix",
             "S8": "long history"}
    for k, x in sec.items():
        fam = k.split()[0]
        if fam in names and " vol-" in k:
            h = int(k.split()[1].split("-")[1])
            contrasts.append({"family": fam, "question": names[fam], "comparison": " ".join(k.split()[2:]),
                              "kind": "volatility", "horizon_h": h, "statistic": round(x["mean"], 5),
                              "t": round(x["t"], 2), "ratio": round(x["ratio"], 4), "diff_bp": None, "n": x["n"]})
        elif fam in names and " book-" in k:
            h = int(k.split()[1].split("-")[1])
            contrasts.append({"family": fam, "question": names[fam], "comparison": " ".join(k.split()[2:-1]),
                              "kind": "book at 7 bp", "horizon_h": h, "statistic": None, "t": round(x["t"], 2),
                              "ratio": None, "diff_bp": round(x["mean"] * 1e4, 2), "n": x["n"]})

    sizing = []
    for m in ("D-P", "V0"):
        x = sec[f"S5 vol-target {m}"]
        for s in ("scaled", "unscaled"):
            if m == "V0" and s == "unscaled":
                continue  # the unscaled basket is the same for both models
            lab = f"EW basket sized by {m} to the target" if s == "scaled" else "EW basket held long, unscaled"
            sizing.append({"basket": lab, "ann_return_pct": round(x[s]["ann_return"] * 100, 1),
                           "ann_vol_pct": round(x[s]["ann_vol"] * 100, 1), "sharpe": round(x[s]["sharpe"], 2),
                           "mean_leverage": round(x[s]["mean_leverage"], 2), "days": x[s]["days"]})

    coverage = [{"year": k.split()[0], "horizon": k.split()[1], "eligible": v["eligible"], "expected": v["expected"],
                 "scored": v["scored"], "share": v["share"]} for k, v in r["coverage"].items()]

    newscov = []
    u = cov["union"].loc["2025-01-01":"2026-11-30"]
    n_ = cov["nocc"].reindex(u.index).fillna(False).astype(bool)
    for mo, g in u.groupby(u.index.strftime("%Y-%m")):
        nn = n_.loc[g.index]
        newscov.append({"month": mo, "hours": int(len(g)), "covered_union": int(g.sum()),
                        "covered_nocc": int(nn.sum()), "share_union": round(g.mean(), 3),
                        "share_nocc": round(nn.mean(), 3)})

    universe = []
    for mo in sorted(m for m in uni if m >= "2025-01"):
        syms = [s[:-4] if s.endswith("USDT") else s for s in uni[mo]]
        universe.append({"month": mo, "symbols": len(syms), "members": ", ".join(syms),
                         "n1_tokens": ", ".join(s for s in syms if s in N1_TOKENS) or "none"})

    refits = []
    for mt in r["meta"]:
        dm = mt["d"]
        refits.append({"refit": mt["tau"][:10], "train_rows": mt["train_rows"], "fit_rows": mt["fit_rows"],
                       "stop_rows": mt["stop_rows"], "seconds": mt["seconds"],
                       "dp_epochs": " ".join(str(e) for e in dm["D-P"]["epochs"]),
                       "dpn_epochs": " ".join(str(e) for e in dm["D-PN"]["epochs"])})

    power_new = []
    for c, stat, se, n, per_year, unit in (
            ("P-vol-4", d["P-vol-4"]["stat"], d["P-vol-4"]["se"], d["P-vol-4"]["n"],
             d["P-vol-4"]["n"] / WINDOW_DAYS * 365.25, "decision hours"),
            ("N-ret-4", pr["N-ret-4"]["mean"], pr["N-ret-4"]["se"], pr["N-ret-4"]["n"], 6 * 365.25,
             "covered 4 h periods (6 a day at full coverage)")):
        n_need, yrs = years_needed(stat, se, n, per_year, z_next)
        power_new.append({"cell": c, "estimate": stat, "se": se, "n_read": n, "unit": unit,
                          "z_next": round(z_next, 3), "n_needed": int(round(n_need)), "years_needed": round(yrs, 1)})

    holm_min = min(d, key=lambda c: d[c]["holm"])
    summary = [{"window": f"{r['window'][0]} – {r['window'][1]}", "code": r["code_sha256"][:12],
                "read_commit": READ_COMMIT, "gate": "passed" if r["gate"]["passed"] else "FAILED",
                "forecast_rows": r["forecast_rows"], "run_hours": round(r["seconds"] / 3600, 1),
                "refits": len(r["refits"]), "cells": len(d), "cells_passing": sum(v["pass"] for v in d.values()),
                "cells_confirmatory": sum(v["confirmatory"] for v in d.values()),
                "largest_power": round(max(v["power"] for v in L["power"].values()), 3),
                "bar_p": d["P-vol-1"]["bar"], "bar_z": L["z"], "n_star": N_BEFORE + len(d), "n_after": N_BEFORE,
                "min_holm": round(d[holm_min]["holm"], 4), "min_holm_cell": holm_min,
                "n_stop": sum(v["precision_rule"] == "stop" for v in d.values()),
                "n_propose": sum(v["precision_rule"].startswith("propose") for v in d.values()),
                "n_measure": sum(v["precision_rule"] == "measurement only" for v in d.values()),
                "news_rows_umap10": r["news_on_rows"]["umap10"],
                "covered_hours": pr["N-vol-1"]["n"], "hours": pr["P-vol-1"]["n"],
                "symbols_test_window": len({s for mo in uni if mo >= "2025-01" for s in uni[mo]})}]
    return {"summary": summary, "cells": cells, "books": books, "groups": groups, "decomp": decomp,
            "contrasts": contrasts, "sizing": sizing, "coverage": coverage, "newscov": newscov,
            "universe": universe, "refits": refits, "power_new": power_new}


# ---------------------------------------------------------------- the note

def note(r, L, dv, P):
    d, pr, sec = r["decisions"], r["primary"], r["secondary"]
    S = P["summary"][0]
    split = {x["bucket"]: x for x in P["decomp"]}
    pw = {x["cell"]: x for x in P["power_new"]}

    def cell(c):
        x = d[c]
        return (f"statistic {x['stat']:.4g} (t {x['stat'] / x['se']:.2f}, one-sided p {x['p']:.3g}, Holm p "
                f"{x['holm']:.3g}); 95% interval [{x['ci95'][0]:.4g}, {x['ci95'][1]:.4g}]")

    def vs(k):
        x = sec[k]
        return f"{x['mean']:+.5f} (t {x['t']:.2f}; ratio {x['ratio']:.4f})"

    def book(k):
        b = sec[k]["book"]
        return f"{bp(b['hL']['mean_net'])} (t {b['hL']['t']:.2f}; IC {sec[k]['ic']['mean']:.4f})"

    r4, r24 = pr["P-ret-4"], pr["P-ret-24"]
    n4 = pr["N-ret-4"]
    out = [
        "# xa-2 results: the locked 2025–26 read",
        "",
        f"Read by `research/xasset2/read2.py test` under `LOCK.json` (code {r['code_sha256'][:12]}); the read "
        f"committed its own records (`READ2_test.json`, `READ2_test.md`, commit {READ_COMMIT}). This note and the "
        "results page's data files (`page/*.json`) are written by `results2.py`: every number is formatted from a "
        "named field of the read record (development values from `DEV2.json`, power from `LOCK.json`), and the prose "
        f"is checked against those fields before anything is written. Quality gate: **{S['gate']}**.",
        "",
        "## Run history",
        "",
        "* The first attempt was killed (exit 137, SIGKILL; most likely out of memory: the container has about 16 GB "
        "and had no swap) before it logged its first refit. A 12 GB swap file was added (machine setup, not study "
        "code; removed after the read). The read was started again with the same locked code and fitted all 8 "
        "refits: the refit cache folder was created by the second attempt, so no refit came from the first, and "
        "nothing was chosen between the attempts.",
        f"* The record's run time, {r['seconds']:,} s, is the second attempt's.",
        "",
        f"## Decisions (PREREG §7.2–7.3; Holm over the fifteen; bar p ≤ {S['bar_p']:.6f}, z {S['bar_z']:.3f})",
        "",
        f"**No cell passes, and none could:** no cell reached the power gate's P ≥ 0.5 (largest "
        f"{S['largest_power']:.3f}, P-vol-24), so all fifteen are precision estimates under xa-1's rules (its §7.3, "
        f"A2 item 11 for B-ret, A7 item 4 for the N cells). N stays {N_BEFORE}. The smallest Holm p is "
        f"{d['P-vol-4']['holm']:.4f} (P-vol-4).",
        "",
        "| cell | statistic [95% interval] | t | Holm p | rule |",
        "|---|---|---:|---:|---|",
    ]
    for c in CELLS:
        x = d[c]
        out.append(f"| {c} | {x['stat']:.3g} [{x['ci95'][0]:.3g}, {x['ci95'][1]:.3g}] | {x['stat'] / x['se']:.2f} | "
                   f"{x['holm']:.3g} | {x['precision_rule']} |")
    out += [
        "",
        "Each rule was recomputed from the record's fields by this script, independently of `read2.decide`, and "
        "agrees.",
        "",
        "### Volatility (QLIKE against V0, the pooled HAR-X; positive statistic: better than V0)",
        "",
        f"* **P-vol-4: propose a powered read.** {cell('P-vol-4')}; ratio {pr['P-vol-4']['ratio']:.4f}. By year "
        f"2025 {pr['P-vol-4']['years']['2025']:+.5f}, 2026 {pr['P-vol-4']['years']['2026']:+.5f}: most of the gain "
        "is in 2025.",
        f"* **P-vol-1: measurement only.** {cell('P-vol-1')}; ratio {pr['P-vol-1']['ratio']:.4f}. Its standard "
        f"error is {d['P-vol-1']['se'] / L['power']['P-vol-1']['se_test']:.1f}× the lock's projection "
        f"({L['power']['P-vol-1']['se_test']:.5f}). The S6 bucket cells partition the hours, and bucket 5, "
        f"{split['bucket 5']['hours']:,} of {S['hours']:,} hours ({split['bucket 5']['share_of_hours']:.1%}), "
        f"carries {split['bucket 5']['share_of_statistic']:.0%} of the statistic (bucket mean "
        f"{split['bucket 5']['bucket_mean']:+.4f}). A few extreme hours decide this cell.",
        f"* **P-vol-24: measurement only, and reversed.** {cell('P-vol-24')}; ratio {pr['P-vol-24']['ratio']:.4f} "
        f"(development {dv['primary']['P-vol-24']['ratio']:.4f}).",
        f"* B-vol: ratios {pr['B-vol-1']['ratio']:.4f}, {pr['B-vol-4']['ratio']:.4f}, "
        f"{pr['B-vol-24']['ratio']:.4f} at 1, 4 and 24 h; all measurement only.",
        "",
        "### Returns (costs 7 bp per side at h_L, 10 bp at h_R; funding not modelled)",
        "",
        f"* **P-ret-4: stop.** Net {bp(r4['book']['hL']['mean_net'])} per 4 h period at 7 bp (gross "
        f"{bp(r4['book']['hL']['mean_gross'])}, turnover {r4['book']['hL']['turnover']:.2f}); 95% interval "
        f"[{d['P-ret-4']['ci95'][0] * 1e4:+.2f}, {d['P-ret-4']['ci95'][1] * 1e4:+.2f}] bp, wholly below 0. Rank IC "
        f"{r4['ic']['mean']:.4f} (t {r4['ic']['t']:.2f}).",
        f"* **P-ret-24: measurement only.** Net {bp(r24['book']['hL']['mean_net'])} per day at 7 bp (t "
        f"{r24['book']['hL']['t']:.2f}; gross {bp(r24['book']['hL']['mean_gross'])}, turnover "
        f"{r24['book']['hL']['turnover']:.2f}), {bp(r24['book']['hR']['mean_net'])} at 10 bp. By year at 7 bp: 2025 "
        f"{bp(r24['years_hL']['2025'])}, 2026 {bp(r24['years_hL']['2026'])}. Development (inner 2022–24): "
        f"{bp(dv['primary']['P-ret-24']['book']['hL']['mean_net'])}. Rank IC {r24['ic']['mean']:.4f} (t "
        f"{r24['ic']['t']:.2f}).",
        f"* B-ret-4 and B-ret-24: Clark–West t {pr['B-ret-4']['cw']['t']:.2f} and {pr['B-ret-24']['cw']['t']:.2f}; "
        f"R² gain {pr['B-ret-4']['cw']['r2_gain']:+.5f} and {pr['B-ret-24']['cw']['r2_gain']:+.5f}. The timing "
        f"book at 10 bp beat the EW basket held long (4 h {bp(pr['B-ret-4']['books']['hR']['timing_net'])} against "
        f"{bp(pr['B-ret-4']['books']['hR']['long_net'])}; 24 h {bp(pr['B-ret-24']['books']['hR']['timing_net'])} "
        f"against {bp(pr['B-ret-24']['books']['hR']['long_net'])}), in a window when the basket fell.",
        "",
        "### News (D-PN against D-P at covered times)",
        "",
        f"* **N-vol: news made the volatility forecast worse at every horizon** (ratios "
        f"{pr['N-vol-1']['ratio']:.4f}, {pr['N-vol-4']['ratio']:.4f}, {pr['N-vol-24']['ratio']:.4f}). N-vol-4: "
        f"**stop** ({cell('N-vol-4')}).",
        f"* **N-ret-4: propose a powered read, but the news book loses money.** The difference of nets is "
        f"{bp(n4['mean'])} per covered 4 h period at 7 bp (t {n4['t']:.2f}; {n4['n']:,} periods) and "
        f"{bp(n4['hR']['mean'])} at 10 bp (t {n4['hR']['t']:.2f}). The rule reads the 10 bp bound, which is above 0; "
        "the table's interval is at 7 bp and includes 0. D-PN's own net at 10 bp is "
        f"{bp(n4['pn_net_hR'])}: news made a losing book lose less.",
        f"* N-ret-24: {bp(pr['N-ret-24']['mean'])} per covered day (t {pr['N-ret-24']['t']:.2f}; "
        f"{pr['N-ret-24']['n']} periods).",
        f"* Coverage: {S['covered_hours']:,} of {S['hours']:,} hours were covered by the news run; none after "
        "2026-05 (the archives' coverage ends; `page/newscov.json` has the months).",
        "",
        "### Power for a new read (arithmetic on this record, DESIGN_RULES §3)",
        "",
        "A proposal is a read on data after 2026-11. With δ = ½ × this read's estimate and P = 0.5 at the next bar "
        f"(N* = {N_BEFORE + 1}, z {pw['P-vol-4']['z_next']:.3f}):",
        f"* P-vol-4 needs about {pw['P-vol-4']['n_needed']:,} {pw['P-vol-4']['unit']}, "
        f"**{pw['P-vol-4']['years_needed']:.1f} years**;",
        f"* N-ret-4 needs about {pw['N-ret-4']['n_needed']:,} {pw['N-ret-4']['unit']}, "
        f"**{pw['N-ret-4']['years_needed']:.1f} years**, and its news book would still lose money.",
        "Neither proposal can be powered in a useful time.",
        "",
        "## Development (inner 2022–24) against the test (2025–26)",
        "",
        "| cell | measure | development | test |",
        "|---|---|---:|---:|",
    ]
    for x in P["cells"]:
        out.append(f"| {x['cell']} | {x['unit']} | {x['value_dev']:g} | {x['value']:g} |")
    out += [
        "",
        "## Secondary families (measurement only)",
        "",
        "QLIKE statistic of the first model against the second (positive: the first is better).",
        "",
        f"* **Depth (S1).** D-P against R-gbm: 1 h {vs('S1 vol-1 D-P vs gbm')}; 4 h {vs('S1 vol-4 D-P vs gbm')}; "
        f"24 h {vs('S1 vol-24 D-P vs gbm')}. Against R-lin: 1 h {vs('S1 vol-1 D-P vs ridge')}; 4 h "
        f"{vs('S1 vol-4 D-P vs ridge')}; 24 h {vs('S1 vol-24 D-P vs ridge')}.",
        f"* **Cross-coin attention (S2).** D-P against D-PnoX: 1 h {vs('S2 vol-1 D-P vs D-PnoX')}; 4 h "
        f"{vs('S2 vol-4 D-P vs D-PnoX')}; 24 h {vs('S2 vol-24 D-P vs D-PnoX')}. Books: 4 h "
        f"{bp(sec['S2 book-4 D-P minus D-PnoX (hL)']['mean'])}, 24 h "
        f"{bp(sec['S2 book-24 D-P minus D-PnoX (hL)']['mean'])} (t "
        f"{sec['S2 book-24 D-P minus D-PnoX (hL)']['t']:.2f}). No |t| reaches 2.",
        f"* **Non-linear news map (S3).** D-PN against D-PN-pca: 1 h {vs('S3 vol-1 D-PN vs D-PN-pca')}; 4 h "
        f"{vs('S3 vol-4 D-PN vs D-PN-pca')}; 24 h {vs('S3 vol-24 D-PN vs D-PN-pca')}.",
        f"* **Archive mix (S4, 2025-01-01 – 2025-08-27).** D-PN-noCC against D-P: 1 h "
        f"{vs('S4 vol-1 D-PN-noCC vs D-P')}; 4 h {vs('S4 vol-4 D-PN-noCC vs D-P')}; 24 h "
        f"{vs('S4 vol-24 D-PN-noCC vs D-P')}. News without CryptoCompare is also worse than no news.",
        f"* **Does volatility pay? (S5).** The EW basket sized by D-P: Sharpe "
        f"{sec['S5 vol-target D-P']['scaled']['sharpe']:.2f} ({sec['S5 vol-target D-P']['scaled']['ann_return']:+.1%} a "
        f"year); by V0: {sec['S5 vol-target V0']['scaled']['sharpe']:.2f}; held unscaled: "
        f"{sec['S5 vol-target D-P']['unscaled']['sharpe']:.2f} "
        f"({sec['S5 vol-target D-P']['unscaled']['ann_return']:+.1%} a year). Sizing by either forecast left the "
        "Sharpe ratio negative.",
        f"* **Breakdowns (S6).** D-P against V0 for BTC/ETH: 1 h {vs('S6 vol-1 D-P vs V0 BTC/ETH')}; 4 h "
        f"{vs('S6 vol-4 D-P vs V0 BTC/ETH')}; 24 h {vs('S6 vol-24 D-P vs V0 BTC/ETH')}. Alts: 1 h "
        f"{vs('S6 vol-1 D-P vs V0 alts')}. By bucket: `page/groups.json`.",
        f"* **The 1 h books (S7).** Every model's book loses at 7 bp (D-P {book('S1/S7 D-P-ret-1')}; R-lin "
        f"{book('S1/S7 ridge-ret-1')}), although every rank IC is positive: costs exceed the edge at 1 h.",
        f"* **Long history (S8).** D-P against D-P-2020: 1 h {vs('S8 vol-1 D-P vs D-P-2020')}; 4 h "
        f"{vs('S8 vol-4 D-P vs D-P-2020')}; 24 h {vs('S8 vol-24 D-P vs D-P-2020')}. Books: 4 h "
        f"{bp(sec['S8 book-4 D-P minus D-P-2020 (hL)']['mean'])}, 24 h "
        f"{bp(sec['S8 book-24 D-P minus D-P-2020 (hL)']['mean'])}. No |t| reaches 2: training from 2018 rather than "
        "2020 changed nothing measurable.",
        "* **24 h books of every model (S1/S7).** All are positive at 7 bp and none has t ≥ 2: "
        + "; ".join(f"{m} {bp(b['net7_bp'] / 1e4)} (t {b['net7_t']:.2f})" for m, b in
                    ((x["model"], x) for x in P["books"] if x["horizon_h"] == 24)) + ".",
        "",
        "**Not run.** §7.4 registered an S6 breakdown by archive-mix period (2025-01; 2025-02 – 08-27; 08-28 – "
        "12-03; katelabs 2026-02 – 04). The locked code (`study2.py`) does not compute it, so the record has no such "
        "cell. It was not run.",
        "",
        "## What this read shows and does not show",
        "",
        "* No return edge after costs in 2025–26, from the network or from simpler models. Every model ranks returns "
        "(rank IC t > 5 at every horizon), but the 1 h books lose, the 4 h books are near 0 or below, and the 24 h "
        "books are small and not significant. The 24 h effect is generic: ridge, trees and every network variant "
        "show it.",
        "* The programme's news representations did not help the network: worse volatility forecasts at every "
        "horizon, and no profitable news book.",
        "* The volatility gain over V0 at 4 h has a 95% interval above 0, but it is small, not confirmatory, and much "
        "smaller in 2026; at 24 h the development gain reversed. These volatility cells are not the first look at this "
        "window (vol-1 and sent-1, branch `research/volforecast-20261128`).",
        "* No cell was confirmatory, so this read could not pass anything; it measured. The test months include the "
        "tokens of PREREG note N1 (gold tokens, apparent tokenized equities, 币安人生), as the locked rule admits them.",
        "* Funding is not modelled; news coverage ends in 2026-05.",
        "* 2025-01 – 2026-11 is now read for these coins' returns. A further test needs data after 2026-11.",
    ]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- outputs

def write_all(r, L, dv, cov, uni):
    facts = facts_of(r, L, dv, cov, uni)
    bad = [k for k, v in facts.items() if not v]
    if bad:
        raise SystemExit(f"the record does not support the note's prose: {bad}")
    P = page_rows(r, L, dv, cov, uni)
    text = note(r, L, dv, P)
    code = open(os.path.abspath(__file__), encoding="utf-8").read()
    inputs = (f"reports/research/xasset2/READ2_test.json (sha256 {sha(os.path.join(REP, 'READ2_test.json'))}, read "
              f"commit {READ_COMMIT}); DEV2.json (sha256 {sha(os.path.join(REP, 'DEV2.json'))[:16]}…); LOCK.json "
              f"(sha256 {sha(os.path.join(REP, 'LOCK.json'))[:16]}…)")
    os.makedirs(PAGE, exist_ok=True)
    for name, rows in P.items():
        meta = [{"label": "results2.py", "value": code, "type": "code", "lang": "python"},
                {"label": "Input", "value": inputs}]
        if name == "newscov":
            meta.append({"label": "News coverage", "value": "covered.parquet of the test news runs (union and noCC), "
                         "each checked against its run's manifest sha256"})
        if name == "universe":
            meta.append({"label": "Universe", "value": f"universe_2026-11.json (sha256 {UNIVERSE_SHA})"})
        with open(os.path.join(PAGE, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False, indent=1, allow_nan=False)
    open(os.path.join(REP, "RESULTS_xa2.md"), "w", encoding="utf-8").write(text)
    print(f"wrote RESULTS_xa2.md and {len(P)} page files; facts checked: {len(facts)}")


def selftest(r, L, dv, cov, uni):
    """Each planted fault must make facts_of report a failure; the clean records must pass."""
    clean = [k for k, v in facts_of(r, L, dv, cov, uni).items() if not v]
    assert not clean, clean

    def flip_rule(x):
        x["decisions"]["N-ret-4"]["precision_rule"] = "measurement only"

    def pass_cell(x):
        x["decisions"]["P-vol-4"]["pass"] = True

    def gate(x):
        x["gate"]["passed"] = False

    def bucket(x):
        x["secondary"]["S6 vol-1 D-P vs V0 bucket 5"]["mean"] *= 0.5

    def news_helps(x):
        x["primary"]["N-vol-4"]["ratio"] = 0.98

    def book24(x):
        x["secondary"]["S1/S7 ridge-ret-24"]["book"]["hL"]["t"] = 2.4

    def pn_book(x):
        x["primary"]["N-ret-4"]["pn_net_hR"] = 0.0001

    def coverage(x):
        x["coverage"]["2026 H4"]["share"] = 0.99

    def code(x):
        x["code_sha256"] = "0" * 64

    def archive_cell(x):
        x["secondary"]["S6 vol-1 D-P vs V0 archive period 2025-01"] = {"mean": 0.0}

    faults = [flip_rule, pass_cell, gate, bucket, news_helps, book24, pn_book, coverage, code, archive_cell]
    caught = 0
    for f in faults:
        x = copy.deepcopy(r)
        f(x)
        failed = [k for k, v in facts_of(x, L, dv, cov, uni).items() if not v]
        print(f"{f.__name__:13s} -> {'caught: ' + ', '.join(failed) if failed else 'NOT CAUGHT'}")
        caught += bool(failed)
    # a fault in the lock and in the news input
    L2 = copy.deepcopy(L)
    L2["confirmatory"] = ["P-vol-24"]
    f2 = [k for k, v in facts_of(r, L2, dv, cov, uni).items() if not v]
    print(f"{'lock_conf':13s} -> {'caught: ' + ', '.join(f2) if f2 else 'NOT CAUGHT'}")
    cov2 = dict(cov)
    cov2["union"] = cov["union"].copy()
    cov2["union"].loc["2026-07-01 00:00:00+00:00"] = True
    f3 = [k for k, v in facts_of(r, L, dv, cov2, uni).items() if not v]
    print(f"{'news_after_05':13s} -> {'caught: ' + ', '.join(f3) if f3 else 'NOT CAUGHT'}")
    caught += bool(f2) + bool(f3)
    total = len(faults) + 2
    print(f"selftest: clean records pass; {caught} of {total} planted faults caught")
    return 0 if caught == total else 1


def main():
    r, L, dv, cov, uni = load()
    if "--selftest" in sys.argv:
        return selftest(r, L, dv, cov, uni)
    write_all(r, L, dv, cov, uni)
    return 0


if __name__ == "__main__":
    sys.exit(main())
