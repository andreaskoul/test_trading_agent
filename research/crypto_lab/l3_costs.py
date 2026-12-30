"""Crypto lab L3: the half-spread of BTC/USD and ETH/USD at Alpaca at L3's own trading time (hurdle h_L).

    python3 -I -W ignore research/crypto_lab/l3_costs.py          # writes data/l3_quotes/*.npz and L3_COSTS.json

Fixed on 2026-12-30 before any quote but five test lines was seen: every Monday of 2026 (2026-01-05 .. 2026-12-28), quotes
stamped 00:00:00 - 00:02:00 UTC, from Alpaca's public crypto feed (no key). Per Monday: the half-spread in bp of the mid,
weighted by how long each quote stood. Bound: mean over Mondays + t(0.95) x standard error, per coin; h_L uses the larger.
Raw quotes are frozen at first use; a rerun reads the saved files. Coverage: every Monday must have at least 60 s of
valid quotes, or it is listed as missing; more than 2 missing per coin fails the check.

Corrected the same day after the first run failed its coverage gate (4 quiet ETH Mondays): a quote stands until the next
one, so the last quote before 00:00 (at most 30 minutes old) also counts from 00:00. No threshold was changed.

The top of Alpaca's book is often small, so the script also walks one order-book snapshot for three order sizes. That is
one moment, for information; it does not enter h_L.
"""
import datetime as dt
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "l3_quotes"
OUT = HERE.parent.parent / "reports" / "research" / "crypto_lab" / "L3_COSTS.json"
API = "https://data.alpaca.markets/v1beta3/crypto/us/"
PAIRS = {"BTCUSDT": "BTC/USD", "ETHUSDT": "ETH/USD"}
MONDAYS = [dt.date(2026, 1, 5) + dt.timedelta(days=7 * i) for i in range(52)]
WINDOW_S, MIN_VALID_S, MAX_MISSING, FEE_BP, STRESS_BP = 120, 60, 2, 25.0, 35.0
SIZES = (1_000, 10_000, 50_000)


def get(path, **q):
    url = API + path + "?" + urllib.parse.urlencode(q)
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001  retried, then raised
            err = e
            time.sleep(2 ** k)
    raise RuntimeError(f"{path}: {err}")


def fetch(sym, day):
    f = RAW / f"{sym}_{day}.npz"
    if f.exists():
        return
    t0 = f"{day}T00:00:00Z"
    q = dict(symbols=PAIRS[sym], start=t0, end=f"{day}T00:02:00Z", limit=10000, sort="asc")
    rows = []
    while True:
        r = get("quotes", **q)
        rows += r["quotes"].get(PAIRS[sym], [])
        if not r.get("next_page_token"):
            break
        q["page_token"] = r["next_page_token"]
    base = np.datetime64(f"{day}T00:00:00", "ns")
    t = np.array([(np.datetime64(x["t"].rstrip("Z"), "ns") - base).astype("int64") for x in rows], dtype="int64")
    np.savez_compressed(f, t_ns=t, bid=np.array([x["bp"] for x in rows], float), ask=np.array([x["ap"] for x in rows], float),
                        bid_size=np.array([x["bs"] for x in rows], float), ask_size=np.array([x["as"] for x in rows], float))


def fetch_prior(sym, day):
    """The quote standing at 00:00: the last one in the 30 minutes before, dated 00:00 (t = 0)."""
    f = RAW / f"{sym}_{day}_prior.json"
    if not f.exists():
        r = get("quotes", symbols=PAIRS[sym], start=f"{day - dt.timedelta(days=1)}T23:30:00Z",
                end=f"{day - dt.timedelta(days=1)}T23:59:59.999999999Z", limit=1, sort="desc")
        f.write_text(json.dumps(r["quotes"].get(PAIRS[sym], [])))


