"""BENCH_TSNE.md: t-SNE against UMAP as the projection before clustering, with k-means, EM (Gaussian mixture) and
e-means as the clustering step on each projection. Public labelled text only.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/bench_tsne.py    # -> BENCH_TSNE_RESULT.json
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench_embed as BE  # noqa: E402

OUT = os.path.join(HERE, "BENCH_TSNE_RESULT.json")
MODELS = ["FinLang/finance-embeddings-investopedia", "mukaj/fin-mpnet-base", "BAAI/bge-base-en-v1.5"]
SEEDS = [BE.SEED + s for s in range(3)]
K, MCS = 20, 30
BIC_K = (10, 15, 20, 25, 30, 40)


# ===================================================================================== e-means (arXiv 2611.09501)
def emeans_hparams(n, k, T):
    """Table 2 scaling laws: batch B (knee at 0.2%, rounded to a power of 2, capped at n), then the peak step alpha0."""
    B = 0.035 * k ** 0.13 * n ** 0.88 * T ** 0.81
    B = int(min(2 ** round(math.log2(B)), n))
    a0 = min(0.824 * k ** -0.46 * B ** 0.90 * n ** -0.45 * T ** -0.11, 1.0)
    return B, a0


def _nearest(X, C):
    d = (X * X).sum(1)[:, None] - 2 * X @ C.T + (C * C).sum(1)[None, :]
    return d.argmin(1), d


def emeans(X, k, seed, T=3, tau=0.1, eps=0.1, delta=2.0 ** -7):
    """Algorithm 1: EMA count/sum updates, cosine-annealed step, revival by donor split every 5 batches, last-epoch-mean
    finalization. Returns (labels of all points to the final centroids, final centroids, B, alpha0)."""
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    B, a0 = emeans_hparams(n, k, T)
    rng = np.random.default_rng(seed)
    C0 = X[rng.choice(n, k, replace=False)]
    N = np.full(k, 1e-10)
    S = N[:, None] * C0
    nb = n // B
    M = T * nb
    pat = np.where(np.arange(d) % 2 == 0, 1 + delta, 1 - delta)
    last = np.full(n, -1)
    t = 0
    for ep in range(T):
        perm = rng.permutation(n)
        for b in range(nb):
            idx = perm[b * B:(b + 1) * B]
            alpha = a0 * (eps + (1 - eps) * 0.5 * (1 + math.cos(math.pi * t / M)))
            g = 1.0 - alpha
            a, _ = _nearest(X[idx], S / N[:, None])
            nj = np.bincount(a, minlength=k).astype(float)
            sj = np.zeros((k, d))
            np.add.at(sj, a, X[idx])
            N = g * N + alpha * nj
            S = g * S + alpha * sj
            t += 1
            if ep == T - 1:
                last[idx] = a
            if t % 5 == 0:
                dead = np.where(N < tau * N.mean())[0]
                if len(dead):
                    alive = np.setdiff1d(np.arange(k), dead)
                    p = N[alive] / N[alive].sum()
                    donors = rng.choice(alive, size=min(len(dead), len(alive)), replace=False, p=p)
                    for j, dj in zip(dead, donors):
                        c = S[dj] / N[dj]
                        half = N[dj] / 2
                        N[j], N[dj] = half, half
                        S[j], S[dj] = half * c * pat, half * c * (2 - pat)
    C = S / N[:, None]
    for j in range(k):                                     # last-epoch mean (clusters with no point keep the EMA one)
        m = last == j
        if m.any():
            C[j] = X[m].mean(0)
    lab, D = _nearest(X, C)
    return lab, C, B, a0, float(D[np.arange(n), lab].mean())


# ===================================================================================== measures
def scores(y, lab, Z=None, X=None, sub=None):
    from sklearn.metrics import v_measure_score
    keep = lab >= 0
    r = {"V_all": float(v_measure_score(y, lab)),                 # noise (-1) counts as one more cluster
         "V_clustered": float(v_measure_score(y[keep], lab[keep])) if keep.sum() > 50 else 0.0,
         "share_clustered": float(keep.mean()), "n_clusters": int(len(set(lab[keep])))}
    if Z is not None:
        from sklearn.manifold import trustworthiness
        r["trust15"] = float(trustworthiness(X[sub], Z[sub], n_neighbors=15, metric="cosine"))
    return r


def km(Z, seed):
    from sklearn.cluster import KMeans
    m = KMeans(K, n_init=4, random_state=seed).fit(Z)
    return m.labels_, float(m.inertia_ / len(Z))


def KMeans_random(Z, seed):
    from sklearn.cluster import KMeans
    return KMeans(K, init="random", n_init=1, random_state=seed).fit(Z)


def em(Z, seed, cov, k=K):
    from sklearn.mixture import GaussianMixture
    g = GaussianMixture(k, covariance_type=cov, n_init=2, random_state=seed, reg_covar=1e-5).fit(Z)
    return g.predict(Z), float(g.predict_proba(Z).max(1).mean()), float(g.bic(Z))


def em_bic(Z, seed, cov):
    fits = {k: em(Z, seed, cov, k) for k in BIC_K}
    kb = min(fits, key=lambda k: fits[k][2])
    return fits[kb][0], fits[kb][1], kb


def tsne(X, seed, perp):
    from sklearn.manifold import TSNE
    return TSNE(n_components=2, perplexity=perp, metric="cosine", init="pca", learning_rate="auto",
                random_state=seed).fit_transform(X)


def umap_(X, seed, d):
    import umap
    return umap.UMAP(n_components=d, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=seed).fit_transform(X)


def cluster_arms(prefix, Z, y, seed, cov):
    """k-means, EM and e-means on one input; MSE for the two MSE methods, mean max posterior for EM."""
    out = {}
    t0 = time.time()
    lab, mse = km(Z, seed)
    out[prefix + "KM"] = {**scores(y, lab), "mse": mse, "sec": time.time() - t0}
    m = KMeans_random(Z, seed)                             # equal-effort comparator of e-means: random init, one run
    out[prefix + "KMr"] = {**scores(y, m.labels_), "mse": float(m.inertia_ / len(Z))}
    t0 = time.time()
    lab, conf, _ = em(Z, seed, cov)
    out[prefix + "EM"] = {**scores(y, lab), "mean_max_posterior": conf, "sec": time.time() - t0}
    t0 = time.time()
    lab, _, B, a0, mse = emeans(Z, K, seed)
    out[prefix + "E"] = {**scores(y, lab), "mse": mse, "B": B, "alpha0": a0, "sec": time.time() - t0}
    return out


def main():
    from sklearn.cluster import HDBSCAN
    dev = BE.device()
    D = BE.load_data()
    texts = {k: D[k]["text"].tolist() for k in ("T", "S_train", "S_val", "C")}
    yT = np.asarray(D["T"]["label"].to_numpy())
    sub = np.random.default_rng(BE.SEED).choice(len(yT), 2000, replace=False)
    res = {"meta": {"n": int(len(yT)), "seeds": SEEDS, "device": dev, "plan": "BENCH_TSNE.md (amendments 1-2)",
                    "emeans_B_alpha0": emeans_hparams(len(yT), K, 3)}, "models": {}}
    for name in MODELS:
        f = BE.embedder(name, BE.E_MODELS[name], dev)
        E = {k: f(v) for k, v in texts.items()}
        X = BE.at_dims(E, 256, BE.E_MODELS[name]["mrl"])["T"].astype(np.float64)
        row = {}
        for seed in SEEDS:
            s = cluster_arms("", X, yT, seed, "diag")                   # KM, EM, E on the 256-d embedding
            t0 = time.time()
            U10 = umap_(X, seed, 10)
            s["U10"] = {**scores(yT, HDBSCAN(min_cluster_size=MCS).fit_predict(U10), U10, X, sub), "sec": time.time() - t0}
            s.update(cluster_arms("U10", U10, yT, seed, "full"))
            lab, conf, kb = em_bic(U10, seed, "full")
            s["U10EM_bic"] = {**scores(yT, lab), "mean_max_posterior": conf, "k_bic": kb}
            t0 = time.time()
            U2 = umap_(X, seed, 2)
            s["U2"] = {**scores(yT, HDBSCAN(min_cluster_size=MCS).fit_predict(U2), U2, X, sub), "sec": time.time() - t0}
            for perp in (30, 10, 50):
                t0 = time.time()
                Z = tsne(X, seed, perp)
                sec = time.time() - t0
                arm = "T2" if perp == 30 else f"T2_p{perp}"
                s[arm] = {**scores(yT, HDBSCAN(min_cluster_size=MCS).fit_predict(Z), Z, X, sub), "sec": sec}
                if perp == 30:
                    s.update(cluster_arms("T2", Z, yT, seed, "full"))
                    lab, conf, kb = em_bic(Z, seed, "full")
                    s["T2EM_bic"] = {**scores(yT, lab), "mean_max_posterior": conf, "k_bic": kb}
            row[str(seed)] = s
            print(name, seed, {a: round(v["V_all"], 3) for a, v in s.items()}, flush=True)
        arms = list(row[str(SEEDS[0])].keys())
        row["mean"] = {a: {m: float(np.mean([row[str(sd)][a][m] for sd in SEEDS])) for m in row[str(SEEDS[0])][a]}
                       for a in arms}
        row["sd_V_all"] = {a: float(np.std([row[str(sd)][a]["V_all"] for sd in SEEDS], ddof=1)) for a in arms}
        res["models"][name] = row
        json.dump(res, open(OUT, "w"), indent=1)
    d = {n: res["models"][n]["mean"]["T2"]["V_all"] - res["models"][n]["mean"]["U10"]["V_all"] for n in MODELS}
    fl = d[MODELS[0]]
    res["decision"] = {"T2_minus_U10_V_all": d,
                       "tsne_replaces_umap": bool(fl >= 0.02 and any(np.sign(d[n]) == np.sign(fl) for n in MODELS[1:]))}
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res["decision"], indent=1))


if __name__ == "__main__":
    main()
