"""Fetch DEVELOPMENT-ONLY raw inputs for the implied-earnings-move study (PREREG_IEM.md, Amendment 1, K = 5).

For each covered development event: the chosen call/put pair's option trades over the window session (09:30-15:55 NY)
and the stock's unadjusted 1-minute SIP bars over the same session. Frozen at first use: one gzip JSON per event,
never overwritten. HARD GUARD: refuses any event whose report session is after 2025-12-31 (confirmation is sealed).
Prints counts only."""
import gzip
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

sys.path.insert(0, "/Users/apollogodofthesun/.fund-data/staging/amf-bars15")
from fund import broker  # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")
CEN = "/Users/apollogodofthesun/.fund-data/staging/iem-census/census_v2.jsonl"
OUT = "/Users/apollogodofthesun/.fund-data/staging/iem-dev/raw"
os.makedirs(OUT, exist_ok=True)
SEAL = "2025-12-31"
K = 5


def utc(day, hm):
    return datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=NY).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def pages(path, key):
    out, tok = {}, None
    for _ in range(50):
        s, b = broker.api("GET", path + (f"&page_token={tok}" if tok else ""), base=broker.DATA)
        if s != 200:
            raise RuntimeError(f"http {s}")
        for sym, rows in ((b or {}).get(key) or {}).items() if isinstance((b or {}).get(key), dict) else []:
            out.setdefault(sym, []).extend(rows)
        if isinstance((b or {}).get(key), list):
            out.setdefault("_", []).extend(b[key])
        tok = (b or {}).get("next_page_token")
        if not tok:
            return out
    raise RuntimeError("too many pages")


def pair(e, px):
    und = e["ticker"].replace(".", "").replace("-", "")
    lo, hi = e["reaction"], str((pd.Timestamp(e["reaction"]) + timedelta(days=40)).date())
    for status in ("inactive", "active"):
        s, b = broker.api("GET", f"/v2/options/contracts?underlying_symbols={und}&status={status}"
                                 f"&expiration_date_gte={lo}&expiration_date_lte={hi}"
                                 f"&strike_price_gte={px*0.85:.2f}&strike_price_lte={px*1.15:.2f}&limit=1000",
                          base=broker.BASE)
        cs = (b or {}).get("option_contracts") or []
        if cs:
            break
    exp = min(c["expiration_date"] for c in cs)
    by = {}
    for c in cs:
        if c["expiration_date"] == exp:
            by.setdefault(float(c["strike_price"]), {})[c["type"]] = c["symbol"]
    ks = sorted((k for k, v in by.items() if len(v) == 2), key=lambda k: (abs(k - px), k))[:2]
    return exp, [(k, by[k]["call"], by[k]["put"]) for k in ks]


ev = [json.loads(l) for l in open(CEN)]
todo = []
for e in ev:
    if e.get("v2") != "ok" or e["reaction"] > SEAL or (e.get("days_to_expiry") or 0) > 35:
        continue
    near = min(e["n_atm_call"], e["n_atm_put"]) >= K
    second = e.get("n_2nd_call") is not None and min(e["n_2nd_call"], e["n_2nd_put"]) >= K
    if near or second:
        todo.append((e, 0 if near else 1))
assert all(e["reaction"] <= SEAL for e, _ in todo), "sealed confirmation event in the development fetch"
print("covered development events", len(todo), flush=True)

done = mismatch = failed = 0
for e, which in todo:
    name = f"{e['ticker']}_{e['acceptance_utc'][:19].replace(':', '').replace(' ', 'T')}.json.gz"
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        done += 1
        continue
    day = e["window"]
    try:
        st = pages(f"/v2/stocks/{e['ticker']}/bars?timeframe=1Min&start={utc(day,'09:30')}&end={utc(day,'16:00')}"
                   f"&adjustment=raw&feed=sip&limit=10000", "bars")["_"]
        px = [b for b in st if b["t"] <= utc(day, "15:30")][-1]["c"]
        exp, pairs = pair(e, px)
        k, call, put = pairs[which]
        tr = pages(f"/v1beta1/options/trades?symbols={call},{put}&start={utc(day,'09:30')}&end={utc(day,'15:55')}"
                   f"&limit=10000", "trades")
        n = (len(tr.get(call, [])), len(tr.get(put, [])))
        rec = dict(event=e, chosen=which, strike=k, expiry=exp, call=call, put=put, stock_bars=st,
                   option_trades={call: tr.get(call, []), put: tr.get(put, [])}, fetched_utc=datetime.now(UTC).isoformat())
        if min(n) < K:
            mismatch += 1
            rec["coverage_mismatch"] = n
        with gzip.open(path + ".part", "wt") as f:
            json.dump(rec, f)
        os.replace(path + ".part", path)
        done += 1
    except Exception as x:  # noqa: BLE001
        failed += 1
        with open(os.path.join(OUT, "..", "failures.jsonl"), "a") as f:
            f.write(json.dumps(dict(ticker=e["ticker"], acceptance_utc=e["acceptance_utc"], error=repr(x)[:200])) + "\n")
    if (done + failed) % 250 == 0:
        print(f"{done + failed}/{len(todo)} done {done} failed {failed} coverage mismatches {mismatch}", flush=True)
print(f"finished: done {done}, failed {failed}, coverage mismatches {mismatch}", flush=True)
