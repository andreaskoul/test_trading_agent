"""Forward shadow record of two ideas taken from the price-factor book (PREREG.md; research only, never traded).

    python research/pricefactor/shadow.py [--state DIR] --out fund_state/live/research/pricefactor [--today YYYY-MM-DD]
    python research/pricefactor/shadow.py --dev --state DIR      # the 12 seen cohorts, printed only, never recorded

A  half size when opposed: for each live lot, whether the price-factor rank strongly opposed the news view at the
   cohort's own frozen screen. Only the flag is recorded; no outcome is computed here (read.py does that, once).
B  reversal sleeve: one week, in the most volatile fifth of the S&P 500, long the 10 biggest one-week losers and short
   the 10 biggest winners, under the fund's own caps and SPY hedge, scaled by a constant fixed at registration.

Every input comes from the cohort's screen.json and the lifecycle state on `fund-data`, committed before the entry
close, so the weights cannot depend on the week they are scored on. Closes are frozen at first use (marks.json).
Records are append-only. Exit 1, after saving, if anything is wrong with the records.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "postmortem"))

START, COHORTS = "2026-12-30", 52                    # first as-of date; cohorts to the single read
OPPOSED = -0.20                                      # side x (rank percentile - 0.5) at or below this
VOL_SHARE, N_SIDE, SECTOR_MAX, UNIT = 0.20, 10, 3, 0.10
SECTOR_CAP, DOLLAR_CAP, COST = 0.30, 0.10, 5e-4      # fund/pm_risk.py's caps; the registered cost per side
SCALE = 0.30                                         # fixed at registration (PREREG.md "Size")
MIN_ROWS, LATE_DAYS = 450, 14
FIELDS = ("ridge_bp", "ret_1w_pct", "vol60_ann_pct", "beta_hedge", "GICS Sector")


class Defect(Exception):
    """An input that fails its contract: no record is made from it."""


def screen_frame(S, asof):
    """The screen's typed fields, checked: size, date, fields present, few gaps."""
    if S.get("asof") != asof:
        raise Defect(f"screen dated {S.get('asof')}, cohort {asof}")
    x = pd.DataFrame(S.get("rows") or [])
    if len(x) < MIN_ROWS:
        raise Defect(f"{len(x)} screen rows, at least {MIN_ROWS} expected")
    miss = [f for f in ("ticker", *FIELDS) if f not in x]
    if miss:
        raise Defect(f"screen without {miss}")
    x = x.set_index("ticker")
    if x.index.duplicated().any():
        raise Defect("duplicate tickers in the screen")
    num = x[list(FIELDS[:4])].apply(pd.to_numeric, errors="coerce")
    if num.isna().any(axis=1).mean() > 0.02:
        raise Defect("more than 2% of the screen rows lack a typed input")
    x = x.assign(**num).dropna(subset=list(FIELDS[:4]))
    x["pct"] = (x["ridge_bp"].rank() - 1) / (len(x) - 1)      # 1 = the price factor's favourite
    return x


def pick(z, ascending):
    """The N_SIDE most extreme one-week moves, at most SECTOR_MAX a sector (ties by ticker)."""
    z = z.assign(t=z.index).sort_values(["ret_1w_pct", "t"], ascending=[ascending, True])
    out, n = [], {}
    for t, s in z["GICS Sector"].fillna("Unknown").items():
        if n.get(s, 0) < SECTOR_MAX:
            out.append(t)
            n[s] = n.get(s, 0) + 1
        if len(out) == N_SIDE:
            break
    return out


def sleeve(x):
    """Weights of arm B from one screen."""
    v = x.sort_values("vol60_ann_pct", kind="mergesort").tail(int(round(VOL_SHARE * len(x))))
    L = pick(v[v["ret_1w_pct"] < 0], True)
    H = pick(v[v["ret_1w_pct"] > 0], False)
    if min(len(L), len(H)) < 5:
        raise Defect(f"one-sided week: {len(L)} losers, {len(H)} winners")
    w = pd.concat([pd.Series(UNIT, index=L), pd.Series(-UNIT, index=H)])
    sec = x["GICS Sector"].fillna("Unknown").reindex(w.index)
    for s, net in w.groupby(sec).sum().items():       # sector net cap: the heavy side shrinks
        if abs(net) > SECTOR_CAP + 1e-9:
            m = (sec == s) & (np.sign(w) == np.sign(net))
            w[m] *= (np.sign(net) * SECTOR_CAP - (net - w[m].sum())) / w[m].sum()
    lo, sh = w[w > 0].sum(), -w[w < 0].sum()          # dollar net cap: the heavy leg shrinks
    k = (1 + DOLLAR_CAP) / (1 - DOLLAR_CAP)
    if lo > sh * k:
        w[w > 0] *= sh * k / lo
    elif sh > lo * k:
        w[w < 0] *= lo * k / sh
    w *= SCALE
    w["SPY"] = -float((w * x["beta_hedge"].reindex(w.index)).sum())
    return {t: round(float(v_), 6) for t, v_ in w.items()}


