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
    assert 480 <= len(names) <= 520 and "AAPL" in names and "BRK.B" in names
    assert source.startswith("checked-in copy 20") and "404" in source


def test_good_upstream_is_used():
    raw = open(M.BUNDLED, "rb").read()
    names, source = M.latest_members(lambda: raw)
    assert source.startswith("upstream ") and names == M.parse(raw)[1]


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
