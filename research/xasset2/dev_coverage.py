"""xa-2 development coverage: scored coin-hours against expected ones, per year and horizon (CLAUDE.md rule 3).

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/dev_coverage.py

Over the development window (the first universe month .. 2024-12-31), `panel2.coverage` counts, per year and horizon,
the eligible coin-hours, the rows the coverage rules alone admit (`panel2.expected`, a code path separate from the
features and targets) and the scored rows. A7 item 1's gate decides only the read window. Its three conditions are
recorded here for every development year:
* (a) scored rows short of expected by more than 0.1% of eligible, or a scored row not expected. This is a defect:
  the record is written, then the run exits 1 (CLAUDE.md rule 9).
* (b) scored < 95% of eligible, and (c) a month with fewer than 25 eligible symbols. These are recorded and do not
  fail: outages and thin early months are not defects (A7 item 1, reason).
The record holds counts only.

Writes reports/research/xasset2/DEV_COVERAGE.json and DEV_COVERAGE.md.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel2 as P2  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
GATE = P2.GATE                                                    # A7 item 1, as read2's gate
CODE = ["hourly2.py", "panel2.py", "universe.py", "window.py", "dev_coverage.py"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    uni, _ = P2.load_universe()
    start, stop = min(uni) + "-01", "2024-12-31"
    P = P2.build(start, stop)
    rep, months = P2.coverage(P)
    a, b, c = P2.coverage_conditions(rep, months, GATE)            # the function read2's gate uses
    last = P2.W.last_month()
    rec = {"written_by": "research/xasset2/dev_coverage.py", "window": [start, stop], "gate": GATE,
           "code_sha256": {f: sha256(os.path.join(HERE, f)) for f in CODE},
           "inputs_sha256": {f: sha256(os.path.join(P2.XDIR, f)) for f in
                             (f"hourly_manifest_{last}.json", f"universe_{last}.json")},
           "coverage": rep, "universe_sizes": months,
           "a_unexplained": a, "b_below_95": b, "c_months_below_25": c,
           "result": "FAIL (a)" if a else "PASS (a)"}
    os.makedirs(REP, exist_ok=True)
    with open(os.path.join(REP, "DEV_COVERAGE.json"), "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    L = ["# xa-2 development coverage", "",
         f"Written by `research/xasset2/dev_coverage.py` from `hourly_manifest_{last}.json` and `universe_{last}.json`."
         f" Window {start} .. {stop} (decision times). Counts only.", "",
         "| year, horizon | eligible | expected | scored | scored / eligible | (expected − scored) / eligible | "
         "scored, not expected |", "|---|---|---|---|---|---|---|"]
    for k, v in rep.items():
        L.append(f"| {k} | {v['eligible']:,} | {v['expected']:,} | {v['scored']:,} | {v['share']} | "
                 f"{v['unexplained']} | {v['scored_not_expected']} |")
    L += ["", f"* (a) unexplained loss > {GATE['unexplained_max_share']:.1%} of eligible, or a scored row not expected:"
          f" {a if a else 'none'}.",
          f"* (b) scored < {GATE['scored_min_share']:.0%} of eligible (recorded, not failing): {b if b else 'none'}.",
          f"* (c) months with < {GATE['min_symbols']} eligible symbols (recorded, not failing): {c if c else 'none'}.",
          f"* Months: {len(months)}, {min(months)} .. {max(months)}; eligible symbols per month: min "
          f"{min(months.values())}, max {max(months.values())}.", "", f"RESULT {rec['result']}"]
    with open(os.path.join(REP, "DEV_COVERAGE.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[-6:]))
    sys.exit(1 if a else 0)


if __name__ == "__main__":
    main()
