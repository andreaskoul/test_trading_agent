"""Implied-earnings-move coverage census, 2024-03-01 .. 2026-11-27. COUNTS ONLY.

For each S&P 500 point-in-time member's earnings release (SEC 8-K Item 2.02 acceptance time, a typed field):
  * timing: before open (<09:30 NY) -> window session = previous session; after close (>=16:00) -> same session;
    during hours -> flagged 'intraday', window = previous session;
  * reaction session = first session after the release; expiry = first listed expiry on/after the reaction session;
  * ATM strike = strike nearest the stock's close on the session BEFORE the window session (pre-event information);
  * counts option trades for that call and put in 15:30-15:55 NY of the window session.
No option price, stock return or post-release figure is read or stored. Resumable (one JSON line per event)."""
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

STAGE = "/Users/apollogodofthesun/.fund-data/staging/amf-bars15"
sys.path.insert(0, STAGE)
sys.path.insert(0, os.path.join(STAGE, "research", "datastore"))
import store  # noqa: E402
from fund import broker  # noqa: E402

OUT = "/Users/apollogodofthesun/.fund-data/staging/iem-census"
os.makedirs(OUT, exist_ok=True)
REC = os.path.join(OUT, "events.jsonl")
NY = ZoneInfo("America/New_York")
START, END = pd.Timestamp("2024-03-01"), pd.Timestamp("2026-11-27")
RATE = 140  # requests per minute, headroom for the live runner
CHANGES = [  # after the membership file's last change (Wikipedia revs 1369954750..1384572480)
    ("2026-09-21", {"BE", "ILMN", "P"}, {"BLDR", "TAP", "TTD"}),
    ("2026-10-01", {"VYLR"}, set()),
    ("2026-10-06", {"TWLO"}, {"CTVA", "WBD"}),  # pairing unconfirmed: both kept until the later date
    ("2026-11-04", {"OKTA"}, {"KVUE"}),
]

_lock, _times = threading.Lock(), []


def throttle():
    with _lock:
        now = time.time()
        while _times and now - _times[0] > 60:
            _times.pop(0)
        if len(_times) >= RATE:
            time.sleep(60 - (now - _times[0]) + 0.05)
        _times.append(time.time())


def get(path, base):
    for k in range(5):
        throttle()
        s, b = broker.api("GET", path, base=base)
        if s == 200:
            return b
        if s in (400, 404, 422):
            return {"_status": s}
        time.sleep(min(30, 2 ** k * 2))
    return {"_status": s}


def membership():
    m = pd.read_csv(os.path.join(STAGE, "data/raw/stocks/sp500_membership.csv"), parse_dates=["date"])
    rows = [(r.date, set(r.tickers.split(","))) for r in m.itertuples()]
    cur = set(rows[-1][1])
    for d, add, rem in CHANGES:
        cur = (cur | add) - rem
        rows.append((pd.Timestamp(d), set(cur)))
    rows.sort(key=lambda x: x[0])
    return rows


def member(rows, t, d):
    s = None
    for dd, ss in rows:
        if dd <= d:
            s = ss
        else:
            break
    return s is not None and t in s


