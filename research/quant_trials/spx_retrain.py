"""The January retrain of the forward S&P models (PREREG_quant_transformers.md Amendment 4, note of 2026-12-27).

    python spx_retrain.py train     # fresh prices, then the three model parts, all in a staging directory
    python spx_retrain.py check     # the staged set loads and scores >= 95% of names; no return or IC decides
    python spx_retrain.py install   # move the checked set to where the Friday job looks

The Friday job uses the newest set that looks complete, so nothing is written there before `install`.
"""
import glob
import json
import os
import subprocess
import sys

HOME = os.path.expanduser("~/.fund-runner/cache")
STAGE = os.environ.get("SPX_STAGE", os.path.join(HOME, "spx_retrain"))
LIVE = os.environ.get("SPX_LIVE", os.path.join(HOME, "spx_models"))
os.environ.update(SPX_CACHE=os.path.join(STAGE, "px"), SPX_MODELS=os.path.join(STAGE, "models"))   # read at import below

import numpy as np
import pandas as pd

import spx_forward as FW
import spx_live as L

PARTS = ("master_h5", "master_h20", "chronos2_ft")
OK = os.path.join(STAGE, "check.json")


def validation(folder):
    """Each MASTER fit's best validation IC and the epoch kept (from 0), as training stored them. Reported only: it decides nothing."""
    import torch
    rep = {}
    for f in sorted(glob.glob(os.path.join(folder, "master_h*_seed*.pt"))):
        c = torch.load(f, map_location="cpu", weights_only=False)          # our own files
        rep[os.path.basename(f)[:-3]] = {"val_ic": round(float(c["val_ic"]), 4), "best_epoch": int(c["best_epoch"])}
    return rep


def train():
    import pandas_market_calendars as mcal
    if glob.glob(os.path.join(STAGE, "models", "live_*")):
        sys.exit(f"{STAGE}/models is not empty: a previous retrain is there")
    for sub in ("px", "models", "logs"):
        os.makedirs(os.path.join(STAGE, sub), exist_ok=True)
    L.download()
    px = pd.read_parquet(L.LIVE_PX)
    now = pd.Timestamp.now(tz="UTC")
    cal = mcal.get_calendar("NYSE").schedule(now - pd.Timedelta(days=14), now)
    want = cal.index[cal["market_close"] < now - pd.Timedelta(hours=1)][-1]
    have = px.iloc[-1].reindex(sorted(L.current_members())).notna().mean()
    print(f"prices to {px.index.max().date()} (expected {want.date()}), {have:.1%} of members at the last close", flush=True)
    if px.index.max() != want or have < FW.MIN_COVERAGE:
        sys.exit("prices incomplete: nothing trained")
    jobs = {}
    for p in PARTS:
        with open(os.path.join(STAGE, "logs", f"{p}.log"), "w") as f:
            jobs[p] = subprocess.Popen([sys.executable, "-W", "ignore", "spx_live.py", "train", p], stdout=f, stderr=f)
    bad = {p: j.returncode for p, j in jobs.items() if j.wait()}
    if bad:
        sys.exit(f"training failed: {bad}; see {STAGE}/logs")
    print("training done; validation IC of each MASTER fit (decides nothing):", flush=True)
    for folder in glob.glob(os.path.join(STAGE, "models", "live_*")):
        for k, v in validation(folder).items():
            print(f"  {k}: {v['val_ic']:+.4f}, epoch {v['best_epoch']}", flush=True)


def check():
    if os.path.exists(OK):
        os.remove(OK)
    new = FW.latest_models()                                   # exits when the staged set is incomplete
    end = pd.Timestamp(os.path.basename(new).split("_")[1])
    olds = [t for t in sorted(glob.glob(os.path.join(LIVE, "live_*"))) if glob.glob(os.path.join(t, "master_h20_seed4.pt"))]
    d = L.build()
    S = d["S"]
    t = int(np.where((S.weekday == 3) & (S <= end))[0][-1])
    expected = int((d["elig"][t] & np.isfinite(d["e"][max(0, t - 59): t + 1]).all(0)).sum())
    a, b = FW.scores_at(d, t, new)[0], FW.scores_at(d, t, olds[-1])[0]
    rep = {"new": os.path.basename(new), "old": os.path.basename(olds[-1]), "thursday": str(S[t].date()),
           "expected": expected, "models": {}}
    for k in a:
        n = int(np.isfinite(a[k]).sum())
        rep["models"][k] = {"scored": n, "distinct": len(np.unique(a[k][np.isfinite(a[k])])),
                            "rank_corr_with_old": round(float(pd.Series(a[k]).corr(pd.Series(b[k]), method="spearman")), 3)}
    bad = [k for k, v in rep["models"].items() if v["scored"] < FW.MIN_COVERAGE * expected or v["distinct"] < v["scored"] / 2]
    rep["failed"] = bad
    rep["validation"] = {"new": validation(new), "old": validation(olds[-1])}       # after `bad`: decides nothing
    print(json.dumps(rep, indent=1))
    if bad:
        sys.exit(f"not installable: {bad}")
    json.dump(rep, open(OK, "w"), indent=1)


def install():
    if not os.path.exists(OK):
        sys.exit("run `check` first")
    tag = json.load(open(OK))["new"]
    src, dst = os.path.join(STAGE, "models", tag), os.path.join(LIVE, tag)
    if os.path.exists(dst):
        sys.exit(f"{dst} exists: a model set is never replaced")
    os.rename(src, dst)                                        # one step on the same disk: never half there
    print("installed", dst)


if __name__ == "__main__":
    {"train": train, "check": check, "install": install}[sys.argv[1]]()
