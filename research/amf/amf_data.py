"""Data for PLAN_AMF.md (§3, Amendment 1). Raw files are frozen at first use (sha256 in AMF_MANIFEST.json, rule 4).

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/amf/amf_data.py etflist                                  # Nasdaq Trader directories, ETF = Y
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/amf/amf_data.py daily'     # Alpaca 1Day, all ETFs
    $PY -I research/amf/amf_data.py select                                   # liquidity / history screen for intraday
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/amf/amf_data.py bars15'    # Alpaca 15Min, selected ETFs (resumable)
    $PY -I research/amf/amf_data.py coverage
"""
import concurrent.futures as cf
import hashlib
import io
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import data as VD  # noqa: E402  (the volatility study's throttled Alpaca pager and 15-minute reducer)
VD.RATE_PER_MIN = 150                                  # leave headroom for the live runner

CACHE = os.path.join(ROOT, ".cache", "amf")
MAN = os.path.join(HERE, "AMF_MANIFEST.json")
START, END = "2016-01-01", "2026-11-27"
UA = "research-client/1.0"
DIRS = {"nasdaqlisted": "http://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "otherlisted": "http://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"}
FLOOR_MUSD = 20.0           # median dollar volume floor ($M/day), as in the ETF studies
MIN_SESSIONS = 252


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def man():
    return json.load(open(MAN)) if os.path.exists(MAN) else {"files": {}}


def save(m):
    json.dump(m, open(MAN, "w"), indent=1, sort_keys=True)


def etflist():
    """Typed field only: the directories' 'ETF' column (rule 1). Test issues excluded. Today's lists (ETF survivorship,
    disclosed in the plan)."""
    os.makedirs(os.path.join(CACHE, "raw"), exist_ok=True)
    m = man()
    frames = []
    for name, url in DIRS.items():
        p = os.path.join(CACHE, "raw", f"{name}.txt")
        if not os.path.exists(p):
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            open(p, "wb").write(urllib.request.urlopen(req, timeout=60).read())
        m["files"][f"raw/{name}.txt"] = sha(p)
        D = pd.read_csv(p, sep="|", dtype=str)
        D = D[~D.iloc[:, 0].str.startswith("File Creation Time", na=False)]
        sym = "Symbol" if "Symbol" in D.columns else "ACT Symbol"
        if "ETF" not in D.columns or "Test Issue" not in D.columns:
            raise SystemExit(f"{name}: typed columns ETF / Test Issue missing (typed defect): {list(D.columns)}")
        D = D[(D["ETF"] == "Y") & (D["Test Issue"] == "N")]
        frames.append(pd.DataFrame({"symbol": D[sym].str.strip(), "name": D["Security Name"].str.strip(),
                                    "source": name}))
    E = pd.concat(frames).drop_duplicates("symbol")
    E = E[E["symbol"].str.fullmatch(r"[A-Z]{1,5}")]                   # plain tickers (no units, warrants, class dots)
    p = os.path.join(CACHE, "etf_list.parquet")
    E.to_parquet(p, index=False)
    m["files"]["etf_list.parquet"] = sha(p)
    m["etf_list_n"] = int(len(E))
    save(m)
    print(f"ETFs (ETF = Y, not test issues, plain tickers): {len(E)}")


def _daily_batch(broker, syms):
    """One multi-symbol 1Day request series (pages hold up to 10,000 bars across symbols)."""
    out, token = {}, None
    while True:
        q = (f"/v2/stocks/bars?symbols={','.join(syms)}&timeframe=1Day&adjustment=all&feed=sip&limit=10000"
             f"&start={START}&end={END}T23:59:59Z" + (f"&page_token={token}" if token else ""))
        for k in range(6):
            VD._throttle()
            s, b = broker.api("GET", q, base=broker.DATA)
            if s == 200:
                break
            import time
            time.sleep(min(60, 2 ** k * 3))
        if s != 200:
            raise RuntimeError(f"daily batch {syms[0]}..: HTTP {s}")
        for sym, bars in (b.get("bars") or {}).items():
            out.setdefault(sym, []).extend(bars)
        token = b.get("next_page_token")
        if not token:
            return out


def daily():
    from fund import broker
    E = pd.read_parquet(os.path.join(CACHE, "etf_list.parquet"))
    syms = E["symbol"].tolist()
    rows = []
    for i in range(0, len(syms), 100):
        got = _daily_batch(broker, syms[i:i + 100])
        for sym, bars in got.items():
            if bars:
                B = pd.DataFrame(bars)
                rows.append(pd.DataFrame({"symbol": sym, "date": pd.to_datetime(B["t"].str[:10]), "open": B["o"],
                                          "high": B["h"], "low": B["l"], "close": B["c"], "volume": B["v"],
                                          "vwap": B.get("vw")}))
        print(f"daily: {min(i + 100, len(syms))}/{len(syms)} symbols requested, {len(rows)} with bars", flush=True)
    D = pd.concat(rows, ignore_index=True)
    p = os.path.join(CACHE, "etf_daily.parquet")
    D.to_parquet(p, index=False)
    m = man()
    m["files"]["etf_daily.parquet"] = sha(p)
    m["daily"] = {"symbols_requested": len(syms), "symbols_with_bars": int(D["symbol"].nunique()), "rows": int(len(D)),
                  "first": str(D["date"].min().date()), "last": str(D["date"].max().date())}
    save(m)
    print(m["daily"])


def select():
    """Which ETFs get intraday bars: ever liquid (median $ volume >= floor over some calendar year) and >= 252 sessions.
    This only decides what is fetched; eligibility at time t is decided in the model from data <= t."""
    D = pd.read_parquet(os.path.join(CACHE, "etf_daily.parquet"))
    D["dv"] = D["close"] * D["volume"] / 1e6
    D["year"] = D["date"].dt.year
    med = D.groupby(["symbol", "year"])["dv"].median().unstack()
    n = D.groupby("symbol").size()
    keep = sorted(set(med.index[(med >= FLOOR_MUSD).any(axis=1)]) & set(n.index[n >= MIN_SESSIONS]))
    p = os.path.join(CACHE, "etf_selected.json")
    json.dump(keep, open(p, "w"))
    m = man()
    m["files"]["etf_selected.json"] = sha(p)
    m["selected"] = {"n": len(keep), "floor_musd": FLOOR_MUSD, "min_sessions": MIN_SESSIONS,
                     "liquid_by_year": {str(y): int((med[y] >= FLOOR_MUSD).sum()) for y in med.columns}}
    save(m)
    print(m["selected"])


def _one(broker, sym):
    out = os.path.join(CACHE, "etf15", f"{sym}.parquet")
    if os.path.exists(out):
        return sym, "cached"
    b1 = VD._alpaca_pages(broker, sym, "1Day", "2016-01-04", END)
    bi = VD._alpaca_pages(broker, sym, "15Min", "2016-01-04", END)
    D = VD._reduce_alpaca(sym, bi, b1, 15)
    if D is None:
        return sym, "no_rows"
    D.to_parquet(out + ".part")
    os.replace(out + ".part", out)
    return sym, "fetched"


def bars15():
    from fund import broker
    os.makedirs(os.path.join(CACHE, "etf15"), exist_ok=True)
    keep = json.load(open(os.path.join(CACHE, "etf_selected.json")))
    done, failed = 0, []
    with cf.ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(_one, broker, s): s for s in keep}
        for f in cf.as_completed(futs):
            try:
                sym, st = f.result()
                done += 1
                if st != "cached" and done % 10 == 0:
                    print(f"15Min: {done}/{len(keep)}", flush=True)
            except Exception as e:                                          # noqa: BLE001
                failed.append((futs[f], repr(e)[:120]))
    m = man()
    m["bars15_failed"] = failed
    for fn in sorted(os.listdir(os.path.join(CACHE, "etf15"))):
        if fn.endswith(".parquet"):
            m["files"][f"etf15/{fn}"] = sha(os.path.join(CACHE, "etf15", fn))
    save(m)
    print(f"15Min done: {done}/{len(keep)}, failed {len(failed)}")
    if failed:
        raise SystemExit(f"{len(failed)} failed (rerun resumes): {failed[:5]}")


def coverage():
    m = man()
    keep = json.load(open(os.path.join(CACHE, "etf_selected.json")))
    have = [s for s in keep if os.path.exists(os.path.join(CACHE, "etf15", f"{s}.parquet"))]
    nb = []
    for s in have:
        D = pd.read_parquet(os.path.join(CACHE, "etf15", f"{s}.parquet"), columns=["n_bars"])
        nb.append(float(D["n_bars"].mean()))
    m["coverage"] = {"selected": len(keep), "bars15_have": len(have),
                     "mean_regular_15min_bars_per_day": float(np.mean(nb)) if nb else None}
    save(m)
    print(m["coverage"])


if __name__ == "__main__":
    {"etflist": etflist, "daily": daily, "select": select, "bars15": bars15, "coverage": coverage}[sys.argv[1]]()
