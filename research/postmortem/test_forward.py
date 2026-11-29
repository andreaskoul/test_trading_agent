"""Contract tests for the weekly forward snapshot (python3 research/postmortem/test_forward.py).

Real fixture: fixtures/ttwo/, the lots 2026-11-11|TTWO and 2026-11-18|TTWO from fund-data (fixtures/make_ttwo.py).
"""
import glob
import json
import os
import shutil
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forward                                                    # noqa: E402

FIX = os.path.join(HERE, "fixtures", "ttwo")
START = "2026-11-11"


def copy():
    d = tempfile.mkdtemp(prefix="pm_fix_")
    base = os.path.join(d, "live")
    shutil.copytree(FIX, base)
    out = os.path.join(d, "snap")
    os.makedirs(out)
    return base, out


def kinds(snap):
    return [x["kind"] for x in snap["defects"]]


def test_snapshot_refuses_changed_code():
    base, out = copy()
    real = forward.frozen.code_hash
    forward.frozen.code_hash = lambda: "x"
    try:
        code = forward.main(["--state", base, "--out", out, "--today", "2026-11-29", "--start", START])
    finally:
        forward.frozen.code_hash = real
    assert code == 2 and not os.listdir(out)


def test_snapshot_covers_every_forward_entry():
    base, out = copy()
    s = forward.snapshot(base, out, "2026-11-29", start=START)
    S = json.load(open(os.path.join(base, "lifecycle", "state.json")))
    n = sum(1 for e in S["events"] if e["action"] == "entry" and e["day"] >= START)
    assert len(s["lots"]) == n == 2
    assert {x["id"] for x in s["lots"]} == {"2026-11-11|TTWO", "2026-11-18|TTWO"}
    assert all(x["status"] == "ok" for x in s["lots"]) and not s["defects"], s["defects"]
    r = next(x for x in s["lots"] if x["id"] == "2026-11-18|TTWO")["rules"]["cap3"]
    assert r["action"] == "close_after_3" and r["delta"] is not None


def test_snapshot_flags_revised_day():
    base, out = copy()
    forward.snapshot(base, out, "2026-11-29", start=START)
    rp = os.path.join(base, "lifecycle", "returns.csv")
    R = pd.read_csv(rp)
    i = R.index[(R["ticker"] == "TTWO") & (R["date"] == "2026-11-13")][0]
    R.loc[i, "ret"] += 1e-4
    R.to_csv(rp, index=False)
    s = forward.snapshot(base, out, "2026-12-06", start=START)
    rev = [x for x in s["defects"] if x["kind"] == "revised_record"]
    assert rev and rev[0]["id"] == "2026-11-11|TTWO" and rev[0]["day"] == "2026-11-13", s["defects"]


def test_snapshot_counts_lot_without_frozen_entry():
    base, out = copy()
    ep = os.path.join(base, "lifecycle", "entries.json")
    E = json.load(open(ep))
    E.pop(next(k for k in E if k.startswith("2026-11-18|TTWO")))
    json.dump(E, open(ep, "w"))
    s = forward.snapshot(base, out, "2026-11-29", start=START)
    lot = next(x for x in s["lots"] if x["id"] == "2026-11-18|TTWO")
    assert lot["status"] == "input_defect"
    assert all(r["delta"] is None for r in lot["rules"].values())
    assert len(s["lots"]) == 2 and "input_defect" in kinds(s)


def test_snapshot_reports_missing_sessions():
    base, out = copy()
    sp = os.path.join(base, "lifecycle", "state.json")
    S = json.load(open(sp))
    S["rows"] = [r for r in S["rows"] if r["date"] != "2026-11-20"]
    json.dump(S, open(sp, "w"))
    s = forward.snapshot(base, out, "2026-11-29", start=START)
    assert {"kind": "missing_session", "day": "2026-11-20"} in s["defects"], s["defects"]


def test_batch_hash_is_stable():
    base, out = copy()
    a = forward.snapshot(base, out, "2026-11-29", start=START)
    b = forward.snapshot(base, tempfile.mkdtemp(), "2026-11-29", start=START)
    assert a["batch_sha256"] == b["batch_sha256"]
    assert forward.batch_hash(a) == a["batch_sha256"]


def test_snapshot_never_overwrites_a_different_record():
    base, out = copy()
    forward.snapshot(base, out, "2026-11-29", start=START)
    first = open(glob.glob(os.path.join(out, "*.json"))[0]).read()
    sp = os.path.join(base, "lifecycle", "state.json")
    S = json.load(open(sp))
    S["rows"] = [r for r in S["rows"] if r["date"] != "2026-11-20"]
    json.dump(S, open(sp, "w"))
    s = forward.snapshot(base, out, "2026-11-29", start=START)
    assert "snapshot_exists" in kinds(s) and open(glob.glob(os.path.join(out, "*.json"))[0]).read() == first


def test_snapshot_reports_lifecycle_down():
    """The real failure: the lifecycle job stops, so returns.csv and the book's rows go stale together."""
    base, out = copy()
    sp, rp = os.path.join(base, "lifecycle", "state.json"), os.path.join(base, "lifecycle", "returns.csv")
    S = json.load(open(sp))
    S["rows"] = [r for r in S["rows"] if r["date"] <= "2026-11-20"]
    json.dump(S, open(sp, "w"))
    R = pd.read_csv(rp)
    R[R["date"] <= "2026-11-20"].to_csv(rp, index=False)
    s = forward.snapshot(base, out, "2026-11-29", start=START)
    miss = sorted(x["day"] for x in s["defects"] if x["kind"] == "missing_session")
    assert miss == ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27"], s["defects"]     # 11-26 is a holiday


def test_revision_is_flagged_against_first_seen_every_week():
    base, out = copy()
    forward.snapshot(base, out, "2026-11-29", start=START)
    rp = os.path.join(base, "lifecycle", "returns.csv")
    R = pd.read_csv(rp)
    R.loc[R.index[(R["ticker"] == "TTWO") & (R["date"] == "2026-11-13")][0], "ret"] += 1e-4
    R.to_csv(rp, index=False)
    forward.snapshot(base, out, "2026-12-06", start=START)
    s = forward.snapshot(base, out, "2026-12-13", start=START)        # still differs from the first-seen value
    assert any(x["kind"] == "revised_record" and x["day"] == "2026-11-13" and x["field"] == "e" for x in s["defects"])


def test_revised_verdict_is_flagged():
    base, out = copy()
    forward.snapshot(base, out, "2026-11-29", start=START)
    np_ = os.path.join(base, "lifecycle", "news", "2026-11-13.json")
    N = json.load(open(np_))
    N["lots"]["2026-11-11|TTWO"]["verdict"] = "exit"
    json.dump(N, open(np_, "w"))
    s = forward.snapshot(base, out, "2026-12-06", start=START)
    assert any(x["kind"] == "revised_record" and x["field"] == "verdict" for x in s["defects"]), s["defects"]


def test_revised_lot_input_is_flagged():
    base, out = copy()
    forward.snapshot(base, out, "2026-11-29", start=START)
    sc = os.path.join(base, "2026-11-18", "screen.json")
    X = json.load(open(sc))
    for r in X["rows"]:
        if r["ticker"] == "TTWO":
            r["GICS Sector"] = "Energy"
    json.dump(X, open(sc, "w"))
    s = forward.snapshot(base, out, "2026-12-06", start=START)
    assert any(x["kind"] == "revised_input" and x["field"] == "sector" for x in s["defects"]), s["defects"]


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} forward-snapshot contract tests pass")
