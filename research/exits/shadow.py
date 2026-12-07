"""Shadow record of two exit rules (research/exits/PREREG.md; research only, never read by the fund).

    python research/exits/shadow.py [--state DIR] --out fund_state/live/research/postmortem/exits [--today YYYY-MM-DD]

TP3 / TP3c: take the profit at the close of the first held session whose residual move (one day / cumulative) passes
3 sigma of the ticker's prior 21-session residual volatility. HOLD2: hold a lot that the horizon review exited by
rule 2 (a loser with no contradicting news, no kill condition, no catalyst) for the extension the review computed.

Writes <out>/<today>.json once (append-only; never overwritten with different content), then exits non-zero if more
than 20% of a rule's forward cases are typed defects (CLAUDE.md rule 9: save first, then fail loudly).
"""
import argparse
import json
import math
import os
import random
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "postmortem"))

FORWARD = pd.Timestamp("2026-12-08")        # first day of the forward sample (PREREG.md)
K_SIGMA, WIN = 3.0, 21                       # the owner's trigger: 3 sigma of the 21-session residual volatility
STOP_K, TARGET_K = 2.0, 3.0                  # fund/lifecycle.py: the extension's stop and target, in W_new
DEFECT_MAX = 0.20


def residual(R, ticker, beta):
    """e_t = r_t - beta * r_SPY,t over the whole record (NaN where a return is missing)."""
    if ticker not in R or "SPY" not in R:
        return pd.Series(np.nan, index=R.index)
    return R[ticker] - beta * R["SPY"]


def sigma21(e):
    """Sample sd of e over the WIN sessions ending at t - 1 (NaN without WIN observations)."""
    return e.rolling(WIN, min_periods=WIN).std().shift(1)


def _week(d):
    y, w, _ = pd.Timestamp(d).isocalendar()
    return f"{y}-W{w:02d}"


def tp_cases(lot, path, e_full):
    """TP3 and TP3c for one lot. lot: id, side, W, closed. path: the lot's ledger rows (day, k, e, pnl_e, notional),
    one per held session. Returns up to two case dicts (the first trigger of each rule), or defect dicts."""
    p = path.sort_values("day").reset_index(drop=True)
    p = p[p["k"] >= 1].reset_index(drop=True)
    if not len(p):
        return []
    sd = sigma21(e_full)
    side, out = int(lot["side"]), []
    cum = 0.0
    hit = {"TP3": None, "TP3c": None}
    for i, row in p.iterrows():
        t = pd.Timestamp(row["day"])
        cum += float(row["e"])
        s = sd.get(t, np.nan)
        if not np.isfinite(s):
            for rule in hit:
                if hit[rule] is None:
                    hit[rule] = ("defect", i, "no_sigma21", t, s)
            break
        if hit["TP3"] is None and side * float(row["e"]) >= K_SIGMA * s:
            hit["TP3"] = ("case", i, None, t, s)
        if hit["TP3c"] is None and side * cum >= K_SIGMA * s * math.sqrt(int(row["k"])):
            hit["TP3c"] = ("case", i, None, t, s)
        if all(hit.values()):
            break
    days = list(p["day"])
    for rule, h in hit.items():
        if h is None:
            continue
        kind, i, why, t, s = h
        base = {"rule": rule, "id": lot["id"], "ticker": lot["ticker"], "side": side, "day": str(t.date()),
                "cohort": _week(t), "sample": "forward" if t >= FORWARD else "in_sample"}
        if kind == "defect":
            out.append({**base, "defect": why})
            continue
        after = p.iloc[i + 1:]
        d_usd = -float(after["pnl_e"].sum())
        unit = float(p.loc[i, "notional"]) * float(lot["W"])
        cand = [j for j in range(len(p) - 1)]                    # a null exit on a held session other than the last
        j = random.Random(f"{lot['id']}|null").choice(cand) if cand else None
        null = -float(p.iloc[j + 1:]["pnl_e"].sum()) if j is not None else 0.0
        out.append({**base, "k": int(p.loc[i, "k"]), "e_t": float(p.loc[i, "e"]), "sigma21": float(s),
                    "delta_usd": d_usd, "delta_W": d_usd / unit if unit else None,
                    "null_day": str(pd.Timestamp(days[j]).date()) if j is not None else None, "null_usd": null,
                    "final": bool(lot["closed"])})
    return out


