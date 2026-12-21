"""M-1 data (action plan, action 7): download once, then build the monthly panel under the content contracts of
PREREG_M1.md section 3.

    python3 -I -W ignore research/multiasset/data_m1.py --download   # once: refuses if the data folder exists
    python3 -I -W ignore research/multiasset/data_m1.py --build      # contracts, coverage, splice checks -> data_m1.json
    python3 -I -W ignore research/multiasset/data_m1.py --check      # files still match the manifest; json reproduces

Frozen at first use (CLAUDE.md rule 4): the download folder is written once and never refreshed. ETF adjusted closes
and French files are revised by their sources; a later download is a new data set and needs a dated amendment.

Ken French files are kept in data/m1_20261215/french/, which git ignores: their terms bar redistribution. Only their
sha256 is committed. The panel built from them is never written to disk; read_m1.py calls load_panel().

--build saves data_m1.json first and then exits 1 if any contract failed (CLAUDE.md rule 9).
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "m1_20261215"
OUT = HERE / "data_m1.json"

FIRST_MONTH = "1975-01"          # warm-up starts here (PREREG section 3: window 1976-01, 12 months of history)
LAST_MONTH = "2026-11"
LAST_DAY = "2026-11-30"          # last session of 2026-11 (a Monday)
STALE_DAYS = 7                   # a month-end value must be dated within 7 days of the calendar month-end
MAX_ABS_RET = 0.50
MIN_SPLICE_CORR = 0.90
MIN_SPLICE_MONTHS = 24

FRENCH = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FRENCH_FILES = {
    "F-F_Research_Data_Factors_CSV.zip": "F-F_Research_Data_Factors.csv",
    "F-F_Research_Data_Factors_daily_CSV.zip": "F-F_Research_Data_Factors_daily.csv",
    "F-F_International_Countries.zip": None,
}
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="

# registered order (PREREG section 3 table): name, class, ETF, expense ratio (OVERLAP.md, read 2026-12-14), proxy
MARKETS = [
    ("US", "equity", "SPY", 0.000945, ("french_us",)),
    ("JP", "equity", "EWJ", 0.0049, ("french_country", "Japan")),
    ("DE", "equity", "EWG", 0.0049, ("french_country", "Germany")),
    ("UK", "equity", "EWU", 0.0050, ("french_country", "UK")),
    ("FR", "equity", "EWQ", 0.0050, ("french_country", "France")),
    ("AU", "equity", "EWA", 0.0050, ("french_country", "Austrlia")),
    ("CA", "equity", "EWC", 0.0050, ("french_country", "Canada")),
    ("UST10", "bond", "IEF", 0.0015, ("par_bond", "DGS10", 10)),
    ("JPY", "currency", "FXY", 0.0040, ("fx", "DEXJPUS", True, "IR3TIB01JPM156N")),
    ("GBP", "currency", "FXB", 0.0040, ("fx", "DEXUSUK", False, "IR3TIB01GBM156N")),
    ("CHF", "currency", "FXF", 0.0040, ("fx", "DEXSZUS", True, "IR3TIB01CHM156N")),
    ("CAD", "currency", "FXC", 0.0040, ("fx", "DEXCAUS", True, "IR3TIB01CAM156N")),
    ("AUD", "currency", "FXA", 0.0040, ("fx", "DEXUSAL", False, "IR3TIB01AUM156N")),
    ("GOLD", "commodity", "IAU", 0.0025, None),   # section 3 gold rule: see GOLD_RULE
]
# The registered first month of each market (coverage is counted against these, not against zero).
EXPECTED_FIRST = {m[0]: FIRST_MONTH for m in MARKETS} | {"CA": "1977-01", "GOLD": "2005-02"}
# A month with |return| > 50% is a defect unless confirmed (PREREG change log, 2026-12-15): the same market's OECD
# share-price index (monthly average, FRED) moves the same way by more than half as much from the month before to the
# month after. Used only as a check, never for a signal or a return. Non-equity markets have no confirming source.
CONFIRM = {"US": "SPASTT01USM661N", "JP": "SPASTT01JPM661N", "DE": "SPASTT01DEM661N", "UK": "SPASTT01GBM661N",
           "FR": "SPASTT01FRM661N", "AU": "SPASTT01AUM661N", "CA": "SPASTT01CAM661N"}
FRED_SERIES = ["DGS10", "DEXJPUS", "DEXUSUK", "DEXSZUS", "DEXCAUS", "DEXUSAL", "DTB4WK",
               "IR3TIB01JPM156N", "IR3TIB01GBM156N", "IR3TIB01CHM156N", "IR3TIB01CAM156N", "IR3TIB01AUM156N",
               *CONFIRM.values(), "DTB3"]
# S12 carry (PREREG section 11 and change log 2026-12-15): DTB3 added to the folder by --download's resume mode.
CARRY_US = "DTB3"
RATE_RANGE = (-2.0, 25.0)       # percent: the contract on every rate S12 reads
ETFS = [m[2] for m in MARKETS]

# PREREG section 3, gold: the outcome of action 7's search, applied by the rule as written. Probes in DATA_M1.md.
GOLD_RULE = {
    "bundesbank_fixing": "BBEX3.D.XAU.DEM.EA.AC.C01, 1968-06-18 to 1998-12: ends 1998; no overlap with IAU (2005-02)",
    "datahub_monthly": "World Bank monthly average, not month-end: excluded by section 3",
    "overlap_between_candidates": "none: datahub is excluded, so the fixing has no candidate to be checked against",
    "outcome": "no source qualifies; gold joins in 2005-02 from IAU",
}


class InputDefect(Exception):
    pass


# --------------------------------------------------------------------------------------------------------- calendar
def months_between(a, b):
    y, m = map(int, a.split("-"))
    out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def next_month(m):
    y, mo = map(int, m.split("-"))
    return f"{y + 1}-01" if mo == 12 else f"{y}-{mo + 1:02d}"


def prev_month(m):
    y, mo = map(int, m.split("-"))
    return f"{y - 1}-12" if mo == 1 else f"{y}-{mo - 1:02d}"


def month_end(m):
    y, mo = map(int, m.split("-"))
    return (date(y + (mo == 12), mo % 12 + 1, 1) - timedelta(days=1)).isoformat()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------------------------- download
def fetch(url, tries=4):
    """curl with its default user agent: on 2026-12-15 requests got a proxy error from FRED here, and FRED gave an
    empty reply to a custom user agent."""
    import subprocess
    last = None
    for i in range(tries):
        p = subprocess.run(["curl", "-sS", "--http1.1", "-L", "-m", "120", "-w", "\n%{http_code}",
                            url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        if p.returncode == 0 and code == b"200" and body:
            return body
        last = f"curl exit {p.returncode}, HTTP {code.decode(errors='replace')}, {p.stderr.decode()[:200]}"
        time.sleep(2 ** (i + 1))  # transport is unreliable: retry, then fail loudly
    raise InputDefect(f"download failed after {tries} tries: {url}: {last}")


def etf_csv(ticker):
    import yfinance as yf
    last = None
    for i in range(4):
        try:
            h = yf.Ticker(ticker).history(start="1990-01-01", end="2026-12-01", auto_adjust=False, actions=True)
            if len(h):
                buf = io.StringIO()
                w = csv.writer(buf, lineterminator="\n")
                w.writerow(["date", "close", "adj_close", "dividends"])
                for ts, row in h.iterrows():
                    w.writerow([ts.strftime("%Y-%m-%d"), f"{row['Close']:.6f}", f"{row['Adj Close']:.6f}",
                                f"{row['Dividends']:.6f}"])
                return buf.getvalue().encode()
            last = "empty"
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
        time.sleep(2 ** (i + 1))
    raise InputDefect(f"yfinance {ticker}: failed after 4 tries: {last}")


def download():
    """Writes the folder once. If an earlier run recorded failures, fetches only the files it lacks; a file already
    saved is never fetched again."""
    files, failed = {}, []
    if DATA.exists():
        man = json.loads((DATA / "manifest.json").read_text())
        wanted = {f"french/{z}" for z in FRENCH_FILES} | {f"fred/{s}.csv" for s in FRED_SERIES} | \
                 {f"etf/{t}.csv" for t in ETFS}
        if not man["failed"] and wanted <= set(man["files"]):
            raise SystemExit(f"{DATA} is complete: data are frozen at first use. A new download needs a new folder "
                             "and a dated amendment.")
        files = man["files"]
        print(f"resuming: {len(files)} files kept; fetching only the {len(wanted - set(files))} missing")
    else:
        (DATA / "french").mkdir(parents=True)
        (DATA / "fred").mkdir()
        (DATA / "etf").mkdir()
        (DATA / "french" / ".gitignore").write_text("# Ken French data: terms bar redistribution; sha256 only\n*\n"
                                                    "!.gitignore\n")

    def save(rel, url, getter):
        if rel in files:
            return
        try:
            b = getter()
        except InputDefect as e:
            failed.append(str(e))
            return
        (DATA / rel).write_bytes(b)
        files[rel] = {"source": url, "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
                      "committed": not rel.startswith("french/")}
        (DATA / "manifest.json").write_text(json.dumps({"files": files, "failed": ["in progress"]}, indent=1) + "\n")

    for z in FRENCH_FILES:
        save(f"french/{z}", FRENCH + z, lambda z=z: fetch(FRENCH + z))
    for s in FRED_SERIES:
        save(f"fred/{s}.csv", FRED + s, lambda s=s: fetch(FRED + s))
    for t in ETFS:
        save(f"etf/{t}.csv", f"yfinance 1.8.0 Ticker('{t}').history(auto_adjust=False)", lambda t=t: etf_csv(t))
    # the manifest is saved first, failures included; then the step fails loudly
    (DATA / "manifest.json").write_text(json.dumps({"files": files, "failed": failed}, indent=1) + "\n")
    print(f"{len(files)} files saved to {DATA.relative_to(HERE.parents[1])}; {len(failed)} failed")
    for f in failed:
        print("FAILED", f)
    if failed:
        sys.exit(1)


# ---------------------------------------------------------------------------------------------------------- parsers
def check_text(rel, raw, markers):
    """Typed content contract on a raw file: it is text, not an HTML error page, and carries its required markers."""
    head = raw[:4000].lower()
    if b"<html" in head or b"<!doctype" in head:
        raise InputDefect(f"{rel}: an HTML page, not data")
    for mk in markers:
        if mk.encode() not in raw[:20000]:
            raise InputDefect(f"{rel}: required marker {mk!r} missing")


def read_zip_member(rel, member=None):
    z = zipfile.ZipFile(DATA / rel)
    names = z.namelist()
    if member is None:
        return {n: z.read(n) for n in names}
    if member not in names:
        raise InputDefect(f"{rel}: member {member} missing (has {names})")
    return z.read(member)


def french_monthly_us():
    """Monthly block of the 3-factor file: Mkt-RF and RF in percent. Returns {month: (mkt, rf)} as fractions."""
    rel = "french/F-F_Research_Data_Factors_CSV.zip"
    raw = read_zip_member(rel, "F-F_Research_Data_Factors.csv")
    check_text(rel, raw, ["Mkt-RF", "RF", "CRSP"])
    out, prev = {}, None
    for line in raw.decode("latin-1").splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) >= 5 and re.fullmatch(r"\d{6}", p[0]):
            ym = f"{p[0][:4]}-{p[0][4:]}"
            if prev and ym <= prev:
                break           # the annual block follows the monthly one
            mkt_rf, rf = float(p[1]) / 100, float(p[4]) / 100
            out[ym], prev = (mkt_rf + rf, rf), ym
    return out


def french_daily_us():
    """Daily block: {YYYY-MM-DD: (mkt, rf)} as fractions (input to the A4 core in read_m1.py)."""
    rel = "french/F-F_Research_Data_Factors_daily_CSV.zip"
    raw = read_zip_member(rel, "F-F_Research_Data_Factors_daily.csv")
    check_text(rel, raw, ["Mkt-RF", "RF", "CRSP"])
    out = {}
    for line in raw.decode("latin-1").splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) >= 5 and re.fullmatch(r"\d{8}", p[0]):
            d = f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:]}"
            out[d] = (float(p[1]) / 100 + float(p[4]) / 100, float(p[4]) / 100)
    return out


def french_country(name):
    """First block of a French country file (USD, value-weighted, dividends included), column Mkt in percent."""
    rel = "french/F-F_International_Countries.zip"
    members = read_zip_member(rel)
    key = [n for n in members if Path(n).stem.lower() == name.lower()]
    if len(key) != 1:
        raise InputDefect(f"{rel}: no single member named {name} (has {sorted(members)})")
    raw = members[key[0]]
    check_text(rel + "/" + key[0], raw, ["Dollar", "Mkt"])
    out, prev = {}, None
    for line in raw.decode("latin-1").splitlines():
        m = re.match(r"^\s*(\d{6})\s+(-?[\d.]+)", line)
        if not m:
            continue
        ym = f"{m.group(1)[:4]}-{m.group(1)[4:]}"
        if prev and ym <= prev:
            break
        v = float(m.group(2))
        if v <= -99.0:   # French's missing-value code is -99.99
            raise InputDefect(f"{rel}/{key[0]}: missing-value code {v} in {ym}")
        out[ym], prev = v / 100, ym
    return out


def fred(sid):
    """FRED CSV: the header must name the series (typed field, CLAUDE.md rule 1). Missing values are dropped."""
    rel = f"fred/{sid}.csv"
    raw = (DATA / rel).read_bytes()
    check_text(rel, raw, [])
    rows = list(csv.reader(io.StringIO(raw.decode())))
    if rows[0] != ["observation_date", sid]:
        raise InputDefect(f"{rel}: header {rows[0]}, expected ['observation_date', '{sid}']")
    out = {}
    for d, v in rows[1:]:
        if v in ("", "."):
            continue
        x = float(v)
        if not math.isfinite(x):
            raise InputDefect(f"{rel}: non-finite value on {d}")
        out[d] = x
    if not out:
        raise InputDefect(f"{rel}: no values")
    return out


def etf(t):
    rel = f"etf/{t}.csv"
    raw = (DATA / rel).read_bytes()
    check_text(rel, raw, ["date,close,adj_close"])
    px = {}
    for r in csv.DictReader(io.StringIO(raw.decode())):
        v = float(r["adj_close"]) if r["adj_close"] else float("nan")
        if not (v > 0 and math.isfinite(v)):
            raise InputDefect(f"{rel}: bad adjusted close {r['adj_close']!r} on {r['date']}")
        px[r["date"]] = v
    days = sorted(px)
    if days[-1] != LAST_DAY:
        raise InputDefect(f"{rel}: last day {days[-1]}, expected {LAST_DAY}")
    return px


def month_ends(daily, name, positive=True):
    """Last value of each calendar month. Contract: the month's last value is dated within STALE_DAYS of the
    month-end, and every month from the first to the last is present."""
    by = {}
    for d in sorted(daily):
        if d <= LAST_DAY:       # values after the window's last session are never read
            by[d[:7]] = (d, daily[d])
    ms = sorted(by)
    out = {}
    for m in ms:
        d, v = by[m]
        if (date.fromisoformat(month_end(m)) - date.fromisoformat(d)).days > STALE_DAYS:
            if m == ms[0]:
                continue        # a series that starts late in its first month has no month-end there
            raise InputDefect(f"{name}: month-end value for {m} is stale (last dated {d})")
        if positive and not v > 0:
            raise InputDefect(f"{name}: non-positive month-end value {v} in {m}")
        out[m] = v
    gaps = [m for m in months_between(min(out), max(out)) if m not in out]
    if gaps:
        raise InputDefect(f"{name}: {len(gaps)} month(s) missing, first {gaps[:3]}")
    return out


def rets(levels):
    ms = sorted(levels)
    return {b: levels[b] / levels[a] - 1 for a, b in zip(ms, ms[1:])}


def bond_return(y0, y1, maturity):
    """Par bond bought at yield y0 (coupon y0, semiannual), repriced a month later at y1, plus a month of coupon."""
    n = 2 * (maturity - 1 / 12)
    price = (y0 / 2) / (y1 / 2) * (1 - (1 + y1 / 2) ** -n) + (1 + y1 / 2) ** -n if y1 > 0 else 1 + y0 / 2 * n
    return price - 1 + y0 / 12


# ------------------------------------------------------------------------------------------------------------ panel
def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def proxy_returns(spec, fee, etf_first, notes):
    """Monthly total return of a market's proxy, before the fee. Returns (returns, carry_note)."""
    kind = spec[0]
    if kind == "french_us":
        return {m: v[0] for m, v in french_monthly_us().items()}, None
    if kind == "french_country":
        return french_country(spec[1]), None
    if kind == "par_bond":
        y = month_ends(fred(spec[1]), spec[1])
        ms = sorted(y)
        return {b: bond_return(y[a] / 100, y[b] / 100, spec[2]) for a, b in zip(ms, ms[1:])}, None
    if kind == "fx":
        sid, invert, rate_id = spec[1], spec[2], spec[3]
        lv = month_ends(fred(sid), sid)
        spot = rets({m: (1 / v if invert else v) for m, v in lv.items()})
        rate = fred(rate_id)
        rate_m = {d[:7]: v for d, v in rate.items()}
        need = months_between(FIRST_MONTH, prev_month(etf_first))   # 1975-01 .. the month before the trust's first
        missing = [m for m in need if m not in rate_m]
        if missing:
            note = {"carry": False, "rate_series": rate_id, "rate_first": min(rate_m), "rate_last": max(rate_m),
                    "missing_months": len(missing), "first_missing": missing[0],
                    "rule": "spot only for the whole proxy history (PREREG section 3)"}
            return spot, note
        note = {"carry": True, "rate_series": rate_id, "rate_first": min(rate_m), "rate_last": max(rate_m),
                "rule": "spot + the month's foreign 3-month rate / 1200 (same convention as DTB4WK bills)"}
        return {m: r + rate_m[m] / 1200 for m, r in spot.items() if m in rate_m}, note
    raise ValueError(kind)


