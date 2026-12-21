"""Currency trusts' spreads (PREREG_M1 section 13, item 5; rule in the change log, 2026-12-15).

    python3 -I -W ignore research/multiasset/spreads_m1.py --download   # once: freezes the raw answers
    python3 -I -W ignore research/multiasset/spreads_m1.py --build      # contract + SPREADS_M1.json; exit 1 on a defect

Source: Invesco's data service, the `priceListing` record its product pages render; field `medianBidAskSpread`
(percent), dated by `effectiveDate`. Identity check: `closingPrice` within 0.1% of Yahoo's unadjusted close for the
same ticker and day. L = max(2 bp, spread / 2 + 1 bp), as power_m1.l_cost. A trust that fails keeps 5 bp.
"""
import argparse
import csv
import hashlib
import io
import json
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / "data" / "spreads_20261215"
OUT = ROOT / "reports" / "research" / "multiasset" / "SPREADS_M1.json"
TRUSTS = ("FXY", "FXB", "FXF", "FXC", "FXA")
API = ("https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/{t}/prices?idType=ticker"
       "&variationType=priceListing&productType=ETF&productSubType=ETF-Non-40%20Act")
MAX_AGE_DAYS = 7
PRICE_TOL = 0.001
UNREAD_COST = 0.0005


class Defect(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def get(url):
    last = None
    for _ in range(2):                                   # one retry (CLAUDE.md rule 7)
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=30) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = f"{type(e).__name__}: {e}"
    raise Defect(f"{url}: {last}")


def yahoo_csv(t):
    import yfinance as yf
    h = yf.Ticker(t).history(start="2026-11-30", end="2026-12-16", auto_adjust=False)
    if h.empty:
        raise Defect(f"yahoo {t}: no rows")
    buf = io.StringIO()
    buf.write("date,close\n")
    for d, row in h.iterrows():
        buf.write(f"{d.date().isoformat()},{float(row['Close'])!r}\n")
    return buf.getvalue().encode()


def download():
    if DATA.exists():
        raise SystemExit(f"{DATA} exists: frozen at first use. A new read needs a new folder and a dated amendment.")
    DATA.mkdir(parents=True)
    files, failed = {}, []
    for t in TRUSTS:
        for rel, src, fn in ((f"invesco/{t}.json", API.format(t=t), lambda t=t: get(API.format(t=t))),
                             (f"yahoo/{t}.csv", f"yfinance 1.8.0 Ticker('{t}').history(auto_adjust=False)",
                              lambda t=t: yahoo_csv(t))):
            try:
                b = fn()
            except Defect as e:
                failed.append(str(e))
                continue
            (DATA / rel).parent.mkdir(exist_ok=True)
            (DATA / rel).write_bytes(b)
            files[rel] = {"source": src, "bytes": len(b), "sha256": sha(b),
                          "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    (DATA / "manifest.json").write_text(json.dumps({"files": files, "failed": failed}, indent=1) + "\n")
    print(f"{len(files)} files saved; {len(failed)} failed")
    if failed:
        sys.exit(1)


def l_cost(spread_pct):
    return max(0.0002, spread_pct / 100 / 2 + 0.0001)


def check_trust(t, raw, yahoo_raw, read_day):
    """Contract on one trust (change log 2026-12-15, point 3). Returns the record, or raises Defect."""
    if raw.lstrip()[:1] != b"{":
        raise Defect(f"{t}: not a JSON object")
    p = json.loads(raw)
    for k in ("effectiveDate", "medianBidAskSpread", "closingPrice"):
        if k not in p or p[k] is None:
            raise Defect(f"{t}: typed field {k} missing")
    day = date.fromisoformat(p["effectiveDate"])
    if not 0 <= (read_day - day).days <= MAX_AGE_DAYS:
        raise Defect(f"{t}: effectiveDate {day} not within {MAX_AGE_DAYS} days of the read ({read_day})")
    s = p["medianBidAskSpread"]
    if isinstance(s, bool) or not isinstance(s, (int, float)) or not 0 <= s <= 1:
        raise Defect(f"{t}: medianBidAskSpread {s!r} not a percent in [0, 1]")
    try:
        closes = {r["date"]: float(r["close"]) for r in csv.DictReader(io.StringIO(yahoo_raw.decode()))}
    except (KeyError, ValueError) as e:
        raise Defect(f"{t}: Yahoo file not date,close numbers ({e})")
    if p["effectiveDate"] not in closes:
        raise Defect(f"{t}: no Yahoo close on {p['effectiveDate']}")
    y = closes[p["effectiveDate"]]
    gap = abs(float(p["closingPrice"]) / y - 1)
    if gap > PRICE_TOL:
        raise Defect(f"{t}: closingPrice {p['closingPrice']} vs Yahoo {y} ({gap:.4%}): not this fund's answer")
    return {"spread_pct": s, "effective_date": p["effectiveDate"], "closing_price": p["closingPrice"],
            "yahoo_close": y, "price_gap": round(gap, 6), "l_cost": l_cost(s)}


def build(data=DATA, out=OUT):
    man = json.loads((data / "manifest.json").read_text())
    read_day = min(date.fromisoformat(f["retrieved_utc"][:10]) for f in man["files"].values())
    res = {"source": "Invesco priceListing.medianBidAskSpread (window not stated by the issuer)",
           "rule": "L = max(2 bp, spread/2 + 1 bp); a trust that fails its contract keeps 5 bp",
           "manifest_sha256": sha((data / "manifest.json").read_bytes()), "download_failures": man["failed"],
           "trusts": {}, "defects": list(man["failed"])}
    for t in TRUSTS:
        try:
            raws = {}
            for rel in (f"invesco/{t}.json", f"yahoo/{t}.csv"):
                if rel not in man["files"]:
                    raise Defect(f"{t}: {rel} not downloaded")
                b = (data / rel).read_bytes()
                if sha(b) != man["files"][rel]["sha256"]:
                    raise Defect(f"{t}: {rel} differs from the manifest")
                raws[rel] = b
            res["trusts"][t] = check_trust(t, raws[f"invesco/{t}.json"], raws[f"yahoo/{t}.csv"], read_day)
        except Defect as e:
            res["defects"].append(str(e))
            res["trusts"][t] = {"defect": str(e), "l_cost": UNREAD_COST}
    res["coverage"] = f"{sum('spread_pct' in v for v in res['trusts'].values())}/{len(TRUSTS)}"
    res["status"] = "ok" if not res["defects"] else "defect"
    out.write_text(json.dumps(res, indent=1) + "\n")              # saved first
    print(json.dumps({k: res[k] for k in ("status", "coverage", "defects")}, indent=1))
    if res["defects"]:
        sys.exit(1)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--download", action="store_true")
    g.add_argument("--build", action="store_true")
    a = ap.parse_args()
    download() if a.download else build()
