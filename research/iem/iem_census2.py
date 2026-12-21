"""Coverage census v2 on a random sample of DEVELOPMENT events. COUNTS ONLY (no option price is stored or printed).

Fixes v1: strike from the UNADJUSTED stock price (Alpaca 1-minute bar, adjustment=raw, at 15:30 NY of the window
session) instead of split-adjusted daily closes. Measures three coverage definitions:
  A  v1 rule: nearest strike, both legs >= 1 trade in 15:30-15:55
  B  nearest strike, both legs >= 1 trade in the whole session 09:30-15:55
  C  either of the two nearest strikes, both legs >= 1 trade in the whole session
One multi-symbol 1-minute option-bar request per event (bar field n = trade count)."""
import json
import random
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

sys.path.insert(0, "/Users/apollogodofthesun/.fund-data/staging/amf-bars15")
from fund import broker  # noqa: E402

NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")
SRC = "/Users/apollogodofthesun/.fund-data/staging/iem-census/events.jsonl"
OUT = "/Users/apollogodofthesun/.fund-data/staging/iem-census/" + ("census_v2.jsonl" if "all" in sys.argv else "sample_v2.jsonl")
ev = [json.loads(l) for l in open(SRC)]
dev = [e for e in ev if e["reaction"] <= "2025-12-31" and e["status"] != "no_ref_close"]
random.Random(20261217).shuffle(dev)
sample = [e for e in ev if e["status"] != "no_ref_close"] if "all" in sys.argv else dev[:int(sys.argv[1]) if len(sys.argv) > 1 else 300]


def utc(day, hm):
    return datetime.fromisoformat(f"{day}T{hm}").replace(tzinfo=NY).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def one(e):
    t, day = e["ticker"], e["window"]
    s, b = broker.api("GET", f"/v2/stocks/{t}/bars?timeframe=1Min&start={utc(day,'15:25')}&end={utc(day,'15:31')}"
                             f"&adjustment=raw&feed=sip&limit=20", base=broker.DATA)
    bars = (b or {}).get("bars") or []
    if s != 200 or not bars:
        return dict(e, v2="no_stock_bar")
    px = bars[-1]["c"]
    und = t.replace(".", "").replace("-", "")
    lo, hi = e["reaction"], str((pd.Timestamp(e["reaction"]) + timedelta(days=40)).date())
    cs = []
    for status in ("inactive", "active"):
        s, b = broker.api("GET", f"/v2/options/contracts?underlying_symbols={und}&status={status}"
                                 f"&expiration_date_gte={lo}&expiration_date_lte={hi}"
                                 f"&strike_price_gte={px*0.85:.2f}&strike_price_lte={px*1.15:.2f}&limit=1000",
                          base=broker.BASE)
        cs = (b or {}).get("option_contracts") or []
        if cs:
            break
    if not cs:
        return dict(e, v2="no_contracts")
    exp = min(c["expiration_date"] for c in cs)
    by = {}
    for c in cs:
        if c["expiration_date"] == exp:
            by.setdefault(float(c["strike_price"]), {})[c["type"]] = c["symbol"]
    ks = sorted((k for k, v in by.items() if len(v) == 2), key=lambda k: (abs(k - px), k))[:2]
    if not ks:
        return dict(e, v2="no_pair")
    syms = [by[k][x] for k in ks for x in ("call", "put")]
    n_all, n_late, tok = {x: 0 for x in syms}, {x: 0 for x in syms}, None
    late0 = utc(day, "15:30")
    for _ in range(10):
        q = (f"/v1beta1/options/bars?symbols={','.join(syms)}&timeframe=1Min&start={utc(day,'09:30')}"
             f"&end={utc(day,'15:55')}&limit=10000" + (f"&page_token={tok}" if tok else ""))
        s, b = broker.api("GET", q, base=broker.DATA)
        if s != 200:
            return dict(e, v2=f"bars_http_{s}")
        for sym, rows in ((b or {}).get("bars") or {}).items():
            for r in rows:
                n_all[sym] += int(r.get("n") or 0)
                if r["t"] >= late0:
                    n_late[sym] += int(r.get("n") or 0)
        tok = (b or {}).get("next_page_token")
        if not tok:
            break
    k0c, k0p = syms[0], syms[1]
    A = n_late[k0c] >= 1 and n_late[k0p] >= 1
    B = n_all[k0c] >= 1 and n_all[k0p] >= 1
    C = B or (len(syms) == 4 and n_all[syms[2]] >= 1 and n_all[syms[3]] >= 1)
    gap = abs(ks[0] - px) / px
    n2 = (n_all[syms[2]], n_all[syms[3]]) if len(syms) == 4 else (None, None)
    return dict(e, v2="ok", A=A, B=B, C=C, n_atm_call=n_all[k0c], n_atm_put=n_all[k0p], n_2nd_call=n2[0], n_2nd_put=n2[1],
                strike_gap_raw=round(gap, 4), expiry2=exp)


import os
done = {(r["ticker"], r["acceptance_utc"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
sample = [e for e in sample if (e["ticker"], e["acceptance_utc"]) not in done]
print("to do", len(sample), "done", len(done), flush=True)
with open(OUT, "a") as f:
    for i, e in enumerate(sample):
        f.write(json.dumps(one(e)) + "\n")
        f.flush()
R = pd.DataFrame([json.loads(l) for l in open(OUT)])
print("sample", len(R), R.v2.value_counts().to_dict())
ok = R[R.v2 == "ok"]
for c in "ABC":
    print(f"coverage {c}: {ok[c].sum()} of {len(R)} = {ok[c].sum()/len(R):.1%}")
print("v1 no_contracts in sample now:", int((R.status == "no_contracts").sum()), "-> v2 ok:",
      int(((R.status == "no_contracts") & (R.v2 == "ok")).sum()))
print("median whole-session trades, ATM call/put:", ok.n_atm_call.median(), ok.n_atm_put.median())
