"""Development pass (PREREG_news_buckets.md R1, §4–§8, §11): fit every arm on 2020-04 – 2021-12, record, choose,
power. No target after 2021-12-31 is computed (the crypto_news guard).

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/dev_buckets.py [N]
N: the ledger count for the admission level (default 45, fixed again at the lock).
Writes reports/research/news_buckets/DEV_BUCKETS.json, .md, INSPECT_BUCKETS.md and $CRYPTO_DATA/news_buckets/
dev_models.pkl (the frozen models; sha256 recorded in DEV_BUCKETS.json). Exits 1 after writing if the quality gate
fails (defined state below 99% of decision times, or grid rows not as expected).
"""
import hashlib
import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bk  # noqa: E402
import build_states as BS  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "news_buckets" + bk.NL.SUFFIX)  # H1
END = bk.DEV1


def cells():
    """(coin, arm, alg) for every fitted arm: primary C × S algorithms (BTC); secondaries (§9)."""
    out = [("btc", "C", a) for a in bk.ALGS]
    out += [("btc", "Mk", a) for a in bk.ALGS] + [("btc", "N", a) for a in bk.ALGS] + [("btc", "C", "U")]
    out += [("eth", "C", a) for a in bk.ALGS]
    return out


def expected_rows(H, start, end):
    step = {"1h": "1h", "4h": "4h", "1d": "1D"}[H]
    return len(pd.date_range(start.ceil(step), end.floor(step), freq=step, tz="UTC"))


def n_val_periods(H):
    return expected_rows(H, bk.VAL0, bk.VAL1)


def fit_cell(G, prep, coin, arm, alg, H, alpha_z):
    defined = G["defined"].values
    fitm = bk.fit_month(G.index)
    X = prep.x(G, arm)
    yt, et, cls = prep.targets(G)
    t0 = time.time()
    m = bk.BucketModel(alg, X, yt, et, cls, G.index, defined, fitm)
    rec = ~fitm
    GB = G[rec]
    out = {"coin": coin, "arm": arm, "alg": alg, "H": H, "K": m.K, "n_fit": m.n_fit, "secs": None}
    if m.K is None:
        m.side, m.adj = np.zeros(0), np.zeros(0)
        out.update(note="no K in 3..12 meets the bucket rule: no buckets, no bets")
        out["secs"] = round(time.time() - t0, 1)
        return m, out, None
    lab = m.assign(X[rec], defined[rec])
    R = bk.records(lab, GB, prep)
    side, adj = bk.choose(R, m.K)
    sm = bk.shrink([r["m"] for r in R], [r["s_m"] for r in R])
    sg = bk.shrink([r["g"] for r in R], [r["s_g"] for r in R])
    for r, a, b in zip(R, sm, sg):
        r["m_shrunk"], r["g_shrunk"] = a, b
        r["side"], r["adj"] = float(side[r["k"]]), float(adj[r["k"]])
    zr = bk.return_series(lab, side, GB)
    zv = bk.vol_series(lab, adj, GB)
    lab_all = m.assign(X, defined)
    ep, share = bk.episodes_and_share(lab_all, G.index, defined)
    nv = n_val_periods(H) * float(defined.mean())
    PR, infoR = bk.power(zr["z"].values, nv, alpha_z)
    PV, infoV = bk.power(zv["z"].values, nv, alpha_z)
    out.update(
        buckets=R, episodes={int(k): int(v) for k, v in ep.items() if k >= 0},
        day_share={int(k): round(float(v), 4) for k, v in share.items()},
        abstain_share_B=round(float((lab[defined[rec]] < 0).mean()), 4),
        R={"mu_dev_B": float(zr["z"].mean()), "net_dev_B": float(zr["net"].mean()),
           "bet_share_B": float((zr["d"] != 0).mean()), "n_B": int(len(zr)), "P": PR, **infoR,
           "chosen": int((side != 0).sum())},
        V={"mu_dev_B": float(zv["z"].mean()), "adj_share_B": float((zv["d"] != 0).mean()), "n_B": int(len(zv)),
           "P": PV, **infoV, "chosen": int((adj != 0).sum())})
    out["secs"] = round(time.time() - t0, 1)
    m.side, m.adj = side, adj
    return m, out, lab_all


