"""ETF against long-history proxy, 2007-04 onward (action 9 of the multi-asset action plan).

For each ETF that read M-1 could trade, compares its monthly returns with the free long-history series that would stand
in for it before the ETF existed. Measures only: tracking difference, tracking error, correlation, beta, volatility.
No signal and no strategy return is computed.

    python3 -I research/multiasset/overlap.py --french DIR [--shiller ie_data.xls]   # writes overlap_result.json and the table in OVERLAP.md
    python3 -I research/multiasset/overlap.py --french DIR --check
    python3 -I research/multiasset/overlap.py --selftest

DIR holds the unzipped Ken French F-F_International_Countries files and F-F_Research_Data_Factors.csv. They are not
committed: the library forbids redistribution. Their sha256 is recorded in the result.

Sampling: a proxy published as monthly averages (World Bank, FRED WTISPLC, Shiller) is compared with the ETF's monthly
average of daily adjusted closes; a month-end proxy with the ETF's month-end adjusted close. Both correlations are
reported, so the declared sampling can be seen to fit.
"""
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data" / "overlap_20261214"
OUT = HERE / "overlap_result.json"
REPORT = ROOT / "reports" / "research" / "multiasset" / "OVERLAP.md"
SHILLER = Path("/tmp/claude-0/s/961973735548/scratchpad/survey/dl_eq/shiller/ie_data.xls")
FIRST_MONTH = "2007-04"
LAST_ETF_DAY = "2026-12-11"


class InputDefect(Exception):
    pass


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def months_between(a, b):
    y, m = map(int, a.split("-"))
    out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


# ------------------------------------------------------------------------------------------------------- ETF prices
def load_etf(t, calendar=None):
    """Daily adjusted closes. Contract: positive finite prices; last day LAST_ETF_DAY; against the market calendar (SPY's
    dates) at most 0.1% of days missing from the ETF's first day."""
    rows = list(csv.DictReader(open(DATA / "etf" / f"{t}.csv")))
    px = {}
    for r in rows:
        v = float(r["adj_close"]) if r["adj_close"] else float("nan")
        if not (v > 0 and math.isfinite(v)):
            raise InputDefect(f"{t}: bad adjusted close {r['adj_close']!r} on {r['date']}")
        px[r["date"][:10]] = v
    days = sorted(px)
    if days[-1] != LAST_ETF_DAY:
        raise InputDefect(f"{t}: last day {days[-1]}, expected {LAST_ETF_DAY}")
    if calendar is not None:
        expected = [d for d in calendar if d >= days[0]]
        missing = [d for d in expected if d not in px]
        if len(missing) > 0.001 * len(expected):
            raise InputDefect(f"{t}: {len(missing)} of {len(expected)} market days missing, first {missing[:3]}")
    return px


def spy_calendar():
    px = load_etf("SPY")
    by_year = {}
    for d in px:
        by_year[d[:4]] = by_year.get(d[:4], 0) + 1
    bad = {y: n for y, n in by_year.items() if "2006" <= y <= "2025" and not 248 <= n <= 253}
    if bad:
        raise InputDefect(f"SPY: trading days per year outside 248-253: {bad}")
    return sorted(px)


def monthly_from_daily(px, how):
    """Month-end level (how='end') or mean of the month's daily levels (how='avg'), full months only."""
    by = {}
    for d in sorted(px):
        by.setdefault(d[:7], []).append(px[d])
    last_full = LAST_ETF_DAY[:7]
    return {m: (v[-1] if how == "end" else mean(v)) for m, v in by.items() if m < last_full}


def returns(levels):
    ms = sorted(levels)
    return {b: levels[b] / levels[a] - 1 for a, b in zip(ms, ms[1:]) if months_between(a, b)[1:] == [b]}


# ----------------------------------------------------------------------------------------------------------- proxies
def fred_daily(sid):
    out = {}
    for r in list(csv.reader(open(DATA / "fred" / f"{sid}.csv")))[1:]:
        if r[1] not in ("", "."):
            out[r[0]] = float(r[1])
    if not out:
        raise InputDefect(f"FRED {sid}: no values")
    return out


