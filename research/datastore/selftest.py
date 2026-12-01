"""Round-trip check of store.py against the real Hub (needs HF_TOKEN through the wrapper). Must fail on corruption."""
import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store as S  # noqa: E402

src = os.path.expanduser("~/.fund-data/selftest_src")
shutil.rmtree(src, ignore_errors=True)
os.makedirs(os.path.join(src, "a/b"), exist_ok=True)
rng = np.random.default_rng(0)
for i in range(30):                                                   # small files -> shards
    open(os.path.join(src, "a/b", f"s{i}.bin"), "wb").write(rng.bytes(1000 + i))
open(os.path.join(src, "big.bin"), "wb").write(rng.bytes(6 * 1024 * 1024))    # direct file (>= 5 MB)
st = S.put("_selftest", src, "synthetic", "none")
assert S.verify("_selftest", st) == [], "remote hashes differ"
shutil.rmtree(st)
shutil.rmtree(os.path.join(S.CACHE, "_selftest"), ignore_errors=True)
for rel in ("big.bin", "a/b/s7.bin"):
    p = S.get("_selftest", rel)
    assert open(p, "rb").read() == open(os.path.join(src, rel), "rb").read(), rel
# failure control: a corrupted cached copy is detected and replaced from the Hub
p = os.path.join(S.CACHE, "_selftest", "a/b/s7.bin")
open(p, "wb").write(b"corrupt")
q = S.get("_selftest", "a/b/s7.bin")
assert open(q, "rb").read() == open(os.path.join(src, "a/b/s7.bin"), "rb").read()
try:
    S.get("_selftest", "not/there.bin")
    raise AssertionError("a missing file was served")
except KeyError:
    pass
shutil.rmtree(src)
print("SELFTEST PASS: put, remote verify, get (direct and shard), corruption repaired, missing file refused")
