"""Trade post-mortem, step 2: issues per trade, reduced to failure classes (reporting only).

    python research/postmortem/diagnose.py      # reads out/trades.json, paths.csv -> out/issues.json, out/issues.md

Each detector is a fixed, mechanical test on one trade's record (thesis, decisions, news checks, residual path), so
the same records always give the same tags; thresholds are in units of the lot's own residual volatility sigma_e
(frozen at entry), so a 3% move means more for a utility than for SMCI. A detector says whether its issue is
OBSERVABLE AT DECISION TIME (ex ante) or only in hindsight (ex post): only ex-ante issues can become rules.

Reduction: every detector belongs to one layer of the trade's life

    SIGNAL   the information was wrong, already in the price, or not about this firm
    SIZING   the position was enlarged on news that was not new, not about the firm, or into a loss
    EXIT     the exit came late, gave back a gain, cut just before a reversal, or held dead money
    RISK     the loss came from a gap, a crowded theme, the hedge or a market shock rather than the thesis

and the report ranks layers and issues by the dollars in losing trades that carry them (a trade can carry several,
so the columns do not add up), and, for ex-ante issues, compares flagged with unflagged trades over ALL closed trades,
winners included: an issue that is as common among winners is not a cause of loss.
"""

import json
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
HARD = {"earnings", "guidance", "capital_return"}
SOFT = {"product_launch", "partnership", "leadership", "macro_readthrough", "mna_rumour", "other"}
STOP_W = 1.0                       # "deep" adverse excursion: one barrier width W

LAYERS = {
    "S1": ("SIGNAL", "market disagreed before entry", True,
           "side x residual move from the signal close to the entry close <= -0.5 sigma sqrt(k)"),
    "S2": ("SIGNAL", "chased: move already made", True,
           "side x residual move from the signal close to the entry close >= +1.5 sigma sqrt(k)"),
    "S3": ("SIGNAL", "soft or unclassified thesis", True, "desk event type not earnings / guidance / capital return"),
    "S4": ("SIGNAL", "read-through from another firm", True, "desk cross_firm label"),
    "S5": ("SIGNAL", "thesis intact, price failed", False,
           "no kill condition flagged while held, yet the residual ended <= -1 sigma sqrt(sessions)"),
    "Z1": ("SIZING", "added on recycled or other-firm news", True,
           "an increase whose quoted news repeats the entry thesis (>= 2 shared numbers or word overlap >= 0.25) "
           "or does not name the company"),
    "Z2": ("SIZING", "added into a loss", True, "an increase while the lot's R < 0"),
    "E1": ("EXIT", "kill came late", False, "news exit or reduction after R had already reached -1 W"),
    "E2": ("EXIT", "gave back a gain", False, "MFE >= 0.75 W, closed at a net loss"),
    "E3": ("EXIT", "cut before a reversal", False, "losing exit, then >= +1 sigma sqrt(5) in the lot's favour in 5 sessions"),
    "E4": ("EXIT", "dead money", False, ">= 10 sessions, |residual| < 0.5 sigma sqrt(sessions)"),
    "K1": ("RISK", "single-session gap", False, "worst session <= -3 sigma and >= 40% of the trade's gross loss"),
    "K2": ("RISK", "crowded theme", True, ">= 3 lots on the same side in the same sector entered in the same cohort"),
    "K3": ("RISK", "market-shock sessions", False, ">= 50% of the residual loss on sessions with |SPY| >= 1.5%"),
}


def truthy(x):
    """Desk labels arrive as True / 1.0 / NaN after the JSON round trip."""
    return x is not None and not (isinstance(x, float) and np.isnan(x)) and bool(x)


def num_tokens(s):
    return set(re.findall(r"\d+(?:\.\d+)?", s or ""))


def words(s):
    return {w for w in re.findall(r"[a-z]{4,}", (s or "").lower())}