def load_panel():
    """The M-1 monthly panel. Returns (months, returns {market: {month: r}}, rf {month: r}, meta).

    Each market's return is the proxy's (minus the ETF's fee / 12) before the ETF's first full month and the ETF's
    adjusted-close return from then on. Months run from the market's registered first month to LAST_MONTH."""
    months = months_between(FIRST_MONTH, LAST_MONTH)
    out, meta = {}, {}
    for name, cls, tk, fee, spec in MARKETS:
        px = month_ends(etf(tk), tk)
        e = rets(px)
        etf_first = min(e)              # the first full month: the month after the first price's month
        r, note = {}, None
        if spec is not None:
            p, note = proxy_returns(spec, fee, etf_first, meta)
            for m in months:
                if m < etf_first and m in p:
                    r[m] = p[m] - fee / 12
        for m in months:
            if m >= etf_first and m in e:
                r[m] = e[m]
        exp = months_between(EXPECTED_FIRST[name], LAST_MONTH)
        missing = [m for m in exp if m not in r]
        extra = [m for m in r if m < EXPECTED_FIRST[name]]
        for m in extra:
            del r[m]
        if missing:
            raise InputDefect(f"{name}: {len(missing)} of {len(exp)} expected months missing, first {missing[:3]}")
        if not all(math.isfinite(v) and v > -1 for v in r.values()):
            raise InputDefect(f"{name}: a non-finite return or one of -100% or less")
        big = {m: v for m, v in r.items() if abs(v) > MAX_ABS_RET}
        confirmed = {m: confirm_large(name, m, v) for m, v in sorted(big.items())}
        meta_ov = None if spec is None else splice_check(name, p, e, [m for m in sorted(p) if m in e])
        out[name] = r
        meta[name] = {"class": cls, "etf": tk, "fee": fee, "first_month": min(r), "etf_first_month": etf_first,
                      "proxy": None if spec is None else spec[0], "proxy_months": sum(m < etf_first for m in r),
                      "etf_months": sum(m >= etf_first for m in r), "carry": note, "splice": meta_ov,
                      "large_months_confirmed": confirmed}
    rf, rf_meta = bills(months)
    cells = sum(len(v) for v in out.values())
    expected = sum(len(months_between(EXPECTED_FIRST[n], LAST_MONTH)) for n in out)
    if cells != expected or len(out) != len(MARKETS):
        raise InputDefect(f"coverage: {cells} market-months for {len(out)} markets, expected {expected} for "
                          f"{len(MARKETS)}")
    meta["_coverage"] = {"market_months": cells, "expected": expected, "markets": len(out)}
    meta["_bills"] = rf_meta
    return months, out, rf, meta


