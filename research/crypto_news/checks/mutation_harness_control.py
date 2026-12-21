"""Failure control for mutation_check.run's "Type:text" matching (PREREG A9 item 12).

    CRYPTO_DATA=research/crypto_news/fixtures python3 -I research/crypto_news/checks/mutation_harness_control.py

The 'expected rows ignored' mutant stops the read at its gate with "scored rows < 99% of". Asked for another gate
message, the harness must report WRONG REASON; asked for its own message, it must report the mutant as caught.
Exit 1 otherwise.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mutation_check as MC  # noqa: E402

for mod in ("secondary", "evaluate", "read", "state", "mplus", "stream", "build", "read2"):
    importlib.import_module(mod)
mu = [m for m in MC.MUTATIONS if m[4] == "expected rows ignored"][0]
wrong = MC.run(mu[0], mu[1], mu[2], mu[3], "SystemExit:a forecast is missing on a scored row")
right = MC.run(mu[0], mu[1], mu[2], mu[3], mu[5])
print("wrong message ->", wrong)
print("own message   ->", right)
sys.exit(0 if wrong.startswith("WRONG REASON") and right.startswith("caught") else 1)
