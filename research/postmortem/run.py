"""Run the whole trade post-mortem: ledger -> issues -> rules (reporting only; re-run weekly as lots close).

    python research/postmortem/run.py [--state DIR]            # tests, ledger, issues, rules
    python research/postmortem/run.py --weekly [--state DIR]   # the runner's Saturday job: also novelty labels of new
                                                               # news increases, then the forward snapshot

Exits non-zero if the ledger does not reconcile with the book (ledger.py) or a contract test fails, so a scheduled run
cannot report on a broken rebuild in silence. In weekly mode the snapshot is saved even when an earlier step failed
(it rebuilds the ledger itself and records what is wrong), and the run exits non-zero afterwards.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
REC = os.path.join(REPO, "fund_state", "live", "research", "postmortem")     # restored from / committed to research-data


def step(*args, check=True):
    r = subprocess.run([sys.executable, *args], cwd=REPO)
    if r.returncode and check:
        sys.exit(f"post-mortem step failed: {' '.join(args)}")
    return r.returncode


def report(state_args):
    step(os.path.join(HERE, "test_postmortem.py"))
    step(os.path.join(HERE, "ledger.py"), *state_args)
    step(os.path.join(HERE, "diagnose.py"))
    step(os.path.join(HERE, "adapt.py"))


def _load(p):
    return json.load(open(p)) if os.path.exists(p) else {}


def weekly(state_args, out=OUT, records=REC):
    os.makedirs(records, exist_ok=True)
    bad = 0
    step(os.path.join(HERE, "test_postmortem.py"))                 # broken code: stop before anything is recorded
    built = step(os.path.join(HERE, "ledger.py"), *state_args, check=False) == 0
    bad += not built
    if built:
        bad += step(os.path.join(HERE, "diagnose.py"), check=False) != 0
        bad += step(os.path.join(HERE, "adapt.py"), check=False) != 0
    # novelty labels: the repo's (validation) and the weekly ones kept on research-data, before labelling new ones
    lab = {**_load(os.path.join(out, "novelty.json")), **_load(os.path.join(records, "novelty.json"))}
    json.dump(lab, open(os.path.join(out, "novelty.json"), "w"), indent=1, sort_keys=True)
    if built and _load(os.path.join(out, "novelty_validation.json")).get("passed") is True:
        kept = os.path.join(records, "novelty_log.jsonl")          # append-only: continue the research-data log
        if os.path.exists(kept):
            shutil.copyfile(kept, os.path.join(out, "novelty_log.jsonl"))
        bad += step(os.path.join(HERE, "novelty.py"), "--only-new", "--out", out, check=False) != 0
        shutil.copyfile(os.path.join(out, "novelty.json"), os.path.join(records, "novelty.json"))
        if os.path.exists(os.path.join(out, "novelty_log.jsonl")):
            shutil.copyfile(os.path.join(out, "novelty_log.jsonl"), os.path.join(records, "novelty_log.jsonl"))
    bad += step(os.path.join(HERE, "forward.py"), *state_args, "--out", records, check=False) != 0
    # exit-rule shadow record (research/exits/PREREG.md, registered 2026-12-07): its own tests, then the snapshot
    exits = os.path.join(REPO, "research", "exits")
    if step(os.path.join(exits, "test_shadow.py"), check=False) == 0:
        bad += step(os.path.join(exits, "shadow.py"), *state_args, "--out", os.path.join(records, "exits"), check=False) != 0
    else:
        bad += 1
    # price-factor shadow record (research/pricefactor/PREREG.md, registered 2026-12-26): its own tests, then the record
    pf = os.path.join(REPO, "research", "pricefactor")
    if step(os.path.join(pf, "test_shadow.py"), check=False) == 0:
        bad += step(os.path.join(pf, "shadow.py"), *state_args, "--out", os.path.join(os.path.dirname(records), "pricefactor"),
                    check=False) != 0
    else:
        bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--weekly" in args:
        args.remove("--weekly")
        sys.exit(weekly(args))
    report(args)
