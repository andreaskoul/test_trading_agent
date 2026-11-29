"""Trade post-mortem, step 3: from issues to management rules, judged on ALL trades and learnt walk-forward.

    python research/postmortem/adapt.py     # reads out/trades.json, paths.csv -> out/rules.json, out/rules.md

Each ex-ante issue of diagnose.py has a candidate rule that would have acted on it at decision time. A rule is
replayed on every lot's recorded residual path, winners included (a rule judged on losers alone always "works"):

    skip_*     the entry is not taken (cost saved too)
    no_*inc    increases are not made (the added notional's P&L and its cost removed)
    cut / stop / trail   the lot is closed at the first close where the rule fires (no intraday fills assumed)

Result per rule: the change in residual dollar P&L net of cost, by entry cohort, with a t clustered by cohort (the
cohort's trades share their market), how many losers it improves and how many winners it hurts.

The adaptive manager is the dynamic part, and it is itself only a candidate: before each cohort's entry day it looks
only at trades already closed, switches on every rule whose evidence so far passes a fixed bar (gain > 0, t >= 1.5
over >= 3 cohorts, >= 6 trades changed), and applies the switched-on set to that cohort. Its out-of-sample gain is
the sum over cohorts it had not seen. Nothing here touches the fund: the fund is frozen, rules reach it only through a
pre-registered read and the owner (PREREG.md).

Limits, stated once: lots are replayed one at a time, so a skipped or shortened lot does not free a slot for another
name, the SPY hedge is not re-sized, and an exit fills at the close where the rule fires.
"""

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from diagnose import HARD, recycled, truthy                      # noqa: E402

OUT = os.path.join(HERE, "out")
COST = 0.0005
NAV0 = 100_000.0
BAR_T, BAR_COHORTS, BAR_N = 1.5, 3, 6


# --- rules: each returns (scale vector over the lot's sessions, cost) or None to leave the lot unchanged -----------

def _sig(t):
    return t["sigma_e"] if np.isfinite(t["sigma_e"]) else np.nan


def skip_if(pred):
    def rule(t, p, ctx):
        return (np.zeros(len(p)), 0.0) if pred(t, ctx) else None
    return rule


def disagreed(t, ctx):
    pre, k = t["pre_entry_move"], max(1, int(t.get("pre_k") or 1))
    return pre is not None and np.isfinite(pre) and pre <= -0.5 * _sig(t) * np.sqrt(k)


def chased(t, ctx):
    pre, k = t["pre_entry_move"], max(1, int(t.get("pre_k") or 1))
    return pre is not None and np.isfinite(pre) and pre >= 1.5 * _sig(t) * np.sqrt(k)


def crowded(t, ctx):
    """Beyond the two largest desk weights on the same side and sector in the cohort."""
    return t["id"] in ctx["crowd_drop"]


def is_hard(t, ctx):
    return t["event_type"] in HARD or truthy(t["hard"])


def no_increase(which="all"):
    def rule(t, p, ctx):
        incs = [d for d in t["decisions"] if d["action"] == "news_increase"]
        if which == "recycled":
            keep, lab = [], (ctx or {}).get("novelty") or {}
            for d in incs:
                key = f"{t['id']}|{d['day']}"
                if key in lab:                      # a validated label decides (Task B2); else the lexical test
                    bad = lab[key] != "novel"
                else:
                    q = next((x["quotes"] for x in t["increase_quotes"] if x["day"] == d["day"]), [])
                    rec = [recycled(x, t["driving_event"] or "", t["ticker"], t["security"]) for x in q]
                    bad = (not rec) or any(r for r, _ in rec) or not any(nm for _, nm in rec)
                if bad:
                    keep.append(d)
            incs = keep
        if not incs:
            return None
        s, cost, days = np.ones(len(p)), t["cost"], p["day"].to_numpy()
        for d in incs:
            f = abs(d["from"]) / abs(d["to"]) if d["to"] else 1.0
            s[days > d["day"]] *= f
            cost -= 2 * COST * (abs(d["to"]) - abs(d["from"]))       # the add and its share of the exit
        return s, max(cost, 0.0)
    return rule