def hold_case(rv, lot, e_full):
    """HOLD2 for one rule-2 review. rv: the recorded review (day, R, sigma, W_new, n). lot: side (None if the ledger
    did not rebuild it). e_full: the lot's residual series on the record's sessions."""
    d = pd.Timestamp(rv["day"])
    base = {"rule": "HOLD2", "id": rv["id"], "ticker": rv["ticker"], "day": str(d.date()), "cohort": _week(d),
            "sample": "forward" if d >= FORWARD else "in_sample"}
    if lot is None:
        return {**base, "defect": "no_lot"}
    side, w, sig = int(lot["side"]), float(rv["W_new"]), float(rv["sigma"])
    h = max(1, int(round((w / sig) ** 2))) if sig > 0 else 1
    r0 = float(rv["R"])
    stop, target = r0 - STOP_K * w, r0 + TARGET_K * w
    after = e_full[e_full.index > d].iloc[:h]
    acc, used, end = 0.0, 0, None
    for t, x in after.items():
        if not np.isfinite(x):
            return {**base, "h": h, "defect": "missing_return", "at": str(t.date())}
        acc += side * float(x)
        used += 1
        if r0 + acc <= stop:
            end = "stop"
            break
        if r0 + acc >= target:
            end = "target"
            break
    if end is None and used == h:
        end = "horizon"
    return {**base, "side": side, "h": h, "sessions": used, "end": end, "R0": r0, "W_new": w,
            "delta_usd": float(rv["n"]) * acc, "delta_W": acc / w if w else None, "final": end is not None}


def z_rows(lot, path, e_full):
    """Every held session with a defined sigma21: z = side * e_t / sigma21_t, the residual return per unit of the lot's
    own risk (Amendment 1: q and the book benchmark b are computed from these at the read)."""
    sd = sigma21(e_full)
    p = path[path["k"] >= 1]
    out = []
    for d, x in zip(p["day"], p["e"]):
        s_ = sd.get(pd.Timestamp(d), np.nan)
        if np.isfinite(s_) and s_ > 0 and np.isfinite(x):
            out.append({"id": lot["id"], "day": str(pd.Timestamp(d).date()), "z": round(int(lot["side"]) * float(x) / float(s_), 6)})
    return out


def tp3n(case, lab):
    """TP3n from a TP3 case and its thesis label: exit unless RUNNING (Amendments 1 and 1b)."""
    c = {**case, "rule": "TP3n"}
    if lab is None:
        return {**{k: case[k] for k in ("id", "ticker", "side", "day", "cohort", "sample")}, "rule": "TP3n", "defect": "unlabelled"}
    if lab.get("defect"):
        return {**{k: case[k] for k in ("id", "ticker", "side", "day", "cohort", "sample")}, "rule": "TP3n", "defect": lab["defect"]}
    ex = lab["label"] in ("SPENT", "CONTRADICTED", "NO_NEWS")
    c.update({"label": lab["label"], "exits": ex, "delta_usd": case["delta_usd"] if ex else 0.0,
              "delta_W": case["delta_W"] if ex else 0.0, "null_usd": case["null_usd"] if ex else 0.0})
    return c


