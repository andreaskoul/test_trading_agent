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
import forward                                                    # noqa: E402
import frozen                                                     # noqa: E402
import ledger                                                     # noqa: E402
from diagnose import recycled                                     # noqa: E402,F401  (the lexical fallback adapt uses)

START, READ_FROM, READ_BY, MIN_COHORTS, ALPHA = "2026-11-30", "2027-03-06", "2027-04-30", 10, 0.05
LAST_SESSION_MIN = "2027-03-05"           # the records must reach the session before the read date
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


def forward_deltas(base, start, snapshots=None):
    """({hypothesis: per-lot deltas on the forward lots}, forward cohorts, integrity info).

    The weekly LLM labels kept with the snapshots (research-data) are merged over the repository's, so H5 uses them
    as registered. The info carries what the read must check before it may run: the latest snapshot, every value that
    differs from its first-seen value in any snapshot, the ledger's reconciliation gap, coverage of the expected
    entries, the last recorded session and the number of forward sessions (for %/yr)."""
    T, P, S = ledger.build(base)
    book = pd.DataFrame(S["rows"]).set_index("date")["pnl_lots"]
    mine = P.groupby("day")["pnl_raw"].sum().reindex(book.index).fillna(0.0)
    gap = float((book - mine).abs().max()) if len(book) else 0.0
    ok = T[np.isfinite(T["sigma_e"].astype(float))]
    F = ok[ok["entry_day"] >= start]
    expected = {e["id"] for e in S["events"] if e.get("action") == "entry" and e["day"] >= start and "|" in str(e.get("id"))}
    allf = set(T.loc[T["entry_day"] >= start, "id"])
    novelty = {**adapt.load_novelty(), **(forward._load_json(os.path.join(snapshots, "novelty.json")) if snapshots else {})}
    ctx = adapt.context(T, novelty)
    D = {h: adapt.deltas(F, P, ctx, [h]) for h in HYPOTHESES if h != "manager"}
    _, O = adapt.manager(ok, P, ctx)
    D["manager"] = O[O["id"].isin(set(F["id"]))] if len(O) else O
    incs = [f"{t['id']}|{d['day']}" for _, t in F.iterrows() for d in t["decisions"] if d["action"] == "news_increase"]
    revs = []
    if snapshots:
        fp = P[P["id"].isin(allf)].sort_values(["id", "k"])
        paths = forward.clean([[r.id, r.day, float(r.e), float(r.pnl_e), r.verdict if isinstance(r.verdict, str) else None]
                               for r in fp.itertuples()])
        lots = forward.clean([{"id": t["id"], "inputs": {f: t[f] for f in forward.INPUT_FIELDS}}
                              for _, t in T[T["entry_day"] >= start].iterrows()])
        revs = forward.revisions(paths, lots, *forward.first_seen(snapshots, "9999"))
    info = {"sessions": int(P.loc[P["id"].isin(set(F["id"])), "day"].nunique()) if len(F) else 0,
            "last_session": max(book.index) if len(book) else None,
            "snapshot": latest_snapshot(snapshots) if snapshots else None, "revisions": revs, "ledger_gap": gap,
            "coverage": {"expected": len(expected), "read": int(len(F)), "input_defect": len(allf) - int(len(F)),
                         "missing": len(expected - allf)},
            "labels": {"llm": sum(k in novelty for k in incs), "lexical": sum(k not in novelty for k in incs)}}
    return D, int(F["cohort"].nunique()), info


def integrity(info):
    """Reasons the read may not run (each a typed defect that needs a person, or a dated amendment)."""
    out = []
    if not info.get("snapshot"):
        out.append("no forward snapshot found: the read needs the weekly records")
    if info.get("revisions"):
        out.append(f"{len(info['revisions'])} recorded values differ from their first-seen snapshot values")
    if (info.get("ledger_gap") or 0) > 1.0:
        out.append(f"the ledger does not reconcile with the book (max daily gap ${info['ledger_gap']:,.2f})")
    if (info.get("coverage") or {}).get("missing"):
        out.append(f"{info['coverage']['missing']} expected forward entries were not rebuilt")
    if not info.get("last_session") or info["last_session"] < LAST_SESSION_MIN:
        out.append(f"the records end on {info.get('last_session')}, before {LAST_SESSION_MIN}")
    return out


def clock():
    return pd.Timestamp.now("UTC").strftime("%Y-%m-%d")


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
    ap.add_argument("--today", help="defaults to the wall clock; may not be later than it")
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
    now = clock()
    today = a.today or now
    if today > now:
        print(f"--today {today} is later than the clock ({now}): nothing done")
        return 1
    if today < READ_FROM:
        print(f"the read is registered for {READ_FROM} or later: nothing done")
        return 1
    base = a.state or ledger.extract_state()
    D, n, info = forward_deltas(base, a.start, a.snapshots)
    problems = integrity(info)
    if problems:
        print("the read may not run: " + "; ".join(problems) + ". Nothing written.")
        return 1
    if n < MIN_COHORTS and today < READ_BY:
        print(f"{n} forward cohorts < {MIN_COHORTS}: the read waits (at the latest {READ_BY}); nothing written")
        return 0
    a.today = today
    v = verdicts(D, n, max(1, info["sessions"]))
    sup = [h for h in ("cap5", "cap3_unless_news") if v[h]["verdict"] == "supported"]
    cap = max(sup, key=lambda h: v[h]["vs_null_usd"]) if sup else None
    prop = [h for h in HYPOTHESES if v[h]["verdict"] == "supported" and (h not in ("cap5", "cap3_unless_news") or h == cap)]
    snap = info["snapshot"]
    os.makedirs(os.path.join(a.root, "out"), exist_ok=True)
    json.dump({"today": a.today, "cohorts": n, "verdicts": v, "proposal": prop, "snapshot": snap, "integrity": info,
               "code_hash": frozen.code_hash()}, open(os.path.join(a.root, "out", "forward_read.json"), "w"), indent=1,
              default=lambda x: None if isinstance(x, float) and not math.isfinite(x) else x)
    open(os.path.join(a.root, "REPORT_forward_read.md"), "w").write(report(v, n, ", ".join(prop), snap))
    json.dump({"read_at": a.today, "snapshot": snap["file"] if snap else None,
               "batch_sha256": snap["batch_sha256"] if snap else None}, open(spent, "w"))
    print(report(v, n, ", ".join(prop), snap))
    return 0


if __name__ == "__main__":
    sys.exit(main())