def cut_at(k=3, z=1.0):
    def rule(t, p, ctx):
        u = (p["side"] * p["e"]).cumsum().to_numpy()
        if len(u) <= k or not np.isfinite(_sig(t)) or u[k - 1] > -z * _sig(t) * np.sqrt(k):
            return None
        s = np.ones(len(p))
        s[k:] = 0.0
        return s, t["cost"]
    return rule


def stop_W(m=1.0):
    def rule(t, p, ctx):
        u = (p["side"] * p["e"]).cumsum().to_numpy()
        hit = np.where(u <= -m * t["W"])[0] if np.isfinite(t["W"]) else []
        if not len(hit) or hit[0] == len(u) - 1:
            return None
        s = np.ones(len(p))
        s[hit[0] + 1:] = 0.0
        return s, t["cost"]
    return rule


def trail_W(m=1.0, arm=1.0):
    def rule(t, p, ctx):
        u = (p["side"] * p["e"]).cumsum().to_numpy()
        if not np.isfinite(t["W"]) or not len(u):
            return None
        peak = np.maximum.accumulate(np.maximum(u, 0))
        hit = np.where((peak >= arm * t["W"]) & (u <= peak - m * t["W"]))[0]
        if not len(hit) or hit[0] == len(u) - 1:
            return None
        s = np.ones(len(p))
        s[hit[0] + 1:] = 0.0
        return s, t["cost"]
    return rule


def cap_at(k=3, unless_news=False):
    """Close at the close of session k (a time stop); with unless_news, keep the lot only while the day's kill check
    finds new hard news in its direction (verdict 'increase'), closing at the first session after k without it."""
    def rule(t, p, ctx):
        if len(p) <= k:
            return None
        s = np.ones(len(p))
        if unless_news:
            v = p["verdict"].fillna("").to_numpy()
            j = next((i for i in range(k - 1, len(p)) if v[i] != "increase"), None)
            if j is None or j == len(p) - 1:
                return None
            s[j + 1:] = 0.0
        else:
            s[k:] = 0.0
        return s, t["cost"]
    return rule


RULES = {
    "skip_disagreed": (skip_if(disagreed), "S1", "do not enter when the market moved against the thesis before entry"),
    "skip_chased": (skip_if(chased), "S2", "do not enter when the move is already made"),
    "skip_crowded": (skip_if(crowded), "K2", "at most two lots a side per sector per cohort (largest desk weights)"),
    "skip_hard": (skip_if(is_hard), "S3", "diagnostic: no earnings / guidance / capital-return entries"),
    "skip_soft": (skip_if(lambda t, c: not is_hard(t, c)), "S3", "diagnostic: no soft entries (live since 2026-11-05)"),
    "no_recycled_inc": (no_increase("recycled"), "Z1", "no increase on news that repeats the thesis or names no company"),
    "no_inc": (no_increase("all"), "Z1/Z2", "no news increases at all"),
    "cut3_1sd": (cut_at(3, 1.0), "S5", "close at session 3 if the residual is <= -1 sigma sqrt(3)"),
    "cut5_1sd": (cut_at(5, 1.0), "S5", "close at session 5 if the residual is <= -1 sigma sqrt(5)"),
    "cap3": (cap_at(3), "seg", "close every lot at its 3rd session"),
    "cap5": (cap_at(5), "seg", "close every lot at its 5th session"),
    "cap3_unless_news": (cap_at(3, True), "seg", "from session 3, hold only while each day's check finds new hard news in the lot's direction"),
    "stop_1W": (stop_W(1.0), "E1", "stop at -1 W instead of -2 W"),
    "trail_1W": (trail_W(1.0, 1.0), "E2", "after +1 W, close on a 1 W give-back"),
}
MANAGED = [k for k in RULES if not k.startswith("skip_hard") and not k.startswith("skip_soft")]


