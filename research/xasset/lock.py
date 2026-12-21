"""xa-1 lock (§8): writes reports/research/xasset/LOCK.json, once, before any 2022–24 data is read.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/lock.py

Refuses unless: the contract tests pass now (last line exactly "ALL PASS"); the dry run's gate passed on the current
code; its content inspection (INSPECT_dry.md) found no difference from the raw files; DEV.json exists; no 2022+ hourly
file or news array exists yet. The bucket centroids are fitted on all
development decisions (§5, A2 item 12) and must equal the dry run's (same rule, same rows).
"""
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read as RD  # noqa: E402  (first: hourly.py puts research/crypto_news, which has its own read.py, first on the path)
if os.path.dirname(os.path.abspath(RD.__file__)) != HERE:
    raise SystemExit(f"wrong read module: {RD.__file__}")
import hourly as HR  # noqa: E402
import models as MD  # noqa: E402
import news as NW  # noqa: E402
import panel as PN  # noqa: E402
import study as SD  # noqa: E402

LOCK_PATH = os.path.join(RD.REPO, RD.LOCK)
DEV_END = pd.Timestamp("2021-12-31 23:00", tz="UTC")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    if os.path.exists(LOCK_PATH):
        raise SystemExit(f"refused: {RD.LOCK} exists (a lock is written once)")
    if os.environ.get("CRYPTO_READ_LOCK"):
        raise SystemExit("refused: run the lock with the open window (no CRYPTO_READ_LOCK)")
    later = [k for k in json.load(open(HR.MANIFEST))["files"] if k.split("/")[1] >= "2022-01"]
    news_files = sorted(f for f in os.listdir(PN.XDIR) if f.startswith("news_") and f.endswith(".npz") and "pca" not in f)
    if later or news_files != ["news_20211231.npz"]:
        raise SystemExit(f"refused: data after the development window exists ({later[:3]}, {news_files})")
    t = subprocess.run([sys.executable, "-I", "-W", "ignore", os.path.join(HERE, "test_xasset.py")],
                       capture_output=True, text=True)
    last = t.stdout.strip().splitlines()[-1] if t.stdout.strip() else ""
    if t.returncode != 0 or last != "ALL PASS":
        raise SystemExit(f"refused: contract tests did not pass (exit {t.returncode}, last line {last!r})")
    insp = os.path.join(RD.REP, "INSPECT_dry.md")
    lines = open(insp).read().splitlines() if os.path.exists(insp) else []
    diffs = [l for l in lines if l.startswith("Rows that differ: ")]
    if len(diffs) != 2 or not all(l.startswith("Rows that differ: 0 of ") for l in diffs):
        raise SystemExit(f"refused: the dry run's content inspection is missing or found differences: {diffs}")
    dev = json.load(open(os.path.join(RD.REP, "DEV.json")))
    dry = json.load(open(os.path.join(RD.REP, "READ_dry.json")))
    code = RD.code_sha()
    if dry["code_sha256"] != code or not dry["gate"]["passed"]:
        raise SystemExit("refused: the dry run's gate did not pass on the current code")
    P = PN.build(str(PN.DEC_START.date()), "2021-12-31")
    D = MD.assemble(P)
    dev_k = np.unique(D["k"][pd.DatetimeIndex(D["dec"]) <= DEV_END])
    B = MD.fit_buckets(P["f"]["S"][dev_k])
    if "buckets" in dry and not all(np.allclose(np.array(dry["buckets"][k]), B[k]) for k in ("mu", "sd", "C")):
        raise SystemExit("refused: the centroids differ from the dry run's")
    man = json.load(open(HR.MANIFEST))
    power = dev["power"]
    lock = {
        "study": "xa-1", "prereg": "reports/research/xasset/PREREG_xasset.md (A1, A2)",
        "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "end": "2024-12-31 23:59:59", "window": list(RD.MODES["validation"]),
        "code_sha256": code, "code_files": {f: sha(os.path.join(HERE, f)) for f in RD.CODE_FILES},
        "cfg": dev["chosen"], "sub": dev["sub"], "seeds": {"D": 5, "DnoNews": 3, "DnoX": 3},
        "refits": [str(x) for x in RD.quarter_starts(*RD.MODES["validation"])],
        "buckets": {k: v.tolist() for k, v in B.items()}, "bucket_rows": int(len(dev_k)),
        "hourly_manifest_sha256": sha(HR.MANIFEST),
        "dev_manifest": {k: v["sha256"] for k, v in man["files"].items()},
        "news_pca_sha256": sha(NW.PCA_FILE), "news_dev_sha256": sha(os.path.join(PN.XDIR, "news_20211231.npz")),
        "power": power, "confirmatory": [c for c in SD.PRIMARY if power[c]["confirmatory"]],
        "bar": 0.10 / 105, "holm_family": SD.PRIMARY,
        "gate": {"unexplained_max_share": 0.001, "scored_min_share": 0.95, "min_symbols": 25,
                 "non_finite": True, "constant_in_refit": True, "dev_files_unchanged": True,
                 "news_covers_window": True},
        "tests": last, "dry_run": {"code_sha256": dry["code_sha256"], "gate": dry["gate"], "seconds": dry["seconds"]},
    }
    json.dump(lock, open(LOCK_PATH, "w"), indent=1, default=float)
    print(f"wrote {RD.LOCK}: code {code[:12]}, cfg {lock['cfg']}, confirmatory {lock['confirmatory']}")


if __name__ == "__main__":
    main()