def inspect_lines(G, lab_all, heads, coin, alg, H, model):
    L = [f"### {coin.upper()} · C · {alg} · {H}: K = {model.K}", ""]
    if model.K is None:
        return L + ["No buckets.", ""]
    d = G[G.index.hour == 0]
    la = pd.Series(lab_all[G.index.hour == 0], index=d.index)
    hv = heads.set_index("avail").sort_index()
    for k in range(model.K):
        days = la[la == k].index
        if not len(days):
            L.append(f"* bucket {k}: no development days")
            continue
        starts = days[(la.shift(1) != k).reindex(days).values]
        ms = d.loc[days, ["r_7d", "r_30d", "har_1d", "lvol", "n24"]].mean()
        mid = days[len(days) // 2]
        hl = hv.loc[mid - pd.Timedelta(hours=24):mid]["title"].tail(5).tolist()
        L.append(f"* bucket {k}: {len(days)} days, {len(starts)} episodes; first starts "
                 f"{[str(x.date()) for x in starts[:5]]}; mean r_7d {ms['r_7d']:+.3f}, r_30d {ms['r_30d']:+.3f}, "
                 f"har_1d {ms['har_1d']:.2f}, lvol {ms['lvol']:+.2f}, n24 {ms['n24']:.1f}")
        L.append(f"  * headlines in the 24 h before {mid.date()}: " + " | ".join(t[:90] for t in hl))
    return L + [""]


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    alpha_z = float(norm.isf(0.10 / N / 24))
    S = {c: BS.load(c, END) for c in ("btc", "eth")}
    res, models, gate, insp = [], {}, [], ["# Inspection of the C-arm buckets (development; PREREG R1 §11)", ""]
    for coin in ("btc", "eth"):
        St, heads = S[coin]
        St.index = pd.DatetimeIndex(St.index)
        for H in bk.WINDOWS:
            G = bk.grid(St, H, bk.DEV0, END)
            exp = expected_rows(H, bk.DEV0, END)
            cov = float(G["defined"].mean())
            gate.append({"coin": coin, "H": H, "rows": len(G), "expected": exp, "defined": round(cov, 4)})
            prep = bk.Prep(G)
            models[(coin, "prep", H)] = prep
            for (c, arm, alg) in cells():
                if c != coin:
                    continue
                m, out, lab_all = fit_cell(G, prep, coin, arm, alg, H, alpha_z)
                models[(coin, arm, alg, H)] = m
                res.append(out)
                print(f"{coin} {arm:2s} {alg:6s} {H}: K {m.K} R chosen {out.get('R', {}).get('chosen')} "
                      f"μ_B {out.get('R', {}).get('mu_dev_B', float('nan')) * 1e4:+.2f}bp P {out.get('R', {}).get('P')} | "
                      f"V chosen {out.get('V', {}).get('chosen')} μ_B {out.get('V', {}).get('mu_dev_B', float('nan')):+.4f} "
                      f"P {out.get('V', {}).get('P')} ({out['secs']}s)", flush=True)
                if coin == "btc" and arm == "C" and alg in bk.ALGS:
                    insp += inspect_lines(G, lab_all, heads, coin, alg, H, m)
    os.makedirs(bk.CACHE, exist_ok=True)
    mp = os.path.join(bk.CACHE, "dev_models.pkl")
    pickle.dump(models, open(mp, "wb"))
    sha = hashlib.sha256(open(mp, "rb").read()).hexdigest()
    fail = [g for g in gate if g["rows"] != g["expected"] or g["defined"] < 0.99]
    doc = {"N": N, "alpha": 0.10 / N, "holm_m": 24, "alpha_z_smallest": alpha_z, "models_sha256": sha,
           "gate": gate, "gate_failures": fail, "cells": res}
    json.dump(doc, open(os.path.join(REP, "DEV_BUCKETS.json"), "w"), indent=1, default=float)
    open(os.path.join(REP, "INSPECT_BUCKETS.md"), "w").write("\n".join(insp) + "\n")
    write_md(doc)
    print(f"written; models sha256 {sha[:12]}; gate failures {fail}")
    sys.exit(1 if fail else 0)


def write_md(doc):
    L = ["# News-state buckets: development pass (2020-04 – 2021-12; records on the record months B)", "",
         f"Admission: α = 0.10/N with N = {doc['N']}, Holm over 24; z for the smallest p = "
         f"{doc['alpha_z_smallest']:.2f}. Power P = Φ(½μ_B/SE − z) (§8).", "",
         "Quality gate (rows against expected; defined state share): " + "; ".join(
             f"{g['coin']} {g['H']} {g['rows']}/{g['expected']} {g['defined']:.2%}" for g in doc["gate"]), "",
         "| coin | arm | algorithm | window | K | return: chosen | μ_B (bp) | net_B (bp) | bet share | P | "
         "vol: chosen | μ_B (QLIKE gain) | adjusted share | P |", "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c in doc["cells"]:
        if c["K"] is None:
            L.append(f"| {c['coin']} | {c['arm']} | {c['alg']} | {c['H']} | none | | | | | | | | | |")
            continue
        R, V = c["R"], c["V"]
        L.append(f"| {c['coin']} | {c['arm']} | {c['alg']} | {c['H']} | {c['K']} | {R['chosen']} | "
                 f"{R['mu_dev_B'] * 1e4:+.2f} | {R['net_dev_B'] * 1e4:+.2f} | {R['bet_share_B']:.2f} | {R['P']:.2f} | "
                 f"{V['chosen']} | {V['mu_dev_B']:+.4f} | {V['adj_share_B']:.2f} | {V['P']:.2f} |")
    open(os.path.join(REP, "DEV_BUCKETS.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