def confirm_large(name, m, r):
    """A month with |return| > 50% stands only if an independent source confirms it (see CONFIRM)."""
    if name not in CONFIRM:
        raise InputDefect(f"{name}: |return| {r:+.3f} in {m} exceeds {MAX_ABS_RET:.0%} and no source can confirm it")
    lv = {d[:7]: v for d, v in fred(CONFIRM[name]).items()}
    a, b = prev_month(m), next_month(m)
    if a not in lv or b not in lv:
        raise InputDefect(f"{name}: |return| {r:+.3f} in {m}: {CONFIRM[name]} lacks {a} or {b}")
    c = lv[b] / lv[a] - 1
    if not (c * r > 0 and abs(c) > abs(r) / 2):
        raise InputDefect(f"{name}: |return| {r:+.3f} in {m} not confirmed: {CONFIRM[name]} {a} to {b} is {c:+.3f}")
    return {"return": round(r, 4), "source": CONFIRM[name], "from": a, "to": b, "source_change": round(c, 4)}


def splice_check(name, proxy, etf_r, overlap):
    """The proxy and the ETF must move together in the same month: correlation >= 0.90 at lag 0, and higher at lag
    0 than with the proxy shifted a month either way. A splice a month off fails this."""
    if len(overlap) < MIN_SPLICE_MONTHS:
        raise InputDefect(f"{name}: proxy and ETF overlap {len(overlap)} months, fewer than {MIN_SPLICE_MONTHS}")
    c0 = corr([proxy[m] for m in overlap], [etf_r[m] for m in overlap])
    lagged = {}
    for k in (-1, 1):
        pairs = []
        for m in overlap:
            shifted = next_month(m) if k == 1 else prev_month(m)
            if shifted in proxy:
                pairs.append((proxy[shifted], etf_r[m]))
        lagged[k] = corr([a for a, _ in pairs], [b for _, b in pairs])
    if not (c0 >= MIN_SPLICE_CORR and c0 > lagged[-1] and c0 > lagged[1]):
        raise InputDefect(f"{name}: splice check failed: corr lag0 {c0:.3f}, proxy one month earlier "
                          f"{lagged[-1]:.3f}, later {lagged[1]:.3f}")
    return {"overlap_months": len(overlap), "first": overlap[0], "last": overlap[-1], "corr": round(c0, 4),
            "corr_proxy_month_earlier": round(lagged[-1], 4), "corr_proxy_month_later": round(lagged[1], 4)}


