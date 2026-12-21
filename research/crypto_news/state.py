"""A3: the Leiden cluster state with memory, its extrinsic geometry and location, and the flow read against it.

PREREG_crypto_news.md §3 (A3). Two cadences share this code:
    loose: state refit every 24 candles (00, 06, 12, 18 UTC), window W = 7 days
    tight: state refit at every candle, window W = 7 days
State S(tau): kept headlines with avail in [tau - W, tau), recency weights 2^(-(tau - a)/48 h); Leiden
(RBConfiguration, resolution 1) on the symmetrised 15-NN cosine graph, seed 20261205.
Flow: a headline arriving in (tau, tau_next] is read against S(tau), the last state fitted before it arrived, so no
headline is ever in both its own state and its flow.

run(st, V, T, step, ...) -> (state features per tau, per-headline flow quantities); both point in time.
"""
import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

SEED = 20261205
K_NN = 15
H_STATE_MIN = 48 * 60
MATCH_COS = 0.8
MIN_NODES = 30                     # below this a state is undefined (features NaN)
MIN_CLUSTER = 3                    # clusters smaller than this do not enter G4 (separation)


def leiden_knn(V, w_edges=True):
    import igraph as ig
    import leidenalg as la
    n = len(V)
    k = min(K_NN, n - 1)
    S = V @ V.T
    np.fill_diagonal(S, -np.inf)
    nb = np.argpartition(-S, k, axis=1)[:, :k]
    a = np.repeat(np.arange(n), k)
    b = nb.ravel()
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    E = np.unique(np.column_stack([lo, hi]), axis=0)
    g = ig.Graph(n=n, edges=E.tolist(), directed=False)
    g.es["weight"] = np.maximum(S[E[:, 0], E[:, 1]], 0).tolist()
    p = la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=1.0,
                          seed=SEED, n_iterations=-1)
    return np.asarray(p.membership)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def describe(V, w, lab, axes):
    """Label-invariant geometry of one state. Returns (features, centroids, masses, global centroid)."""
    W = w / w.sum()
    K = lab.max() + 1
    mass = np.bincount(lab, weights=W, minlength=K)
    size = np.bincount(lab, minlength=K)
    C = unit(np.stack([(V[lab == c] * W[lab == c, None]).sum(0) for c in range(K)]))
    cos_own = (V * C[lab]).sum(1)
    disp_c = np.bincount(lab, weights=W * (1 - cos_own), minlength=K) / np.maximum(mass, 1e-12)
    p = mass[mass > 0]
    f = {"G1_keff": float(np.exp(-(p * np.log(p)).sum())), "G2_hhi": float((p ** 2).sum()),
         "G3_disp": float((mass * disp_c).sum())}
    big = np.where(size >= MIN_CLUSTER)[0]
    if len(big) >= 2:
        D = 1 - C[big] @ C[big].T
        iu = np.triu_indices(len(big), 1)
        f["G4_sep_mean"], f["G4_sep_min"] = float(D[iu].mean()), float(D[iu].min())
    else:
        f["G4_sep_mean"] = f["G4_sep_min"] = np.nan
    f["G5_ratio"] = f["G4_sep_mean"] / f["G3_disp"] if f["G3_disp"] > 0 else np.nan
    mu = (V * W[:, None]).sum(0)
    Xc = (V - mu) * np.sqrt(W)[:, None]
    lam = np.linalg.svd(Xc, compute_uv=False) ** 2
    f["G6_pr"] = float(lam.sum() ** 2 / (lam ** 2).sum())
    g = unit(mu)
    for j in range(axes.shape[0]):
        f[f"G11_loc{j + 1}"] = float(g @ axes[j])
    f["n_nodes"] = int(len(V))
    f["k"] = int(K)
    return f, C, mass, g


def match(C0, m0, C1, m1):
    """Hungarian match of centroids (cosine >= MATCH_COS). Returns pairs (i0, i1)."""
    from scipy.optimize import linear_sum_assignment
    S = C1 @ C0.T
    r, c = linear_sum_assignment(-S)
    keep = S[r, c] >= MATCH_COS
    return list(zip(c[keep], r[keep]))


def dynamics(prev, cur):
    """G7-G10 between the state 24 h earlier (prev) and now (cur); each is (C, mass, g)."""
    if prev is None or cur is None:
        return {k: np.nan for k in ("G7_drift", "G8_birth", "G8_death", "G9_cdrift", "G10_growth")}
    C0, m0, g0 = prev
    C1, m1, g1 = cur
    pairs = match(C0, m0, C1, m1)
    i0 = np.array([a for a, _ in pairs], int)
    i1 = np.array([b for _, b in pairs], int)
    born = np.ones(len(m1), bool)
    born[i1] = False
    died = np.ones(len(m0), bool)
    died[i0] = False
    f = {"G7_drift": float(1 - g0 @ g1), "G8_birth": float(m1[born].sum()), "G8_death": float(m0[died].sum())}
    if len(pairs):
        dr = 1 - (C0[i0] * C1[i1]).sum(1)
        f["G9_cdrift"] = float((m1[i1] * dr).sum() / m1[i1].sum())
    else:
        f["G9_cdrift"] = np.nan
    top = int(np.argmax(m1))
    before = m0[i0[i1 == top][0]] if top in set(i1.tolist()) else 0.0
    f["G10_growth"] = float(m1[top] - before)
    return f


