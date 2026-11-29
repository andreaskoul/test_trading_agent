"""When should the risk halt end? Re-entry rules for the fund's core on 1926-2026 daily data (research/halt/PREREG.md).
Run once, from the repository root:

    python3 research/halt/halt.py          # -> research/halt/results.json (refuses to overwrite it)

Input: .cache/exposure/F-F_Research_Data_Factors_daily.csv (Ken French), as research/exposure/exposure.py.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "exposure"))
import exposure as X                                              # noqa: E402

OUT = os.path.join(HERE, "results.json")
DD, WEEK, FLAT_MIN, RECOVER, AFTER = 0.10, 0.05, 5, 0.95, 20
RULES = ("none", "never", "after20", "trend", "recover5")
TESTED = ("after20", "trend", "recover5")
COST, SEED, DRAWS, BLOCK = 0.0002, 20261129, 2000, 20


def apply(ret, rf, above, rule, w=None, cost=COST):
    """(realised daily return, flat mask) of the core `ret` under the halt and re-entry `rule`.

    At each close t: halt when the drawdown of the realised NAV from its peak since the last (re-)entry is >= 10% or
    NAV_t / NAV_{t-5} - 1 <= -5%; flat (earning rf) from t+1. Re-entry is decided at a close and invested from the next
    session. Leaving and re-entering pay cost x |w|. `above`: the index closed above its 200-session average at t."""
    r, f, up = ret.to_numpy(float), rf.reindex(ret.index).to_numpy(float), above.reindex(ret.index).fillna(False).to_numpy(bool)
    wv = np.ones(len(r)) if w is None else np.abs(w.reindex(ret.index).ffill().fillna(1.0).to_numpy(float))
    shadow = np.cumprod(1 + r)
    speak = np.maximum.accumulate(shadow)
    out, mask = np.empty(len(r)), np.zeros(len(r), bool)
    nav, peak, flat, n_flat, hist = 1.0, 1.0, False, 0, []
    for t in range(len(r)):
        prev = nav
        if flat:
            nav *= 1 + f[t]
            n_flat += 1
            mask[t] = True
        else:
            nav *= 1 + r[t]
            peak = max(peak, nav)
        hist.append(nav)
        if rule != "none":
            if not flat:
                wk = nav / hist[t - 5] - 1 if t >= 5 else 0.0
                if 1 - nav / peak >= DD or wk <= -WEEK:
                    flat, n_flat = True, 0
                    nav *= 1 - cost * wv[t]
            else:
                go = ((rule == "after20" and n_flat >= AFTER) or
                      (rule == "trend" and n_flat >= FLAT_MIN and up[t]) or
                      (rule == "recover5" and n_flat >= FLAT_MIN and shadow[t] >= RECOVER * speak[t]))
                if go:
                    flat = False
                    nav *= 1 - cost * wv[min(t + 1, len(r) - 1)]
                    peak = nav
            hist[-1] = nav
        out[t] = nav / prev - 1
    return pd.Series(out, index=ret.index), pd.Series(mask, index=ret.index)


def core(cost):
    ff = X.french()
    r, rf = ff.mkt, ff.rf
    R, W, rfs, start = X.run(r, rf, cost)
    idx = (1 + r).cumprod()
    above = (idx > idx.rolling(200).mean()).loc[start:]
    return R["P3"], W["P3"], rfs, above, ff


def evaluate(pr, w, rf, above, cost):
    res, series = {}, {}
    for rule in RULES:
        rp, flat = apply(pr, rf, above, rule, w, cost)
        halts = int(((~flat.shift(1, fill_value=False)) & flat).sum())
        res[rule] = {**X.stats(rp, rf), "share_flat": float(flat.mean()), "halts": halts}
        series[rule] = rp
    return res, series


def main(out=OUT):
    if os.path.exists(out):
        sys.exit(f"{out} exists: the read is spent")
    pr, w, rf, above, ff = core(COST)
    full, S = evaluate(pr, w, rf, above, COST)
    ex = {k: (S[k] - rf).to_numpy() for k in S}
    rng, n = np.random.default_rng(SEED), len(rf)
    diffs = {k: [] for k in TESTED}
    for _ in range(DRAWS):
        ix = X.stationary_boot_idx(n, BLOCK, rng)
        s0 = X.sharpe_np(ex["none"][ix])
        for k in TESTED:
            diffs[k].append(X.sharpe_np(ex[k][ix]) - s0)
    p_better = {k: float(np.mean(np.array(v) <= 0)) for k, v in diffs.items()}
    p_worse = {k: float(np.mean(np.array(v) >= 0)) for k, v in diffs.items()}
    hb, hw = X.holm(p_better), X.holm(p_worse)
    tests = {}
    for k in TESTED:
        d = full[k]["sharpe"] - full["none"]["sharpe"]
        dd_gain = full[k]["maxdd"] - full["none"]["maxdd"]          # > 0: shallower drawdown
        if d >= 0 and dd_gain >= 0.05:
            v = "supported"
        elif d < -0.05 and hw[k]:
            v = "rejected"
        else:
            v = "inconclusive"
        tests[k] = {"sharpe_diff": d, "maxdd_gain": dd_gain, "p_better": p_better[k], "p_worse": p_worse[k],
                    "holm_better": bool(hb[k]), "holm_worse": bool(hw[k]),
                    "ci90": [float(np.percentile(diffs[k], 5)), float(np.percentile(diffs[k], 95))], "verdict": v}
    sup = [k for k in TESTED if tests[k]["verdict"] == "supported"]
    proposal = sorted(sup, key=lambda k: (-full[k]["maxdd"], -full[k]["sharpe"]))[0] if sup else None
    subs = {}
    for a, b in (("1926", "1962"), ("1963", "1999"), ("2000", "2026")):
        subs[f"{a}-{b}"] = {k: X.stats(S[k].loc[a:b], rf.loc[a:b]) for k in RULES}
    pr10, w10, rf10, above10, _ = core(0.0010)
    c10, _ = evaluate(pr10, w10, rf10, above10, 0.0010)
    res = {"data": {"first": str(ff.index[0].date()), "last": str(ff.index[-1].date()),
                    "evaluation_start": str(pr.index[0].date()), "sessions": n},
           "full": full, "tests": tests, "proposal": proposal, "sub_periods": subs, "costs_10bp": c10,
           "registered": "research/halt/PREREG.md (commit ca77ccb)"}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({"tests": tests, "proposal": proposal}, indent=1))
    return res


if __name__ == "__main__":
    main()
