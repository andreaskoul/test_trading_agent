"""A3 on the development window: the novelty threshold and the inspection of states (PREREG_crypto_news.md §3, §6).

    python -I research/crypto_news/dev_state.py run THETA loose|tight   # states + flow, 2020-21 -> $CRYPTO_DATA/feat
    python -I research/crypto_news/dev_state.py inspect THETA            # 20 seeded loose states -> STATE_INSPECT.md

run: the state is fitted on kept headlines (sim_prev24 < theta) for every tau in the development window; the flow
distances ('far' = 1 - cosine to the nearest centroid of the state in force) give the novelty threshold q95 for that
cadence, written to DEV_STATE.json. No market data is read.
inspect: for 20 seeded loose taus, the 5 heaviest clusters, each with the 5 titles nearest its weighted centroid.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import news_load as NL  # noqa: E402
import state as SA  # noqa: E402
import stream as STR  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "crypto_news")
FEAT = os.path.join(NL.ROOT, "feat")
MODELS = os.path.join(NL.ROOT, "models")
DEV_START = pd.Timestamp("2020-01-01", tz="UTC")
DEV_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
STEP = {"loose": 24, "tight": 1}
SEED = 20261205


def dev_grid():
    return pd.date_range(DEV_START + pd.Timedelta(minutes=15), DEV_END.ceil("15min"), freq="15min", tz="UTC")


def kept(theta):
    st, X = STR.stream(until=DEV_END)
    k = st[st["sim_prev24"] < theta].reset_index(drop=True)
    return k, X[k["row"].values]


def run(theta, cadence):
    st, V = kept(theta)
    axes = np.load(os.path.join(MODELS, "g11_axes.npy"))
    T = dev_grid()
    t0 = time.time()
    S, F = SA.run(st, V, T, STEP[cadence], axes, q_novel=1.0)
    os.makedirs(FEAT, exist_ok=True)
    S.to_parquet(os.path.join(FEAT, f"dev_state_{cadence}.parquet"))
    F.to_parquet(os.path.join(FEAT, f"dev_flow_{cadence}.parquet"))
    q95 = float(np.quantile(F["far"].values, 0.95))
    p = os.path.join(REP, "DEV_STATE.json")
    D = json.load(open(p)) if os.path.exists(p) else {}
    D[cadence] = {"theta": theta, "taus": int(len(S)), "undefined_states": int(S["G1_keff"].isna().sum()),
                  "flow_headlines": int(len(F)), "q95_far": round(q95, 6), "seconds": round(time.time() - t0),
                  "nodes_median": float(S["n_nodes"].median()), "k_median": float(S["k"].median())}
    json.dump(D, open(p, "w"), indent=1)
    print(json.dumps(D[cadence], indent=1))


def inspect(theta):
    st, V = kept(theta)
    a_ns = st["avail"].values.astype("datetime64[ns]").astype(np.int64)
    T = dev_grid()
    taus = T[(T.hour % 6 == 0) & (T.minute == 0)]
    rng = np.random.default_rng(SEED)
    pick = np.sort(rng.choice(len(taus), 20, replace=False))
    W = np.int64(7 * 86400 * 10 ** 9)
    L = ["# A3 states, development window: 20 seeded loose states (PREREG_crypto_news.md §6)", "",
         f"θ = {theta}. Each state: kept headlines available in [τ − 7 d, τ), recency half-life 48 h, Leiden on the "
         "15-NN cosine graph. Shown: the 5 heaviest clusters (mass = share of recency weight), each with the 5 titles "
         "nearest its weighted centroid. No market data is read.", ""]
    for i in pick:
        tau = taus[i].value
        lo, hi = np.searchsorted(a_ns, tau - W, "left"), np.searchsorted(a_ns, tau, "left")
        Vw = V[lo:hi]
        w = 2.0 ** (-((tau - a_ns[lo:hi]) / 6e10) / SA.H_STATE_MIN)
        lab = SA.leiden_knn(Vw)
        f, C, mass, _ = SA.describe(Vw, w, lab, np.zeros((0, V.shape[1])))
        L += [f"## τ = {taus[i]:%Y-%m-%d %H:%M} UTC: {hi - lo} headlines, {f['k']} clusters, "
              f"effective topics {f['G1_keff']:.1f}, HHI {f['G2_hhi']:.3f}", ""]
        for c in np.argsort(-mass)[:5]:
            idx = np.where(lab == c)[0]
            near = idx[np.argsort(-(Vw[idx] @ C[c]))[:5]]
            L.append(f"* **cluster mass {mass[c]:.3f}, {len(idx)} headlines**")
            L += [f"  * {st['title'].iloc[lo + j]}" for j in near]
        L.append("")
    open(os.path.join(REP, "STATE_INSPECT.md"), "w").write("\n".join(L) + "\n")
    print(f"wrote STATE_INSPECT.md ({len(pick)} states)")


if __name__ == "__main__":
    th = float(sys.argv[2])
    if sys.argv[1] == "run":
        run(th, sys.argv[3])
    else:
        inspect(th)