def bills(months):
    """French RF to its last month, then the month's average DTB4WK / 1200 (PREREG section 3)."""
    fr = {m: v[1] for m, v in french_monthly_us().items()}
    last_fr = max(fr)
    tb = fred("DTB4WK")
    by = {}
    for d, v in tb.items():
        by.setdefault(d[:7], []).append(v)
    rf, used = {}, []
    for m in months:
        if m <= last_fr:
            rf[m] = fr[m]
        elif m in by and len(by[m]) >= 15:
            rf[m] = sum(by[m]) / len(by[m]) / 1200
            used.append(m)
        else:
            raise InputDefect(f"bills: no French RF and fewer than 15 DTB4WK days in {m}")
        if not (-0.001 <= rf[m] <= 0.02):
            raise InputDefect(f"bills: {m} monthly bill return {rf[m]} outside [-0.1%, 2%]")
    return rf, {"french_rf_last": last_fr, "dtb4wk_months": used}


# ------------------------------------------------------------------------------------------------------------ rates
def bey(d):
    """3-month bill discount rate (percent) to a bond-equivalent yield (percent): 365 d / (360 - 91 d)."""
    x = d / 100
    return 100 * 365 * x / (360 - 91 * x)


def in_range(name, vals):
    for k, v in vals.items():
        if not (RATE_RANGE[0] <= v <= RATE_RANGE[1]):
            raise InputDefect(f"{name}: rate {v} on {k} outside {RATE_RANGE}")


