"""Hand check of the M-1 dry run (PREREG section 13, item 7; action 16): 20 targets recomputed from the source files.

    python3 -I -W ignore research/multiasset/dry_check_m1.py

Written independently of data_m1.py and read_m1.py: it imports neither, and uses no pandas. It reads the raw French
zip lines and FRED CSV rows, builds month-end levels and monthly returns, the score, the EWMA volatility and the
class budget, and compares 20 targets with DRY_M1.json. Pass: every target within 1e-6 and every score within
5e-5 (DRY_M1.json rounds targets to 6 decimals and scores to 4). The comparison is saved first; the script exits 1
on a failure. No return is printed or saved.
"""
import csv
import json
import math
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = HERE / "data" / "m1_20261215"
DRY = ROOT / "reports" / "research" / "multiasset" / "DRY_M1.json"
OUT = HERE / "dry_check_m1.json"

FIRST, LAST = "1975-01", "1978-12"
FEES = {"US": 0.000945, "JP": 0.0049, "DE": 0.0049, "UK": 0.005, "FR": 0.005, "AU": 0.005, "CA": 0.005,
        "UST10": 0.0015, "JPY": 0.004, "GBP": 0.004, "CHF": 0.004, "CAD": 0.004, "AUD": 0.004}
CLASS = {**{m: "equity" for m in ("US", "JP", "DE", "UK", "FR", "AU", "CA")}, "UST10": "bond",
         **{m: "currency" for m in ("JPY", "GBP", "CHF", "CAD", "AUD")}}
RHO = {"equity": 0.37, "bond": 0.38, "currency": 0.10}
FX = {"JPY": ("DEXJPUS", True, None), "GBP": ("DEXUSUK", False, "IR3TIB01GBM156N"),
      "CHF": ("DEXSZUS", True, None), "CAD": ("DEXCAUS", True, "IR3TIB01CAM156N"),
      "AUD": ("DEXUSAL", False, "IR3TIB01AUM156N")}
COUNTRY = {"JP": "Japan.Dat", "DE": "Germany.Dat", "UK": "UK.Dat", "FR": "France.Dat", "AU": "Austrlia.Dat",
           "CA": "Canada.Dat"}
CHECKS = [("US", "1976-03"), ("JP", "1976-06"), ("DE", "1976-12"), ("UK", "1977-03"), ("FR", "1977-06"),
          ("AU", "1977-09"), ("CA", "1977-12"), ("CA", "1978-06"), ("UST10", "1976-01"), ("UST10", "1978-12"),
          ("JPY", "1976-09"), ("JPY", "1978-10"), ("GBP", "1977-01"), ("GBP", "1978-03"), ("CHF", "1977-11"),
          ("CHF", "1978-09"), ("CAD", "1976-04"), ("CAD", "1978-02"), ("AUD", "1977-05"), ("AUD", "1978-12")]


def months(a, b):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def french_lines(zname, member):
    text = zipfile.ZipFile(D / "french" / zname).read(member).decode("latin-1")
    return text.splitlines()


def first_block(lines, sep):
    out, prev = {}, None
    for l in lines:
        p = [x.strip() for x in (l.split(",") if sep == "," else l.split())]
        if len(p) >= 2 and len(p[0]) == 6 and p[0].isdigit():
            ym = p[0][:4] + "-" + p[0][4:]
            if prev and ym <= prev:
                break
            out[ym], prev = p, ym
    return out


def fred_rows(sid):
    rows = list(csv.reader(open(D / "fred" / f"{sid}.csv")))
    assert rows[0] == ["observation_date", sid], rows[0]
    return [(d, float(v)) for d, v in rows[1:] if v not in ("", ".")]


def month_end(sid):
    last = {}
    for d, v in fred_rows(sid):
        last[d[:7]] = v            # rows are in date order: the last one of each month stays
    return last


