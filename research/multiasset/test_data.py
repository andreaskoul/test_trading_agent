"""Contract tests for data_m1.py on the real downloaded files (CLAUDE.md rule 12), with planted faults.

    python3 -I -W ignore research/multiasset/test_data.py

Each fault test copies data/m1_20261215 to a scratch folder, plants one defect in a real file and requires the defect
named by its own message. Golden values are computed here from raw file lines, not with data_m1's parsers. Then each
code mutation of data_m1.py must make at least one test fail (and the named test, where one is given).
"""
import csv
import io
import re
import shutil
import sys
import tempfile
import types
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "data_m1.py").read_text()
DATA = HERE / "data" / "m1_20261215"


def load(src, name):
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / "data_m1.py")
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


# ----------------------------------------------------------------------------------------------------------- helpers
def raw_rows(rel):
    return list(csv.reader(open(DATA / rel)))


def raw_value(rel, day, col=1):
    return float([r for r in raw_rows(rel) if r[0] == day][0][col])


class Copy:
    """A scratch copy of the data folder, pointed at by the module under test."""

    def __init__(self, D):
        self.dir = Path(tempfile.mkdtemp(prefix="m1data_", dir=SCRATCH)) / "d"
        shutil.copytree(DATA, self.dir)
        D.DATA = self.dir

    def edit(self, rel, fn):
        p = self.dir / rel
        p.write_text(fn(p.read_text()))

    def edit_zip_member(self, rel, member, fn):
        p = self.dir / rel
        z = zipfile.ZipFile(p)
        items = {n: z.read(n) for n in z.namelist()}
        z.close()
        items[member] = fn(items[member].decode("latin-1")).encode("latin-1")
        with zipfile.ZipFile(p, "w") as w:
            for n, b in items.items():
                w.writestr(n, b)

    def close(self):
        shutil.rmtree(self.dir.parent)


def defect(D, *must):
    """load_panel must raise InputDefect whose message contains every string in must."""
    try:
        D.load_panel()
    except D.InputDefect as e:
        return all(m in str(e) for m in must)
    return False


def faulted(D, plant, *must):
    c = Copy(D)
    try:
        plant(c)
        return defect(D, *must)
    finally:
        c.close()
        D.DATA = DATA


def drop_lines(pred):
    return lambda t: "".join(l for l in t.splitlines(True) if not pred(l))


# -------------------------------------------------------------------------------------------------------------- tests
def t_clean(D):
    ms, r, rf, meta = D.load_panel()
    return meta["_coverage"] == {"market_months": 8337, "expected": 8337, "markets": 14} and len(ms) == 623


def t_hand_values(D):
    """Six panel values against raw file lines (dry-run inspection, CLAUDE.md rule 11)."""
    ms, r, rf, meta = D.load_panel()
    ewj = raw_value("etf/EWJ.csv", "2008-10-31", 2) / raw_value("etf/EWJ.csv", "2008-09-30", 2) - 1
    jpy = raw_value("fred/DEXJPUS.csv", "1985-08-30") / raw_value("fred/DEXJPUS.csv", "1985-09-30") - 1 - 0.004 / 12
    gbp = (raw_value("fred/DEXUSUK.csv", "1990-05-31") / raw_value("fred/DEXUSUK.csv", "1990-04-30") - 1
           + raw_value("fred/IR3TIB01GBM156N.csv", "1990-05-01") / 1200 - 0.004 / 12)
    z = zipfile.ZipFile(DATA / "french" / "F-F_International_Countries.zip")
    line = [l for l in z.read("Japan.Dat").decode("latin-1").splitlines() if l.strip().startswith("199001")][0]
    jp = float(line.split()[1]) / 100 - 0.0049 / 12
    nov = [float(x[1]) for x in raw_rows("fred/DTB4WK.csv")[1:] if x[0].startswith("2026-11") and x[1] not in ("", ".")]
    bill = sum(nov) / len(nov) / 1200
    # par bond by hand: 10-year semiannual bond at 5.70%, repriced at 6.15% with 9 11/12 years left, plus coupon
    y0, y1, n = 0.0570, 0.0615, 2 * (10 - 1 / 12)
    price = (y0 / 2) / (y1 / 2) * (1 - (1 + y1 / 2) ** -n) + (1 + y1 / 2) ** -n
    ust = price - 1 + y0 / 12 - 0.0015 / 12
    pairs = [(r["JP"]["2008-10"], ewj), (r["JPY"]["1985-09"], jpy), (r["GBP"]["1990-05"], gbp),
             (r["JP"]["1990-01"], jp), (rf["2026-11"], bill), (r["UST10"]["1994-02"], ust)]
    return all(abs(a - b) < 1e-12 for a, b in pairs) and abs(ust + 0.0284) < 0.001


