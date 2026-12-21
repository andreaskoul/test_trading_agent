"""Window guard: nothing after the development window is computed unless a committed lock file says so.

OPEN_END is the last day of the development window (PREREG_crypto_news.md §5). Any function that builds features or
targets calls allowed_end(); it returns OPEN_END unless CRYPTO_READ_LOCK names a lock file that exists in the
repository and is tracked by git, in which case it returns the end the lock records.
"""
import json
import os
import subprocess

import pandas as pd

OPEN_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def allowed_end():
    lock = os.environ.get("CRYPTO_READ_LOCK")
    if not lock:
        return OPEN_END
    p = os.path.join(ROOT, lock)
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", lock], capture_output=True).returncode
    if not os.path.exists(p) or tracked != 0:
        raise SystemExit(f"lock {lock} is not a committed file")
    return pd.Timestamp(json.load(open(p))["end"], tz="UTC")


def check(end):
    end = pd.Timestamp(end)
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    if end > allowed_end():
        raise SystemExit(f"refused: {end} is after the open window ({allowed_end()}); a committed lock is needed")
    return end