def fred_monthly_avg(sid):
    return {d[:7]: v for d, v in fred_daily(sid).items()}


def par_bond_returns(yields_end, maturity):
    """Monthly total return of a constant-maturity par bond: bought at par with coupon y0 (semiannual), repriced a
    month later at y1 with maturity - 1/12 years left, plus a month of coupon. Yields in percent."""
    out, ms = {}, sorted(yields_end)
    for a, b in zip(ms, ms[1:]):
        if months_between(a, b)[1:] != [b]:
            continue
        out[b] = bond_return(yields_end[a] / 100, yields_end[b] / 100, maturity)
    return out


def bond_return(y0, y1, maturity):
    n = 2 * (maturity - 1 / 12)
    price = (y0 / 2) / (y1 / 2) * (1 - (1 + y1 / 2) ** -n) + (1 + y1 / 2) ** -n if y1 > 0 else 1 + y0 / 2 * n
    return price - 1 + y0 / 12


def fx_returns(sid, invert):
    lv = monthly_from_daily(fred_daily(sid), "end")
    return returns({m: (1 / v if invert else v) for m, v in lv.items()})


def usd_index_returns():
    """DTWEXM (1973-2019) returns, then DTWEXAFEGS from 2020-01: the two overlap 2006-2019."""
    a = returns(monthly_from_daily(fred_daily("DTWEXM"), "end"))
    b = returns(monthly_from_daily(fred_daily("DTWEXAFEGS"), "end"))
    return {**{m: v for m, v in a.items() if m <= "2019-12"}, **{m: v for m, v in b.items() if m >= "2020-01"}}


def pink(sheet, col_name):
    import openpyxl
    wb = openpyxl.load_workbook(DATA / "CMO-Historical-Data-Monthly.xlsx", read_only=True, data_only=True)
    rows = list(wb[sheet].iter_rows(values_only=True))
    hdr = next(i for i, r in enumerate(rows[:12]) if r and any(isinstance(c, str) and c.strip() == col_name for c in r))
    ci = [j for j, c in enumerate(rows[hdr]) if isinstance(c, str) and c.strip() == col_name][0]
    out = {}
    for r in rows:
        if r and isinstance(r[0], str) and re.fullmatch(r"\d{4}M\d{2}", r[0]) and isinstance(r[ci], (int, float)):
            out[f"{r[0][:4]}-{r[0][5:]}"] = float(r[ci])
    return returns(out)


def french_country(path):
    """First block of a French country file: value-weight dollar returns, all firms; column Mkt, in percent."""
    out, prev = {}, None
    for line in open(path, errors="replace"):
        m = re.match(r"^\s*(\d{6})\s+(-?[\d.]+)", line)
        if not m:
            continue
        ym = f"{m.group(1)[:4]}-{m.group(1)[4:]}"
        if prev and ym <= prev:
            break
        out[ym], prev = float(m.group(2)) / 100, ym
    return out


def french_us(path):
    out = {}
    for line in open(path):
        p = line.strip().split(",")
        if len(p) == 5 and re.fullmatch(r"\d{6}", p[0]):
            out[f"{p[0][:4]}-{p[0][4:]}"] = (float(p[1]) + float(p[4])) / 100
    return out


def shiller(col):
    import xlrd
    ws = xlrd.open_workbook(SHILLER).sheet_by_name("Data")
    out = {}
    for r in range(8, ws.nrows):
        d, v = ws.cell_value(r, 0), ws.cell_value(r, col)
        if isinstance(d, float) and isinstance(v, float):
            out[f"{int(d)}-{round(d % 1 * 100):02d}"] = v
    return out