def context(T, novelty=None):
    """Shared inputs of the rules: the crowded lots to drop, and validated novelty labels {"<lot>|<day>": label}."""
    drop = set()
    for _, g in T.groupby(["cohort", "side", "sector"]):
        if len(g) > 2:
            g = g.assign(aw=g["desk_weight"].abs().fillna(0)).sort_values("aw", ascending=False)
            drop |= set(g["id"].iloc[2:])
    return {"crowd_drop": drop, "novelty": novelty or {}}


def load_novelty():
    """out/novelty.json, only if the one-time validation (out/novelty_validation.json) passed; else {}."""
    v, n = os.path.join(OUT, "novelty_validation.json"), os.path.join(OUT, "novelty.json")
    if os.path.exists(v) and os.path.exists(n) and json.load(open(v)).get("passed") is True:
        return json.load(open(n))
    return {}


def apply(t, p, names, ctx):
    """(net residual $, exposure in $-sessions) of lot t under the rules in `names` (skip > size > exit; scales
    multiply)."""
    s, cost = np.ones(len(p)), t["cost"]
    for nm in names:
        r = RULES[nm][0](t, p, ctx)
        if r is None:
            continue
        s2, c2 = r
        s = s * s2
        cost = min(cost, c2) if nm.startswith(("skip", "no_")) else cost
        if not s.any():
            return 0.0, 0.0
    return float((p["pnl_e"].to_numpy() * s).sum() - cost), float((p["notional"].abs().to_numpy() * s).sum())


def deltas(T, P, ctx, names):
    out = []
    G = {k: g.sort_values("k") for k, g in P.groupby("id")}
    for _, t in T.iterrows():
        p = G.get(t["id"], pd.DataFrame(columns=P.columns))
        new, ex = apply(t, p, names, ctx)
        out.append({"id": t["id"], "cohort": t["cohort"], "closed": t["closed"], "base": t["net"], "new": new,
                    "gross": float(p["pnl_e"].sum()) if len(p) else 0.0,
                    "ex0": float(p["notional"].abs().sum()) if len(p) else 0.0, "ex1": ex,
                    "delta": new - t["net"], "exit_day": t["exit_day"], "entry_day": t["entry_day"]})
    return pd.DataFrame(out)


def clustered(D):
    """Sum of deltas, t over cohort sums (CR1), cohorts with any change."""
    by = D.groupby("cohort")["delta"].sum()
    n = len(by)
    if n < 2 or by.std(ddof=1) == 0:
        return float(by.sum()), None, n
    return float(by.sum()), float(by.mean() / (by.std(ddof=1) / np.sqrt(n))), n


def summarise(D, sessions):
    ch = D[D["delta"].abs() > 1e-6]
    tot, tstat, n = clustered(D)
    share = 1 - D["ex1"].sum() / D["ex0"].sum() if D["ex0"].sum() else 0.0
    null = -share * D["gross"].sum()          # the same exposure cut at random: the base's loss rate times the cut
    return {"delta_usd": tot, "exposure_cut": float(share), "null_usd": float(null), "vs_null_usd": float(tot - null),
            "delta_pct_yr": tot / NAV0 * 252 / sessions * 100, "t_cohort": tstat, "cohorts": n,
            "changed": int(len(ch)), "losers_helped": int(((ch["base"] < 0) & (ch["delta"] > 0)).sum()),
            "winners_hurt": int(((ch["base"] >= 0) & (ch["delta"] < 0)).sum()),
            "losers_hurt": int(((ch["base"] < 0) & (ch["delta"] < 0)).sum())}


def manager(T, P, ctx):
    """Walk-forward: before each cohort's entry day, switch on rules whose evidence on already-closed trades passes the
    bar; apply them to that cohort only."""
    log, oos = [], []
    for a in sorted(T["cohort"].unique()):
        ent = T.loc[T["cohort"] == a, "entry_day"].min()
        seen = T[T["closed"] & (T["exit_day"] < ent)]
        on = []
        for nm in MANAGED:
            if not len(seen):
                break
            D = deltas(seen, P, ctx, [nm])
            tot, tstat, n = clustered(D)
            if tot > 0 and tstat is not None and tstat >= BAR_T and n >= BAR_COHORTS and (D["delta"].abs() > 1e-6).sum() >= BAR_N:
                on.append(nm)
        cur = T[T["cohort"] == a]
        D = deltas(cur, P, ctx, on)
        oos.append(D)
        log.append({"cohort": a, "evidence_trades": int(len(seen)), "rules_on": on, "lots": int(len(cur)),
                    "delta_usd": float(D["delta"].sum())})
    return log, pd.concat(oos)


