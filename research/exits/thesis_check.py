"""TP3n's thesis check (research/exits/PREREG.md, Amendments 1 and 1b): has anything new appeared since entry that
supports a further move, read from the fund's own frozen daily news records. No prices or returns enter the prompt
(CLAUDE.md 8).

Labels: RUNNING (a headline dated after the entry day reports a new development in the thesis's direction or a dated
catalyst still ahead; quoted), SPENT (nothing new: the default), CONTRADICTED (quoted); NO_NEWS when there is no
headline (no model call).
Three passes through guards.guarded_llm at temperature 0, headlines in a seeded order per pass; a failed pass is re-run
once; the majority wins, a split including CONTRADICTED is CONTRADICTED; without two agreeing valid passes (and no
CONTRADICTED among them) the case is the typed defect `llm_failed`.
"""
import glob
import json
import os
import random
import sys

LABELS = ("SPENT", "RUNNING", "CONTRADICTED")
MAX_HEADLINES, PASSES = 40, 3

SYS = """A stock position was opened on a thesis. You read the news headlines published since it was opened and say
whether anything NEW has appeared since the entry day that supports a further move in the thesis's direction. You do
NOT judge the stock, its price or whether to keep it.
- RUNNING: a headline dated AFTER the entry day reports a new development that supports the thesis (new facts, not a
  recap of what was known at entry), or names a dated catalyst still ahead that the thesis depends on;
- SPENT: nothing new; the headlines since entry only recap, preview or comment on what was already known when the
  position was opened, or are unrelated;
- CONTRADICTED: a headline reports a development that goes against the thesis or meets one of its end conditions.
For RUNNING or CONTRADICTED, quote the headline's own words (an exact substring) with its number; for RUNNING the
headline must be dated after the entry day.
Return JSON only: {"status": "SPENT"|"RUNNING"|"CONTRADICTED", "evidence": [{"headline": int, "quote": str}]}"""


def headlines(base, lid, entry_day, trigger_day):
    """[(day, headline)] from lifecycle/news/<day>.json for days entry_day..trigger_day, first-seen order, deduplicated;
    a day whose news ran past the trigger day's close is dropped (counted)."""
    files = sorted(glob.glob(os.path.join(base, "lifecycle", "news", "20*.json")))
    recs = {os.path.basename(f)[:10]: f for f in files}
    tr = recs.get(trigger_day)
    close = json.load(open(tr)).get("close_ts") if tr else None
    out, seen, late = [], set(), 0
    for day in sorted(d for d in recs if entry_day <= d <= trigger_day):
        x = (json.load(open(recs[day])).get("lots") or {}).get(lid)
        if not x:
            continue
        if close is not None and x.get("news_until") and x["news_until"] > close:
            late += 1
            continue
        for h in x.get("headlines") or []:
            k = " ".join(str(h).lower().split())
            if k and k not in seen:
                seen.add(k)
                out.append((day, k))
    return out[-MAX_HEADLINES:], late


def prompt(lot, hl):
    side = "LONG" if int(lot["side"]) > 0 else "SHORT"
    lines = "\n".join(f"[{i}] {d}: {h}" for i, (d, h) in enumerate(hl))
    return (f"Stock {lot['ticker']}, position {side}, opened at the close of {lot['entry_day']}.\n"
            f"THESIS (the event it rests on): {lot.get('driving_event') or 'not recorded'}\n"
            "Conditions that would end it: " + "; ".join(k for k in (lot.get("kill_conditions") if isinstance(lot.get("kill_conditions"), list) else []) if isinstance(k, str)) +
            f"\n\nHEADLINES since it was opened:\n{lines}")


def checker(hl, entry_day=""):
    def check(o):
        if not isinstance(o, dict) or o.get("status") not in LABELS or not isinstance(o.get("evidence"), list):
            return "status (SPENT|RUNNING|CONTRADICTED) and an evidence list are required"
        ok = after = 0
        for ev in o["evidence"]:
            i, q = ev.get("headline"), " ".join(str(ev.get("quote") or "").lower().split())
            if not (isinstance(i, int) and 0 <= i < len(hl)):
                return "each evidence item needs a valid headline number"
            if q and q in hl[i][1]:
                ok += 1
                after += hl[i][0] > entry_day
            elif q:
                return f"quote for headline {i} is not an exact substring of it"
        if o["status"] == "CONTRADICTED" and not ok:
            return "CONTRADICTED needs at least one exact quote from a headline"
        if o["status"] == "RUNNING" and not after:
            return f"RUNNING needs an exact quote from a headline dated after the entry day ({entry_day})"
        return None
    return check


def combine(votes):
    """Majority of the valid passes; a split that includes CONTRADICTED is CONTRADICTED; else None (llm_failed)."""
    v = [x for x in votes if x in LABELS]
    if len(v) < 2:
        return None
    c = {k: v.count(k) for k in LABELS}
    top = max(LABELS, key=lambda k: c[k])
    if c["CONTRADICTED"] >= 2 or (c[top] < 2 and c["CONTRADICTED"]):
        return "CONTRADICTED"
    return top if c[top] >= 2 else None


def label(lot, hl, key, llm=None):
    """The label record for one trigger. llm(system, user, check, temperature) -> (status, out, meta, err, log)."""
    if not hl:
        return {"label": "NO_NEWS", "headlines": 0}
    if llm is None:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "fund"))
        import guards                                                  # research desks call the model through guards
        llm = guards.guarded_llm
    passes = []
    for k in range(PASSES):
        xs = list(range(len(hl)))
        random.Random(f"{key}|{k}").shuffle(xs)
        order = [hl[i] for i in xs]
        check = checker(order, str(lot["entry_day"])[:10])
        got = None
        for attempt in range(2):                                        # a failed pass is re-run once (rule 7)
            st, out, meta, err, log = llm(SYS, prompt(lot, order), check, temperature=0.0)
            got = {"pass": k, "attempt": attempt, "status": st, "label": (out or {}).get("status") if st == "ok" else None,
                   "evidence": [{"day": order[e["headline"]][0], "headline": order[e["headline"]][1], "quote": e.get("quote")}
                                for e in (out or {}).get("evidence", []) if st == "ok"],
                   "error": err, "provider": (meta or {}).get("provider"), "log": log}
            if st == "ok":
                break
        passes.append(got)
    lab = combine([p["label"] for p in passes])
    rec = {"label": lab, "headlines": len(hl), "votes": [p["label"] for p in passes], "passes": passes}
    if lab is None:
        rec["defect"] = "llm_failed"
    return rec