# ------------------------------------------------------------------------------------------------------------ metrics
def compare(etf_r, proxy_r, months):
    common = [m for m in months if m in etf_r and m in proxy_r]
    missing = [m for m in months if m not in proxy_r]
    if missing:
        raise InputDefect(f"proxy missing {len(missing)} months in the window, first {missing[:3]}")
    e, p = [etf_r[m] for m in common], [proxy_r[m] for m in common]
    d = [x - y for x, y in zip(e, p)]
    me, mp = mean(e), mean(p)
    cov = sum((x - me) * (y - mp) for x, y in zip(e, p)) / (len(e) - 1)
    return {"first": common[0], "last": common[-1], "n": len(common),
            "vol_etf": stdev(e) * math.sqrt(12), "vol_proxy": stdev(p) * math.sqrt(12),
            "corr": cov / (stdev(e) * stdev(p)), "beta": cov / stdev(p) ** 2,
            "te": stdev(d) * math.sqrt(12), "td": mean(d) * 12}


PAIRS = [  # (etf, proxy id, sampling, label)
    ("SPY", "french_us", "end", "Ken French US market (Mkt-RF + RF)"),
    ("SPY", "shiller_tr", "avg", "Shiller S&P composite total return (real TR price x CPI)"),
    ("EWJ", "french_Japan", "end", "Ken French Japan, USD"),
    ("EWG", "french_Germany", "end", "Ken French Germany, USD"),
    ("EWU", "french_UK", "end", "Ken French UK, USD"),
    ("EWQ", "french_France", "end", "Ken French France, USD"),
    ("EWA", "french_Austrlia", "end", "Ken French Australia, USD"),
    ("EWC", "french_Canada", "end", "Ken French Canada, USD"),
    ("IEF", "par10", "end", "10-year par bond from DGS10"),
    ("IEF", "shiller_bond", "avg", "Shiller Monthly Total Bond Returns"),
    # added after the first run (corr 0.28): Shiller's row t holds the return from month t to t+1, so it is
    # relabelled to the month it ends in. The declared row above stays in the table.
    ("IEF", "shiller_bond_end_label", "avg", "Shiller Monthly Total Bond Returns, relabelled to the month it ends"),
    ("TLT", "par20", "end", "20-year par bond from DGS20"),
    ("TLT", "par30", "end", "30-year par bond from DGS30"),
    ("IAU", "pink_gold", "avg", "World Bank gold"),
    ("GLD", "pink_gold", "avg", "World Bank gold"),
    ("GSG", "pink_energy", "avg", "World Bank energy index"),
    ("GSG", "pink_total", "avg", "World Bank total commodity index"),
    ("GSG", "wti", "avg", "FRED WTISPLC, WTI spot"),
    ("DBC", "pink_total", "avg", "World Bank total commodity index"),
    ("DBC", "wti", "avg", "FRED WTISPLC, WTI spot"),
    ("UUP", "usd", "end", "FRED DTWEXM to 2019, DTWEXAFEGS after"),
    ("FXY", "fx_JPY", "end", "FRED DEXJPUS, inverted"),
    ("FXB", "fx_GBP", "end", "FRED DEXUSUK"),
    ("FXF", "fx_CHF", "end", "FRED DEXSZUS, inverted"),
    ("FXC", "fx_CAD", "end", "FRED DEXCAUS, inverted"),
    ("FXA", "fx_AUD", "end", "FRED DEXUSAL"),
]