def t_gap(D):
    return faulted(D, lambda c: c.edit("fred/DGS10.csv", drop_lines(lambda l: l.startswith("1990-06"))),
                   "DGS10", "month(s) missing")


def t_stale(D):
    return faulted(D, lambda c: c.edit("fred/DEXJPUS.csv", drop_lines(lambda l: "1999-03-20" <= l[:10] <= "1999-03-31")),
                   "DEXJPUS", "stale")


def t_etf_last_day(D):
    return faulted(D, lambda c: c.edit("etf/SPY.csv", drop_lines(lambda l: l.startswith("2026-11-30"))),
                   "SPY", "last day")


def t_nonpositive(D):
    def plant(c):
        c.edit("etf/EWG.csv", lambda t: "\n".join(
            (l.rsplit(",", 2)[0] + ",0.000000," + l.rsplit(",", 1)[1]) if l.startswith("2010-06-15") else l
            for l in t.splitlines()) + "\n")
    return faulted(D, plant, "EWG", "bad adjusted close")


def t_large_unconfirmed(D):
    def plant(c):
        def dbl(t):
            out = []
            for l in t.splitlines():
                p = l.split(",")
                if p[0] >= "2010-06-01" and p[0] != "date":
                    p[2] = f"{2 * float(p[2]):.6f}"
                out.append(",".join(p))
            return "\n".join(out) + "\n"
        c.edit("etf/IEF.csv", dbl)
    return faulted(D, plant, "UST10", "no source can confirm")


def t_large_confirm_needed(D):
    """UK 1975-01 (+54.9%) stands only on the OECD index; flatten the index and it must fail."""
    def plant(c):
        c.edit("fred/SPASTT01GBM661N.csv", lambda t: "\n".join(
            ("1975-02-01," + [x for x in t.splitlines() if x.startswith("1974-12-01")][0].split(",")[1])
            if l.startswith("1975-02-01") else l for l in t.splitlines()) + "\n")
    return faulted(D, plant, "UK", "not confirmed")


def t_french_missing_code(D):
    def plant(c):
        c.edit_zip_member("french/F-F_International_Countries.zip", "Japan.Dat", lambda t: "\n".join(
            re.sub(r"^(198001\s+)(-?[\d.]+)", r"\g<1>-99.99", l) for l in t.splitlines()) + "\n")
    return faulted(D, plant, "Japan", "missing-value code")


def t_splice_shift(D):
    """A proxy a month off: Japan's French returns from 1990 written one row late. The splice check must catch it."""
    def shift(t):
        lines = t.splitlines()
        idx, prev = [], None
        for i, l in enumerate(lines):
            m = re.match(r"^(\d{6})(\s.*)$", l)
            if m:
                if prev and m.group(1) <= prev:
                    break
                prev = m.group(1)
                if m.group(1) >= "199001":
                    idx.append(i)
        tails = [lines[i][6:] for i in idx]
        for j, i in enumerate(idx[1:], 1):
            lines[i] = lines[i][:6] + tails[j - 1]
        return "\n".join(lines) + "\n"
    return faulted(D, lambda c: c.edit_zip_member("french/F-F_International_Countries.zip", "Japan.Dat", shift),
                   "JP", "splice check failed")


def t_html(D):
    return faulted(D, lambda c: c.edit("fred/DEXCAUS.csv", lambda t: "<!DOCTYPE html><html><body>Not found</body>"
                                       "</html>\n" + t), "DEXCAUS", "HTML")


def t_wrong_series(D):
    """A file of another series under this series' name: the typed header field must catch it."""
    return faulted(D, lambda c: c.edit("fred/DEXCAUS.csv", lambda t: (DATA / "fred" / "DEXSZUS.csv").read_text()),
                   "DEXCAUS", "header")


def t_coverage(D):
    def plant(c):
        c.edit_zip_member("french/F-F_Research_Data_Factors_CSV.zip", "F-F_Research_Data_Factors.csv",
                          drop_lines(lambda l: l[:6].isdigit() and "197501" <= l[:6] <= "197912"))
    return faulted(D, plant, "US", "expected months missing")