def window(sym, day):
    z = np.load(RAW / f"{sym}_{day}.npz")
    q = {k: z[k] for k in z.files}
    prior = json.load(open(RAW / f"{sym}_{day}_prior.json"))
    if prior:
        x = prior[0]
        if not x["t"].startswith(f"{day - dt.timedelta(days=1)}T23:"):
            raise ValueError(f"{sym} {day}: prior quote dated {x['t']}")
        q = {k: np.r_[np.array([v]).astype(q[k].dtype), q[k]] for k, v in
             {"t_ns": 0, "bid": x["bp"], "ask": x["ap"], "bid_size": x["bs"], "ask_size": x["as"]}.items()}
    return q


def half_spread(t_ns, bid, ask, window_s=WINDOW_S):
    """Time-weighted half-spread (bp of mid) and the seconds covered. A quote stands until the next one."""
    if not len(t_ns):
        return np.nan, 0.0
    if (np.diff(t_ns) < 0).any():
        raise ValueError("quotes out of order")
    d = np.diff(np.r_[t_ns, window_s * 10 ** 9]) / 1e9
    ok = (bid > 0) & (ask >= bid) & (d >= 0)
    if d[ok].sum() == 0:
        return np.nan, 0.0
    hs = (ask[ok] - bid[ok]) / (ask[ok] + bid[ok]) * 1e4
    return float((hs * d[ok]).sum() / d[ok].sum()), float(d[ok].sum())


def upper(x):
    x = np.asarray(x, float)
    return float(x.mean() + stats.t.ppf(0.95, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


def walk(side, usd):
    """Average price paid for `usd` of notional through one side of the book, or None if the book is too thin."""
    left = usd
    qty = 0.0
    for lv in side:
        take = min(left, lv["p"] * lv["s"])
        qty, left = qty + take / lv["p"], left - take
        if left <= 1e-9:
            return usd / qty
    return None


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda a: fetch(*a), [(s, d) for s in PAIRS for d in MONDAYS]))
        list(ex.map(lambda a: fetch_prior(*a), [(s, d) for s in PAIRS for d in MONDAYS]))
    res, fails = {"mondays": len(MONDAYS), "coins": {}}, []
    h = hashlib.sha256()
    for s in PAIRS:
        v, miss, top = {}, [], []
        for d in MONDAYS:
            z = window(s, d)
            for k in sorted(z):
                h.update(z[k].tobytes())
            hs, sec = half_spread(z["t_ns"], z["bid"], z["ask"])
            if sec < MIN_VALID_S:
                miss.append(str(d))
                continue
            v[str(d)] = round(hs, 3)
            top.append(float(np.median(np.r_[z["bid"] * z["bid_size"], z["ask"] * z["ask_size"]])))
        if len(miss) > MAX_MISSING:
            fails.append(f"{s}: {len(miss)} Mondays without enough quotes")
        x = list(v.values())
        res["coins"][s] = {"mondays_used": len(x), "missing": miss, "mean_bp": round(float(np.mean(x)), 3),
                           "median_bp": round(float(np.median(x)), 3), "max_bp": max(x), "upper95_bp": round(upper(x), 3),
                           "median_top_of_book_usd": round(float(np.median(top)), 0), "by_monday": v}
    snap = RAW / "orderbook_snapshot.json"
    if not snap.exists():
        snap.write_text(json.dumps(get("latest/orderbooks", symbols="BTC/USD,ETH/USD")))
    ob = json.load(open(snap))["orderbooks"]
    res["snapshot"] = {}
    for s, pair in PAIRS.items():
        a, b = ob[pair]["a"], ob[pair]["b"]
        mid = (a[0]["p"] + b[0]["p"]) / 2
        res["snapshot"][s] = {"time": ob[pair]["t"], "cost_from_mid_bp": {
            str(u): None if None in (walk(a, u), walk(b, u)) else
            round((walk(a, u) - walk(b, u)) / 2 / mid * 1e4, 2) for u in SIZES}}
    hs = max(c["upper95_bp"] for c in res["coins"].values())
    res["h_L_round_trip_bp"], res["h_R_round_trip_bp"] = round(2 * (FEE_BP + hs), 2), 2 * STRESS_BP
    res["quotes_sha256"] = h.hexdigest()
    res["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    res["failures"], res["passed"] = fails, not fails
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({**res, "coins": {k: {a: b for a, b in c.items() if a != "by_monday"} for k, c in res["coins"].items()}}, indent=1))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
