"""Contract tests for the 2026-12-21/22 archive failures: the upstream member list gone (HTTP 404) and a clone that
fails while the network comes up after a boot.

    python fund/tests/test_archive_recovery.py
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import urllib.error

FUND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FUND)
import membership as M  # noqa: E402


def _runner():
    spec = importlib.util.spec_from_file_location("runner", os.path.join(FUND, "local", "runner.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def _raises(exc):
    def f():
        raise exc
    return f


def test_upstream_404_uses_the_checked_in_list_and_says_so():
    names, source = M.latest_members(_raises(urllib.error.HTTPError(M.URL, 404, "Not Found", {}, None)))
    assert 480 <= len(names) <= 540 and "AAPL" in names and "BRK.B" in names
    assert source.startswith("checked-in copy 20") and "404" in source


def test_good_upstream_is_used():
    raw = open(M.BUNDLED, "rb").read()
    names, source = M.latest_members(lambda: raw)
    assert source.startswith("upstream ") and set(M.parse(raw)[1]) <= set(names)
    assert set(M.parse(open(M.REFRESHED, "rb").read())[1]) <= set(names)       # an older upstream drops no new member


def test_screen_takes_the_newest_list_on_or_before_the_asof():
    down = _raises(OSError("down"))
    new, old = (M.parse(open(p, "rb").read())[1] for p in (M.REFRESHED, M.BUNDLED))
    names, source = M.screen_members("2026-12-30", down)
    assert names == new and source.startswith("refreshed 2026-12-23") and "down" in source
    assert M.screen_members("2026-12-23", down)[0] == old                       # recorded weeks keep their list
    stale = open(M.BUNDLED, "rb").read()                                        # upstream returns, still behind
    assert M.screen_members("2026-12-30", lambda: stale)[0] == new
    later = ('date,tickers\n2026-12-29,"' + ",".join(sorted(set(new) - {"BE"} | {"ZZZ"})) + '"\n').encode()
    assert "ZZZ" in M.screen_members("2026-12-30", lambda: later)[0]
    assert "ZZZ" not in M.screen_members("2026-12-28", lambda: later)[0]        # never a list from after the as-of


def test_a_new_name_is_backfilled_over_the_whole_window_once():
    names, _ = M.latest_members(_raises(OSError("down")))
    days = {"2026-12-24": {"complete": True, "missing": []}, "2026-12-23": {"complete": False, "missing": ["AAPL"]},
            "2026-09-01": {"complete": True, "missing": []}}
    man = {"days": dict(days)}
    window = ["2026-12-24", "2026-12-23", "2026-12-22"]
    new = M.flag_new_names(man, names, window)
    assert len(new) == 11 and "TWLO" in new and "AAPL" not in new
    assert man["days"]["2026-12-24"] == {"complete": False, "missing": new}
    assert man["days"]["2026-12-23"]["missing"] == sorted(new + ["AAPL"])       # an earlier failure is kept
    assert "2026-12-22" not in man["days"] and man["days"]["2026-09-01"]["complete"]
    man["days"] = dict(days)
    assert M.flag_new_names(man, names, window) == [] and man["days"] == days   # once: the next run flags nothing


def test_every_screened_name_has_a_sector():
    import csv
    have = set()
    for p in (M.ADDED_SECTORS, os.path.join(os.path.dirname(M.BUNDLED), "sp500_current.csv")):
        have |= {r["Symbol"] for r in csv.DictReader(open(p)) if r["Security"] and r["GICS Sector"] and r["GICS Sub-Industry"]}
    assert set(M.screen_members("2026-12-30", _raises(OSError("down")))[0]) <= have


def test_the_fallback_adds_new_members_and_keeps_every_name_the_screen_can_pick():
    """2026-12-27: the checked-in list was of 2026-08-18, 11 members behind."""
    (day, new), (old_day, old) = (M.parse(open(p, "rb").read()) for p in (M.REFRESHED, M.BUNDLED))
    names, _ = M.latest_members(_raises(OSError("down")))
    assert day >= old_day and set(names) == set(new) | set(old) and names == sorted(set(names))
    assert {"BE", "ILMN", "LNG", "OKTA", "P", "RKT", "ROIV", "SKYD", "SN", "TWLO", "VYLR"} <= set(new)
    assert all(t.replace(".", "").isalpha() for t in new)       # no cash or placeholder line of a holdings file


def test_an_upstream_page_that_is_not_the_list_is_a_defect():
    for raw in (b"<html>Not Found</html>", b"", b'date,tickers\n2026-12-20,"A,AAPL"\n'):
        assert M.latest_members(lambda raw=raw: raw)[1].startswith("checked-in copy")


def test_archive_jobs_have_no_other_member_source():
    for f in ("archive.py", "context_archive.py"):
        src = open(os.path.join(FUND, f)).read()
        assert "fja05680" not in src and "latest_members()" in src


def test_clone_is_retried_until_the_network_is_up():
    r = _runner()
    with tempfile.TemporaryDirectory() as d:
        repo, work = os.path.join(d, "repo"), os.path.join(d, "work")
        r.REPO, r.log = repo, lambda m: None
        assert r.clone_main(work, dict(os.environ), waits=(0, 0)) is False and not os.path.exists(work)

        def network_up(_):                                  # the repository appears during the first wait
            if not os.path.exists(repo):
                g = ["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"]
                subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
                subprocess.run([*g, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        sleep, r.time.sleep = r.time.sleep, network_up
        try:
            assert r.clone_main(work, dict(os.environ), waits=(0, 0)) is True
        finally:
            r.time.sleep = sleep
        assert os.path.isdir(os.path.join(work, ".git"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