def proxies(french_dir):
    fd = Path(french_dir)
    files = {k: fd / f"{k}.Dat" for k in ("Japan", "Germany", "UK", "France", "Austrlia", "Canada")}
    us = fd / "F-F_Research_Data_Factors.csv"
    pr = {f"french_{k}": french_country(p) for k, p in files.items()}
    pr["french_us"] = french_us(us)
    real_tr, cpi = shiller(9), shiller(4)   # column 9 is the REAL total return price; times CPI gives nominal
    pr["shiller_tr"] = returns({m: v * cpi[m] for m, v in real_tr.items() if m in cpi})
    pr["shiller_bond"] = {m: v - 1 for m, v in shiller(17).items()}
    sb = sorted(pr["shiller_bond"])
    pr["shiller_bond_end_label"] = {b: pr["shiller_bond"][a] for a, b in zip(sb, sb[1:])}
    for k, sid, mat in (("par10", "DGS10", 10), ("par20", "DGS20", 20), ("par30", "DGS30", 30)):
        pr[k] = par_bond_returns(monthly_from_daily(fred_daily(sid), "end"), mat)
    pr["pink_gold"] = pink("Monthly Prices", "Gold")
    pr["pink_energy"] = pink("Monthly Indices", "Energy")
    pr["pink_total"] = pink("Monthly Indices", "Total Index")
    pr["wti"] = returns(fred_monthly_avg("WTISPLC"))
    pr["usd"] = usd_index_returns()
    for k, sid, inv in (("JPY", "DEXJPUS", True), ("GBP", "DEXUSUK", False), ("CHF", "DEXSZUS", True),
                        ("CAD", "DEXCAUS", True), ("AUD", "DEXUSAL", False)):
        pr[f"fx_{k}"] = fx_returns(sid, inv)
    hashes = {str(p.name): sha(p) for p in list(files.values()) + [us, SHILLER]}
    return pr, hashes


def run(french_dir):
    cal = spy_calendar()
    pr, hashes = proxies(french_dir)
    results, defects = [], []
    for etf, pid, how, label in PAIRS:
        try:
            px = load_etf(etf, cal)
            r_end, r_avg = returns(monthly_from_daily(px, "end")), returns(monthly_from_daily(px, "avg"))
            prox = pr[pid]
            last = min(max(prox), max(r_end))
            months = months_between(FIRST_MONTH, last)
            row = compare(r_end if how == "end" else r_avg, prox, months)
            row["corr_end"] = compare(r_end, prox, months)["corr"]
            row["corr_avg"] = compare(r_avg, prox, months)["corr"]
            results.append({"etf": etf, "proxy": pid, "sampling": how, "label": label, **row})
        except InputDefect as e:
            defects.append({"etf": etf, "proxy": pid, "defect": str(e)})
    inputs = {"etf_sha256": {p.name: sha(p) for p in sorted((DATA / "etf").glob("*.csv"))},
              "fred_sha256": {p.name: sha(p) for p in sorted((DATA / "fred").glob("*.csv"))},
              "pink_sha256": sha(DATA / "CMO-Historical-Data-Monthly.xlsx"), "not_committed_sha256": hashes}
    return {"results": results, "defects": defects, "inputs": inputs}


# ------------------------------------------------------------------------------------------------------------- report
BEGIN, END = "<!-- overlap:begin -->", "<!-- overlap:end -->"


