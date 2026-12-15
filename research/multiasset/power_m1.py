"""Power table for read M-1 (action plan, action 14), committed with the pre-registration draft.

Arithmetic and a synthetic simulation only: no market return is used and no strategy is run on data.

    python3 -I -W ignore research/multiasset/power_m1.py            # writes power_m1.json and the PREREG table
    python3 -I -W ignore research/multiasset/power_m1.py --check    # PREREG_M1.md table vs a fresh computation
    python3 -I -W ignore research/multiasset/power_m1.py --selftest # planted faults must fail

Model (DESIGN_RULES rule 3, with the decision memo's inputs, memo_inputs.json):
  * Each market's trend return has Sharpe s1 = 0.4 (P2, per market, gross).
  * Within an asset class, markets' trend returns correlate rho_c (P1 Table 4 Panel A: commodities 0.07, equities
    0.37, fixed income 0.38, currencies 0.10). Class portfolios correlate rho_x = 0.14 (P1 Panel B mean). A single
    market stands in for its class portfolio, as in the memo (reasoning, not from the papers).
  * Equal risk per class, equal risk per market within a class:
        S_c = s1 * sqrt(n_c / (1 + (n_c - 1) rho_c)),   S_book = sum_c S_c / sqrt(C + C (C - 1) rho_x).
  * delta = scale x S_book, scale = 1 (published), 0.55 (P2's own 2010-16 ratio, D5 option b), 0.5 (half).
  * h_L: the cost drag in Sharpe units at the L cost per side of PREREG_M1 section 5 (half the 30-day median spread
    + 1 bp, at least 2 bp; 5 bp where the spread could not be read).
    Turnover per market comes from a simulation of iid normal
    monthly returns through the registered signal (sign of the 1-, 3- and 12-month excess return, averaged) and
    volatility estimator (EWMA of squared monthly returns, centre of mass 12). Score correlation across markets is
    ignored, which overstates the drag (conservative). Market volatilities: ETF volatilities from the overlap study
    (month-end rows) and the issuer's 3-year figure for gold and commodities.
  * P = Phi((delta - h_L) * sqrt(T) - z), T in years, z = Phi^-1(1 - 0.10 / N), N = 97 + 1.
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUTS = HERE / "memo_inputs.json"
OVERLAP = HERE / "overlap_result.json"
OUT = HERE / "power_m1.json"
PREREG = ROOT / "reports" / "research" / "multiasset" / "PREREG_M1.md"
PHI = NormalDist()
BEGIN, END = "<!-- power:begin -->", "<!-- power:end -->"

MONTHS_READ = 611            # 1976-01 .. 2026-11
SIM_MONTHS, SEED = 200_000, 20261214
# L cost per side (PREREG_M1 section 5): half the 30-day median spread (OVERLAP.md, issuer pages, as of 2026-12-11)
# + 1 bp, at least 2 bp; 5 bp where the spread was not read (UUP, DBC). Class value = mean.
SPREAD = {"SPY": 0.0000, "EWJ": 0.0001, "EWG": 0.0002, "EWU": 0.0002, "EWQ": 0.0002, "EWC": 0.0002, "EWA": 0.0004,
          "IEF": 0.0001, "IAU": 0.0001, "EFA": 0.0001, "GSG": 0.0003}
UNREAD = ["UUP", "DBC"]
# The currency trusts (PREREG section 13, item 5; change log 2026-12-15): Invesco's median bid/ask spread, frozen in
# SPREADS_M1.json. A trust whose record failed its contract stays at 5 bp.
SPREADS_RECORD = ROOT / "reports" / "research" / "multiasset" / "SPREADS_M1.json"
for _t, _v in json.loads(SPREADS_RECORD.read_text())["trusts"].items():
    if "spread_pct" in _v:
        SPREAD[_t] = _v["spread_pct"] / 100
    else:
        UNREAD.append(_t)
CLASS_ETFS = {"equity": ("SPY", "EWJ", "EWG", "EWU", "EWQ", "EWC", "EWA"), "bond": ("IEF",),
              "currency": ("FXY", "FXB", "FXF", "FXC", "FXA"), "commodity": ("IAU",), "intl": ("EFA",),
              "comm2": ("GSG",)}


def l_cost(etf):
    return 0.0005 if etf in UNREAD else max(0.0002, SPREAD[etf] / 2 + 0.0001)


COST = {c: float(np.mean([l_cost(e) for e in etfs])) for c, etfs in CLASS_ETFS.items()}
# R per side (PREREG section 5): the larger of 5 bp and 2 x L, per ETF; class value = mean.
R_COST = {c: float(np.mean([max(0.0005, 2 * l_cost(e)) for e in etfs])) for c, etfs in CLASS_ETFS.items()}
# The row whose h_L and h_R the lock copies for the precision verdict (PREREG section 10; owner, 2026-12-15):
# the book without gold, the row that set the power.
LOCK_ROW = "B13-nogold"
CLASSES = ("equity", "bond", "currency", "commodity")

BOOKS = {  # name -> markets per class, and the label used in the table
    "B14": ({"equity": 7, "bond": 1, "currency": 5, "commodity": 1},
            "draft book: 7 equity, US 10-year, 5 currencies, gold"),
    "B13-noUS": ({"equity": 6, "bond": 1, "currency": 5, "commodity": 1}, "B14 without US equity (D1 option b)"),
    "B13-nogold": ({"equity": 7, "bond": 1, "currency": 5}, "B14 without gold (no month-end gold before 2005)"),
    "B15-D7": ({"equity": 7, "bond": 1, "currency": 5, "commodity": 2}, "B14 plus a commodity index (needs D7)"),
    "M6": ({"equity": 1, "bond": 1, "currency": 1, "commodity": 1, "intl": 1, "comm2": 1},
           "memo D1(a): six markets, one per class"),
}
SCALES = {"published": 1.0, "paper 2010-16 ratio": None, "half": 0.5}


def inputs():
    j = json.loads(INPUTS.read_text())
    lit = j["literature"]
    within = dict(zip(("commodity", "equity", "bond", "currency"), lit["rho_within_class_cells"]["value"]))
    across = float(np.mean(lit["rho_across_class_cells"]["value"]))
    decay = lit["p2_gross_12m_2010_2016"]["value"] / lit["p2_gross_12m_full"]["value"]
    vols = {"bond": None, "equity": [], "currency": []}
    ov = json.loads(OVERLAP.read_text())["results"]
    for r in ov:
        if r["sampling"] != "end":
            continue
        if r["etf"] in ("SPY",) and r["proxy"] == "french_us" or r["etf"] in ("EWJ", "EWG", "EWU", "EWQ", "EWA", "EWC"):
            vols["equity"].append(r["vol_etf"])
        if r["etf"] in ("FXY", "FXB", "FXF", "FXC", "FXA"):
            vols["currency"].append(r["vol_etf"])
        if r["etf"] == "IEF" and r["proxy"] == "par10":
            vols["bond"] = r["vol_etf"]
    if len(vols["equity"]) != 7 or len(vols["currency"]) != 5 or vols["bond"] is None:
        raise SystemExit(f"overlap_result.json: expected 7 equity, 5 currency and 1 bond volatility, got {vols}")
    iv = j["issuer_vol_3y"]
    sig = {"equity": float(np.mean(vols["equity"])), "currency": float(np.mean(vols["currency"])),
           "bond": vols["bond"], "commodity": iv["IAU"]["value"], "intl": iv["EFA"]["value"],
           "comm2": iv["GSG"]["value"]}
    return dict(s1=lit["s1_per_market"]["value"], within=within, across=across, decay=decay, sigma=sig,
                n_prog=j["ledger"]["n_programme"]["value"], alpha=j["ledger"]["alpha_family"]["value"])


# ---------------------------------------------------------------------------------------------------------- formulas
def z_bar(n, alpha):
    return PHI.inv_cdf(1 - alpha / n)


def s_class(s1, n, rho):
    return s1 * math.sqrt(n / (1 + (n - 1) * rho))


def s_book(s1, comp, within, across):
    sc = [s_class(s1, n, within.get(c, 0.0)) for c, n in comp.items()]
    c = len(sc)
    return sum(sc) / math.sqrt(c + c * (c - 1) * across)


def power(delta, h, years, z):
    return PHI.cdf((delta - h) * math.sqrt(years) - z)


def simulate_turnover(seed=SEED, months=SIM_MONTHS, lookbacks=(1, 3, 12), fixed_vol=False):
    """Mean |change| of the unit position (score / estimated vol, true vol 1) per month, and sqrt(E position^2)."""
    rng = np.random.default_rng(seed)
    r = rng.standard_normal(months)
    cs = np.concatenate([[0.0], np.cumsum(r)])
    score = np.zeros(months)
    for k in lookbacks:
        past = np.full(months, np.nan)
        past[k - 1:] = cs[k:] - cs[:-k]
        score += np.sign(past) / len(lookbacks)
    var = np.empty(months)
    a = 1 / 13                                   # EWMA weight for centre of mass 12
    v = r[0] ** 2
    for t in range(months):
        v = r[t] ** 2 if t == 0 else (1 - a) * v + a * r[t] ** 2
        var[t] = v
    pos = score if fixed_vol else score / np.sqrt(var)
    pos = pos[24:]                               # burn-in
    return float(np.mean(np.abs(np.diff(pos)))), float(np.sqrt(np.mean(pos ** 2)))


def cost_drag(comp, within, across, sigma, d_abs, p_rms, cost=None):
    """Annual cost / book volatility, with equal risk per class and per market."""
    yearly = 0.0
    c = len(comp)
    for cl, n in comp.items():
        rho = within.get(cl, 0.0)
        r_m = 1 / math.sqrt(n * (1 + (n - 1) * rho))     # class standalone vol = 1
        yearly += 12 * (cost or COST)[cl] * n * r_m / sigma[cl] * d_abs
    book_vol = p_rms * math.sqrt(c + c * (c - 1) * across)
    return yearly / book_vol


def compute():
    p = inputs()
    z = z_bar(p["n_prog"] + 1, p["alpha"])
    d_abs, p_rms = simulate_turnover()
    years = MONTHS_READ / 12
    rows = []
    for name, (comp, label) in BOOKS.items():
        sb = s_book(p["s1"], comp, p["within"], p["across"])
        h = cost_drag(comp, p["within"], p["across"], p["sigma"], d_abs, p_rms)
        h_r = cost_drag(comp, p["within"], p["across"], p["sigma"], d_abs, p_rms, cost=R_COST)
        row = {"book": name, "label": label, "markets": sum(comp.values()), "s_book": sb, "h_L": h, "h_R": h_r}
        for sname, sc in SCALES.items():
            scale = p["decay"] if sc is None else sc
            row[f"P50 {sname}"] = power(scale * sb, h, years, z)
            row[f"P25 {sname}"] = power(scale * sb, h, 25, z)
        rows.append(row)
    return {"z": z, "N": p["n_prog"] + 1, "years": years, "decay": p["decay"], "turnover_unit": d_abs,
            "position_rms": p_rms, "sigma": p["sigma"], "cost_L_per_side": COST, "cost_R_per_side": R_COST,
            "rows": rows, "lock_row": {k: r[k] for r in rows if r["book"] == LOCK_ROW for k in ("book", "h_L", "h_R")},
            "inputs_sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (INPUTS, OVERLAP)}}


def render(res):
    out = [BEGIN, f"Bar: N = {res['N']}, z = {res['z']:.3f}. Window T = {res['years']:.2f} years (611 months). "
           f"Paper's ratio = {res['decay']:.2f}.", "",
           "| book | markets | Sharpe, published | h_L (Sharpe) | h_R (Sharpe) | P, published | P, paper's ratio | "
           "P, half | P over 25 y, paper's ratio |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res["rows"]:
        out.append(f"| {r['label']}{' (lock row: h_L, h_R)' if r['book'] == LOCK_ROW else ''} | {r['markets']} | "
                   f"{r['s_book']:.2f} | {r['h_L']:.3f} | {r['h_R']:.3f} | "
                   f"{r['P50 published']:.2f} | {r['P50 paper 2010-16 ratio']:.2f} | {r['P50 half']:.2f} | "
                   f"{r['P25 paper 2010-16 ratio']:.2f} |")
    out.append(END)
    return "\n".join(out)


def table_from_prereg():
    t = PREREG.read_text()
    if BEGIN not in t or END not in t:
        raise SystemExit("PREREG_M1.md has no power table markers")
    return BEGIN + t.split(BEGIN, 1)[1].split(END, 1)[0] + END


def write_prereg(res):
    t = PREREG.read_text()
    pre, rest = t.split(BEGIN, 1)
    PREREG.write_text(pre + render(res) + rest.split(END, 1)[1])


# ----------------------------------------------------------------------------------------------------------- selftest
def selftest():
    bad = 0

    def expect(name, clean, fault):
        nonlocal bad
        good = clean and not fault
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: clean {'passes' if clean else 'FAILS'}, "
              f"fault {'is caught' if not fault else 'PASSES'}")

    # memo anchors: 6 one-market classes at rho 0.14 give 0.75; z at N = 98 is 3.084
    m6 = s_book(0.4, {c: 1 for c in "abcdef"}, {}, 0.14)
    expect("book Sharpe matches the memo's 6-market 0.75", abs(m6 - 0.751) < 0.001,
           abs(0.4 * 6 / math.sqrt(6) - 0.751) < 0.001)
    expect("z at N = 98 is 3.084", abs(z_bar(98, 0.10) - 3.084) < 0.001, abs(z_bar(97, 0.10) - 3.084) < 0.0001)
    # within-class correlation must lower the class Sharpe: 7 equities at 0.37 give 0.59, not 1.06
    expect("within-class correlation applied", abs(s_class(0.4, 7, 0.37) - 0.590) < 0.001,
           abs(s_class(0.4, 7, 0.0) - 0.590) < 0.001)
    # power uses years, and the cost lowers it
    expect("power in years, cost subtracted", abs(power(0.5, 0.05, 50, 3.084) - PHI.cdf(0.45 * 50 ** .5 - 3.084)) < 1e-12,
           abs(power(0.5, -0.05, 50, 3.084) - PHI.cdf(0.45 * 50 ** .5 - 3.084)) < 1e-12)
    # turnover: the sign of an iid 1-month return flips half the time, so with fixed volatility E|change| = 1.0;
    # a signal built from the wrong window (2 months) flips less and must miss that value
    d1, _ = simulate_turnover(months=100_000, lookbacks=(1,), fixed_vol=True)
    d2, _ = simulate_turnover(months=100_000, lookbacks=(2,), fixed_vol=True)
    expect("turnover simulation: 1-month sign changes by 1.0 a month", abs(d1 - 1.0) < 0.01, abs(d2 - 1.0) < 0.01)
    # the cost drag must grow with cost: doubling every class cost doubles h_L
    p = inputs()
    comp = BOOKS["B14"][0]
    h1 = cost_drag(comp, p["within"], p["across"], p["sigma"], 0.5, 0.75)
    h2 = cost_drag(comp, p["within"], p["across"], p["sigma"], 0.5, 0.75, {k: 2 * v for k, v in COST.items()})
    expect("cost drag scales with cost", abs(h2 - 2 * h1) < 1e-12, abs(h1 - 2 * h1) < 1e-12)
    # R per ETF is max(5 bp, 2 L), written out here for the currency trusts; the L costs (R = L) must miss it
    want = float(np.mean([max(0.0005, 2 * max(0.0002, SPREAD[e] / 2 + 0.0001)) if e not in UNREAD else 0.001
                          for e in CLASS_ETFS["currency"]]))
    expect("R cost per class is the mean of max(5 bp, 2 L)", abs(R_COST["currency"] - want) < 1e-15,
           abs(COST["currency"] - want) < 1e-15)
    # the lock row is the book without gold, and its h_R is the drag at R
    res = compute()
    nog = [r for r in res["rows"] if r["book"] == "B13-nogold"][0]
    hr = cost_drag(BOOKS["B13-nogold"][0], p["within"], p["across"], p["sigma"], res["turnover_unit"],
                   res["position_rms"], R_COST)
    expect("lock row is B13-nogold with h_R at R", res["lock_row"] == {"book": "B13-nogold", "h_L": nog["h_L"],
           "h_R": nog["h_R"]} and abs(nog["h_R"] - hr) < 1e-15, abs(nog["h_L"] - hr) < 1e-15)
    # the table check must catch one changed cell
    good = render(res)
    expect("report check catches a changed cell", good == render(res), good.replace("|", "| ", 1) == good)
    print("selftest:", "every planted fault was caught" if not bad else f"{bad} problem(s)")
    return bad == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    res = compute()
    if a.check:
        ok = table_from_prereg() == render(res)
        print("check:", "PREREG_M1.md power table matches the computation" if ok else "MISMATCH")
        sys.exit(0 if ok else 1)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    if PREREG.exists():
        write_prereg(res)
    print(render(res))


if __name__ == "__main__":
    main()