def t_bills_range(D):
    def plant(c):
        c.edit("fred/DTB4WK.csv", lambda t: "\n".join(
            (l.split(",")[0] + ",300.0") if l.startswith("2026-11") and not l.endswith(",") else l
            for l in t.splitlines()) + "\n")
    return faulted(D, plant, "bills", "outside")


def t_carry_rule(D):
    """A missing month of AUD's foreign rate inside 1975-01 .. the trust's start turns carry off for AUD."""
    c = Copy(D)
    try:
        c.edit("fred/IR3TIB01AUM156N.csv", drop_lines(lambda l: l.startswith("1980-03")))
        ms, r, rf, meta = D.load_panel()
        note = meta["AUD"]["carry"]
        spot = raw_value("fred/DEXUSAL.csv", "1990-05-31") / raw_value("fred/DEXUSAL.csv", "1990-04-30") - 1
        return note["carry"] is False and note["first_missing"] == "1980-03" and \
            abs(r["AUD"]["1990-05"] - (spot - 0.004 / 12)) < 1e-12
    finally:
        c.close()
        D.DATA = DATA


# ----------------------------------------------------------------------- S12 rates (PREREG section 11, 2026-12-15)
def raw_bey(d):
    return 100 * 365 * (d / 100) / (360 - 91 * (d / 100))


def raw_month(rel, month):
    """Raw (day, value) rows of a month, missing values dropped, computed here without data_m1's parsers."""
    return [(r[0], float(r[1])) for r in raw_rows(rel)[1:] if r[0][:7] == month and r[1] not in ("", ".")]


def rates_defect(D, *must):
    try:
        D.load_rates()
    except D.InputDefect as e:
        return all(m in str(e) for m in must)
    return False


def rates_faulted(D, plant, *must):
    c = Copy(D)
    try:
        plant(c)
        return rates_defect(D, *must)
    finally:
        c.close()
        D.DATA = DATA


def t_rates_hand(D):
    """S12 inputs against raw lines: month-end and month-mean DTB3 bond-equivalent yields, DGS10, a foreign rate."""
    r, meta = D.load_rates()
    ok = True
    for m in ("1981-06", "2008-12", "2023-06", "2026-11"):
        rows = raw_month("fred/DTB3.csv", m)
        ok &= abs(r["us3m_end"][m] - raw_bey(rows[-1][1])) < 1e-12
        ok &= abs(r["us3m_avg"][m] - sum(raw_bey(v) for _, v in rows) / len(rows)) < 1e-12
        ok &= r["us10y_end"][m] == raw_month("fred/DGS10.csv", m)[-1][1]
    ok &= r["GBP"]["1990-05"] == raw_value("fred/IR3TIB01GBM156N.csv", "1990-05-01")
    ok &= all(len(r[k]) == 623 for k in ("us3m_end", "us3m_avg", "us10y_end"))
    ok &= meta["GBP"]["last"] == "2026-01" and meta["JPY"]["first"] == "2002-04" and meta["CHF"]["first"] == "1999-07"
    return ok


def t_rates_thin(D):
    """A month of DTB3 with fewer than 15 days is a defect (no average from a thin month)."""
    def plant(c):
        keep = [d for d, _ in raw_month("fred/DTB3.csv", "1990-05")][-10:]
        c.edit("fred/DTB3.csv", drop_lines(lambda l: l.startswith("1990-05") and l.split(",")[0] not in keep))
    return rates_faulted(D, plant, "DTB3", "fewer than 15 days")


def t_rates_range(D):
    def plant(c):
        c.edit("fred/DTB3.csv", lambda t: "\n".join(
            (l.split(",")[0] + ",300.0") if l.startswith("2000-03-1") and not l.endswith(",") else l
            for l in t.splitlines()) + "\n")
    return rates_faulted(D, plant, "DTB3", "outside")


TESTS = {f.__name__: f for f in [t_clean, t_hand_values, t_gap, t_stale, t_etf_last_day, t_nonpositive,
                                 t_large_unconfirmed, t_large_confirm_needed, t_french_missing_code, t_splice_shift, t_html,
                                 t_wrong_series, t_coverage, t_bills_range, t_carry_rule,
                                 t_rates_hand, t_rates_thin, t_rates_range]}

