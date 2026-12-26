"""Contract test for the weekly mode of run.py (python3 research/postmortem/test_run.py): labels before the snapshot,
labels kept on research-data, the snapshot saved even when labelling fails, and a non-zero exit afterwards."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run                                                        # noqa: E402


def fake(calls, fail=()):
    def step(*args, check=True):
        name = os.path.basename(args[0])
        calls.append(name)
        if name == "novelty.py":
            out = args[args.index("--out") + 1]
            lab = json.load(open(os.path.join(out, "novelty.json"))) if os.path.exists(os.path.join(out, "novelty.json")) else {}
            lab["new|2026-12-01"] = "recycled"
            json.dump(lab, open(os.path.join(out, "novelty.json"), "w"))
        rc = 1 if name in fail else 0
        if rc and check:
            sys.exit(f"failed {name}")
        return rc
    return step


def setup():
    d = tempfile.mkdtemp()
    out, rec = os.path.join(d, "out"), os.path.join(d, "rec")
    os.makedirs(out)
    os.makedirs(rec)
    json.dump({"old|2026-10-26": "novel"}, open(os.path.join(out, "novelty.json"), "w"))
    json.dump({"passed": True}, open(os.path.join(out, "novelty_validation.json"), "w"))
    json.dump({"kept|2026-12-01": "other_firm"}, open(os.path.join(rec, "novelty.json"), "w"))
    return out, rec


def test_weekly_labels_then_snapshots_and_keeps_labels():
    out, rec = setup()
    calls = []
    run.step = fake(calls)
    assert run.weekly([], out=out, records=rec) == 0
    assert calls.index("novelty.py") < calls.index("forward.py")
    kept = json.load(open(os.path.join(rec, "novelty.json")))
    assert set(kept) == {"old|2026-10-26", "kept|2026-12-01", "new|2026-12-01"}


def test_weekly_snapshots_even_when_labelling_fails_then_exits_nonzero():
    out, rec = setup()
    calls = []
    run.step = fake(calls, fail=("novelty.py",))
    assert run.weekly([], out=out, records=rec) == 1
    assert "forward.py" in calls


def test_weekly_skips_labels_when_validation_did_not_pass():
    out, rec = setup()
    json.dump({"passed": False}, open(os.path.join(out, "novelty_validation.json"), "w"))
    calls = []
    run.step = fake(calls)
    assert run.weekly([], out=out, records=rec) == 0
    assert "novelty.py" not in calls and "forward.py" in calls


def test_weekly_keeps_the_label_log_append_only():
    out, rec = setup()
    open(os.path.join(out, "novelty_log.jsonl"), "w").write('{"validation": 1}\n')
    open(os.path.join(rec, "novelty_log.jsonl"), "w").write('{"validation": 1}\n{"week": 1}\n')
    calls = []
    run.step = fake(calls)
    run.weekly([], out=out, records=rec)
    assert '{"week": 1}' in open(os.path.join(rec, "novelty_log.jsonl")).read()


def test_weekly_runs_the_exit_shadow_after_the_snapshot():
    out, rec = setup()
    calls = []
    run.step = fake(calls)
    assert run.weekly([], out=out, records=rec) == 0
    assert calls.index("forward.py") < calls.index("test_shadow.py") < calls.index("shadow.py")


def test_weekly_runs_both_shadow_records():
    out, rec = setup()
    calls = []
    run.step = fake(calls)
    run.weekly([], out=out, records=rec)
    assert calls.count("test_shadow.py") == 2 and calls.count("shadow.py") == 2      # research/exits, research/pricefactor


def test_weekly_exit_shadow_test_failure_skips_it_and_exits_nonzero():
    out, rec = setup()
    calls = []
    run.step = fake(calls, fail=("test_shadow.py",))
    assert run.weekly([], out=out, records=rec) == 1
    assert "forward.py" in calls and "shadow.py" not in calls


if __name__ == "__main__":
    test_weekly_keeps_the_label_log_append_only()
    test_weekly_skips_labels_when_validation_did_not_pass()
    test_weekly_labels_then_snapshots_and_keeps_labels()
    test_weekly_snapshots_even_when_labelling_fails_then_exits_nonzero()
    test_weekly_runs_the_exit_shadow_after_the_snapshot()
    test_weekly_exit_shadow_test_failure_skips_it_and_exits_nonzero()
    test_weekly_runs_both_shadow_records()
    print("7 weekly-mode contract tests pass")