def main():
    T = pd.read_json(os.path.join(OUT, "trades.json"))
    P = pd.read_csv(os.path.join(OUT, "paths.csv"))
    T["exit_day"] = T["exit_day"].where(T["closed"], None)
    sessions = P["day"].nunique()
    ctx = context(T, load_novelty())
    res = {"sessions": sessions, "note": "all lots, closed and open (open marked to the last close); in-sample", "rules": {}}
    for nm, (_, code, desc) in RULES.items():
        D = deltas(T, P, ctx, [nm])
        res["rules"][nm] = {"issue": code, "what": desc, **summarise(D, sessions),
                            "by_era": {e: summarise(D[T["era"].values == e], sessions) for e in ("pre-7B", "7B")}}
    log, O = manager(T, P, ctx)
    res["manager"] = {"bar": {"t": BAR_T, "cohorts": BAR_COHORTS, "changed": BAR_N}, "log": log,
                      "oos": summarise(O, sessions)}
    json.dump(res, open(os.path.join(OUT, "rules.json"), "w"), indent=1, default=float)
    L = ["# Candidate management rules, replayed on every recorded lot (in sample)\n",
         f"{len(T)} lots ({int(T['closed'].sum())} closed), {sessions} sessions. Δ = change in residual $ net of cost; "
         "%/yr of the $100k book, annualised from the sample (noisy); t over entry-cohort sums.\n",
         "Exposure cut = share of $-sessions the rule removes; null = what removing that share at random would have "
         "saved, given the base lost money (any rule that trades less 'wins' when the base loses); vs null = Δ − null, "
         "the part that is selection rather than less exposure.\n",
         "| rule | issue | Δ $ | Δ %/yr | t (cohorts) | exposure cut | vs null $ | lots changed | losers helped | winners hurt | losers hurt | Δ $ pre-7B | Δ $ 7B |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for nm, r in res["rules"].items():
        t = f"{r['t_cohort']:+.2f} ({r['cohorts']})" if r["t_cohort"] is not None else ""
        L.append(f"| {nm} | {r['issue']} | {r['delta_usd']:+,.0f} | {r['delta_pct_yr']:+.1f} | {t} | {r['exposure_cut']:.0%} | "
                 f"{r['vs_null_usd']:+,.0f} | {r['changed']} | "
                 f"{r['losers_helped']} | {r['winners_hurt']} | {r['losers_hurt']} | {r['by_era']['pre-7B']['delta_usd']:+,.0f} | "
                 f"{r['by_era']['7B']['delta_usd']:+,.0f} |")
    L += ["\n" + "\n".join(f"* **{k}**: {v[2]}." for k, v in RULES.items()),
          "\n## Adaptive manager (walk-forward, out of sample per cohort)\n",
          f"Bar: Δ > 0, t ≥ {BAR_T} over ≥ {BAR_COHORTS} cohorts, ≥ {BAR_N} lots changed, on trades closed before the "
          "cohort's entry day.\n", "| cohort | closed trades seen | rules on | lots | Δ $ |", "|---|---:|---|---:|---:|"]
    L += [f"| {x['cohort']} | {x['evidence_trades']} | {', '.join(x['rules_on']) or '—'} | {x['lots']} | {x['delta_usd']:+,.0f} |" for x in log]
    o = res["manager"]["oos"]
    L.append(f"\nOut of sample: Δ {o['delta_usd']:+,.0f} $ ({o['delta_pct_yr']:+.1f} %/yr), t {o['t_cohort'] if o['t_cohort'] is None else round(o['t_cohort'], 2)}, "
             f"{o['changed']} lots changed, {o['losers_helped']} losers helped, {o['winners_hurt']} winners hurt.")
    open(os.path.join(OUT, "rules.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