def company_tokens(t, security):
    toks = {t.lower().replace(".", "")}
    for w in re.findall(r"[A-Za-z]{3,}", security or ""):
        if w.lower() not in {"inc", "corp", "corporation", "company", "group", "holdings", "the", "class", "and", "co"}:
            toks.add(w.lower())
            break
    return toks


def recycled(q, thesis, t, security):
    """(repeats the thesis, names the company) for one quote."""
    shared = num_tokens(q) & num_tokens(thesis)
    w1, w2 = words(q), words(thesis)
    jac = len(w1 & w2) / max(1, len(w1 | w2))
    names = any(tok in (q or "").lower() for tok in company_tokens(t, security))
    return (len(shared) >= 2 or jac >= 0.25), names


def detect(T, P):
    """One row per trade with a boolean per detector and the dollars each attributable detector touches."""
    P = P.copy()
    P["u"] = P["side"] * P["e"]
    rows = []
    crowd = T.groupby(["cohort", "side", "sector"])["id"].transform("count")
    for i, t in T.iterrows():
        p = P[P["id"] == t["id"]].sort_values("k")
        sig, n = t["sigma_e"], max(1, int(t["sessions"]))
        R = p["u"].cumsum().to_numpy() if len(p) else np.zeros(0)
        W = t["W"]
        f = {k: False for k in LAYERS}
        dol = {k: 0.0 for k in LAYERS}
        pre, kp = t["pre_entry_move"], max(1, int(t.get("pre_k") or 1))
        if pre is not None and np.isfinite(pre) and np.isfinite(sig):
            f["S1"] = pre <= -0.5 * sig * np.sqrt(kp)
            f["S2"] = pre >= 1.5 * sig * np.sqrt(kp)
        et = t["event_type"]
        f["S3"] = not (et in HARD or truthy(t["hard"]))
        f["S4"] = truthy(t["cross_firm"])
        f["S5"] = bool(t["news_flags"] == 0 and len(R) and R[-1] <= -sig * np.sqrt(n))
        # sizing: each increase, the P&L its added notional earned afterwards
        dec = t["decisions"]
        for j, d in enumerate(dec):
            if d["action"] != "news_increase":
                continue
            q = next((x["quotes"] for x in t["increase_quotes"] if x["day"] == d["day"]), [])
            rec = [recycled(x, t["driving_event"] or "", t["ticker"], t["security"]) for x in q]
            bad = (not rec) or any(r for r, _ in rec) or not any(nm for _, nm in rec)
            Rz = d.get("R") or 0.0
            after = p[p["day"] > d["day"]]
            share = (abs(d["to"]) - abs(d["from"])) / abs(d["to"]) if d["to"] else 0.0
            added = float((after["pnl_e"] * share).sum())   # until the next resize: an approximation, see README
            if bad:
                f["Z1"] = True
                dol["Z1"] += added
            if Rz < 0:
                f["Z2"] = True
                dol["Z2"] += added
        # exits
        if len(R) and np.isfinite(W):
            deep = np.where(R <= -STOP_W * W)[0]
            kills = [d for d in dec if d["action"] in ("news_exit", "news_reduce")]
            if len(deep) and kills:
                d_deep = p["day"].iloc[deep[0]]
                if kills[0]["day"] > d_deep:
                    f["E1"] = True
                    dol["E1"] = float(p.loc[p["day"] > d_deep, "pnl_e"].sum())
        f["E2"] = bool(t["closed"] and (t["mfe_W"] or 0) >= 0.75 and t["net"] < 0)
        if t["closed"] and t["net"] < 0 and t["post5"] is not None and np.isfinite(t["post5"]) and np.isfinite(sig):
            f["E3"] = t["post5"] >= sig * np.sqrt(5)
        f["E4"] = bool(n >= 10 and len(R) and abs(R[-1]) < 0.5 * sig * np.sqrt(n))
        # risk
        loss = -float(p.loc[p["pnl_e"] < 0, "pnl_e"].sum()) if len(p) else 0.0
        if len(p) and np.isfinite(sig):
            w = p.loc[p["u"].idxmin()]
            f["K1"] = bool(w["u"] <= -3 * sig and -w["pnl_e"] >= 0.4 * loss and w["pnl_e"] < 0)
            dol["K1"] = float(w["pnl_e"]) if f["K1"] else 0.0
            shock = p["spy"].abs() >= 0.015
            f["K3"] = bool(t["pnl_e"] < 0 and loss > 0 and float(p.loc[shock, "pnl_e"].sum()) <= -0.5 * loss)
        f["K2"] = bool(crowd.loc[i] >= 3)
        rows.append({"id": t["id"], **{k: bool(v) for k, v in f.items()}, **{f"usd_{k}": v for k, v in dol.items() if v}})
    return pd.DataFrame(rows).fillna(0.0)


