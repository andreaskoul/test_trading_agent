"""Contract: a lifecycle run that has no restored fund state stops at its start and publishes nothing
(fund/state_check.py, fund/local/runner.py: RESTORE_REQUIRED and job_lifecycle, fund/lifecycle.py: trade).

    python fund/tests/test_restore_guard.py

The failure class (2026-12-16, issue #216): the restore step's `git fetch … || exit 0` ended "ok" with no
`fund_state`. The trade step slept until the T-20 min news checks and crashed there. The ledger step then published
an empty dashboard and an empty Excel ledger, and the issue came at 20:45 UTC, too late to re-run. The fixture
`fixtures/restore/dashboard_empty_20261216.json` is the head of that dashboard from fund-data commit 10ec04f.
The restore scripts run here for real, against local git repositories.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FUND = os.path.dirname(HERE)
ROOT = os.path.dirname(FUND)
sys.path.insert(0, FUND)
import state_check as SC                                           # noqa: E402

spec = importlib.util.spec_from_file_location("runner", os.path.join(FUND, "local", "runner.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def sh(cmd, cwd, env=None):
    return subprocess.run(["bash", "-c", "set -eo pipefail\n" + cmd], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def make_origin(d, with_lifecycle=True):
    """A bare origin with a fund-data branch holding a weekly book and (optionally) the lifecycle book."""
    src, bare = os.path.join(d, "src"), os.path.join(d, "origin.git")
    os.makedirs(os.path.join(src, "fund_state", "live", "2026-12-09"))
    open(os.path.join(src, "fund_state", "live", "2026-12-09", "book.json"), "w").write('{"status": "ok"}')
    if with_lifecycle:
        os.makedirs(os.path.join(src, "fund_state", "live", "lifecycle"))
        open(os.path.join(src, "fund_state", "live", "lifecycle", "state.json"), "w").write('{"rows": [], "lots": []}')
    r = sh("git init -q -b fund-data && git add -A && git -c user.name=t -c user.email=t@t commit -q -m s && "
           f"git clone -q --bare . {bare}", src)
    assert r.returncode == 0, r.stderr
    return bare


def make_work(d, origin):
    """The job's checkout: the repository's own fund/ code, no fund_state, `origin` as its remote."""
    w = os.path.join(d, "work")
    os.makedirs(os.path.join(w, "fund"))
    subprocess.run(["cp", os.path.join(FUND, "state_check.py"), os.path.join(w, "fund")], check=True)
    r = sh(f"git init -q && git remote add origin {origin}", w)
    assert r.returncode == 0, r.stderr
    return w


def test_state_check():
    with tempfile.TemporaryDirectory() as d:
        assert len(SC.missing(d)) == 2
        try:
            SC.require(d, "lifecycle trade")
            raise AssertionError("an empty state must stop the run")
        except SystemExit as e:
            assert "fund state not restored" in str(e) and "nothing sent" in str(e)
        os.makedirs(os.path.join(d, "2026-12-09"))
        open(os.path.join(d, "2026-12-09", "book.json"), "w").write("{}")
        assert len(SC.missing(d)) == 1 and "lifecycle" in SC.missing(d)[0]
        os.makedirs(os.path.join(d, "lifecycle"))
        open(os.path.join(d, "lifecycle", "state.json"), "w").write("{}")
        assert SC.missing(d) == []
        SC.require(d, "lifecycle trade")


def test_old_restore_was_silent():
    """The defect as it was: an unreachable fund-data leaves no state and the step still exits 0."""
    with tempfile.TemporaryDirectory() as d:
        w = make_work(d, os.path.join(d, "nowhere.git"))
        r = sh(R.RESTORE.format(paths="fund_state"), w)
        assert r.returncode == 0 and not os.path.exists(os.path.join(w, "fund_state"))


def test_required_restore():
    env = {"RESTORE_RETRY_SLEEP": "0"}
    with tempfile.TemporaryDirectory() as d:                        # unreachable: retried, then the step fails
        w = make_work(d, os.path.join(d, "nowhere.git"))
        r = sh(R.RESTORE_REQUIRED.format(paths="fund_state"), w, env)
        assert r.returncode != 0 and "fetch failed 3 times" in r.stdout
        assert r.stdout.count("fund-data fetch failed (attempt") == 3
    with tempfile.TemporaryDirectory() as d:                        # reachable, lifecycle book missing: fails
        w = make_work(d, make_origin(d, with_lifecycle=False))
        r = sh(R.RESTORE_REQUIRED.format(paths="fund_state"), w, env)
        assert r.returncode != 0 and "no lifecycle book" in r.stderr
    with tempfile.TemporaryDirectory() as d:                        # the normal case
        w = make_work(d, make_origin(d))
        r = sh(R.RESTORE_REQUIRED.format(paths="fund_state"), w, env)
        assert r.returncode == 0, r.stderr
        assert "fund state restored" in r.stdout
        assert os.path.exists(os.path.join(w, "fund_state", "live", "lifecycle", "state.json"))


class FakeJob:
    """Runner step semantics (R.Job.step) without running anything; the restore step's exit code is given."""

    def __init__(self, restore_rc):
        self.failed, self.env, self.titles, self.restore_rc = False, {"RUN_LOG": "x.log"}, [], restore_rc

    def step(self, title, cmd, when="success", allow_fail=False, timeout_min=None):
        if (when == "success" and self.failed) or (when == "failure" and not self.failed):
            return None
        self.titles.append(title)
        rc = self.restore_rc if title.startswith("Restore") else 0
        if rc and not allow_fail:
            self.failed = True
        return rc


class Args:
    mode = None


def test_lifecycle_job_publishes_nothing_without_state():
    j = FakeJob(restore_rc=1)
    R.job_lifecycle(j, Args())
    assert j.titles == ["Restore fund state (required)", "Alert (GitHub issue)"], j.titles
    j = FakeJob(restore_rc=0)
    R.job_lifecycle(j, Args())
    assert j.titles == ["Restore fund state (required)", "Protocol 7 lifecycle trade", "Position ledger (Excel)",
                        "Commit lifecycle records"], j.titles


def test_the_incident_dashboard_is_what_an_empty_state_publishes():
    """The fixture is what the old job published; the guard above is what keeps it from being published again."""
    dash = json.load(open(os.path.join(HERE, "fixtures", "restore", "dashboard_empty_20261216.json")))
    assert dash["positions"] == [] and dash["balance"] is None and dash["account"] == []


def test_trade_checks_state_before_it_waits():
    src = open(os.path.join(FUND, "lifecycle.py")).read()
    body = src[src.index("def trade(plan_only):"):]
    guard, wait = body.index('state_check.require(os.path.join(STATE, MODE), "lifecycle trade")'), \
        body.index("clock.sleep_until(close_at - NEWS_AT)")
    assert guard < wait and body.index("if not C:") < wait


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