def flags(x, lots):
    """Arm A: the price factor's view of each entry. A name outside the screen is a typed defect, not a guess."""
    out = {}
    for t, side in lots:
        if t not in x.index:
            out[t] = {"side": side, "status": "input_defect"}
            continue
        a = side * (float(x.at[t, "pct"]) - 0.5)
        out[t] = {"side": side, "status": "ok", "agree": round(a, 4), "opposed": bool(a <= OPPOSED)}
    return out


def entries(state):
    """{cohort: [(ticker, side)]} from the lifecycle record's entry events."""
    out = {}
    for e in state["events"]:
        if e.get("action") == "entry" and "|" in str(e.get("id")) and e["to"]:
            a, t = e["id"].split("|", 1)
            out.setdefault(a, []).append((t, int(np.sign(e["to"]))))
    return out


def closes(names, start, end):
    import yfinance as yf
    p = yf.download([t.replace(".", "-") for t in names], start=str(start.date()), end=str((end + pd.Timedelta(days=1)).date()),
                    progress=False, auto_adjust=True, threads=True)["Close"]
    p.columns = [c.replace("-", ".") for c in p.columns]
    p.index = pd.to_datetime(p.index).tz_localize(None).normalize()
    return p


def window(asof, px, today):
    """Entry and exit sessions, as fund/score.py: the first close after the as-of Wednesday to the first close on or
    after the next Thursday. None until the exit session is complete (strictly before `today`)."""
    A, idx = pd.Timestamp(asof), px.index[px["SPY"].notna() & (px.index < pd.Timestamp(today))]
    a, b = idx[idx > A], idx[idx >= A + pd.Timedelta(days=8)]
    return (a[0], b[0]) if len(a) and len(b) else None


def mark(asof, w, prev, px, today):
    """One week of arm B, gross and net. None if the week is not over; a missing price waits, then counts as flat."""
    win = window(asof, px, today)
    if win is None:
        return None
    names = sorted({*w, "SPY"})
    r = px.loc[win[1]].reindex(names) / px.loc[win[0]].reindex(names) - 1
    miss = sorted(r.index[~np.isfinite(r)])
    if miss and ("SPY" in miss or (pd.Timestamp(today) - win[1]).days <= LATE_DAYS):
        raise Defect(f"no price for {miss} between {win[0].date()} and {win[1].date()}")
    w_, p_ = pd.Series(w, dtype=float), pd.Series(prev, dtype=float)
    to = float(w_.subtract(p_, fill_value=0).abs().sum())
    g = float((w_ * r.fillna(0)).sum())
    return {"entry": str(win[0].date()), "exit": str(win[1].date()), "gross": g, "turnover": to, "net": g - COST * to,
            "spy": float(r["SPY"]), "missing": miss, "returns": {t: None if t in miss else float(v) for t, v in r.items()}}


def digest(d):
    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != "sha256"}, sort_keys=True).encode()).hexdigest()


def write_once(path, d):
    """Append-only: an existing record is never overwritten; a different one is a defect. -> (written now, error)"""
    d = {**d, "sha256": digest(d)}
    if os.path.exists(path):
        old = json.load(open(path))
        return False, None if old["sha256"] == d["sha256"] else f"{os.path.basename(path)} exists with other content (kept)"
    json.dump(d, open(path, "w"), indent=1)
    return True, None


def expected(today):
    """Every Wednesday cohort whose entry session has passed, so a missed week is counted, not skipped."""
    d = pd.date_range(START, periods=COHORTS, freq="7D")
    return [str(a.date()) for a in d if a + pd.Timedelta(days=2) <= pd.Timestamp(today)]


