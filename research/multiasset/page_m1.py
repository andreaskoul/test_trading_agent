#!/usr/bin/env python3
"""Data files for the M-1 results page, from the locked read.

Presentation only: no new test. The monthly series are rebuilt with the locked code's own functions (read_m1.py at
the lock), under the lock's costs and long-flat list, and each must reproduce its summary in RESULTS_M1.json
exactly (months, mean, volatility, Sharpe to 1e-12), or nothing is written. Summary rows are copied from
RESULTS_M1.json by field. Rolling Sharpe ratios and cumulative sums are derived here, for drawing, and labelled so.

Writes reports/research/multiasset/page/*.json, each {rows, meta}; meta carries this script's text and the hashes.

    python3 -I -W ignore research/multiasset/page_m1.py
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "multiasset"))
import data_m1  # noqa: E402
import read_m1 as D  # noqa: E402

OUT = ROOT / "reports" / "research" / "multiasset" / "page"
ROLL = 60      # months in the rolling Sharpe drawn on the page (presentation, not registered)
TOL = 1e-12


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def same(got, want, what):
    for k in ("months", "mean_month", "mean_year", "vol_year", "sharpe"):
        g, w = got[k], want[k]
        if (g is None) != (w is None) or (g is not None and abs(g - w) > TOL):
            raise SystemExit(f"{what}: {k} {g!r} != RESULTS_M1.json {w!r}; nothing written")


def month(t):
    return str(t.date())[:7]


def main():
    lock = D.check_lock()
    res = json.loads(D.RESULTS.read_text())
    if res.get("status") != "ok" or res.get("lock_sha256") != D.sha(D.LOCK):
        raise SystemExit("RESULTS_M1.json is not an ok read under this lock")
    lf, lc = tuple(lock["long_flat"]), lock["cost_L"]

    # the read's own steps (read_m1.analyse and read_m1.s9), unchanged, keeping the series
    R, RF = D.load()
    X = D.excess(R, RF)
    S, V = D.scores(X), D.vols(X)
    present = S.notna() & V.notna() & (V > 0)
    W = D.weights(S, V, present, long_flat=lf)
    bk = D.run_book(R, RF, W, lc)
    x = D.net_excess(bk, RF)
    xr = D.net_excess(D.run_book(R, RF, W, D.r_cost(lc)), RF)
    pls = [D.net_excess(D.run_book(R, RF, D.weights(D.own_time_scores(S, k), V, present, long_flat=lf), lc), RF)
           for k in range(1, len(D.MARKETS))]
    pl = pd.concat(pls, axis=1).mean(axis=1)
    same(D.stats(x), res["A1"]["L"], "A1 L")
    same(D.stats(xr), res["A2"]["R"], "A2 R")
    same(D.stats(pl), res["A3"]["placebo"], "A3 placebo")
    for k, v in res["secondary"]["S3_subperiods"].items():
        a, b = k.split("..")
        same(D.stats(x.loc[D.month_index([a])[0]:D.month_index([b])[0]]), v, f"S3 {k}")

    keep = {}
    real_stats = D.stats
    D.stats = lambda v: keep.setdefault(len(keep), v) is None or real_stats(v)   # noqa: E731  keep s9's series
    try:
        D.s9(lc, D.weights(S, V, long_flat=lf), lf)
    finally:
        D.stats = real_stats
    s9 = {"lag0": keep[0], "lag1": keep[1]}
    for k in s9:
        same(D.stats(s9[k]), res["secondary"]["S9_daily"][k], f"S9 {k}")

    code = Path(__file__).read_text()
    meta = [{"label": "page_m1.py", "value": code, "type": "code", "lang": "python"},
            {"label": "Input", "value": "reports/research/multiasset/RESULTS_M1.json and the frozen M-1 data"},
            {"label": "RESULTS_M1.json sha256", "value": sha(D.RESULTS)},
            {"label": "LOCK_M1.json sha256", "value": sha(D.LOCK)},
            {"label": "Check", "value": "each series reproduces its RESULTS_M1.json summary to 1e-12, or nothing is written"}]
    OUT.mkdir(exist_ok=True)

    def write(name, rows, extra=()):
        (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta + list(extra)}, indent=0) + "\n")

    def roll(s):
        m, sd = s.rolling(ROLL).mean(), s.rolling(ROLL).std(ddof=1)
        return m / sd * math.sqrt(12)

    rl, rp = roll(x), roll(pl)
    cl, cr, cp = x.cumsum(), xr.cumsum(), pl.cumsum()
    r4 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 8)  # noqa: E731
    write("monthly", [{"month": month(t), "net_L": r4(x[t]), "net_R": r4(xr[t]), "placebo": r4(pl[t]),
                       "cum_L": r4(cl[t]), "cum_R": r4(cr[t]), "cum_placebo": r4(cp[t]),
                       "roll_sharpe_L": r4(rl[t]), "roll_sharpe_placebo": r4(rp[t]),
                       "gross": r4(bk.daily["gross"].get(t))} for t in x.index],
          [{"label": "Derived for drawing", "value": f"cum_* are running sums of monthly net excess returns; "
                                                    f"roll_sharpe_* are {ROLL}-month rolling annual Sharpe ratios"}])
    a, b = s9["lag0"].cumsum(), s9["lag1"].cumsum()
    write("s9", [{"month": month(t), "lag0": r4(s9["lag0"][t]), "lag1": r4(s9["lag1"][t]),
                  "cum_lag0": r4(a[t]), "cum_lag1": r4(b[t])} for t in s9["lag0"].index],
          [{"label": "Derived for drawing", "value": "cum_* are running sums of monthly net excess returns"}])

    d, A1, A4 = res["decision"], res["A1"], res["A4"]
    write("intervals", [
        {"series": "Net at L (A1)", "key": "L", "sharpe": A1["L"]["sharpe"], "lo": d["sharpe_interval_95_L"][0],
         "hi": d["sharpe_interval_95_L"][1], "h_recorded": d["h_L_recorded"]},
        {"series": "Net at R (A2)", "key": "R", "sharpe": res["A2"]["R"]["sharpe"], "lo": d["sharpe_interval_95_R"][0],
         "hi": d["sharpe_interval_95_R"][1], "h_recorded": d["h_R_recorded"]}])

    def period(label, group, v, key, short):
        return {"key": key, "period": label, "short": short, "group": group, "months": v["months"], "mean_year": v["mean_year"],
                "vol_year": v["vol_year"], "sharpe": v["sharpe"]}
    sub = res["secondary"]["S3_subperiods"]
    s9r = res["secondary"]["S9_daily"]
    write("periods", [period("1976–2026, full span", "Monthly panel", A1["L"], "full", "Full span")]
          + [period(k.replace("..", " – "), "Monthly panel", v, k, f"{k[:4]}–{k[-7:-3]}") for k, v in sub.items()]
          + [period("2007-04 – 2026-11, ETF closes, fill at the signal's close (lag 0)", "ETF closes (S9)", s9r["lag0"], "s9_lag0",
                    "ETFs, lag 0"),
             period("2007-04 – 2026-11, ETF closes, fill next session (lag 1)", "ETF closes (S9)", s9r["lag1"], "s9_lag1",
                    "ETFs, lag 1")])

    sec = res["secondary"]
    rows = [("A1", "Registered", "Net at L (the book)", A1["L"]),
            ("A2", "Registered", "Net at R (twice the spread)", res["A2"]["R"]),
            ("A3", "Registered", "Own-time placebo, mean of 13", res["A3"]["placebo"])]
    rows += [(f"S1_{k}", "S1 class alone", f"{k.capitalize()} alone", v) for k, v in sec["S1_class_alone"].items()]
    rows += [(f"S2_{k}", "S2 lookback alone", f"{k}-month lookback alone", v) for k, v in sec["S2_lookback_alone"].items()]
    rows += [("S4_2R", "S4 costs", "At 2R costs", sec["S4_costs"]["2R"]),
             ("S5_0", "S5 borrow fee", "Borrow fee 0%", sec["S5_borrow_fee"]["0%"]),
             ("S5_2", "S5 borrow fee", "Borrow fee 2%", sec["S5_borrow_fee"]["2%"]),
             ("S6", "S6 financing", "Levered, financed", sec["S6_levered_financing"]),
             ("S7", "S7 without US", "Without US equity", sec["S7_without_US"]),
             ("S8", "S8 long-flat", "Long-flat (no shorts)", sec["S8_long_flat"]),
             ("S11", "S11 average room", "Gross capped at 0.36", sec["S11_gross_capped"]),
             ("S12a", "S12 carry", "Carry alone", sec["S12_carry"]["S12a_carry"]),
             ("S12d", "S12 carry", "50/50 trend and carry", sec["S12_carry"]["S12d_50_50"]),
             ("S13x", "S13 placebo", "Cross-wired placebo", sec["S13"]["cross_wired_placebo"])]
    write("variants", [{"key": k, "group": g, "variant": n, "months": v["months"], "mean_year": v["mean_year"],
                        "vol_year": v["vol_year"], "sharpe": v["sharpe"]} for k, g, n, v in rows])

    A5 = res["A5"]["means_without_each_third"]
    bkr = res["book"]
    facts = [
        ("verdict", "Verdict (section 10)", d["verdict"], "decision.verdict"),
        ("mode", "Mode", "precision estimate", "decision.mode"),
        ("window", "Window", f"{res['window'][0]} – {res['window'][1]}", "window"),
        ("months", "Months", res["months"], "months"),
        ("sharpe_L", "Sharpe, net at L", A1["L"]["sharpe"], "A1.L.sharpe"),
        ("mean_year_L", "Mean a year, net at L", A1["L"]["mean_year"], "A1.L.mean_year"),
        ("vol_year_L", "Volatility a year, net at L", A1["L"]["vol_year"], "A1.L.vol_year"),
        ("nw_t", "Newey–West t (A1)", A1["newey_west"]["t"], "A1.newey_west.t"),
        ("boot_p", "Block-bootstrap p (A1)", A1["bootstrap_p"], "A1.bootstrap_p"),
        ("draws", "Bootstrap draws", A1["draws"], "A1.draws"),
        ("book_minus_placebo_year", "Book minus own-time placebo, a year", 12 * res["A3"]["book_minus_placebo_month"],
         "12 × A3.book_minus_placebo_month"),
        ("alpha_year", "Alpha on the core, a year (A4)", A4["alpha_year"], "A4.alpha_year"),
        ("beta", "Beta on the core (A4)", A4["beta"], "A4.beta"),
        ("t_alpha", "Alpha t, Newey–West (A4)", A4["t_alpha_nw"], "A4.t_alpha_nw"),
        ("a5_flag", "A5 flag (one third carries the mean)", res["A5"]["flag"], "A5.flag"),
        ("mean_gross", "Mean gross exposure", bkr["mean_gross"], "book.mean_gross"),
        ("max_gross", "Largest gross exposure", bkr["max_gross"], "book.max_gross"),
        ("turnover", "Turnover a month", bkr["turnover_month"], "book.turnover_month"),
        ("cost_year", "Cost a year", bkr["cost_year"], "book.cost_year"),
        ("dsr", "Deflated Sharpe (S10)", sec["S10_deflated_sharpe"]["dsr"], "S10_deflated_sharpe.dsr"),
        ("carry_corr", "Correlation of carry with trend (S12c)", sec["S12_carry"]["S12c_corr_with_trend"], "S12c"),
        ("core_corr", "Correlation with the core (S13)", sec["S13"]["corr_with_core"], "S13.corr_with_core"),
        ("s9_gap_year", "S9 lag 0 minus lag 1, a year", s9r["lag0"]["mean_year"] - s9r["lag1"]["mean_year"],
         "S9_daily.lag0.mean_year − S9_daily.lag1.mean_year"),
        ("budget", "Ex-ante volatility budget (D3, as signed)", 0.015, "PREREG_M1 section 1"),
        ("n", "N (decisions counted)", 97, "LOCK_M1.json N"),
    ]
    facts += [(f"a5_{i}", f"A5 mean a month without {k.replace('without ', '')}", v, f"A5.means_without_each_third")
              for i, (k, v) in enumerate(A5.items())]
    write("summary", [{"key": k, "label": lab, "value": v, "field": f} for k, lab, v, f in facts])
    print(f"wrote {len(list(OUT.glob('*.json')))} files to {OUT.relative_to(ROOT)}; every series matched RESULTS_M1.json")


if __name__ == "__main__":
    main()
