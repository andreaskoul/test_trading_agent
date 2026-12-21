"""Finish the W = 30 validation state with one worker at a time (operational; no locked file is changed).

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK2_A10.json CRYPTO_DATA=/home/user/crypto_data \
        python3 -I research/crypto_news/checks/finish_w30_state.py

Run once, on 2026-12-08 from 02:29 to 08:47 UTC, from the session's scratch directory (this file, moved here
unchanged except for this usage line and the paragraph below after the read; it imports the read's modules from
research/crypto_news by absolute path). Its log is kept in the data directory (finish_w30_state.log).

Why: the lock-2 validation read was stopped twice while it built this state with 4 workers: once when the container
restarted at about 01:14 UTC, and once (02:28 UTC) by the kernel's out-of-memory killer, which killed a worker at
6.8 GB resident. Per window, state.leiden_knn holds an n x n similarity matrix, its negation and an n x n int64
index array; a 30-day window in 2024 holds roughly 13-20 thousand headlines.

What: the read's own call, build.build_news(THETA, start, last, q95, **read2.VARIANTS["W30"]), with
state.ProcessPoolExecutor replaced by one that runs one process at a time. os.cpu_count() is unchanged, so the chunk
cuts are the read's (32 chunks of 7,787 loose taus) and the 26 chunks the read saved are reused. Each chunk still runs
under threadpool_limits(1), as in the read. build.state_run writes the assembled state to the cache file the read
loads, keyed on the same inputs.

Check bound to the read: chunk 0-243, which the read computed with 4 workers, is moved aside and recomputed here;
the two must be equal, frame by frame. Failure control: the same comparison against chunk 243-486 must report a
difference. If the check fails, the assembled state and the chunks computed here are deleted and the script exits 1.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = "/home/user/test_trading_agent"
sys.path.insert(0, os.path.join(ROOT, "research/crypto_news"))
import build as BD  # noqa: E402
import pandas as pd  # noqa: E402
import read as RD  # noqa: E402
import read2 as R2  # noqa: E402
import state as SA  # noqa: E402

FEAT = BD.FEAT
CK = os.path.join(FEAT, "state_0.94_30_201909030015_202412312345_6faef88c696a_W30_loose.chunks")
PKL = CK[:-len(".chunks")] + ".pkl"
SIDE = "/home/user/crypto_data/w30_check"
C0, C1 = "chunk_7787_0_243.pkl", "chunk_7787_243_486.pkl"


def one_at_a_time(n, **kw):
    print(f"state.run asked for {n} workers; running 1 at a time", flush=True)
    return ProcessPoolExecutor(1, **kw)


def same(a, b):
    (ra, fa), (rb, fb) = a, b
    if len(ra) != len(rb) or len(fa) != len(fb):
        return False
    try:
        pd.testing.assert_frame_equal(pd.DataFrame(ra), pd.DataFrame(rb), check_exact=True)
        for x, y in zip(fa, fb):
            pd.testing.assert_frame_equal(x, y, check_exact=True)
    except AssertionError:
        return False
    return True


def main():
    if os.path.exists(PKL):
        raise SystemExit(f"{PKL} exists already: nothing to do")
    if not os.path.isdir(CK):
        raise SystemExit(f"{CK} missing: the read's checkpoint directory is not where expected")
    before = set(os.listdir(CK))
    print(f"{len(before)} chunks saved by the read", flush=True)
    os.makedirs(SIDE, exist_ok=True)
    shutil.move(os.path.join(CK, C0), os.path.join(SIDE, C0))
    SA.ProcessPoolExecutor = one_at_a_time
    cfg = RD.MODES["validation"]
    d2 = json.load(open(os.path.join(RD.REP, "DEV_LOCK2.json")))
    q = {"loose": d2["W30_state"]["q95_far"]}
    BD.build_news(RD.THETA, cfg["start"], cfg["last"], q95=q, info={}, **R2.VARIANTS["W30"])
    made = sorted(set(os.listdir(CK)) - (before - {C0}))
    print(f"computed here: {made}", flush=True)
    saved = pd.read_pickle(os.path.join(SIDE, C0))
    ok = same(pd.read_pickle(os.path.join(CK, C0)), saved)
    control = same(pd.read_pickle(os.path.join(CK, C1)), saved)
    print(f"chunk 0-243 recomputed == the read's: {ok}; control (243-486 == the read's 0-243): {control}", flush=True)
    if not ok or control:
        os.remove(PKL)
        for f in made:
            if f != C0:
                os.remove(os.path.join(CK, f))
        shutil.move(os.path.join(SIDE, C0), os.path.join(CK, C0))
        raise SystemExit("check failed: assembled state and chunks computed here removed; the read's chunk restored")
    print(f"W30 state written: {PKL}", flush=True)


if __name__ == "__main__":
    main()
