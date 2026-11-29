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


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} forward-snapshot contract tests pass")