def perm_p(y, flag, block, n=20000, seed=7):
    """Two-sided p of mean(y | flag) - mean(y | not flag), flags permuted within blocks (entry cohort), so a
    cohort's common market move cannot create the difference."""
    y, flag, block = np.asarray(y, float), np.asarray(flag, bool), np.asarray(block)
    if flag.all() or not flag.any():
        return np.nan, np.nan
    obs = y[flag].mean() - y[~flag].mean()
    rng = np.random.default_rng(seed)
    idx = [np.where(block == b)[0] for b in np.unique(block)]
    cnt = 0
    for _ in range(n):
        g = flag.copy()
        for ix in idx:
            g[ix] = rng.permutation(flag[ix])
        if g.all() or not g.any():
            continue
        cnt += abs(y[g].mean() - y[~g].mean()) >= abs(obs) - 1e-12
    return float(obs), (cnt + 1) / (n + 1)


def report(T, F):
    D = T.merge(F, on="id")
    C = D[D["closed"]].copy()
    L = C[C["net"] < 0]
    out = {"n_closed": int(len(C)), "n_losers": int(len(L)), "loss_usd": float(L["net"].sum()),
           "win_usd": float(C.loc[C["net"] >= 0, "net"].sum()), "issues": []}
    for k, (layer, label, ex_ante, rule) in LAYERS.items():
        fl, fw = L[k], C.loc[C["net"] >= 0, k]
        r = {"code": k, "layer": layer, "issue": label, "ex_ante": ex_ante, "rule": rule,
             "losers": int(fl.sum()), "winners": int(fw.sum()),
             "share_losers": float(fl.mean()) if len(L) else None,
             "share_winners": float(fw.mean()) if len(fw) else None,
             "usd_losers_with_issue": float(L.loc[fl, "net"].sum()),
             "usd_attributed": float(D[f"usd_{k}"].sum()) if f"usd_{k}" in D else None}
        if ex_ante:
            diff, pv = perm_p(C["net"], C[k], C["cohort"])
            r.update(mean_flag=float(C.loc[C[k], "net"].mean()) if C[k].any() else None,
                     mean_clear=float(C.loc[~C[k], "net"].mean()) if (~C[k]).any() else None,
                     diff=diff, p_perm=pv, n_flag=int(C[k].sum()))
        out["issues"].append(r)
    lay = {}
    for k, (layer, *_ ) in LAYERS.items():
        lay.setdefault(layer, []).append(k)
    out["layers"] = [{"layer": g, "losers_touched": int(L[ks].any(axis=1).sum()),
                      "usd_losers_touched": float(L.loc[L[ks].any(axis=1), "net"].sum())} for g, ks in lay.items()]
    out["trades"] = [{"id": r["id"], "net": r["net"], "era": r["era"], "exit": r["exit_rule"],
                      "issues": [k for k in LAYERS if r[k]]} for _, r in C.sort_values("net").iterrows()]
    return out