_G = {}                            # shared with forked workers (no per-job copy of the vectors)


def _chunk(args):
    """One BLAS thread per worker: the workers already use every core (oversubscription made a 15-minute run take
    hours on 4 cores, 2026-12-05)."""
    from threadpoolctl import threadpool_limits
    with threadpool_limits(1):
        return _chunk_body(args)


def _chunk_body(args):
    """States at taus[i0:i1] (with a 24 h warm-up before i0 for G7-G10) and the flow of their arrivals."""
    i0, i1 = args
    taus, step, a_ns, V, axes, W_ns, q_novel = (_G[k] for k in ("taus", "step", "a_ns", "V", "axes", "W_ns",
                                                                 "q_novel"))
    lag = int(round(96 / step))                                          # states per 24 h
    w0 = max(0, i0 - lag)
    hist = {}
    rows, flow = [], []
    for i in range(w0, i1):
        tau = taus[i]
        lo, hi = np.searchsorted(a_ns, tau - W_ns, "left"), np.searchsorted(a_ns, tau, "left")
        cur = None
        if hi - lo >= MIN_NODES:
            Vw = V[lo:hi]
            w = 2.0 ** (-((tau - a_ns[lo:hi]) / 6e10) / H_STATE_MIN)
            lab = leiden_knn(Vw)
            f, C, mass, g = describe(Vw, w, lab, axes)
            cur = (C, mass, g)
        else:
            f = {"n_nodes": int(hi - lo)}
        hist[i] = cur
        if i < i0:
            continue
        f.update(dynamics(hist.get(i - lag), cur))
        f["tau"] = tau
        rows.append(f)
        # flow: arrivals in (tau, next tau]
        nxt = taus[i + 1] if i + 1 < len(taus) else tau + step * 15 * 60 * 10 ** 9
        f0, f1 = np.searchsorted(a_ns, tau, "right"), np.searchsorted(a_ns, nxt, "right")
        if f1 > f0 and cur is not None:
            C, mass, g = cur
            cs = V[f0:f1] @ C.T
            j = cs.argmax(1)
            mx = cs.max(1)
            flow.append(pd.DataFrame({"idx": np.arange(f0, f1), "novel": (1 - mx) > q_novel,
                                      "surprise": -np.log(np.maximum(mass[j], 1e-9)),
                                      "to_top": j == int(np.argmax(mass)), "dist_g": 1 - V[f0:f1] @ g,
                                      "far": 1 - mx}))
        for old in [k for k in hist if k < i - lag]:
            del hist[old]
    return rows, flow


def run(st, V, T, step, axes, q_novel, W_days=7, workers=None, ckpt=None):
    """st: kept headlines sorted by avail (V aligned, L2-normalised). T: candle closes. step: candles per refit.

    ckpt: a directory for per-chunk results. A chunk's result does not depend on where the chunks are cut (each chunk
    recomputes its own 24 h warm-up), so a run stopped part-way resumes from the chunks it finished and gives the
    result of an uninterrupted run (test_state_checkpoints_resume_to_the_same_result). The caller keys the directory on
    the inputs; a chunk file is named by its tau range and the number of taus."""
    a_ns = st["avail"].values.astype("datetime64[ns]").astype(np.int64)
    t_ns = T.values.astype("datetime64[ns]").astype(np.int64)
    taus = t_ns[::step] if step > 1 else t_ns
    if step == 24:                                                       # loose: 00, 06, 12, 18 UTC
        taus = t_ns[(pd.DatetimeIndex(T).hour % 6 == 0) & (pd.DatetimeIndex(T).minute == 0)]
    W_ns = np.int64(W_days * 86400 * 10 ** 9)
    workers = workers or os.cpu_count()
    n = len(taus)
    cuts = np.linspace(0, n, min(n, workers * 8) + 1).astype(int)
    _G.update(taus=taus, step=step, a_ns=a_ns, V=np.ascontiguousarray(V, dtype=np.float32), axes=axes, W_ns=W_ns,
              q_novel=q_novel)
    jobs = [(a, b) for a, b in zip(cuts[:-1], cuts[1:]) if b > a]
    path = (lambda j: os.path.join(ckpt, f"chunk_{n}_{j[0]}_{j[1]}.pkl")) if ckpt else None  # noqa: E731
    done = {}
    if ckpt:
        os.makedirs(ckpt, exist_ok=True)
        done = {j: pd.read_pickle(path(j)) for j in jobs if os.path.exists(path(j))}
    todo = [j for j in jobs if j not in done]
    if todo:
        with ProcessPoolExecutor(workers, mp_context=mp.get_context("fork")) as ex:
            for j, res in zip(todo, ex.map(_chunk, todo)):
                done[j] = res
                if ckpt:
                    tmp = path(j) + f".tmp{os.getpid()}"
                    pd.to_pickle(res, tmp)
                    os.replace(tmp, path(j))                         # a killed run leaves no half-written chunk
    rows, flows = [], []
    for j in jobs:                                                   # assembled in tau order, as before
        r, f = done[j]
        rows += r
        flows += f
    S = pd.DataFrame(rows)
    S["tau"] = pd.to_datetime(S["tau"], utc=True)
    S = S.set_index("tau").sort_index()
    Fl = pd.concat(flows, ignore_index=True) if flows else pd.DataFrame()
    return S, Fl