def total_returns():
    ff = first_block(french_lines("F-F_Research_Data_Factors_CSV.zip", "F-F_Research_Data_Factors.csv"), ",")
    rf = {m: float(ff[m][4]) / 100 for m in months(FIRST, LAST)}
    r = {"US": {m: (float(ff[m][1]) + float(ff[m][4])) / 100 for m in months(FIRST, LAST)}}
    for k, f in COUNTRY.items():
        blk = first_block(french_lines("F-F_International_Countries.zip", f), " ")
        r[k] = {m: float(blk[m][1]) / 100 for m in months(FIRST, LAST) if m in blk}
    y = month_end("DGS10")
    r["UST10"] = {}
    for m in months(FIRST, LAST):
        prev = months("1974-12", m)[-2]
        y0, y1, n = y[prev] / 100, y[m] / 100, 2 * (10 - 1 / 12)
        price = (y0 / 2) / (y1 / 2) * (1 - (1 + y1 / 2) ** -n) + (1 + y1 / 2) ** -n
        r["UST10"][m] = price - 1 + y0 / 12
    for k, (sid, inv, rate) in FX.items():
        lv = month_end(sid)
        rt = {d[:7]: v for d, v in fred_rows(rate)} if rate else {}
        r[k] = {}
        for m in months(FIRST, LAST):
            prev = months("1974-12", m)[-2]
            a, b = (1 / lv[prev], 1 / lv[m]) if inv else (lv[prev], lv[m])
            r[k][m] = b / a - 1 + (rt[m] / 1200 if rate else 0.0)
    for k in r:
        r[k] = {m: v - FEES[k] / 12 for m, v in r[k].items()}
    return r, rf


def sign(v):
    return (v > 0) - (v < 0)


def target(r, rf, mkt, t):
    ms = months(FIRST, t)
    present = [k for k in r if sum(1 for m in ms if m in r[k]) >= 12]
    xs = [r[mkt][m] - rf[m] for m in ms if m in r[mkt]]
    score = (sign(xs[-1]) + sign(sum(xs[-3:])) + sign(sum(xs[-12:]))) / 3
    a = 1 / 13
    w = [(1 - a) ** i for i in range(len(xs))]
    vol = math.sqrt(12 * sum(wi * x * x for wi, x in zip(w, reversed(xs))) / sum(w))
    classes = sorted({CLASS[k] for k in present})
    C = len(classes)
    scale = 0.015 / math.sqrt(C + C * (C - 1) * 0.14)
    n = sum(1 for k in present if CLASS[k] == CLASS[mkt])
    rc = 1 / math.sqrt(n * (1 + (n - 1) * RHO[CLASS[mkt]]))
    return {"score": score, "vol": vol, "classes": C, "n_in_class": n, "target": score * scale * rc / vol}


def main():
    r, rf = total_returns()
    dry = json.loads(DRY.read_text())
    rows, bad = [], 0
    for mkt, t in CHECKS:
        h = target(r, rf, mkt, t)
        got = dry["target"][t][mkt]
        ok = abs(h["target"] - got) < 1e-6 and abs(h["score"] - dry["score"][t][mkt]) < 5e-5   # DRY_M1.json rounds scores to 4 decimals
        bad += not ok
        rows.append({"market": mkt, "month_end": t, "score": h["score"], "vol": round(h["vol"], 6),
                     "classes": h["classes"], "n_in_class": h["n_in_class"], "target_hand": round(h["target"], 8),
                     "target_dry": got, "diff": h["target"] - got, "pass": ok})
    res = {"checks": len(rows), "failed": bad, "rows": rows, "tolerance": 1e-6}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    for x in rows:
        print(f"{x['market']:6s} {x['month_end']}  score {x['score']:+.3f}  vol {x['vol']:.4f}  "
              f"hand {x['target_hand']:+.6f}  dry {x['target_dry']:+.6f}  {'ok' if x['pass'] else 'FAIL'}")
    print(f"{len(rows)} targets checked by hand, {bad} failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
