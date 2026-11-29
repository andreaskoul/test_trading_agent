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


def good_info(**kw):
    return {"sessions": 63, "last_session": "2027-03-05", "snapshot": {"file": "2027-03-06.json", "batch_sha256": "h"},
            "revisions": [], "ledger_gap": 0.0, "coverage": {"expected": 12, "read": 12, "input_defect": 0, "missing": 0},
            "labels": {"llm": 3, "lexical": 0}, **kw}


def run_main(today, root, n_cohorts=12, clock=None, **info):
    real, rclock = read.forward_deltas, read.clock
    read.forward_deltas = lambda base, start, snapshots=None: (
        {h: frame([1.0] * n_cohorts) for h in read.HYPOTHESES}, n_cohorts, good_info(**info))
    read.clock = lambda: clock or today
    try:
        return read.main(["--state", FIX, "--today", today, "--root", root])
    finally:
        read.forward_deltas, read.clock = real, rclock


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


def test_today_cannot_move_past_the_clock():
    root = tempfile.mkdtemp()
    assert run_main("2027-05-01", root, clock="2027-03-01") != 0 and written(root) == []


def test_read_refuses_on_integrity_problems():
    for bad in ({"snapshot": None}, {"revisions": [{"id": "x", "day": "d", "field": "e"}]}, {"ledger_gap": 5.0},
                {"coverage": {"expected": 12, "read": 11, "input_defect": 0, "missing": 1}},
                {"last_session": "2027-02-19"}):
        root = tempfile.mkdtemp()
        assert run_main("2027-03-06", root, **bad) != 0 and written(root) == [], bad


def test_pct_per_year_uses_forward_sessions():
    root = tempfile.mkdtemp()
    assert run_main("2027-03-06", root) == 0
    v = json.load(open(os.path.join(root, "out", "forward_read.json")))["verdicts"]["cap5"]
    assert abs(v["delta_pct_yr"] - 12 / 1e5 * 252 / 63 * 100) < 1e-9


def test_read_uses_the_weekly_labels():
    """The weekly LLM labels live with the snapshots (research-data); the read must use them for forward increases."""
    snaps = tempfile.mkdtemp()
    json.dump({"2026-11-18|TTWO|2026-11-20": "recycled"}, open(os.path.join(snaps, "novelty.json"), "w"))
    D, n, info = read.forward_deltas(FIX, "2026-11-11", snaps)
    d = D["no_recycled_inc"].set_index("id")["delta"]
    assert abs(d["2026-11-18|TTWO"]) > 1 and info["labels"]["llm"] == 2 and info["labels"]["lexical"] == 0
    D2, _, _ = read.forward_deltas(FIX, "2026-11-11", tempfile.mkdtemp())
    assert abs(D2["no_recycled_inc"].set_index("id")["delta"]["2026-11-18|TTWO"]) < 1e-9   # repo label: novel


def test_read_reports_revisions_against_snapshots():
    import forward
    import shutil
    base = tempfile.mkdtemp() + "/live"
    shutil.copytree(FIX, base)
    snaps = tempfile.mkdtemp()
    forward.snapshot(base, snaps, "2026-11-29", start="2026-11-11")
    rp = os.path.join(base, "lifecycle", "returns.csv")
    R = pd.read_csv(rp)
    R.loc[R.index[(R["ticker"] == "TTWO") & (R["date"] == "2026-11-13")][0], "ret"] += 1e-4
    R.to_csv(rp, index=False)
    _, _, info = read.forward_deltas(base, "2026-11-11", snaps)
    assert info["revisions"] and info["ledger_gap"] > 0 and info["snapshot"]["file"] == "2026-11-29.json"


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} forward-read contract tests pass")