def main():
    acc = json.load(open(store.get("volforecast", "edgar_202.json")))["acceptance_utc"]
    sessions = pd.DatetimeIndex(sorted(pd.to_datetime(
        pd.read_parquet(store.get("volforecast", "daily/alpaca/SPY.parquet"), columns=["close"]).index)))
    sessions = sessions[sessions >= "2023-12-01"]
    rows = membership()
    events = []
    for t, stamps in acc.items():
        last = None
        for s in sorted(stamps):
            ts = pd.Timestamp(s)
            ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
            ny = ts.tz_convert(NY)
            day = pd.Timestamp(ny.date())
            if not (START <= day <= END) or not member(rows, t, day):
                continue
            mins = ny.hour * 60 + ny.minute
            timing = "before_open" if mins < 570 else ("after_close" if mins >= 960 else "intraday")
            same = day in sessions
            if timing == "after_close" and same:
                win = day
            else:
                prior = sessions[sessions < day]
                win = prior[-1]
            nxt = sessions[sessions > win]
            if len(nxt) == 0 or len(sessions[sessions < win]) == 0:
                continue
            react, ref = nxt[0], sessions[sessions < win][-1]
            gap = (day - last).days if last is not None else None
            last = day
            events.append(dict(ticker=t, acceptance_utc=str(ts), timing=timing, window=str(win.date()),
                               reaction=str(react.date()), ref_close_session=str(ref.date()),
                               days_since_prev_release=gap))
    done = set()
    if os.path.exists(REC):
        done = {(r["ticker"], r["acceptance_utc"]) for r in map(json.loads, open(REC))}
    todo = [e for e in events if (e["ticker"], e["acceptance_utc"]) not in done]
    if len(sys.argv) > 1:
        todo = todo[:int(sys.argv[1])]
    print(f"events {len(events)}, already done {len(done)}, to do {len(todo)}", flush=True)
    closes = {}

    def close_for(t, d):
        if t not in closes:
            try:
                closes[t] = pd.read_parquet(store.get("volforecast", f"daily/alpaca/{t}.parquet"), columns=["close"])
                closes[t].index = pd.to_datetime(closes[t].index)
            except KeyError:
                p = f"/Users/apollogodofthesun/.fund-data/staging/stocks-added/daily/alpaca/{t}.parquet"
                closes[t] = pd.read_parquet(p, columns=["close"]) if os.path.exists(p) else None
                if closes[t] is not None:
                    closes[t].index = pd.to_datetime(closes[t].index)
        c = closes[t]
        if c is None or pd.Timestamp(d) not in c.index:
            return None
        return float(c.loc[pd.Timestamp(d), "close"])

    def one(e):
        t = e["ticker"]
        ref = close_for(t, e["ref_close_session"])
        if ref is None:
            return dict(e, status="no_ref_close")
        und = t.replace(".", "").replace("-", "")
        lo, hi = e["reaction"], str((pd.Timestamp(e["reaction"]) + timedelta(days=40)).date())
        q = (f"/v2/options/contracts?underlying_symbols={und}&status=inactive&expiration_date_gte={lo}"
             f"&expiration_date_lte={hi}&strike_price_gte={ref*0.85:.2f}&strike_price_lte={ref*1.15:.2f}&limit=1000")
        b = get(q, broker.BASE)
        cs = (b or {}).get("option_contracts") or []
        if not cs:
            b = get(q.replace("status=inactive", "status=active"), broker.BASE)
            cs = (b or {}).get("option_contracts") or []
        cs = [c for c in cs if c.get("style", "american") and (c.get("root_symbol") or und) == und]
        if not cs:
            return dict(e, status="no_contracts")
        exp = min(c["expiration_date"] for c in cs)
        cs = [c for c in cs if c["expiration_date"] == exp]
        by = {}
        for c in cs:
            by.setdefault(float(c["strike_price"]), {})[c["type"]] = c["symbol"]
        both = [k for k, v in by.items() if "call" in v and "put" in v]
        if not both:
            return dict(e, status="no_pair", expiry=exp)
        k = min(both, key=lambda x: (abs(x - ref), x))
        w0 = datetime.fromisoformat(e["window"] + "T15:30").replace(tzinfo=NY).astimezone(ZoneInfo("UTC"))
        w1 = w0 + timedelta(minutes=25)
        counts = {}
        for side in ("call", "put"):
            n, tok = 0, None
            for _ in range(5):
                p = (f"/v1beta1/options/trades?symbols={by[k][side]}&start={w0:%Y-%m-%dT%H:%M:%SZ}"
                     f"&end={w1:%Y-%m-%dT%H:%M:%SZ}&limit=1000" + (f"&page_token={tok}" if tok else ""))
                r = get(p, broker.DATA)
                if "_status" in r:
                    n = None
                    break
                n += len(((r.get("trades") or {}).get(by[k][side])) or [])
                tok = r.get("next_page_token")
                if not tok:
                    break
            counts[side] = n
        dte = (pd.Timestamp(exp) - pd.Timestamp(e["window"])).days
        return dict(e, status="ok", expiry=exp, days_to_expiry=dte, n_call=counts["call"], n_put=counts["put"],
                    strike_gap_frac=round(abs(k - ref) / ref, 4))

    for t in sorted({e["ticker"] for e in todo}):  # load sequentially: store.get is not thread-safe per file
        close_for(t, "2000-01-03")
    print("closes loaded", len(closes), "missing", sorted(t for t, c in closes.items() if c is None), flush=True)
    t0, n = time.time(), 0
    with open(REC, "a") as f, ThreadPoolExecutor(4) as ex:
        for r in ex.map(one, todo):
            f.write(json.dumps(r) + "\n")
            f.flush()
            n += 1
            if n % 200 == 0:
                print(f"{n}/{len(todo)} in {time.time()-t0:.0f}s", flush=True)
    print("done", n, flush=True)


if __name__ == "__main__":
    main()
