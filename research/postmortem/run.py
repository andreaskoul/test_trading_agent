"""Run the whole trade post-mortem: ledger -> issues -> rules (reporting only; re-run weekly as lots close).

    python research/postmortem/run.py [--state DIR]

Exits non-zero if the ledger does not reconcile with the book (ledger.py) or a contract test fails, so a scheduled run
cannot report on a broken rebuild in silence.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def step(*args):
    r = subprocess.run([sys.executable, *args], cwd=os.path.dirname(os.path.dirname(HERE)))
    if r.returncode:
        sys.exit(f"post-mortem step failed: {' '.join(args)}")


if __name__ == "__main__":
    step(os.path.join(HERE, "test_postmortem.py"))
    step(os.path.join(HERE, "ledger.py"), *sys.argv[1:])
    step(os.path.join(HERE, "diagnose.py"))
    step(os.path.join(HERE, "adapt.py"))
