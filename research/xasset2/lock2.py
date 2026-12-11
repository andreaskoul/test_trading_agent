"""xa-2 lock (PREREG_xasset2.md §8; A7 items 5-6): writes reports/research/xasset2/LOCK.json, once, before any data of
the test window (2025-01-01 .. 2026-11-30) is fetched or computed.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/lock2.py

Refuses unless:
* LOCK.json does not exist, and neither XA2_LOCK nor CRYPTO_READ_LOCK is set (the lock is written in the open window);
* no data of the test window exists: no record of a month after 2024-12 under <ROOT>/xasset2 (daily, minute and hourly
  manifests, universe), no hourly file of a month after 2024-12, no test-window news run;
* the contract tests pass now (last line exactly "ALL PASS");
* the development records pass: DEV_COVERAGE.json "PASS (a)"; each development news run's inspection
  (INSPECT_NEWS_<run>.md) and the dry run's inspection (INSPECT_dry2.md) end with the line "RESULT PASS";
* the dry run (READ2_dry.json) ran on the current code with DEV2.json's configuration, and its gate passed;
* the bucket centroids fitted now on all development decision times (A5 item 3) equal the dry run's.
Records what read2.py's test mode reads (code sha256, cfg, buckets, confirmatory cells, the frozen references, the
development universe months, hourly files and news manifests, end), and the power table, refits, gate and the checks.
"""
import json
import os
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import read2 as RD  # noqa: E402
import models as MD  # noqa: E402  (xa-1)
import models2 as M2  # noqa: E402
import panel2 as P2  # noqa: E402
import study2 as S2  # noqa: E402

LOCK_PATH = os.path.join(RD.REPO, RD.LOCK)
END = "2026-11-30 23:59:59"
DEV_LAST = "2024-12"
DEV_RUNS = [os.path.basename(RD.NEWS["dev"]), os.path.basename(RD.NEWS["dev"]) + "_nocc"]


def last_line(path):
    lines = [l for l in open(path).read().splitlines() if l.strip()] if os.path.exists(path) else []
    return lines[-1] if lines else ""


def refuse(msg):
    raise SystemExit("refused: " + msg)


def main():
    if os.path.exists(LOCK_PATH):
        refuse(f"{RD.LOCK} exists (a lock is written once)")
    if os.environ.get("XA2_LOCK") or os.environ.get("CRYPTO_READ_LOCK"):
        refuse("run the lock in the open window (no XA2_LOCK, no CRYPTO_READ_LOCK)")
    later = sorted(f for f in os.listdir(P2.XDIR)
                   if (m := re.search(r"_(\d{4}-\d{2})", f)) and m.group(1) > DEV_LAST)
    hm = json.load(open(os.path.join(P2.XDIR, f"hourly_manifest_{DEV_LAST}.json")))["files"]
    later += sorted(k for k in hm if k.split("/")[1] > DEV_LAST)
    later += [d for d in (RD.NEWS["test"], RD.NEWS["test"] + "_nocc") if os.path.exists(d)]
    if later:
        refuse(f"data of the test window exists: {later[:5]}")
    t = subprocess.run([sys.executable, "-I", "-W", "ignore", os.path.join(HERE, "test_xasset2.py")],
                       capture_output=True, text=True)
    tests = t.stdout.strip().splitlines()[-1] if t.stdout.strip() else ""
    if t.returncode != 0 or tests != "ALL PASS":
        refuse(f"contract tests did not pass (exit {t.returncode}, last line {tests!r})")
    cov = json.load(open(os.path.join(RD.REP, "DEV_COVERAGE.json")))
    if cov["result"] != "PASS (a)":
        refuse(f"development coverage: {cov['result']}")
    insp = {f"INSPECT_NEWS_{r}.md": last_line(os.path.join(RD.REP, f"INSPECT_NEWS_{r}.md")) for r in DEV_RUNS}
    insp["INSPECT_dry2.md"] = last_line(os.path.join(RD.REP, "INSPECT_dry2.md"))
    bad = {k: v for k, v in insp.items() if v != "RESULT PASS"}
    if bad:
        refuse(f"inspections missing or not passed: {bad}")
    dev = json.load(open(os.path.join(RD.REP, "DEV2.json")))
    dry = json.load(open(os.path.join(RD.REP, "READ2_dry.json")))
    code = RD.code_sha()
    if dry["code_sha256"] != code or not dry["gate"]["passed"]:
        refuse("the dry run's gate did not pass on the current code")
    if dry["cfg"] != dev["chosen"]:
        refuse(f"the dry run's configuration {dry['cfg']} is not DEV2's {dev['chosen']}")
    uni, _ = P2.load_universe()
    dec_start = pd.Timestamp(min(uni) + "-01", tz="UTC")
    P = P2.build(str(dec_start.date()), "2024-12-31")
    D = M2.assemble(P, dec_start, RD.news_for("dry"))
    dec = pd.DatetimeIndex(D["dec"])
    dev_k = np.unique(D["k"][dec <= RD.DEV_END])
    B = MD.fit_buckets(P["f"]["S"][dev_k])
    if not all(np.allclose(np.array(dry["buckets"][k]), B[k]) for k in ("mu", "sd", "C")):
        refuse("the centroids differ from the dry run's")
    u = json.load(open(os.path.join(P2.XDIR, f"universe_{DEV_LAST}.json")))["universe"]
    lock = {
        "study": "xa-2", "prereg": "reports/research/xasset2/PREREG_xasset2.md (A5, A7)",
        "written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "end": END, "window": list(RD.MODES["test"]),
        "code_sha256": code, "code_files": {os.path.relpath(p, RD.REPO): RD.sha(p) for p in RD.CODE_FILES},
        "cfg": dev["chosen"], "refits": [str(x) for x in RD.quarter_starts(*RD.MODES["test"])],
        "buckets": {k: np.asarray(v).tolist() for k, v in B.items()}, "bucket_rows": int(len(dev_k)),
        **RD.refs(),
        "dev_universe": {m: s for m, s in u.items() if m <= DEV_LAST},
        "dev_hourly": {k: v["sha256"] for k, v in hm.items()},
        "dev_news": {r: RD.sha(os.path.join(os.path.dirname(RD.NEWS["dev"]), r, "manifest.json")) for r in DEV_RUNS},
        "power": dev["power"], "confirmatory": dev["confirmatory"],
        "bar": 0.10 / S2.N_STAR, "z": S2.Z_PROG, "holm_family": S2.PRIMARY,
        "gate": dict(RD.GATE, non_finite=True, constant_in_refit=True, dev_hourly_unchanged=True,
                     refs_unchanged=True, unplaced_zero=True),
        "checks": {"tests": tests, "dev_coverage": cov["result"], "inspections": insp},
        "dry_run": {"code_sha256": dry["code_sha256"], "gate": dry["gate"], "seconds": dry["seconds"]},
        "dev2": {"inputs_sha256": dev["inputs_sha256"], "seconds": dev["seconds"]},
    }
    with open(LOCK_PATH, "w") as f:
        json.dump(lock, f, indent=1, default=float)
    print(f"wrote {RD.LOCK}: code {code[:12]}, cfg {lock['cfg']}, confirmatory {lock['confirmatory']}")


if __name__ == "__main__":
    main()