def render(res):
    lines = [BEGIN, "| ETF | proxy | sampling | months | ETF vol | proxy vol | corr | beta | tracking error | "
             "tracking difference /yr | corr month-end / avg |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["results"]:
        lines.append(f"| {r['etf']} | {r['label']} | {r['sampling']} | {r['first']} – {r['last']} ({r['n']}) | "
                     f"{r['vol_etf']:.1%} | {r['vol_proxy']:.1%} | {r['corr']:.2f} | {r['beta']:.2f} | {r['te']:.1%} | "
                     f"{r['td']:+.1%} | {r['corr_end']:.2f} / {r['corr_avg']:.2f} |")
    for d in res["defects"]:
        lines.append(f"| {d['etf']} | {d['proxy']} | input defect | {d['defect']} | | | | | | | |")
    lines.append(END)
    return "\n".join(lines)


def write_report(res):
    text = REPORT.read_text()
    if BEGIN not in text or END not in text:
        raise SystemExit("OVERLAP.md has no table markers")
    pre, rest = text.split(BEGIN, 1)
    REPORT.write_text(pre + render(res) + rest.split(END, 1)[1])


# ----------------------------------------------------------------------------------------------------------- selftest
def selftest():
    bad = 0

    def expect(name, clean_ok, fault_ok):
        nonlocal bad
        good = clean_ok and not fault_ok
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: clean {'passes' if clean_ok else 'FAILS'}, "
              f"fault {'is caught' if not fault_ok else 'PASSES'}")

    # bond pricing: unchanged yield gives exactly the coupon; +1pt on a 10-year loses 6.5-8.5%
    def bond_ok(f):
        return abs(f(0.05, 0.05, 10) - 0.05 / 12) < 1e-9 and -0.085 < f(0.04, 0.05, 10) < -0.065
    expect("bond return without coupon", bond_ok(bond_return), bond_ok(lambda a, b, m: bond_return(a, b, m) - a / 12))
    expect("bond return with yields swapped", bond_ok(bond_return), bond_ok(lambda a, b, m: bond_return(b, a, m)))

    # metrics: identical series give te 0 and corr 1; a one-month lag of the proxy must lower corr below 0.5
    import random
    rnd = random.Random(7)
    ms = months_between("2007-04", "2026-11")
    s = {m: rnd.gauss(0, 0.04) for m in ms}
    lag = {b: s[a] for a, b in zip(ms, ms[1:])}
    c0 = compare(s, s, ms[1:])
    expect("metrics: proxy lagged one month", c0["te"] < 1e-12 and abs(c0["corr"] - 1) < 1e-12,
           compare(s, lag, ms[1:])["corr"] > 0.5)
    expect("metrics: a proxy month missing", True,
           not _raises(lambda: compare(s, {m: v for m, v in s.items() if m != "2015-06"}, ms)))

    # ETF contract: 10 market days removed must be a defect; the clean file passes
    import shutil, tempfile
    global DATA
    keep = DATA
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        shutil.copytree(keep, td / "d")
        f = td / "d" / "etf" / "IEF.csv"
        lines = f.read_text().splitlines()
        f.write_text("\n".join(lines[:1000] + lines[1010:]) + "\n")
        DATA = td / "d"
        cal = spy_calendar()
        caught = _raises(lambda: load_etf("IEF", cal))
        g = td / "d" / "etf" / "GLD.csv"
        gl = g.read_text().splitlines()
        g.write_text("\n".join(gl[:-1]) + "\n")
        caught_last = _raises(lambda: load_etf("GLD", cal))
        DATA = keep
    expect("ETF contract: 10 days removed", not _raises(lambda: load_etf("IEF", spy_calendar())), not caught)
    expect("ETF contract: last day removed", not _raises(lambda: load_etf("GLD", spy_calendar())), not caught_last)

    # report check: a changed cell must differ from the rendered table
    res = {"results": [{"etf": "X", "label": "y", "sampling": "end", "first": "2007-05", "last": "2026-11", "n": 235,
                        "vol_etf": .1, "vol_proxy": .1, "corr": .9, "beta": 1.0, "te": .02, "td": -.01,
                        "corr_end": .9, "corr_avg": .8}], "defects": []}
    t = render(res)
    expect("report check: one cell changed", t == render(res), t.replace("0.90", "0.91", 1) == render(res))
    return bad


def _raises(f):
    try:
        f()
        return False
    except InputDefect:
        return True


def main(argv):
    if "--selftest" in argv:
        bad = selftest()
        print(f"selftest: {bad} planted fault(s) passed" if bad else "selftest: every planted fault was caught")
        return 1 if bad else 0
    if "--french" not in argv:
        raise SystemExit("--french DIR is required (unzipped Ken French files; not committed)")
    global SHILLER
    if "--shiller" in argv:
        SHILLER = Path(argv[argv.index("--shiller") + 1])
    res = run(argv[argv.index("--french") + 1])
    if "--check" in argv:
        ok = render(res) in REPORT.read_text()
        print("check: OVERLAP.md table matches the computation" if ok else "check: OVERLAP.md table DIFFERS")
        return 0 if ok else 1
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    write_report(res)
    print(render(res))
    if res["defects"]:
        print(f"quality gate: {len(res['defects'])} input defect(s); results saved, exiting non-zero")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
