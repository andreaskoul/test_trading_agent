"""Operational guard (2026-12-16): a job that trades or writes records starts from the restored fund state, or stops.

The failure class: on 2026-12-16 the lifecycle job's restore step exited 0 without restoring `fund_state`. The trade step
found no weekly books, slept 4.5 hours until the T-20 min news checks, and crashed there. The issue came at 20:45 UTC,
too late to re-run. The ledger step then published an empty dashboard over the real one. This check makes such a run
stop at its start: the restore step and `lifecycle.py trade` both call it.

    python fund/state_check.py fund_state/live          exit 1, with the reason, when the state is not there

Reads nothing but file names; changes no decision.
"""
import glob
import os
import sys


def missing(base):
    """What a restored live state must hold and does not: at least one weekly book and the lifecycle book."""
    out = []
    if not glob.glob(os.path.join(base, "20*", "book.json")):
        out.append(f"no weekly book ({os.path.join(base, '20*', 'book.json')})")
    if not os.path.exists(os.path.join(base, "lifecycle", "state.json")):
        out.append(f"no lifecycle book ({os.path.join(base, 'lifecycle', 'state.json')})")
    return out


def require(base, who):
    m = missing(base)
    if m:
        raise SystemExit(f"{who}: fund state not restored ({'; '.join(m)}): nothing decided, nothing sent")


if __name__ == "__main__":
    require(sys.argv[1] if len(sys.argv) > 1 else os.path.join("fund_state", "live"), "restore")
    print("fund state restored")
