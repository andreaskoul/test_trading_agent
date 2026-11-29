"""Trade post-mortem, step 1: the closed-trade ledger (reporting only; nothing in the fund reads it).

    python research/postmortem/ledger.py [--state DIR]      # -> research/postmortem/out/trades.json, paths.csv

One row per lifecycle lot (cohort|ticker) of the live model book (fund_state/live/lifecycle/state.json), with
everything the post-mortem needs, all taken from records frozen at first use:

* thesis: the desk's call for the name (driving event, event type, hard / structural / cross-firm labels, kill
  conditions, catalyst), the dispersion of its samples, the fund weight and the entry check (move since the signal,
  "priced in" flag);
* life: every decision on the lot (entry, increases, reductions, exits) with its notional;
* path: per session held, the raw return r, SPY's return, the hedged residual e = r - beta x r_SPY (beta = the
  cohort's hedge beta, as fund/attribution.py), the lot's notional before the session and the dollar P&L on it;
* news: per session, the kill checker's verdict, matched / partial / hard-news counts and the headlines it read;
  the horizon-end reviews (CONFIRMING / CONTRADICTING / STALE);
* outcome: residual and raw dollar P&L, costs at 5 bp a side, MFE / MAE in units of the lot's barrier width W, the
  worst single session, the exit rule, and what the stock did in the 5 and 10 sessions after the exit.

Timing: decisions trade at the close of their day (fund/lifecycle.py, pre-close), so a lot earns the returns of the
sessions after its entry day up to and including its exit day.
"""

import argparse
import glob
import gzip
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
COST = 0.0005                       # the fund's registered cost model, 5 bp a side
P7B = "2026-10-28"                  # the live record's clock (memory: experiment-thoughts-not-deploy)
EXIT = {"horizon", "capacity", "news_exit", "flip_close", "stop", "target", "slot", "checkpoint", "caps_rebalance"}


def extract_state(ref="origin/fund-data"):
    """fund_state/live from the fund-data branch into a temporary directory (read only)."""
    d = tempfile.mkdtemp(prefix="pm_state_")
    raw = subprocess.run(["git", "archive", ref, "fund_state/live"], capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(raw)).extractall(d)
    return os.path.join(d, "fund_state", "live")


def load_returns(base):
    R = pd.read_csv(os.path.join(base, "lifecycle", "returns.csv"), parse_dates=["date"])
    return R.pivot_table(index="date", columns="ticker", values="ret", aggfunc="first").sort_index()


def cohorts(base):
    out = {}
    for wd in sorted(glob.glob(os.path.join(base, "20*"))):
        a = os.path.basename(wd)
        lp, bp, sp = (os.path.join(wd, f) for f in ("lifecycle.json", "book.json", "screen.json"))
        if not os.path.exists(lp):
            continue
        L = json.load(open(lp))
        beta, sector, name = {}, {}, {}
        if os.path.exists(sp):
            S = pd.DataFrame(json.load(open(sp))["rows"]).set_index("ticker")
            beta = (S["beta_hedge"] if "beta_hedge" in S else S["beta60"]).fillna(1.0).to_dict()
            sector = S["GICS Sector"].to_dict() if "GICS Sector" in S else {}
            name = S["Security"].to_dict() if "Security" in S else {}
        w = (json.load(open(bp)).get("books") or {}).get("fund", {}) if os.path.exists(bp) else {}
        out[a] = {"names": L.get("names", {}) or {}, "beta": beta, "w": w, "entry_day": L.get("entry_day"),
                  "sector": sector, "security": name}
    return out


def news_checks(base):
    """{day: {lot id: check}} from lifecycle/news/<day>.json."""
    out = {}
    for p in sorted(glob.glob(os.path.join(base, "lifecycle", "news", "20*.json"))):
        try:
            out[os.path.basename(p)[:10]] = (json.load(open(p)).get("lots") or {})
        except (OSError, ValueError):
            pass
    return out


def entry_checks(base):
    out = {}
    for p in sorted(glob.glob(os.path.join(base, "lifecycle", "live", "20*.json"))):
        try:
            out[os.path.basename(p)[:10]] = json.load(open(p)).get("entry_check") or {}
        except (OSError, ValueError):
            pass
    return out


def dispersion(samples):
    """Share of the desk's samples that agree with the modal event type and with the modal structural label."""
    s = [x for x in (samples or []) if isinstance(x, dict)]
    if not s:
        return None, None
    def agree(k):
        v = [str(x.get(k)) for x in s]
        return max(v.count(u) for u in set(v)) / len(v)
    return agree("event_type"), agree("structural")