FAULTS = [
    ("splice a month off: proxy lagged", "        return french_country(spec[1]), None\n",
     "        return {next_month(m): v for m, v in french_country(spec[1]).items()}, None\n", "t_clean"),
    ("fee added instead of subtracted", "r[m] = p[m] - fee / 12", "r[m] = p[m] + fee / 12", "t_hand_values"),
    ("currency quote not inverted", "(1 / v if invert else v)", "(v if invert else 1 / v)", "t_clean"),
    ("carry dropped", "return {m: r + rate_m[m] / 1200 for m", "return {m: r for m", "t_hand_values"),
    ("carry rate in percent per month", "return {m: r + rate_m[m] / 1200 for m", "return {m: r + rate_m[m] / 12 for m",
     None),
    ("stale check off", "if (date.fromisoformat(month_end(m)) - date.fromisoformat(d)).days > STALE_DAYS:",
     "if (date.fromisoformat(month_end(m)) - date.fromisoformat(d)).days > 999:", "t_stale"),
    ("gap check off", "    if gaps:\n", "    if False:\n", "t_gap"),
    ("unconfirmed large month accepted", "if not (c * r > 0 and abs(c) > abs(r) / 2):", "if False:",
     "t_large_confirm_needed"),
    ("large-month check off", "big = {m: v for m, v in r.items() if abs(v) > MAX_ABS_RET}", "big = {}",
     "t_large_unconfirmed"),
    ("typed header check off", 'if rows[0] != ["observation_date", sid]:', "if False:", "t_wrong_series"),
    ("HTML check off", 'if b"<html" in head or b"<!doctype" in head:', "if False:", "t_html"),
    ("French missing-value code accepted", "if v <= -99.0:", "if False:", "t_french_missing_code"),
    ("bills yield not divided by 12", "rf[m] = sum(by[m]) / len(by[m]) / 1200", "rf[m] = sum(by[m]) / len(by[m]) / 100",
     None),
    ("values after the window read", "if d <= LAST_DAY:", "if True:", "t_clean"),
    ("ETF last-day check off", "if days[-1] != LAST_DAY:", "if False:", "t_etf_last_day"),
    ("coverage check off", "        if missing:\n            raise InputDefect(f\"{name}: {len(missing)} of",
     "        if False:\n            raise InputDefect(f\"{name}: {len(missing)} of", "t_coverage"),
    ("carry rule ignores a missing rate month", "        if missing:\n            note = {\"carry\": False",
     "        if False:\n            note = {\"carry\": False", "t_carry_rule"),
    ("ETF takes over a month late", "etf_first = min(e) ", "etf_first = next_month(min(e)) ", None),
    ("bill discount rate not converted", "return 100 * 365 * x / (360 - 91 * x)", "return d", "t_rates_hand"),
    ("US average taken from month-ends", '"us3m_avg": {m: sum(by[m]) / len(by[m]) for m in need}',
     '"us3m_avg": {m: end[m] for m in need}', "t_rates_hand"),
    ("thin-month check off", "    if thin:\n", "    if False:\n", "t_rates_thin"),
    ("rate range check off", "if not (RATE_RANGE[0] <= v <= RATE_RANGE[1]):", "if False:", "t_rates_range"),
    ("splice check off", "if not (c0 >= MIN_SPLICE_CORR and c0 > lagged[-1] and c0 > lagged[1]):", "if False:",
     "t_splice_shift"),
]


def run_tests(D):
    res = {}
    for name, f in TESTS.items():
        try:
            res[name] = bool(f(D))
        except Exception as e:  # a crash is a failure of that test
            res[name] = False
            res[name + "_error"] = f"{type(e).__name__}: {e}"
    return res


def main():
    global SCRATCH
    SCRATCH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir())
    bad = 0
    clean = run_tests(load(SRC, "data_clean"))
    for name in TESTS:
        ok = clean[name]
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} clean: {name}" + ("" if ok else f"  {clean.get(name + '_error', '')}"))
    for label, old, new, must in FAULTS:
        if SRC.count(old) != 1:
            print(f"FAIL fault '{label}': its line occurs {SRC.count(old)} times in data_m1.py")
            bad += 1
            continue
        res = run_tests(load(SRC.replace(old, new), "data_fault"))
        failed = [n for n in TESTS if not res[n]]
        good = bool(failed) and (must is None or must in failed)
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} fault '{label}': caught by {failed if failed else 'nothing'}"
              + ("" if must is None or must in failed else f"; {must} did not catch it"))
    print(f"{len(TESTS)} tests on the real files, {len(FAULTS)} planted code faults:",
          "all tests pass and every fault is caught" if not bad else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