def life_tables(T, P):
    """Where in a lot's life the money is made or lost, and what the day's news check said about the next session."""
    P = P.merge(T[["id", "era"]], on="id").sort_values(["id", "k"])
    P["u"] = P["side"] * P["e"]
    P["seg"] = pd.cut(P["k"], [0, 1, 3, 5, 15, 999], labels=["1", "2-3", "4-5", "6-15", "16+"]).astype(str)
    seg = [{"era": e, "seg": g, "sessions": int(len(x)), "mean_bp": float(x["u"].mean() * 1e4),
            "t": float(x["u"].mean() / (x["u"].std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 else None,
            "usd": float(x["pnl_e"].sum())}
           for (e, g), x in P.groupby(["era", "seg"])]
    order = {"1": 0, "2-3": 1, "4-5": 2, "6-15": 3, "16+": 4}
    seg.sort(key=lambda r: (r["era"] != "7B", order[r["seg"]]))
    P["u_next"] = P.groupby("id")["u"].shift(-1)
    ver = []
    for v, x in P.groupby(P["verdict"].fillna("no check")):
        y = x["u_next"].dropna()
        if len(y) > 2:
            ver.append({"verdict": v, "n": int(len(y)), "next_bp": float(y.mean() * 1e4),
                        "t": float(y.mean() / (y.std(ddof=1) / np.sqrt(len(y))))})
    return seg, ver


def increase_labels(T, P):
    """The news behind each increase, by hand label (increase_labels.json), with the added notional's residual until
    the lot's next resize, and the mechanical Z1 detector's recall against the labels."""
    fp = os.path.join(HERE, "increase_labels.json")
    if not os.path.exists(fp):
        return None
    lab = {k: v for k, v in json.load(open(fp)).items() if not k.startswith("_")}
    th, rows = T.set_index("id"), []
    for k, v in lab.items():
        lid, day = k.rsplit("|", 1)
        if lid not in th.index:
            continue
        t = th.loc[lid]
        d = next((d for d in t["decisions"] if d["action"] == "news_increase" and d["day"] == day), None)
        if d is None:
            continue
        q = next((x["quotes"] for x in t["increase_quotes"] if x["day"] == day), [])
        rec = [recycled(x, t["driving_event"] or "", t["ticker"], t["security"]) for x in q]
        det = (not rec) or any(r for r, _ in rec) or not any(nm for _, nm in rec)
        nxt = [x["day"] for x in t["decisions"] if x["day"] > day]
        p = P[(P["id"] == lid) & (P["day"] > day) & (P["day"] <= (nxt[0] if nxt else "9999"))]
        share = (abs(d["to"]) - abs(d["from"])) / abs(d["to"]) if d["to"] else 0.0
        rows.append({"label": v, "det": bool(det), "usd": float((p["pnl_e"] * share).sum()),
                     "bp": float((p["side"] * p["e"]).sum() * 1e4)})
    D = pd.DataFrame(rows)
    bad = D["label"] != "novel"
    return {"by_label": [{"label": g, "n": int(len(x)), "added_usd": float(x["usd"].sum()), "mean_bp": float(x["bp"].mean())}
                         for g, x in D.groupby("label")],
            "recall": [int((D["det"] & bad).sum()), int(bad.sum())],
            "false_alarms": [int((D["det"] & ~bad).sum()), int((~bad).sum())]}


def to_md(o, T):
    L = [f"# Post-mortem of closed lifecycle trades\n",
         f"Closed lots: {o['n_closed']}; losing (hedged residual, net of 5 bp a side): {o['n_losers']}, "
         f"${o['loss_usd']:,.0f}; winners ${o['win_usd']:,.0f}.\n",
         "## Failure layers (losing trades touched; a trade can sit in several)\n",
         "| layer | losers | $ in those losers |", "|---|---:|---:|"]
    L += [f"| {x['layer']} | {x['losers_touched']} | {x['usd_losers_touched']:,.0f} |" for x in o["layers"]]
    L += ["\n## Issues\n",
          "Share = how often the issue appears among losers vs winners. For ex-ante issues, `flag - clear` is the mean "
          "net $ per closed trade with the issue minus without, over all closed trades, and p is a permutation p "
          "within entry cohorts. Attributed $ = the P&L of the part of the trade the issue explains (added notional "
          "after a bad increase, loss after the late kill point, the gap session).\n",
          "| code | layer | issue | ex ante | losers | winners | $ in losers with it | attributed $ | flag − clear $/trade | p |",
          "|---|---|---|:-:|---:|---:|---:|---:|---:|---:|"]
    for x in o["issues"]:
        d = f"{x['diff']:+,.0f} (n={x['n_flag']})" if x.get("diff") is not None and np.isfinite(x.get("diff") or np.nan) else ""
        pv = f"{x['p_perm']:.3f}" if x.get("p_perm") is not None and np.isfinite(x.get("p_perm") or np.nan) else ""
        at = f"{x['usd_attributed']:,.0f}" if x["usd_attributed"] else ""
        L.append(f"| {x['code']} | {x['layer']} | {x['issue']} | {'yes' if x['ex_ante'] else 'no'} | {x['losers']} | "
                 f"{x['winners']} | {x['usd_losers_with_issue']:,.0f} | {at} | {d} | {pv} |")
    L += ["\n## Where in the life the money went (side x residual per lot-session)\n",
          "| era | session of the lot | lot-sessions | mean bp | t | $ |", "|---|---|---:|---:|---:|---:|"]
    L += [f"| {x['era']} | {x['seg']} | {x['sessions']} | {x['mean_bp']:+.1f} | {x['t']:+.2f} | {x['usd']:,.0f} |"
          for x in o["segments"]]
    L += ["\nSessions are not independent across lots (one market), so these t are optimistic.\n",
          "## What the daily news check said, and the next session\n",
          "| verdict that day | n | next session, mean bp | t |", "|---|---:|---:|---:|"]
    L += [f"| {x['verdict']} | {x['n']} | {x['next_bp']:+.1f} | {x['t']:+.2f} |" for x in o["verdicts"]]
    if o.get("increases"):
        x = o["increases"]
        L += ["\n## What the news increases acted on (hand labels, increase_labels.json)\n",
              "Added notional's residual until the lot's next resize. The labeller saw the outcomes (a known bias).\n",
              "| news behind the increase | n | added notional $ | mean bp |", "|---|---:|---:|---:|"]
        L += [f"| {r['label']} | {r['n']} | {r['added_usd']:,.0f} | {r['mean_bp']:+.0f} |" for r in x["by_label"]]
        L.append(f"\nMechanical detector Z1 vs the labels: finds {x['recall'][0]} of {x['recall'][1]} non-novel "
                 f"increases, false alarms on {x['false_alarms'][0]} of {x['false_alarms'][1]} novel ones.")
    L += ["\n## Detector definitions\n"] + [f"* **{k}** {v[1]}: {v[3]}." for k, v in LAYERS.items()]
    L += ["\n## Losing trades\n", "| lot | era | exit | net $ | issues |", "|---|---|---|---:|---|"]
    th = T.set_index("id")
    for x in o["trades"]:
        if x["net"] < 0:
            L.append(f"| {x['id']} ({th.at[x['id'], 'driving_event'][:70] if th.at[x['id'], 'driving_event'] else ''}) | "
                     f"{x['era']} | {x['exit']} | {x['net']:,.0f} | {' '.join(x['issues'])} |")
    return "\n".join(L) + "\n"


def main():
    T = pd.read_json(os.path.join(OUT, "trades.json"))
    P = pd.read_csv(os.path.join(OUT, "paths.csv"))
    F = detect(T, P)
    F.to_csv(os.path.join(OUT, "flags.csv"), index=False)
    o = report(T, F)
    o["segments"], o["verdicts"] = life_tables(T, P)
    o["increases"] = increase_labels(T, P)
    json.dump(o, open(os.path.join(OUT, "issues.json"), "w"), indent=1, default=float)
    open(os.path.join(OUT, "issues.md"), "w").write(to_md(o, T))
    print(to_md(o, T)[:6000])


if __name__ == "__main__":
    main()
