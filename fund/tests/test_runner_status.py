"""Contract: the runner's job status in heartbeat.json (fund/local/runner.py: log_status, job_status), read by the
website's operations panel.

    python fund/tests/test_runner_status.py

The failure class: jobs that never ran or ended without a verdict line were noticed only by a person (2026-11-04: the
installed runner predated `spxmark`, so the S&P chart stayed empty). The fixtures are the ends of real logs from
2026-11-05/06; the failed, silent and missed cases are written here.
"""
import datetime as dt
import importlib.util
import os
import shutil
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures", "runner_logs")
spec = importlib.util.spec_from_file_location("runner", os.path.join(HERE, "..", "local", "runner.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
NOW = dt.datetime(2026, 11, 6, 19, 30, tzinfo=dt.timezone.utc)


def test_real_logs_read_ok():
    for f, job in [("spx-20261106-0345.log", "spx"), ("spxmark-20261105-2145.log", "spxmark"),
                   ("reconcile-20261106-0110.log", "reconcile"), ("report-20261106-0550.log", "report")]:
        assert R.log_status(job, os.path.join(FIX, f), NOW) == "ok", f


def test_failed_silent_and_running():
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, "spxmark-20261106-2145.log")
        open(p, "w").write("── Mark\n[2026-11-06 21:47:00Z] spxmark: FAILED in 1.2 min\n")
        assert R.log_status("spxmark", p, NOW) == "failed"
        open(p, "w").write("── Mark\nTraceback (most recent call last):\n")          # no verdict line
        old = (NOW - dt.timedelta(minutes=R.TIMEOUT["r5"] + 16)).timestamp()
        os.utime(p, (old, old))
        assert R.log_status("spxmark", p, NOW) == "no result"                       # past its group's time budget
        os.utime(p, (NOW.timestamp(), NOW.timestamp()))
        assert R.log_status("spxmark", p, NOW) == "running"
        open(p, "w").write("lifecycle: nothing to do\n[2026-11-06 21:47:00Z] spxmark: ok in 0.1 min\n")
        assert R.log_status("spxmark", p, NOW) == "nothing to do"
        q = os.path.join(d, "reconcile-20261106-0110.log")                          # reconcile reports as `execute`
        open(q, "w").write("[2026-11-06 01:13:26Z] execute: FAILED in 2.9 min\n")
        assert R.log_status("reconcile", q, NOW) == "failed"
    finally:
        shutil.rmtree(d)


def test_job_status_takes_each_jobs_latest_log_and_slot():
    d = tempfile.mkdtemp()
    try:
        for f in os.listdir(FIX):
            shutil.copy(os.path.join(FIX, f), d)
        open(os.path.join(d, "spx-20261030-0345.log"), "w").write("spx: FAILED\n")   # older log: ignored
        open(os.path.join(d, "spx-backfill.log"), "w").write("spx: FAILED\n")       # not a scheduled run's name
        old, R.LOGS = R.LOGS, d
        try:
            st = R.job_status(NOW)
        finally:
            R.LOGS = old
        assert set(st) == set(R.SCHEDULE)
        assert st["spx"]["status"] == "ok" and st["spx"]["started"] == "2026-11-06T03:45+00:00"
        assert st["spx"]["slot"] == "2026-11-06T03:45+00:00"
        assert st["spxmark"]["slot"] == "2026-11-05T21:45+00:00" and st["spxmark"]["status"] == "ok"
        assert "started" not in st["qshadow"] and st["qshadow"]["slot"] == "2026-11-05T03:30+00:00"   # no log: the page says "did not run"
        assert st["prices"]["every"] == 30 and st["prices"]["slot"] == "2026-11-06T19:15+00:00"
    finally:
        shutil.rmtree(d)


def test_postmortem_job_scheduled_and_saves_loudly():
    """The weekly post-mortem snapshot (research/postmortem, research only): scheduled, keyed, serialised with the other
    research-data pushes, and its push loop fails loudly after its retries (CLAUDE.md rule 10)."""
    assert R.SCHEDULE["postmortem"] == {"days": "5", "at": "03:00", "late": 600}
    assert R.NEEDS["postmortem"] == ["OPENROUTER_API_KEY"] and R.GROUP["postmortem"] == "r5"
    assert "|| true" not in R.PM_COMMIT
    assert 'if [ -z "$pushed" ]' in R.PM_COMMIT and "exit 1" in R.PM_COMMIT
    assert 'git commit -q -m "postmortem snapshot' in R.PM_COMMIT
    assert R.JOBS["postmortem"] is R.job_postmortem


def test_l3_job_scheduled_and_saves_loudly():
    """The Monday BTC/ETH forward record (research only, no capital): no secret, serialised with the other research-data
    pushes, a strict restore (a silent one would start a second chain), and no push to main."""
    assert R.SCHEDULE["l3"] == {"days": "0", "at": "00:20", "late": 1380} and R.NEEDS["l3"] == [] and R.GROUP["l3"] == "r5"
    assert R.JOBS["l3"] is R.job_l3
    mon = dt.datetime(2027, 1, 4, 0, 21, tzinfo=dt.timezone.utc)
    assert R.last_slot("l3", mon) == mon.replace(minute=20)
    assert R.last_slot("l3", mon.replace(minute=19)) == mon.replace(minute=20) - dt.timedelta(days=7)
    for cmd in (R.L3_RESTORE, R.L3_COMMIT):
        assert "|| true" not in cmd and "exit 1" in cmd and "HEAD:main" not in cmd and "2>/dev/null" not in R.L3_RESTORE
    assert 'if [ -z "$pushed" ]' in R.L3_COMMIT and 'git commit -q -m "l3 forward record' in R.L3_COMMIT
    steps = []

    class J:
        env = {"RUN_LOG": "x"}

        def step(self, title, cmd, when="success", allow_fail=False, timeout_min=None):
            steps.append((cmd, when, allow_fail))
    R.job_l3(J(), None)
    assert [s[0] for s in steps[:1]] == [R.L3_RESTORE] and steps[2] == (R.L3_COMMIT, "always", False)
    assert steps[1][1:] == ("success", False) and "--record --folder fund_state/live/research/l3 --also " in steps[1][0]
    assert steps[3][1] == "failure" and "gh issue create" in steps[3][0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