def run(base, out, today, get=closes):
    os.makedirs(out, exist_ok=True)
    bad, state = [], json.load(open(os.path.join(base, "lifecycle", "state.json")))
    E = entries(state)
    for a in expected(today):
        fa, fb = (os.path.join(out, f"{k}_{a}.json") for k in "ab")
        over = pd.Timestamp(today) >= pd.Timestamp(a) + pd.Timedelta(days=9)     # the next cohort has started
        try:
            p = os.path.join(base, a, "screen.json")
            if not os.path.exists(p):
                raise Defect("no screen")
            x = screen_frame(json.load(open(p)), a)
            w = sleeve(x)
        except Defect as e:
            if os.path.exists(fb):                    # recorded earlier (a gap, or a screen since changed)
                if "gap" not in json.load(open(fb)):
                    bad.append(f"{a}: {e}, but a record exists (kept)")
                continue
            bad.append(f"{a}: {e}")
            if over:                                  # give the week up: flat in B, no flags in A; reported once
                write_once(fb, {"asof": a, "weights": {}, "gap": str(e)})
                write_once(fa, {"asof": a, "flags": {}, "gap": str(e)})
            continue
        if os.path.exists(fb) and "gap" in json.load(open(fb)):
            continue                                  # never back-filled
        _, err = write_once(fb, {"asof": a, "weights": w})
        bad += [f"{a}: {err}"] if err else []
        if over:                                      # entries can come on any day of the cohort's week
            f = flags(x, E.get(a, []))
            new, err = write_once(fa, {"asof": a, "flags": f})
            bad += [f"{a}: {err}"] if err else []
            bad += [f"{a}: {t} not in the screen" for t, v in f.items() if new and v["status"] != "ok"]
    mp = os.path.join(out, "marks.json")
    M = json.load(open(mp)) if os.path.exists(mp) else {}
    B = {os.path.basename(f)[2:12]: json.load(open(f))["weights"] for f in sorted(glob.glob(os.path.join(out, "b_*.json")))}
    todo = [a for a in B if a not in M]
    if todo:
        px = get(sorted({"SPY", *(t for a in todo for t in B[a])}), pd.Timestamp(todo[0]), pd.Timestamp(today))
        for a in todo:
            last = str((pd.Timestamp(a) - pd.Timedelta(days=7)).date())
            try:
                m = mark(a, B[a], B.get(last, {}), px, today)
                if m:
                    M[a] = m
            except Defect as e:
                bad.append(f"{a}: {e}")
        json.dump(M, open(mp, "w"), indent=1)
    return M, bad


def dev(base):
    """The seen cohorts, for the size constant and the power table. Printed, never recorded."""
    X = {}
    for p in sorted(glob.glob(os.path.join(base, "20*", "screen.json"))):
        a = os.path.basename(os.path.dirname(p))
        if a < START:
            X[a] = sleeve(screen_frame(json.load(open(p)), a))
    px = closes(sorted({t for w in X.values() for t in w}), pd.Timestamp(min(X)), pd.Timestamp("2026-12-25"))
    prev, R = {}, []
    for a, w in X.items():
        m = mark(a, w, prev, px, "2026-12-26")
        prev = w
        if m:
            R.append({"asof": a, **{k: m[k] for k in ("gross", "net", "turnover", "spy")},
                      "stock_gross": sum(abs(v) for t, v in w.items() if t != "SPY"), "spy_w": w["SPY"]})
    R = pd.DataFrame(R)
    print(R.round(4).to_string(index=False))
    n = R["net"]
    print(f"weeks {len(n)} mean net {n.mean():.4%} sd {n.std():.4%} t {n.mean() / n.std() * len(n) ** .5:.2f} "
          f"without the best two {n.sort_values()[:-2].mean():.4%}")
    return R


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--out")
    ap.add_argument("--today", default=pd.Timestamp.now("UTC").strftime("%Y-%m-%d"))
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args(argv)
    base = a.state
    if not base:
        import ledger
        base = ledger.extract_state()
    if a.dev:
        dev(base)
        return 0
    if not a.out:
        ap.error("--out is required")
    M, bad = run(base, a.out, a.today)
    print(f"price-factor shadow {a.today}: {len(expected(a.today))} cohorts due, {len(M)} sleeve weeks marked, {len(bad)} defects")
    for b in bad:
        print("DEFECT", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
