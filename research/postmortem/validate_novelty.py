"""One-time validation of the novelty labels against the hand labels (PREREG.md, "H5 detector"). Never re-run.

    run through the redacting secrets wrapper (CLAUDE.md rule 16): python3 research/postmortem/validate_novelty.py

Labels every news increase in out/trades.json with novelty.py, then scores the LLM labels against
increase_labels.json: found = non-novel hand labels (recycled, other firm, irrelevant) the LLM also calls non-novel;
false alarms = novel hand labels the LLM calls non-novel. An increase without an LLM label counts as not found and as
no alarm. Passed iff found >= 15 of 18 and false alarms <= 2 of 10 (registered 2026-11-29, before the run). Writes
out/novelty_validation.json and refuses to run when it exists.
"""
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import novelty                                                    # noqa: E402

OUT = os.path.join(HERE, "out")
MIN_FOUND, MAX_ALARMS = 15, 2


def score(per_item):
    bad = [x for x in per_item if x["hand"] != "novel"]
    nov = [x for x in per_item if x["hand"] == "novel"]

    def flagged(x):
        return x["llm"] is not None and x["llm"] != "novel"

    found, alarms = sum(map(flagged, bad)), sum(map(flagged, nov))
    return {"recall": [found, len(bad)], "false_alarms": [alarms, len(nov)],
            "passed": bool(found >= MIN_FOUND and alarms <= MAX_ALARMS)}


def main():
    vp = os.path.join(OUT, "novelty_validation.json")
    if os.path.exists(vp):
        sys.exit(f"{vp} exists: the validation is spent")
    hand = {k: v for k, v in json.load(open(os.path.join(HERE, "increase_labels.json"))).items() if not k.startswith("_")}
    trades = json.load(open(os.path.join(OUT, "trades.json")))
    statuses = novelty.label_all(trades, OUT)
    llm = json.load(open(os.path.join(OUT, "novelty.json")))
    per = [{"key": k, "hand": v, "llm": llm.get(k)} for k, v in sorted(hand.items())]
    res = {**score(per), "criteria": {"min_found": MIN_FOUND, "max_false_alarms": MAX_ALARMS},
           "statuses": {s: statuses.count(s) for s in set(statuses)}, "per_item": per,
           "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    json.dump(res, open(vp, "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("recall", "false_alarms", "passed", "statuses")}))


if __name__ == "__main__":
    main()
