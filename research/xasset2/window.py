"""xa-2 window guard (PREREG_xasset2.md §6): nothing after 2024-12-31 is fetched or computed without xa-2's lock.

OPEN_END is the last instant of xa-2's development window. 2022-01-01 .. 2024-12-31 is open to xa-2 because xa-1 read
it under a committed lock (reports/research/xasset/LOCK.json, commit de920ac8); xa-2 fits and evaluates nothing on
2022-24 before xa-1's read record is committed (PREREG §6). allowed_end() returns OPEN_END unless XA2_LOCK names a lock
file that exists in the repository and is tracked by git; it then returns the end that lock records.
"""
import json
import os
import subprocess

import pandas as pd

OPEN_END = pd.Timestamp("2024-12-31 23:59:59", tz="UTC")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def allowed_end():
    lock = os.environ.get("XA2_LOCK")
    if not lock:
        return OPEN_END
    p = os.path.join(REPO, lock)
    tracked = subprocess.run(["git", "-C", REPO, "ls-files", "--error-unmatch", lock], capture_output=True).returncode
    if not os.path.exists(p) or tracked != 0:
        raise SystemExit(f"refused: XA2_LOCK {lock} is not a committed file")
    return pd.Timestamp(json.load(open(p))["end"], tz="UTC")


def check(end):
    end = pd.Timestamp(end)
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    if end > allowed_end():
        raise SystemExit(f"refused: {end} is after xa-2's open window ({allowed_end()}); a committed lock is needed")
    return end


def last_month():
    """The last calendar month that ends on or before allowed_end(), as 'YYYY-MM'."""
    return str((allowed_end() + pd.Timedelta(seconds=1)).tz_localize(None).to_period("M") - 1)
