"""Before deleting a local copy: download a random sample of a dataset's files from the Hub (pinned revision) into a
temporary cache and compare them byte for byte with the local source. Usage: spotcheck.py <id> <local_src> [n]"""
import filecmp
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store as S  # noqa: E402

ds, src = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 25
tmp = tempfile.mkdtemp(prefix="spot_")
S.CACHE = tmp
man = S._manifest(ds)["files"]
local = set()
for d, _, fs in os.walk(src):
    for f in fs:
        if f not in S.SKIP and not f.endswith(".part") and not os.path.islink(os.path.join(d, f)):
            local.add(os.path.relpath(os.path.join(d, f), src))
missing = sorted(local - set(man))
rng = random.Random(20261201)
direct = sorted(r for r in man if man[r]["where"].startswith("files/"))
shards = sorted({man[r]["where"] for r in man if not man[r]["where"].startswith("files/")})
pick = rng.sample(direct, min(n // 2, len(direct)))
for sh in rng.sample(shards, min(2, len(shards))):                    # two whole shards, 5 members each
    mem = sorted(r for r in man if man[r]["where"] == sh)
    pick += rng.sample(mem, min(5, len(mem)))
biggest = sorted(direct, key=lambda r: -man[r]["size"])[:3]
bad = []
for rel in sorted(set(pick) | set(biggest)):
    p = S.get(ds, rel)
    if not filecmp.cmp(p, os.path.join(src, rel), shallow=False):
        bad.append(rel)
shutil.rmtree(tmp)
print(f"{ds}: manifest {len(man)} files, local {len(local)}, local-not-in-manifest {len(missing)}; "
      f"downloaded {len(set(pick) | set(biggest))} (incl. 3 largest), byte mismatches {len(bad)}")
if missing or bad:
    print("NOT SAFE TO DELETE", missing[:5], bad[:5])
    sys.exit(1)
print("SAFE TO DELETE")
