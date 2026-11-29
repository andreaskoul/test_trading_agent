"""The registered rule code (PREREG.md, "Frozen code"): a sha256 over ledger.py, diagnose.py and adapt.py, in that
order. forward.py refuses to snapshot, and read.py to read, when the code no longer matches the registration; a change
to those files is a dated amendment in PREREG.md with a new hash."""
import hashlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("ledger.py", "diagnose.py", "adapt.py")
REGISTERED = "f61466ed89f884384bfdada8bf6130e7ad706ca6936c22ecf29d4df8770ab224"


def code_hash():
    h = hashlib.sha256()
    for f in FILES:
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()
