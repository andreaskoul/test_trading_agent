"""Development placebo for the A4 primary family (PREREG_crypto_news.md §9, A4.2). Diagnostic only: changes no choice.

    python -I research/crypto_news/dev_placebo.py THETA ridge|trees   # -> feat/dev_placebo_{kind}.json
    python -I research/crypto_news/dev_placebo.py THETA report        # -> reports/research/crypto_news/DEV_PLACEBO_A4.*

For each of the 28 cells (A1 ridge; A2-umap10, A3-loose, A3-tight with trees and with ridge; 4 horizons) the cell's
news features are moved by 26, 52 and 78 weeks over 2020-21 (evaluate.placebo_shift) and fitted exactly like the
cell: the hyper-parameter chosen in DEV_MODELS_A4.json (trees) or
DEV_MODELS.json (ridge, unchanged by A4), monthly refits, training from 2020-01-01, the same common
rows. Reported: the 2021 R² gain over M (same kind) of the aligned cell and of each placebo, and Clark–West t
against M. Condition 5 (validation) asks the aligned gain to exceed every placebo gain.
"""
import json
import os
import sys
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import dev_models as DM  # noqa: E402
import evaluate as EV  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402

FAMILY = {"ridge": ("A1", "A2:umap10", "A3:loose", "A3:tight"), "trees": ("A2:umap10", "A3:loose", "A3:tight")}
SHIFTS = (26, 52, 78)


def _hp(b):
    return tuple(b) if isinstance(b, list) else b


def run(theta, kind):
    src = "DEV_MODELS_A4.json" if kind == "trees" else "DEV_MODELS.json"     # A4: ridge choices unchanged
    C = json.load(open(os.path.join(DM.REP, src)))["cells"]
    news = pd.read_pickle(os.path.join(NL.ROOT, "feat", f"dev_news_{theta}.pkl"))
    M, Y = BD.build_market("BTCUSDT", DM.START, DM.END)
    cdir = os.path.join(NL.ROOT, "feat", f"dev_oos_{theta}")
    tag = "_a4" if kind == "trees" else ""
    out = {}
    for H, n in MK.HORIZONS.items():
        y = Y[H][0]
        common = y.notna() & M.notna().all(axis=1)
        for F in news.values():
            common &= F.reindex(M.index).notna().all(axis=1)
        common &= (M.index > DM.FIRST)
        yy = y[common].values
        bM = _hp(C[f"{H}|M|{kind}"]["best"])
        fM = pd.read_pickle(os.path.join(cdir, f"{H}_M_{kind}{tag}.pkl"))[str(bM)][common].values
        r2M = EV.r2_oos(yy, fM)
        for name in FAMILY[kind]:
            b = _hp(C[f"{H}|{name}|{kind}"]["best"])
            fa = pd.read_pickle(os.path.join(cdir, f"{H}_{name.replace(':', '-')}_{kind}{tag}.pkl"))[str(b)][common].values
            cell = {"best": b, "r2_M": r2M, "gain_aligned": EV.r2_oos(yy, fa) - r2M,
                    "cw_aligned": EV.clark_west(yy, fM, fa, n)[0], "placebo": {}}
            F = news[name].reindex(M.index)
            for w in SHIFTS:
                t0 = time.time()
                X = pd.concat([M, EV.placebo_shift(F, w)], axis=1)
                P = EV.oos(X, y, n, kind, [b], DM.FIRST, DM.LAST, pd.Timestamp(DM.START, tz="UTC"))
                fp = P.loc[common, str(b)].values
                cell["placebo"][str(w)] = {"gain": EV.r2_oos(yy, fp) - r2M, "cw": EV.clark_west(yy, fM, fp, n)[0]}
                print(H, name, kind, w, {k: round(v, 5) for k, v in cell["placebo"][str(w)].items()},
                      round(time.time() - t0), flush=True)
            cell["aligned_beats_all"] = all(cell["gain_aligned"] > p["gain"] for p in cell["placebo"].values())
            out[f"{H}|{name}|{kind}"] = cell
            json.dump(out, open(os.path.join(NL.ROOT, "feat", f"dev_placebo_{kind}.json"), "w"), indent=1, default=str)


def report(theta):
    cells = {}
    for kind in ("ridge", "trees"):
        cells.update(json.load(open(os.path.join(NL.ROOT, "feat", f"dev_placebo_{kind}.json"))))
    json.dump({"theta": theta, "shifts_weeks": SHIFTS, "cells": cells},
              open(os.path.join(DM.REP, "DEV_PLACEBO_A4.json"), "w"), indent=1, default=str)
    L = ["# Development placebo for the A4 family (2020-21, scored 2021)", "",
         "Diagnostic only (PREREG §9, A4.2): it changes no choice. Gains are 2021 R² minus the R² of M with the same "
         "model; CW is Clark–West t against M. Placebos: the cell's news features moved by 26, 52 and 78 weeks.", "",
         "| horizon | cell | chosen | gain aligned | CW aligned | gain 26 w | 52 w | 78 w | CW 26 w | 52 w | 78 w | aligned beats all |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    order = [f"{H}|{nm}|{k}" for H in MK.HORIZONS for k in ("ridge", "trees") for nm in FAMILY[k]]
    for key in order:
        c = cells[key]
        H, nm, k = key.split("|")
        p = [c["placebo"][str(w)] for w in SHIFTS]
        L.append(f"| {H} | {nm} {k} | {c['best']} | {c['gain_aligned']:.5f} | {c['cw_aligned']:.2f} | "
                 + " | ".join(f"{x['gain']:.5f}" for x in p) + " | " + " | ".join(f"{x['cw']:.2f}" for x in p)
                 + f" | {'yes' if c['aligned_beats_all'] else 'no'} |")
    pl = [x["cw"] for c in cells.values() for x in c["placebo"].values()]
    L += ["", f"Placebo fits: {len(pl)}; CW t ≥ 1.645: {sum(t >= 1.645 for t in pl)}; ≥ 2.33: {sum(t >= 2.33 for t in pl)}; "
          f"≥ 2.91: {sum(t >= 2.91 for t in pl)}. Under a correctly sized one-sided test about 5%, 1% and 0.2% would "
          "be expected; the placebos are correlated, so this is a reading, not a test.",
          f"Cells where the aligned features beat all three placebos: "
          f"{sum(c['aligned_beats_all'] for c in cells.values())} of {len(cells)}."]
    open(os.path.join(DM.REP, "DEV_PLACEBO_A4.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    theta, what = float(sys.argv[1]), sys.argv[2]
    report(theta) if what == "report" else run(theta, what)
