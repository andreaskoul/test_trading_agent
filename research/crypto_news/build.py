"""Per-candle feature matrices and targets for one window (PREREG_crypto_news.md §3–§4). Guarded.

build_news(theta, start, end, L_min=30, q95=None, cadences=("loose", "tight"), maps=("umap10",)) -> dict of DataFrames
    'A1', 'A2:<map>' (one per frozen map), 'A3:<cadence>' (per cadence), all indexed by the candle grid (start, end].
build_market(sym, start, end) -> (M, {H: (y, rv)}).

Point in time throughout: the information at t is every headline with avail <= t (A1, A2, A3 flow), and the A3
state in force at t was fitted on avail < tau <= t. Warm-up: the grid starts WARM days before `start`, so trailing
90-day standardisation and the 24 h state lags are defined from `start`; rows before `start` are dropped at the end.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dev_reduce as DR  # noqa: E402
import features as FE  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import state as SA  # noqa: E402
import stream as STR  # noqa: E402

WARM = 120                                                                   # days of warm-up before start
STEP = {"loose": 24, "tight": 1}
STATE_COLS = ["G1_keff", "G2_hhi", "G3_disp", "G4_sep_mean", "G4_sep_min", "G5_ratio", "G6_pr", "G7_drift",
              "G8_birth", "G8_death", "G9_cdrift", "G10_growth"] + [f"G11_loc{j}" for j in range(1, 6)]
FLOW_Q = ["novel", "surprise", "to_top", "dist_g"]


def grid(start, end):
    s = pd.Timestamp(start, tz="UTC") - pd.Timedelta(days=WARM)
    return pd.date_range(s.floor("D") + pd.Timedelta(minutes=15), pd.Timestamp(end, tz="UTC").floor("15min"),
                         freq="15min", tz="UTC")


def z_cols(F, cols):
    F = F.copy()
    F[cols] = FE.trailing_z(F[cols])
    return F


def a3_frame(keep, V, T, cadence, axes, q95, ech, workers=None):
    """State features carried forward from the last refit (as-of, no look-ahead) + EW flow means; trailing z."""
    S, Fl = SA.run(keep, V, T, STEP[cadence], axes, q_novel=q95, workers=workers)
    state = S.reindex(T, method="ffill")[STATE_COLS]
    # the state at tau is in force from tau on; before the first tau nothing is in force
    state[T < S.index.min()] = np.nan
    out = [state]
    n_all, age_all = FE.arrival(keep, T)
    one = np.ones((len(keep), 1))
    fk, fage = n_all[Fl["idx"].values], age_all[Fl["idx"].values]
    Q = Fl[FLOW_Q].astype(np.float64).values
    flow = {}
    for h in ("1h", "6h"):
        _, N = FE.ew_sums(n_all, age_all, one, len(T), FE.HALF[h])
        flow[f"int_{h}"] = np.log1p(N)
        Sq, Nq = FE.ew_sums(fk, fage, Q, len(T), FE.HALF[h])
        for j, q in enumerate(FLOW_Q):
            flow[f"{q}_{h}"] = np.where(Nq > 1e-9, Sq[:, j] / np.maximum(Nq, 1e-12), np.nan)
    out.append(pd.DataFrame(flow, index=T))
    out.append(ech)
    F = pd.concat(out, axis=1).astype(np.float32)
    return FE.trailing_z(F).astype(np.float32), S, Fl


def build_news(theta, start, end, L_min=30, q95=None, cadences=("loose", "tight"), maps=("umap10",), workers=None,
               with_a1=True):
    end = guard.check(end)
    T = grid(start, end)
    st, X = STR.stream(L_min, until=end)
    keep = st[st["sim_prev24"] < theta].reset_index(drop=True)
    V = X[keep["row"].values]
    ech = FE.echo(st, theta, T)
    out = {}
    if with_a1:
        A1 = FE.a1(keep, X, T, ech)
        out["A1"] = z_cols(A1, [c for c in A1.columns if c.startswith("n_")])
    for m in maps:
        Z = DR.place(DR.load(m), keep, X)
        A2 = FE.a2(keep, Z, T, ech)
        out[f"A2:{m}"] = z_cols(A2, [c for c in A2.columns if c.startswith("n_")])
    if cadences:
        axes = np.load(os.path.join(DR.MODELS, "g11_axes.npy"))
        for c in cadences:
            out[f"A3:{c}"], _, _ = a3_frame(keep, V, T, c, axes, q95[c], ech, workers)
    s = pd.Timestamp(start, tz="UTC")
    return {k: v.loc[v.index > s] for k, v in out.items()}


def build_market(sym, start, end):
    end = guard.check(end)
    s = pd.Timestamp(start, tz="UTC")
    c = MK.candles(sym, s - pd.Timedelta(days=WARM), end)
    M = MK.base(c)
    Y = {H: MK.targets(c, H) for H in MK.HORIZONS}
    keep = c.index > s
    return M.loc[keep], {H: (y.loc[keep], rv.loc[keep]) for H, (y, rv) in Y.items()}
