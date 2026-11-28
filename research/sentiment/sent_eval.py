"""Evaluation of PREREG_SENT.md §5–§6.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/sent_eval.py dev     # development (open, implementation checks) -> DEV_SENT.json
    $PY -I research/sentiment/sent_eval.py read    # THE out-of-sample read, once -> RESULT_SENT.json / .md
"""
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import evaluate as EV  # noqa: E402
import sent_data as SD  # noqa: E402
import sent_features as SF  # noqa: E402
import sent_models as SM  # noqa: E402

HORIZONS = (1, 7, 31)
WIN = {"dev": ("2021-03-24", "2021-12-31"), "oos": ("2022-01-01", "2026-11-27")}
FRESH = ("2026-01-01", "2026-11-27")
ALPHA = 0.10 / 45
LOCK_REL = "research/sentiment/READ_SENT.lock"
BRANCH = "research/volforecast-20261128"
CODE = ["research/sentiment/" + f for f in ("PREREG_SENT.md", "sent_data.py", "sent_features.py", "sent_models.py",
                                            "sent_eval.py", "test_sent.py", "SENT_MANIFEST.json")] + \
       ["research/volforecast/" + f for f in ("models.py", "features.py", "evaluate.py", "data.py", "noise.py")]
PAIRS = [("X1", "B"), ("X2", "B"), ("X3", "B"), ("X4", "B"), ("X5", "B"), ("T5", "T")]


def load_panel():
    p = os.path.join(os.path.dirname(SD.CACHE), "panel_sent.parquet")
    m = SD.man()
    if m.get("panel_sent") is None or not os.path.exists(p) or SD.sha(p) != m["panel_sent"]:
        raise SystemExit("refusing: panel_sent.parquet does not match SENT_MANIFEST")
    if m.get("panel_crypto_from_vol") != EV.DATA.load_manifest()["panels"]["crypto"]:
        raise SystemExit("refusing: panel_sent was built from a crypto panel the volatility manifest does not hold")
    return pd.read_parquet(p)


def pair_stats(F, Y, end, a, b, rows_mask, H, which):
    fa, fb, y = F[a].values, F[b].values, Y.values
    ok = rows_mask & np.isfinite(fa) & np.isfinite(fb) & (fa > 0) & (fb > 0) & np.isfinite(y) & (y >= 0)
    if ok.sum() < 200:
        return {"rows": int(ok.sum()), "note": "too few common rows"}
    idx = F.index[ok]
    La = pd.Series(EV.lstar(y[ok], fa[ok]), index=idx).groupby(level="date").mean()
    Lb = pd.Series(EV.lstar(y[ok], fb[ok]), index=idx).groupby(level="date").mean()
    pos = y[ok] > 0
    qa, qb = EV.qlike(y[ok][pos], fa[ok][pos]).mean(), EV.qlike(y[ok][pos], fb[ok][pos]).mean()
    r = {"rows": int(ok.sum()), "assets": int(idx.get_level_values("asset").nunique()), "first": str(idx.get_level_values("date").min().date()),
         "qlike": {a: float(qa), b: float(qb)}, "ratio": float(qa / qb), "dm": EV.dm(Lb, La, H),
         "realised_over_forecast": {a: float(y[ok].sum() / fa[ok].sum()), b: float(y[ok].sum() / fb[ok].sum())}}
    if which == "oos":
        f = (La.index >= pd.Timestamp(FRESH[0]))
        r["fresh_2026"] = EV.dm(Lb[f], La[f], H) if f.sum() > 30 else None
    return r


def evaluate(which, P=None):
    a, b = WIN[which]
    P = load_panel() if P is None else P
    if which == "dev":
        P = EV.truncate(P, b, HORIZONS)
    res = {}
    for H in HORIZONS:
        F = pd.DataFrame(SM.forecasts(P, H, b, SF.FAM))
        end = pd.to_datetime(P[f"end{H}"])
        d = P.index.get_level_values("date")
        win = ((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b)) & (end <= pd.Timestamp(b)).values)
        rH = {}
        for tg, Y in (("cc", P[f"y{H}_r2"].astype(float)), ("rv", P[f"y{H}"].astype(float))):
            tests = {f"{x}_vs_{y}": pair_stats(F, Y, end, x, y, win, H, which) for x, y in PAIRS}
            ps = {k: v["dm"]["p_two_sided"] for k, v in tests.items() if "dm" in v}
            adj = EV.holm(ps) if ps else {}
            for k in tests:
                if k in adj:
                    tests[k]["dm"]["p_holm"] = float(adj[k])
            allm = list(F.columns)
            ok = win & np.isfinite(F.values).all(1) & (F.values > 0).all(1) & np.isfinite(Y.values) & (Y.values >= 0)
            mcs = None
            if ok.sum() > 500:
                L = pd.DataFrame({m_: EV.lstar(Y.values[ok], F[m_].values[ok]) for m_ in allm},
                                 index=F.index[ok]).groupby(level="date").mean()
                from arch.bootstrap import MCS
                mc = MCS(L, size=0.10, reps=1000, block_size=max(5, H), method="R", bootstrap="stationary", seed=SM.SEED)
                mc.compute()
                mcs = {"included": sorted(mc.included), "rows": int(ok.sum()), "days": int(len(L))}
            rH[tg] = {"pairs": tests, "mcs_90": mcs}
        res[f"H{H}"] = rH
        x5 = rH["cc"]["pairs"]["X5_vs_B"]
        print(f"{which} H={H}: X5 vs B cc: rows {x5.get('rows')}, ratio {x5.get('ratio', float('nan')):.3f}, "
              f"t {x5.get('dm', {}).get('t', float('nan')):+.2f}", flush=True)
    return res


