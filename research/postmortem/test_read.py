"""Contract tests for the one-shot forward read (python3 research/postmortem/test_read.py)."""
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read                                                       # noqa: E402

FIX = os.path.join(HERE, "fixtures", "ttwo")


def frame(deltas, base=-10.0, gross=-10.0, cut=0.1):
    """One lot per cohort: delta per cohort, the lot's base net, gross, and an exposure cut share."""
    n = len(deltas)
    return pd.DataFrame({"id": [f"c{i}|X" for i in range(n)], "cohort": [f"2026-12-{i + 1:02d}" for i in range(n)],
                         "delta": deltas, "base": base, "gross": gross, "ex0": 100.0, "ex1": 100.0 * (1 - cut)})


def test_holm_order():
    ok = read.holm(dict(zip("abcdef", [0.001, 0.009, 0.02, 0.03, 0.2, 0.5])))
    assert [k for k, v in ok.items() if v] == ["a", "b"]


def test_verdict_rules():
    rng = np.random.default_rng(1)
    strong = list(50 + rng.normal(0, 5, 12))
    D = {"rej": frame([-1.0] * 12),
         "nonull": frame(strong, gross=-1e6, cut=0.5),            # the random cut of half would save far more
         "hurts": frame(strong, base=10.0),                       # every changed lot was a winner
         "sup": frame(strong),
         "e": frame(list(rng.normal(0, 5, 12))), "f": frame(list(rng.normal(0, 5, 12)))}
    v = read.verdicts(D, 12)
    assert v["rej"]["verdict"] == "rejected"
    assert v["nonull"]["holm_ok"] and v["nonull"]["verdict"] == "inconclusive"
    assert v["hurts"]["holm_ok"] and v["hurts"]["verdict"] == "inconclusive"
    assert v["sup"]["verdict"] == "supported"


def test_cohorts_needed():
    assert read.cohorts_needed(8, 1.0, 2.0) == 32
    assert read.cohorts_needed(8, -0.5, 2.0) is None


def run_main(today, root, n_cohorts=12):
    real = read.forward_deltas
    read.forward_deltas = lambda base, start: ({h: frame([1.0] * n_cohorts) for h in read.HYPOTHESES}, n_cohorts)
    try:
        return read.main(["--state", FIX, "--today", today, "--root", root])
    finally:
        read.forward_deltas = real


def written(root):
    return sorted(f for f in os.listdir(root))


def test_read_refuses_early():
    root = tempfile.mkdtemp()
    assert run_main("2027-03-05", root) != 0 and written(root) == []


def test_read_refuses_when_spent():
    root = tempfile.mkdtemp()
    json.dump({"read_at": "x"}, open(os.path.join(root, "READ_SPENT.json"), "w"))
    assert run_main("2027-03-06", root) != 0 and written(root) == ["READ_SPENT.json"]


def test_read_defers_under_10_cohorts():
    root = tempfile.mkdtemp()
    assert run_main("2027-03-06", root, n_cohorts=9) == 0 and written(root) == []
    assert run_main("2027-04-30", root, n_cohorts=9) == 0
    assert "READ_SPENT.json" in written(root) and os.path.exists(os.path.join(root, "out", "forward_read.json"))


def test_read_writes_once():
    root = tempfile.mkdtemp()
    assert run_main("2027-03-06", root) == 0
    assert {"READ_SPENT.json", "REPORT_forward_read.md", "out"} <= set(written(root))
    assert run_main("2027-03-13", root) != 0


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} forward-read contract tests pass")
