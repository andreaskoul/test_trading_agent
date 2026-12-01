"""N-PORT holdings for the ETF basis (PLAN_AMF.md §3). SEC requires a declared User-Agent: SEC_USER_AGENT is supplied
by the redacting wrapper. Raw files are frozen with sha256 in AMF_MANIFEST.json.

    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/amf/nport.py probe'   # landing page -> quarter zip links + sizes
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/amf/nport.py fetch'   # stream each zip, keep our ETFs' holdings
"""
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import amf_data as AD  # noqa: E402

PAGES = ["https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets",
         "https://www.sec.gov/dera/data/form-n-port-data-sets"]
MF = "https://www.sec.gov/files/company_tickers_mf.json"
NDIR = os.path.join(AD.CACHE, "nport")


def _ua():
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if not ua:
        raise SystemExit("SEC_USER_AGENT is needed (run through the redacting wrapper)")
    return ua


def _get(url, head=False, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": _ua(), "Accept-Encoding": "identity"},
                                         method="HEAD" if head else "GET")
            time.sleep(0.15)                                            # well under SEC's 10 requests a second
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.headers, (None if head else r.read())
        except Exception as e:                                          # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(2 ** k)


def probe():
    os.makedirs(NDIR, exist_ok=True)
    links = []
    for pg in PAGES:
        try:
            _, body = _get(pg)
        except Exception as e:                                          # noqa: BLE001
            print(f"{pg}: {e!r}")
            continue
        html = body.decode("utf-8", "replace")
        links = sorted(set(re.findall(r'href="([^"]*nport[^"]*\.zip)"', html, flags=re.I)))
        if links:
            break
    links = [l if l.startswith("http") else "https://www.sec.gov" + l for l in links]
    sizes = {}
    for l in links:
        h, _ = _get(l, head=True)
        sizes[l] = int(h.get("Content-Length", 0))
    _, mf = _get(MF)
    p = os.path.join(NDIR, "company_tickers_mf.json")
    open(p, "wb").write(mf)
    m = AD.man()
    m["files"]["nport/company_tickers_mf.json"] = AD.sha(p)
    m["nport_links"] = sizes
    AD.save(m)
    tot = sum(sizes.values()) / 1e9
    print(f"{len(links)} quarter zips, total {tot:.1f} GB")
    for l, s in sizes.items():
        print(f"  {l.rsplit('/', 1)[-1]}: {s / 1e6:.0f} MB")


def _series_for_etfs():
    """Typed join: SEC's fund ticker map (fields cik, seriesId, classId, symbol) to our ETF list."""
    mf = json.load(open(os.path.join(NDIR, "company_tickers_mf.json")))
    F = pd.DataFrame(mf["data"], columns=mf["fields"])
    E = pd.read_parquet(os.path.join(AD.CACHE, "etf_list.parquet"))
    keep = set(json.load(open(os.path.join(AD.CACHE, "etf_selected.json"))))
    J = F[F["symbol"].isin(keep & set(E["symbol"]))]
    return J


def fetch():
    m = AD.man()
    J = _series_for_etfs()
    series = set(J["seriesId"])
    print(f"selected ETFs with an SEC series id: {J['symbol'].nunique()} (series {len(series)})", flush=True)
    for url in sorted(m["nport_links"]):
        q = url.rsplit("/", 1)[-1].replace(".zip", "")
        out = os.path.join(NDIR, f"{q}_holdings.parquet")
        if os.path.exists(out):
            continue
        _, body = _get(url)
        zf = zipfile.ZipFile(io.BytesIO(body))
        names = {n.upper().rsplit("/", 1)[-1]: n for n in zf.namelist()}
        need = ["SUBMISSION.TSV", "FUND_REPORTED_INFO.TSV", "FUND_REPORTED_HOLDING.TSV"]
        if any(n not in names for n in need):
            raise SystemExit(f"{q}: expected tables missing (typed defect): {sorted(names)[:12]}")
        sub = pd.read_csv(zf.open(names["SUBMISSION.TSV"]), sep="\t", dtype=str,
                          usecols=lambda c: c in ("ACCESSION_NUMBER", "FILING_DATE", "REPORT_DATE", "SUB_TYPE"))
        info = pd.read_csv(zf.open(names["FUND_REPORTED_INFO.TSV"]), sep="\t", dtype=str,
                           usecols=lambda c: c in ("ACCESSION_NUMBER", "SERIES_ID", "TOTAL_ASSETS", "NET_ASSETS"))
        info = info[info["SERIES_ID"].isin(series)]
        acc = set(info["ACCESSION_NUMBER"])
        cols = ("ACCESSION_NUMBER", "HOLDING_ID", "ISSUER_NAME", "ISSUER_CUSIP", "ISSUER_TYPE", "ASSET_CAT",
                "CURRENCY_VALUE", "PERCENTAGE", "INVESTMENT_COUNTRY")
        parts = []
        for ch in pd.read_csv(zf.open(names["FUND_REPORTED_HOLDING.TSV"]), sep="\t", dtype=str, chunksize=500_000,
                              usecols=lambda c: c in cols):
            parts.append(ch[ch["ACCESSION_NUMBER"].isin(acc)])
        H = pd.concat(parts).merge(info, on="ACCESSION_NUMBER").merge(sub, on="ACCESSION_NUMBER", how="left")
        H.to_parquet(out + ".part", index=False)
        os.replace(out + ".part", out)
        m = AD.man()
        m["files"][f"nport/{q}_holdings.parquet"] = AD.sha(out)
        m.setdefault("nport_zip_sha", {})[q] = __import__("hashlib").sha256(body).hexdigest()
        AD.save(m)
        print(f"{q}: {len(H):,} holdings rows, {H['SERIES_ID'].nunique()} series", flush=True)
        del body, zf


if __name__ == "__main__":
    {"probe": probe, "fetch": fetch}[sys.argv[1]]()