def dev():
    bad = EV.dirty(CODE)
    if bad:
        raise SystemExit(f"refusing: commit first: {bad}")
    out = {"commit": EV.head(), "note": "development (open): implementation checks only; precision estimate registered"}
    out["results"] = evaluate("dev")
    out["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(out, open(os.path.join(HERE, "DEV_SENT.json"), "w"), indent=1, default=float)


def read_guard():
    why = []
    b = EV.dirty(CODE + ["research/sentiment/DEV_SENT.json"])
    if b:
        why.append(f"uncommitted: {b}")
    w = EV.lock_exists(lock_rel=LOCK_REL, refs=["HEAD", f"origin/{BRANCH}", "origin/main"])
    if w:
        why.append(f"READ_SENT.lock exists ({w})")
    dp = os.path.join(HERE, "DEV_SENT.json")
    if not os.path.exists(dp):
        why.append("DEV_SENT.json missing")
    else:
        st = json.load(open(dp)).get("commit")
        if not st or EV.git("merge-base", "--is-ancestor", st, "HEAD").returncode:
            why.append("DEV_SENT.json's commit is not an ancestor of HEAD")
        elif EV.git("diff", "--quiet", st, "HEAD", "--", *[p for p in CODE if not p.endswith((".md", ".json"))]).returncode:
            why.append("code changed since the development run")
    try:
        load_panel()
    except SystemExit as e:
        why.append(str(e))
    if subprocess.run([sys.executable, "-I", os.path.join(HERE, "test_sent.py")], capture_output=True).returncode:
        why.append("test_sent.py fails")
    return why


def read():
    why = read_guard()
    if why:
        raise SystemExit("refusing:\n  " + "\n  ".join(why))
    lock = os.path.join(ROOT, LOCK_REL)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, json.dumps({"locked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             "commit": EV.head()}).encode())
    os.close(fd)
    with open(os.path.join(ROOT, "reports", "research", "DATA_USE.md"), "a") as f:
        f.write("| sent-1 | 2022-01-01 – 2026-11-27 | 8 coins (Binance spot) | crypto sentiment/attention/implied-vol/"
                "positioning proxies as volatility features (PREREG_SENT.md): primary X5 vs B, H 7 (1); secondary "
                "families (measurement) | 1 | locked | 2026-11 | `research/sentiment/READ_SENT.lock` |\n")
    if EV.git("add", LOCK_REL, "reports/research/DATA_USE.md").returncode or \
            EV.git("commit", "-q", "-m", "Crypto sentiment study: READ_SENT.lock (the out-of-sample read starts) and DATA_USE row").returncode:
        raise SystemExit("could not commit the lock; nothing was computed")
    if EV.git("push", "-q", "origin", BRANCH).returncode:
        raise SystemExit("could not push the lock; nothing was computed (the local lock stands)")
    res = {"commit": EV.head(), "results": evaluate("oos")}
    p = res["results"]["H7"]["cc"]["pairs"]["X5_vs_B"]
    dmv = p["dm"]
    hi = dmv["mean_gain"] + stats.norm.ppf(0.95) * dmv["se"]
    base = p["qlike"]["B"]
    verdict = ("supported" if dmv["p_one_sided"] <= ALPHA and dmv["mean_gain"] > 0 else
               "rejected" if hi < 0.01 * base else "inconclusive")
    res["primary"] = {"test": "X5 vs B, H = 7 days, close-to-close, one-sided panel DM", "gain": dmv["mean_gain"],
                      "t": dmv["t"], "p": dmv["p_one_sided"], "alpha": ALPHA, "upper_90": hi, "one_percent_of_B": 0.01 * base,
                      "ratio": p["ratio"], "rows": p["rows"], "verdict": verdict, "precision_estimate": True}
    res["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(res, open(os.path.join(HERE, "RESULT_SENT.json"), "w"), indent=1, default=float)
    print(json.dumps(res["primary"], indent=1, default=float))


if __name__ == "__main__":
    {"dev": dev, "read": read}[sys.argv[1]]()
