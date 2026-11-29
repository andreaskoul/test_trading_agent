"""The one forward read of the post-mortem rules (PREREG.md). Run once, by hand, on or after 2027-03-06:

    python3 research/postmortem/read.py [--state DIR]

Refuses (exit 1, writing nothing) before 2027-03-06 or once READ_SPENT.json exists, and (exit 2) when the code no
longer matches the registered hash. With fewer than 10 forward entry cohorts it defers (exit 0, nothing written)
until 2027-04-30, when it reads with whatever there is.

Per hypothesis (H1-H5 rules, H6 the adaptive manager): delta = change in residual $ net of cost, summed by entry
cohort; one-sided t over cohort sums (df = cohorts - 1); Holm across the six at 0.05. Verdicts:
* supported: Holm-significant, and delta beats the exposure-matched null, and losers helped > winners hurt;
* rejected: delta <= 0;
* inconclusive: anything else, with the cohorts it would need at the observed t (Holm's first-step critical value).
If both time caps (H1, H2) are supported, the proposal is the one with the larger gain over the null.
"""
import argparse
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import adapt                                                      # noqa: E402
import frozen                                                     # noqa: E402
import ledger                                                     # noqa: E402

START, READ_FROM, READ_BY, MIN_COHORTS, ALPHA = "2026-11-30", "2027-03-06", "2027-04-30", 10, 0.05
HYPOTHESES = ("cap5", "cap3_unless_news", "skip_disagreed", "skip_crowded", "no_recycled_inc", "manager")
LABEL = dict(zip(HYPOTHESES, ("H1", "H2", "H3", "H4", "H5", "H6")))


def holm(p, alpha=ALPHA):
    order = sorted(p, key=p.get)
    m, res, ok = len(p), {}, True
    for i, k in enumerate(order):
        ok = ok and p[k] <= alpha / (m - i)
        res[k] = ok
    return {k: res[k] for k in p}


def cohorts_needed(n, t_obs, t_crit):
    if t_obs is None or not np.isfinite(t_obs) or t_obs <= 0:
        return None
    return int(math.ceil(n * (t_crit / t_obs) ** 2))


def one_sided(by):
    n, m = len(by), float(by.mean())
    sd = float(by.std(ddof=1)) if n > 1 else 0.0
    if n < 2:
        return None, None
    if sd == 0:
        t = math.inf if m > 0 else (-math.inf if m < 0 else 0.0)
    else:
        t = m / (sd / math.sqrt(n))
    return t, float(1 - stats.t.cdf(t, n - 1)) if np.isfinite(t) else (0.0 if t > 0 else 1.0)


def verdicts(D, n_cohorts, sessions=252):
    rows = {}
    for h, d in D.items():
        by = d.groupby("cohort")["delta"].sum()
        t, p = one_sided(by)
        rows[h] = {"t": t, "p": p, "cohorts": int(len(by)), **adapt.summarise(d, sessions)}
    ok = holm({h: (r["p"] if r["p"] is not None else 1.0) for h, r in rows.items()})
    t_crit = float(stats.t.ppf(1 - ALPHA / len(D), max(1, n_cohorts - 1)))
    for h, r in rows.items():
        r["holm_ok"] = bool(ok[h])
        if r["delta_usd"] <= 0:
            r["verdict"] = "rejected"
        elif r["holm_ok"] and r["vs_null_usd"] > 0 and r["losers_helped"] > r["winners_hurt"]:
            r["verdict"] = "supported"
        else:
            r["verdict"] = "inconclusive"
        r["cohorts_needed"] = cohorts_needed(n_cohorts, r["t"], t_crit) if r["verdict"] == "inconclusive" else None
    return rows


def forward_deltas(base, start):
    """{hypothesis: per-lot deltas on the forward lots}, number of forward cohorts. Lots without a frozen entry
    volatility are left out here; the weekly snapshots count them as input defects."""
    T, P, S = ledger.build(base)
    ok = T[np.isfinite(T["sigma_e"].astype(float))]
    F = ok[ok["entry_day"] >= start]
    ctx = adapt.context(T, adapt.load_novelty())
    D = {h: adapt.deltas(F, P, ctx, [h]) for h in HYPOTHESES if h != "manager"}
    _, O = adapt.manager(ok, P, ctx)
    D["manager"] = O[O["id"].isin(set(F["id"]))] if len(O) else O
    return D, int(F["cohort"].nunique())