def build(T, P, S, R, base=None, labels=None, labeler=None):
    """All cases from the ledger (T lots, P paths), the book state S (reviews) and the returns pivot R; TP3n labels
    are taken from `labels` (key "<lot id>|<trigger day>") or made with `labeler(lot, headlines, key)` and added."""
    import thesis_check as TC
    cases, rows = [], []
    labels = {} if labels is None else labels
    lots = {r["id"]: r for r in T.to_dict("records")}
    for lid, lot in lots.items():
        e = residual(R, lot["ticker"], float(lot["beta"]))
        path = P[P["id"] == lid]
        rows += z_rows(lot, path, e)
        for c in tp_cases(lot, path, e):
            cases.append(c)
            if c["rule"] != "TP3" or "defect" in c:
                continue
            key = f"{lid}|{c['day']}"
            if key not in labels and labeler is not None and base is not None:
                hl, late = TC.headlines(base, lid, str(pd.Timestamp(lot["entry_day"]).date()), c["day"])
                lab = labeler(lot, hl, key)
                lab["late_days_dropped"] = late
                if not lab.get("defect"):
                    labels[key] = lab                               # written once, never re-run (PREREG rule 4)
                cases.append(tp3n(c, lab))
                continue
            cases.append(tp3n(c, labels.get(key)))
    for rv in S.get("reviews", []):
        if rv.get("decision") == "exit" and str(rv.get("rule")) == "2":
            lot = lots.get(rv["id"])
            e = residual(R, rv["ticker"], float(lot["beta"])) if lot is not None else None
            cases.append(hold_case(rv, lot, e))
    return cases, rows


def summary(cases):
    """Counts only: no outcome statistic is computed before the registered read."""
    out = {}
    for rule in ("TP3", "TP3c", "TP3n", "HOLD2"):
        c = [x for x in cases if x["rule"] == rule]
        fw = [x for x in c if x["sample"] == "forward"]
        out[rule] = {"cases": len(c), "forward": len(fw), "forward_final": sum(bool(x.get("final")) for x in fw),
                     "forward_defects": sum("defect" in x for x in fw), "in_sample": len(c) - len(fw),
                     "defect_types": sorted({x["defect"] for x in c if "defect" in x})}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="an extracted fund_state/live directory (default: git archive origin/fund-data)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--today", default=str(date.today()))
    ap.add_argument("--no-llm", action="store_true", help="make no new thesis labels (TP3n cases stay unlabelled)")
    a = ap.parse_args(argv)
    import ledger                                                    # research/postmortem (frozen; read only)
    import thesis_check as TC
    base = a.state or ledger.extract_state()
    T, P, S = ledger.build(base)
    R = ledger.load_returns(base)
    os.makedirs(a.out, exist_ok=True)
    lp = os.path.join(a.out, "labels.json")
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    before = dict(labels)

    def labeler(lot, hl, key):
        try:
            return TC.label(lot, hl, key)
        except Exception as exc:                                    # transport or key failure: retried next week
            return {"label": None, "defect": "llm_failed", "error": repr(exc)[:300]}

    cases, rows = build(T, P, S, R, base, labels, None if a.no_llm else labeler)
    assert all(labels[k] == v for k, v in before.items()), "a recorded label changed"   # append-only
    json.dump(labels, open(lp, "w"), indent=1, sort_keys=True, default=str)
    rec = {"registered": "research/exits/PREREG.md", "today": a.today, "state_updated": S.get("updated"),
           "summary": summary(cases), "cases": cases, "sessions": rows}
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, f"{a.today}.json")
    txt = json.dumps(rec, indent=1, sort_keys=True, default=str)
    if os.path.exists(p) and open(p).read() != txt:
        print(f"exit shadow: {p} exists with different content; never overwritten", file=sys.stderr)
        return 1
    open(p, "w").write(txt)
    print("exit shadow:", json.dumps(rec["summary"]))
    bad = [r for r, s in rec["summary"].items() if s["forward"] and s["forward_defects"] / s["forward"] > DEFECT_MAX]
    if bad:
        print(f"exit shadow: forward defects above {DEFECT_MAX:.0%} for {bad}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