def load_rates():
    """S12's inputs (PREREG section 11). Returns ({series: {month: percent}}, meta).

    us3m_end: DTB3 bond-equivalent yield on the month's last session; us3m_avg: mean of the month's daily DTB3
    bond-equivalent yields (at least 15 days); us10y_end: DGS10 on the month's last session; foreign: each
    currency's IR3TIB01 value as published (a monthly average). No lag is applied here: read_m1 applies it."""
    dtb3 = fred(CARRY_US)
    in_range(CARRY_US, dtb3)
    daily = {d: bey(v) for d, v in dtb3.items()}
    need = months_between(FIRST_MONTH, LAST_MONTH)
    end = month_ends(daily, CARRY_US, positive=False)
    by = {}
    for d, v in daily.items():
        if d[:7] <= LAST_MONTH:
            by.setdefault(d[:7], []).append(v)
    thin = [m for m in need if len(by.get(m, [])) < 15]
    if thin:
        raise InputDefect(f"{CARRY_US}: fewer than 15 days in {len(thin)} month(s), first {thin[:3]}")
    missing = [m for m in need if m not in end]
    if missing:
        raise InputDefect(f"{CARRY_US}: no month-end in {len(missing)} month(s), first {missing[:3]}")
    ten = month_ends(fred("DGS10"), "DGS10")
    in_range("DGS10", ten)
    out = {"us3m_end": {m: end[m] for m in need}, "us3m_avg": {m: sum(by[m]) / len(by[m]) for m in need},
           "us10y_end": {m: ten[m] for m in need}}
    meta = {"us": {"series": CARRY_US, "months": len(need), "convention": "bond-equivalent 365d/(360-91d)"}}
    for name, _, _, _, spec in MARKETS:
        if spec and spec[0] == "fx":
            rid = spec[3]
            raw = fred(rid)
            in_range(rid, raw)
            vals = {d[:7]: v for d, v in raw.items() if d[:7] <= LAST_MONTH}
            ms = sorted(vals)
            gaps = [m for m in months_between(ms[0], ms[-1]) if m not in vals]
            out[name] = vals
            meta[name] = {"series": rid, "first": ms[0], "last": ms[-1], "months": len(ms), "gaps": len(gaps)}
    return out, meta


