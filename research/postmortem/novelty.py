"""Is the news a position was enlarged on actually new? A grounded LLM label per news increase (research only).

    python3 ~/.claude/hooks/with_secrets.py 'python3 research/postmortem/novelty.py [--only-new]'

For each news_increase in out/trades.json, the kill checker's first quote (the one the hand labels were made from) is
classified against the lot's thesis as one of:

    recycled    the same event as the entry thesis: a re-report, a syndication, the print the thesis already described
    other_firm  another company's news, or a report of a price move
    irrelevant  not hard news about this firm's thesis
    novel       a new firm-specific event

Three passes (two wordings; the second order puts the quote before the thesis), temperature 0, fixed schema, no
prices. Each answer must quote 8-200 characters of evidence verbatim from the article (grounding), else the validator
rejects it and guards.guarded_llm gives one repair turn; a pass that fails on transport is re-run once. A label needs
at least two passes agreeing. A quote under 20 characters or a missing thesis is an input defect: no call.

Writes out/novelty.json ({"<lot>|<day>": label}, ok labels only, merged with earlier ones) and appends every record,
with the rejected raw answers and providers, to out/novelty_log.jsonl; then exits 1 if more than 25% of the batch
failed (guards.quality_gate). The labels are used by the post-mortem only if the one-time validation passed
(validate_novelty.py, PREREG.md "H5 detector").
"""
import argparse
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "fund"))
from guards import guarded_llm, quality_gate                      # noqa: E402

OUT = os.path.join(HERE, "out")
LABELS = ("recycled", "other_firm", "irrelevant", "novel")
DEFS = """Labels:
- recycled: the article reports the same event as the thesis (a re-report, a syndication, a recap, or the results/guidance the thesis already describes).
- other_firm: the article is about another company's news, or only reports a share-price move.
- irrelevant: the article is about the company but is not hard news bearing on the thesis (a minor deal, a listicle, an opinion).
- novel: the article reports a new event about the company itself, after or beyond the thesis event."""
SYSTEM = [
    "You check whether a news article reports NEW information about a company, relative to an investment thesis "
    "that was formed earlier. " + DEFS + "\nAnswer as JSON only: {\"label\": one of the four labels, \"evidence\": "
    "a short span copied verbatim from the article that shows it}.",
    "You are an editor deduplicating a news feed. Decide whether the article below is new firm-specific news or a "
    "repeat, another firm's story, or noise, compared with the earlier story summarised as the thesis. " + DEFS +
    "\nReturn JSON only: {\"label\": \"recycled\" | \"other_firm\" | \"irrelevant\" | \"novel\", \"evidence\": "
    "an exact quote from the article, 8 to 200 characters}.",
]


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def build_user(company, thesis, first_reported, quote, quote_first=False):
    t = f"Company: {company}\nThesis (first reported {first_reported}): {thesis}"
    a = f"Article excerpt:\n\"\"\"{quote}\"\"\""
    return (a + "\n\n" + t if quote_first else t + "\n\n" + a)


def check_for(quote):
    q = norm(quote)

    def chk(o):
        if not isinstance(o, dict) or o.get("label") not in LABELS:
            return f"label must be one of {list(LABELS)}"
        ev = o.get("evidence")
        if not isinstance(ev, str) or not 8 <= len(ev.strip()) <= 200:
            return "evidence must be a string of 8-200 characters"
        if norm(ev) not in q:
            return "evidence is not a verbatim span of the article excerpt"
        return None
    return chk


def classify(company, thesis, first_reported, quote, passes=3):
    if not thesis or len((quote or "").strip()) < 20:
        return {"status": "input_defect", "label": None, "votes": [], "evidence": [], "providers": [], "log": []}
    plan = [(SYSTEM[0], False), (SYSTEM[1], False), (SYSTEM[0], True)][:passes]
    votes, evidence, providers, logs = [], [], [], []
    for system, qf in plan:
        user = build_user(company, thesis, first_reported, quote, qf)
        for attempt in (1, 2):                                   # a transport failure is re-run once
            st, out, meta, err, log = guarded_llm(system, user, check_for(quote), temperature=0.0)
            logs.append({"quote_first": qf, "attempt": attempt, "status": st, "error": err, "log": log,
                         "provider": (meta or {}).get("provider")})
            transport = st != "ok" and (not log.get("attempts") or log["attempts"][-1].get("kind") == "transport")
            if st == "ok" or not transport:
                break
        if st == "ok":
            votes.append(out["label"])
            evidence.append(out["evidence"])
            providers.append((meta or {}).get("provider"))
    top = Counter(votes).most_common(1)
    if top and top[0][1] >= 2:
        return {"status": "ok", "label": top[0][0], "votes": votes, "evidence": evidence, "providers": providers,
                "log": logs}
    return {"status": "no_majority", "label": None, "votes": votes, "evidence": evidence, "providers": providers,
            "log": logs}


def items(trades):
    for t in trades:
        for d in t.get("decisions") or []:
            if d.get("action") != "news_increase":
                continue
            q = next((x["quotes"] for x in t.get("increase_quotes") or [] if x["day"] == d["day"]), [])
            yield {"key": f"{t['id']}|{d['day']}", "company": t.get("security") or t.get("ticker"),
                   "thesis": t.get("driving_event") or "", "first_reported": t.get("first_reported"),
                   "quote": q[0] if q else ""}


GATE = {"ok": "ok", "input_defect": "input_defect", "no_majority": "error"}


def label_all(trades, out_dir, only_new=False):
    lp = os.path.join(out_dir, "novelty.json")
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    statuses = []
    with open(os.path.join(out_dir, "novelty_log.jsonl"), "a") as log:
        for it in items(trades):
            if only_new and it["key"] in labels:
                continue
            r = classify(it["company"], it["thesis"], it["first_reported"], it["quote"])
            log.write(json.dumps({**it, **r}, default=str) + "\n")
            statuses.append(GATE[r["status"]])
            if r["status"] == "ok":
                labels[it["key"]] = r["label"]
    json.dump(labels, open(lp, "w"), indent=1, sort_keys=True)
    return statuses


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=os.path.join(OUT, "trades.json"))
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--only-new", action="store_true")
    a = ap.parse_args(argv)
    st = label_all(json.load(open(a.trades)), a.out, a.only_new)
    ok, s = quality_gate(st)
    print(f"novelty labels: {s}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