def latest_snapshot(d):
    f = sorted(glob.glob(os.path.join(d, "20*.json")))
    if not f:
        return None
    s = json.load(open(f[-1]))
    return {"file": os.path.basename(f[-1]), "batch_sha256": s.get("batch_sha256"), "defects": len(s.get("defects", []))}


def report(v, n, prop, snap):
    L = ["# Post-mortem rules: the forward read\n",
         f"{n} forward entry cohorts (entry from {START}). One read; READ_SPENT.json marks it spent. Latest snapshot: "
         f"{snap['file'] if snap else 'none'}.\n",
         "| # | rule | verdict | Δ $ | Δ %/yr | t | p (one-sided) | Holm | vs null $ | losers helped | winners hurt | cohorts needed |",
         "|---|---|---|---:|---:|---:|---:|:-:|---:|---:|---:|---:|"]
    for h in HYPOTHESES:
        r = v[h]
        t = "" if r["t"] is None else f"{r['t']:+.2f}"
        p = "" if r["p"] is None else f"{r['p']:.4f}"
        L.append(f"| {LABEL[h]} | {h} | **{r['verdict']}** | {r['delta_usd']:+,.0f} | {r['delta_pct_yr']:+.1f} | {t} | {p} | "
                 f"{'yes' if r['holm_ok'] else 'no'} | {r['vs_null_usd']:+,.0f} | {r['losers_helped']} | {r['winners_hurt']} | "
                 f"{r['cohorts_needed'] or ''} |")
    L.append(f"\nProposal to the owner: {prop or 'none (no rule supported)'}.")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--today", default=pd.Timestamp.now("UTC").strftime("%Y-%m-%d"))
    ap.add_argument("--root", default=HERE)
    ap.add_argument("--start", default=START)
    ap.add_argument("--snapshots", default=os.path.join(REPO, "fund_state", "live", "research", "postmortem"))
    a = ap.parse_args(argv)
    if frozen.code_hash() != frozen.REGISTERED:
        print("code hash does not match the registration: no read")
        return 2
    spent = os.path.join(a.root, "READ_SPENT.json")
    if os.path.exists(spent):
        print(f"the read is spent ({open(spent).read().strip()}): nothing done")
        return 1
    if a.today < READ_FROM:
        print(f"the read is registered for {READ_FROM} or later: nothing done")
        return 1
    base = a.state or ledger.extract_state()
    D, n = forward_deltas(base, a.start)
    if n < MIN_COHORTS and a.today < READ_BY:
        print(f"{n} forward cohorts < {MIN_COHORTS}: the read waits (at the latest {READ_BY}); nothing written")
        return 0
    sessions = 252
    v = verdicts(D, n, sessions)
    sup = [h for h in ("cap5", "cap3_unless_news") if v[h]["verdict"] == "supported"]
    cap = max(sup, key=lambda h: v[h]["vs_null_usd"]) if sup else None
    prop = [h for h in HYPOTHESES if v[h]["verdict"] == "supported" and (h not in ("cap5", "cap3_unless_news") or h == cap)]
    snap = latest_snapshot(a.snapshots)
    os.makedirs(os.path.join(a.root, "out"), exist_ok=True)
    json.dump({"today": a.today, "cohorts": n, "verdicts": v, "proposal": prop, "snapshot": snap,
               "code_hash": frozen.code_hash()}, open(os.path.join(a.root, "out", "forward_read.json"), "w"), indent=1,
              default=lambda x: None if isinstance(x, float) and not math.isfinite(x) else x)
    open(os.path.join(a.root, "REPORT_forward_read.md"), "w").write(report(v, n, ", ".join(prop), snap))
    json.dump({"read_at": a.today, "snapshot": snap["file"] if snap else None,
               "batch_sha256": snap["batch_sha256"] if snap else None}, open(spent, "w"))
    print(report(v, n, ", ".join(prop), snap))
    return 0


if __name__ == "__main__":
    sys.exit(main())
