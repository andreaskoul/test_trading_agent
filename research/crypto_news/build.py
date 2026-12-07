"""Per-candle feature matrices and targets for one window (PREREG_crypto_news.md §3–§4). Guarded.

build_news(theta, start, end, L_min=30, q95=None, cadences=("loose", "tight"), maps=("umap10",)) -> dict of DataFrames
    'A1', 'A2:<map>' (one per frozen map), 'A3:<cadence>' (per cadence), all indexed by the candle grid (start, end].
build_market(sym, start, end) -> (M, {H: (y, rv)}).

Point in time throughout: the information at t is every headline with avail <= t (A1, A2, A3 flow), and the A3
state in force at t was fitted on avail < tau <= t. Warm-up: the grid starts WARM days before `start`, so trailing
90-day standardisation and the 24 h state lags are defined from `start`; rows before `start` are dropped at the end.
"""
import hashlib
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

FEAT = os.path.join(STR.NL.ROOT, "feat")
WARM = 120                                                                   # days of warm-up before start
STEP = {"loose": 24, "tight": 1}
STATE_COLS = ["G1_keff", "G2_hhi", "G3_disp", "G4_sep_mean", "G4_sep_min", "G5_ratio", "G6_pr", "G7_drift",
              "G8_birth", "G8_death", "G9_cdrift", "G10_growth"] + [f"G11_loc{j}" for j in range(1, 6)]
FLOW_Q = ["novel", "surprise", "to_top", "dist_g"]


def utc(x):
    x = pd.Timestamp(x)
    return x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")


def grid(start, end):
    s = utc(start) - pd.Timedelta(days=WARM)
    return pd.date_range(s.floor("D") + pd.Timedelta(minutes=15), utc(end).floor("15min"), freq="15min", tz="UTC")


def z_cols(F, cols):
    F = F.copy()
    F[cols] = FE.trailing_z(F[cols])
    return F


def tag(theta, L_min, T, keep, W_days=7):
    """Cache key of a state run: theta, L, the grid and the exact kept headlines; the window W only when it is not the
    registered 7 days, so every key written before lock 2 is unchanged."""
    h = hashlib.sha1("|".join(keep["key"]).encode()).hexdigest()[:12]
    k = f"{theta}_{L_min}_{T[0]:%Y%m%d%H%M}_{T[-1]:%Y%m%d%H%M}_{h}"
    return k if W_days == 7 else f"{k}_W{W_days}"


def state_run(keep, V, T, cadence, axes, key=None, workers=None, W_days=7):
    """SA.run, cached under $CRYPTO_DATA/feat when a key is given. The novelty flag is set later from 'far'."""
    p = os.path.join(FEAT, f"state_{key}_{cadence}.pkl") if key else None
    if p and os.path.exists(p):
        return pd.read_pickle(p)
    S, Fl = SA.run(keep, V, T, STEP[cadence], axes, q_novel=np.inf, W_days=W_days, workers=workers,
                   ckpt=p[:-4] + ".chunks" if p else None)          # the tight state takes hours: resumable
    if p:
        os.makedirs(FEAT, exist_ok=True)
        pd.to_pickle((S, Fl), p)
    return S, Fl


def a3_frame(keep, V, T, cadence, axes, q95, ech, workers=None, key=None, W_days=7):
    """State features carried forward from the last refit (as-of, no look-ahead) + EW flow means; trailing z."""
    S, Fl = state_run(keep, V, T, cadence, axes, key, workers, W_days)
    Fl = Fl.assign(novel=Fl["far"] > q95)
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
               with_a1=True, W_days=7, archives=None, info=None):
    """W_days: the A3 state window (registered 7; lock 2 also 30). archives: a subset of the archives (lock 2).
    info: a dict that receives the availability times of the kept headlines (the read's headline-count gate)."""
    end = guard.check(end)
    T = grid(start, end)
    st, X = STR.stream(L_min, until=end, archives=archives)
    keep = st[st["dup_sim"] < theta].reset_index(drop=True)
    if info is not None:
        info["kept_avail"] = keep["avail"].copy()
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
            out[f"A3:{c}"], _, _ = a3_frame(keep, V, T, c, axes, q95[c], ech, workers, tag(theta, L_min, T, keep, W_days),
                                            W_days)
    s = utc(start)
    return {k: v.loc[v.index > s] for k, v in out.items()}


def build_market(sym, start, end):
    end = guard.check(end)
    s = utc(start)
    c = MK.candles(sym, s - pd.Timedelta(days=WARM), end)
    M = MK.base(c)
    Y = {H: MK.targets(c, H) for H in MK.HORIZONS}
    keep = c.index > s
    return M.loc[keep], {H: (y.loc[keep], rv.loc[keep]) for H, (y, rv) in Y.items()}