# ------------------------------------------------------------------------------------------------------------ build
def build():
    man = json.loads((DATA / "manifest.json").read_text())
    res = {"data_folder": str(DATA.relative_to(HERE.parents[1])), "manifest_sha256": sha(DATA / "manifest.json"),
           "files": len(man["files"]), "download_failures": man["failed"], "defects": [], "gold_rule": GOLD_RULE}
    bad = list(man["failed"])
    for rel, f in man["files"].items():
        if sha(DATA / rel) != f["sha256"]:
            bad.append(f"{rel}: sha256 differs from the manifest")
    try:
        months, r, rf, meta = load_panel()
        res["panel"] = {"first_month": months[0], "last_month": months[-1], "months": len(months),
                        "markets": {k: v for k, v in meta.items() if not k.startswith("_")},
                        "coverage": meta["_coverage"], "bills": meta["_bills"]}
    except InputDefect as e:
        bad.append(str(e))
    try:
        d = french_daily_us()
        days = sorted(d)
        res["french_daily"] = {"first_day": days[0], "last_day": days[-1], "sessions": len(days),
                               "covers_window_end": days[-1] >= LAST_DAY}
        mu = french_monthly_us()
        res["french_monthly"] = {"first_month": min(mu), "last_month": max(mu)}
        res["french_countries_last_month"] = {n: max(french_country(s[1]))
                                              for n, _, _, _, s in MARKETS if s and s[0] == "french_country"}
    except InputDefect as e:
        bad.append(str(e))
    try:
        res["rates"] = load_rates()[1]
    except InputDefect as e:
        bad.append(str(e))
    res["defects"] = bad
    res["status"] = "ok" if not bad else "input_defect"
    OUT.write_text(json.dumps(res, indent=1, sort_keys=False) + "\n")   # saved first
    print(json.dumps({k: res[k] for k in ("status", "defects")}, indent=1))
    if bad:
        sys.exit(1)


def check():
    old = OUT.read_text()
    build_ok = True
    try:
        build()
    except SystemExit as e:
        build_ok = e.code in (0, None)
    new = OUT.read_text()
    if new != old:
        OUT.write_text(old)
        print("FAIL: data_m1.json differs from a fresh build")
        sys.exit(1)
    print("data_m1.json reproduces from the frozen files" + ("" if build_ok else " (with its recorded defects)"))
    sys.exit(0 if build_ok else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--download", action="store_true")
    g.add_argument("--build", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    download() if a.download else build() if a.build else check()