def build(base):
    S = json.load(open(os.path.join(base, "lifecycle", "state.json")))
    R, C, N, EC = load_returns(base), cohorts(base), news_checks(base), entry_checks(base)
    FZ = json.load(open(os.path.join(base, "lifecycle", "entries.json")))     # frozen entry beta and sigma_e
    days = R.index
    by = {}
    for e in S["events"]:
        if "|" in str(e.get("id")) and e.get("action") != "hedge":
            by.setdefault(e["id"], []).append(e)
    reviews = {}
    for r in S.get("reviews", []):
        reviews.setdefault(r["id"], []).append(r)
    trades, paths = [], []
    for lid, ev in by.items():
        ev = sorted(ev, key=lambda e: e["day"])
        ent = next((e for e in ev if e["action"] == "entry"), None)
        if ent is None or not np.sign(ent["to"]):
            continue
        a, t = lid.split("|", 1)
        side = int(np.sign(ent["to"]))
        c = C.get(a, {})
        info = c.get("names", {}).get(t) or {}
        out = info.get("out") or {}
        fz = FZ.get(f"{lid}|{ent['day']}") or {}
        beta = float(fz.get("beta") or c.get("beta", {}).get(t, 1.0))   # the beta the book froze at entry
        sigma = float(fz.get("sigma_e") or np.nan)
        d0 = pd.Timestamp(ent["day"])
        shut = [e for e in ev if e is not ent and abs(e["to"]) < 1e-9 and pd.Timestamp(e["day"]) >= d0]
        closed = bool(shut)
        d1 = pd.Timestamp(shut[0]["day"]) if closed else days[-1]
        held = days[(days > d0) & (days <= d1)]
        if t not in R or "SPY" not in R:
            continue
        # notional before each session: reset by each decision, drifting with the raw return in between
        set_at = {pd.Timestamp(e["day"]): abs(e["to"]) for e in ev}
        notional, cost, prow = abs(ent["to"]), COST * abs(ent["to"]), []
        for e in ev[1:]:
            cost += COST * abs(e["to"] - e["from"])
        cum_e = cum_raw = 0.0
        for k, d in enumerate(held, 1):
            r, m = R.at[d, t], R.at[d, "SPY"]
            r = float(r) if np.isfinite(r) else 0.0         # a missing session is marked flat, as fund/score.py
            m = float(m) if np.isfinite(m) else 0.0
            e_ = r - beta * m
            pnl_e, pnl_r = side * notional * e_, side * notional * r
            cum_e += pnl_e
            cum_raw += pnl_r
            chk = (N.get(str(d.date())) or {}).get(lid) or {}
            prow.append({"id": lid, "ticker": t, "day": str(d.date()), "k": k, "side": side, "notional": notional,
                         "r": float(r), "spy": float(m), "e": float(e_), "pnl_e": pnl_e, "pnl_raw": pnl_r,
                         "cum_e": cum_e, "cum_raw": cum_raw, "verdict": chk.get("verdict"),
                         "matched": chk.get("matched"), "partial": chk.get("partial"), "hard": chk.get("hard"),
                         "n_headlines": len(chk.get("headlines") or [])})
            notional = notional * (1 + r)
            if d in set_at:
                notional = set_at[d]
        p = pd.DataFrame(prow)
        W = float(ent.get("W") or np.nan)
        n0 = abs(ent["to"])
        if len(p):
            unit = (p["e"] * side).cumsum()
            mfe, mae = float(max(unit.max(), 0)), float(min(unit.min(), 0))
            worst = p.loc[(p["e"] * side).idxmin()]
            worst_bp, worst_day = float(worst["e"] * side * 1e4), worst["day"]
        else:
            unit, mfe, mae, worst_bp, worst_day = pd.Series(dtype=float), 0.0, 0.0, None, None
        after = days[days > d1]
        post = {}
        for h in (5, 10):
            if closed and len(after) >= h:
                v = (R[t] - beta * R["SPY"]).reindex(after[:h])
                post[f"post{h}"] = float(side * v.sum()) if v.notna().all() else None
            else:
                post[f"post{h}"] = None
        pre_d = days[(days > pd.Timestamp(a)) & (days <= d0)]
        pre = (R[t] - beta * R["SPY"]).reindex(pre_d)
        x = (EC.get(ent["day"]) or {}).get(t) or {}
        de, ds = dispersion(info.get("samples"))
        chk_days = [r for r in prow if r["verdict"]]
        inc_q = []                                   # the news each increase acted on: the checker's own quotes
        for e in ev:
            if e["action"] == "news_increase":
                chk = (N.get(e["day"]) or {}).get(lid) or {}
                q = [((ps.get("out") or {}).get("hard_news_same_direction") or {}).get("quote") or ""
                     for ps in chk.get("passes") or [] if ps.get("status") == "ok"]
                inc_q.append({"day": e["day"], "quotes": [x for x in q if x]})
        trades.append({
            "id": lid, "ticker": t, "cohort": a, "side": side, "era": "7B" if ent["day"] >= P7B else "pre-7B",
            "entry_day": ent["day"], "exit_day": str(d1.date()) if closed else None, "closed": closed,
            "exit_rule": shut[0]["action"] if closed else "open", "sessions": int(len(held)),
            "H": info.get("H"), "W": W, "sigma_e": sigma, "beta": beta,
            "sector": c.get("sector", {}).get(t), "security": c.get("security", {}).get(t), "n0": n0, "n_max": float(max(abs(e["to"]) for e in ev)),
            "increases": sum(e["action"] == "news_increase" for e in ev),
            "reductions": sum(e["action"] == "news_reduce" for e in ev),
            "extended": any(e["action"] == "horizon_extend" for e in ev),
            "decisions": [{k: e.get(k) for k in ("day", "action", "from", "to", "R", "days_held")} for e in ev],
            "event_type": out.get("event_type"), "hard": out.get("hard"), "structural": out.get("structural"),
            "cross_firm": out.get("cross_firm"), "complex": out.get("complex"), "first_report": out.get("first_report"),
            "driving_event": out.get("driving_event"), "kill_conditions": out.get("kill_conditions"),
            "first_reported": out.get("first_reported"), "catalyst_date": out.get("catalyst_date"),
            "desk_weight": c.get("w", {}).get(t), "agree_type": de, "agree_struct": ds,
            "p_entry": x.get("p_entry"), "priced_in": x.get("priced_in_entry"),
            "pre_entry_move": float(side * pre.sum()) if len(pre) and pre.notna().all() else None, "pre_k": int(len(pre)),
            "pnl_e": float(p["pnl_e"].sum()) if len(p) else 0.0, "pnl_raw": float(p["pnl_raw"].sum()) if len(p) else 0.0,
            "cost": cost, "R_unit": float(unit.iloc[-1]) if len(unit) else 0.0, "mfe": mfe, "mae": mae,
            "mfe_W": mfe / W if W else None, "mae_W": mae / W if W else None,
            "worst_bp": worst_bp, "worst_day": worst_day,
            "news_checks": len(chk_days), "increase_quotes": inc_q,
            "news_flags": sum(1 for r in chk_days if (r["matched"] or 0) + (r["partial"] or 0) > 0),
            "news_hard_same": sum(1 for r in chk_days if (r["hard"] or 0) >= 2),
            "first_flag_day": next((r["day"] for r in chk_days if (r["matched"] or 0) + (r["partial"] or 0) > 0), None),
            "reviews": [{k: r.get(k) for k in ("day", "decision", "label", "z", "kill_hit")} for r in reviews.get(lid, [])],
            **post})
        paths.extend(prow)
    T = pd.DataFrame(trades)
    T["net"] = T["pnl_e"] - T["cost"]
    return T, pd.DataFrame(paths), S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="an extracted fund_state/live directory (default: git archive origin/fund-data)")
    a = ap.parse_args()
    base = a.state or extract_state()
    T, P, S = build(base)
    os.makedirs(OUT, exist_ok=True)
    T.to_json(os.path.join(OUT, "trades.json"), orient="records", indent=1)
    P.to_csv(os.path.join(OUT, "paths.csv"), index=False)
    # gate: the rebuilt lots must reproduce the book's own daily lot P&L, else nothing downstream is meaningful
    book = pd.DataFrame(S["rows"]).set_index("date")["pnl_lots"]
    mine = P.groupby("day")["pnl_raw"].sum().reindex(book.index).fillna(0.0)
    gap = float((book - mine).abs().max())
    if gap > 1.0:
        sys.exit(f"ledger does not reconcile with the book: max daily gap ${gap:,.2f}")
    cl = T[T["closed"]]
    print(f"{len(T)} lots, {len(cl)} closed ({(cl['net'] < 0).sum()} losing on hedged residual net of cost); "
          f"state updated {S.get('updated')}; reconciles with the book's daily lot P&L (max gap ${gap:.2f})")


if __name__ == "__main__":
    main()
