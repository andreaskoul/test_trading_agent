"""R3 development pass: BTC and ETH pooled, fitted on 2020-04 – 2021-12 (the models that score 2022), with records,
choices and the power table of the primary family (PREREG §0c, §6, §8).

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/dev_pooled.py N
Writes reports/research/news_buckets/DEV_POOLED.json, .md, INSPECT_POOLED.md and $CRYPTO_DATA/news_buckets/
dev_pooled.pkl (sha256 in DEV_POOLED.json). Exits 1 after writing if the gate fails.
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
import dev_buckets as DB  # noqa: E402
import pool  # noqa: E402

ARMS = [("C", a) for a in bk.ALGS] + [("Mk", a) for a in bk.ALGS] + [("N", a) for a in bk.ALGS] + [("C", "U")]


def grids(S, H, end):
    return {c: bk.grid(S[c], H, bk.DEV0, end) for c in S}


def main():
    N = int(sys.argv[1])
    alpha_z = float(norm.isf(0.10 / N / 24))
    S = {}
    for c in ("btc", "eth"):
        s, h = BS.load(c, bk.DEV1)
        s.index = pd.DatetimeIndex(s.index)
        S[c] = s
    heads = BS.load("btc", bk.DEV1)[1]
    models, cells, gate, insp = {}, [], [], ["# Inspection of the pooled C-arm buckets, BTC days (R3 §11)", ""]
    for H in bk.WINDOWS:
        Gs = grids(S, H, bk.DEV1)
        for c, G in Gs.items():
            gate.append({"coin": c, "H": H, "rows": len(G), "expected": DB.expected_rows(H, bk.DEV0, bk.DEV1),
                         "defined": round(float(G["defined"].mean()), 4)})
        Gb = Gs["btc"]
        rec = ~bk.fit_month(Gb.index)
        for arm, alg in ARMS:
            t0 = time.time()
            m, preps, R = pool.fit_from_grids(Gs, arm, alg, bk.DEV1)
            models[(arm, alg, H)] = (m, preps)
            out = {"arm": arm, "alg": alg, "H": H, "K": m.K, "n_fit": m.n_fit, "buckets": R}
            if m.K:
                lab, Rs, _, Vs = pool.score(Gb[rec], m, preps["btc"], arm)
                nv = DB.n_val_periods(H) * float(Gb["defined"].mean())
                PR, iR = bk.power(Rs["z"].values, nv, alpha_z)
                PV, iV = bk.power(Vs["z"].values, nv, alpha_z)
                out["R"] = {"mu_dev_B": float(Rs["z"].mean()), "net_dev_B": float(Rs["net"].mean()),
                            "bet_share_B": float((Rs["d"] != 0).mean()), "P": PR, **iR, "chosen": int((m.side != 0).sum())}
                out["V"] = {"mu_dev_B": float(Vs["z"].mean()), "adj_share_B": float((Vs["d"] != 0).mean()), "P": PV,
                            **iV, "chosen": int((m.adj != 0).sum())}
                if arm == "C" and alg in bk.ALGS:
                    la = m.assign(preps["btc"].x(Gb, "C"), Gb["defined"].values)
                    insp += DB.inspect_lines(Gb, la, heads, "btc", alg, H, m)
            out["secs"] = round(time.time() - t0, 1)
            cells.append(out)
            r, v = out.get("R", {}), out.get("V", {})
            print(f"pooled {arm:2s} {alg:6s} {H}: K {m.K} | R chosen {r.get('chosen')} μ_B "
                  f"{r.get('mu_dev_B', float('nan')) * 1e4:+.2f}bp P {r.get('P')} | V chosen {v.get('chosen')} "
                  f"μ_B {v.get('mu_dev_B', float('nan')):+.4f} P {v.get('P')} ({out['secs']}s)", flush=True)
    mp = os.path.join(bk.CACHE, "dev_pooled.pkl")
    pickle.dump(models, open(mp, "wb"))
    sha = hashlib.sha256(open(mp, "rb").read()).hexdigest()
    fail = [g for g in gate if g["rows"] != g["expected"] or g["defined"] < 0.99]
    doc = {"N": N, "alpha": 0.10 / N, "holm_m": 24, "alpha_z_smallest": alpha_z, "models_sha256": sha,
           "gate": gate, "gate_failures": fail, "cells": cells}
    json.dump(doc, open(os.path.join(DB.REP, "DEV_POOLED.json"), "w"), indent=1, default=float)
    open(os.path.join(DB.REP, "INSPECT_POOLED.md"), "w").write("\n".join(insp) + "\n")
    L = ["# News-state buckets, R3: pooled BTC + ETH, fitted on 2020-04 – 2021-12 (scores 2022)", "",
         f"N = {N}; z for the smallest p (Holm 24) = {alpha_z:.2f}. μ_B and P are on BTC's record months.", "",
         "| arm | algorithm | window | K | return: chosen | μ_B (bp) | net_B (bp) | bet share | P | vol: chosen | "
         "μ_B (QLIKE gain) | adjusted share | P |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c in cells:
        if not c["K"]:
            L.append(f"| {c['arm']} | {c['alg']} | {c['H']} | none | | | | | | | | | |")
            continue
        R, V = c["R"], c["V"]
        L.append(f"| {c['arm']} | {c['alg']} | {c['H']} | {c['K']} | {R['chosen']} | {R['mu_dev_B'] * 1e4:+.2f} | "
                 f"{R['net_dev_B'] * 1e4:+.2f} | {R['bet_share_B']:.2f} | {R['P']:.2f} | {V['chosen']} | "
                 f"{V['mu_dev_B']:+.4f} | {V['adj_share_B']:.2f} | {V['P']:.2f} |")
    open(os.path.join(DB.REP, "DEV_POOLED.md"), "w").write("\n".join(L) + "\n")
    print(f"written; models sha256 {sha[:12]}; gate failures {fail}")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
