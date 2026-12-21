"""BENCH_CLUSTER.md: parameter-light alternatives to HDBSCAN. Public labelled text only.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/cluster_alt.py    # -> BENCH_CLUSTER_RESULT.json
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

OUT = os.path.join(HERE, "BENCH_CLUSTER_RESULT.json")
W, TAU, EPS, KDEF = 3, 1000, 1e-10, 5
BIC_K = (10, 15, 20, 25, 30, 40, 60, 80)


# ===================================================================================== §3.1 spectral estimate of k
def affinity(X):
    """Rectified cosine matrix of row-normalised X (S_ii = 1)."""
    Xn = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    return np.maximum(Xn @ Xn.T, 0.0)


def laplacian_sym(S):
    """L_sym = I - D^{-1/2} S D^{-1/2}; requires every degree > 0."""
    d = S.sum(1)
    if (d <= 0).any():
        raise ValueError("zero degree: L_sym undefined")
    r = 1.0 / np.sqrt(d)
    return np.eye(len(S)) - (r[:, None] * S) * r[None, :]


def spectrum(X):
    return np.linalg.eigvalsh(laplacian_sym(affinity(X)))          # ascending, real (symmetric)


def deltas(lam, w=W, eps=EPS):
    """(indices i = w+1..floor(n/2), delta_i), 1-based: |l_i - l_{i-1}| / (mean(l_{i-w}..l_{i-1}) + eps)."""
    lam = np.asarray(lam, float)
    m = len(lam) // 2
    L = np.concatenate([[np.nan], lam])                               # L[i] = lambda_i, 1-based
    idx = np.arange(w + 1, m + 1)
    return idx, np.array([abs(L[i] - L[i - 1]) / (L[i - w:i].mean() + eps) for i in idx])


def k_from_spectrum(lam, w=W, eps=EPS, kdef=KDEF):
    """1-based: delta_i = |l_i - l_{i-1}| / (mean(l_{i-w..i-1}) + eps), i = w+1..m, m = floor(n/2);
    threshold = E[delta](1 + sd[delta]/(E[delta]+eps)); first i from m downward with delta_i > threshold -> k = i - 1."""
    idx, delta = deltas(lam, w, eps)
    if not len(idx):
        return kdef
    mu, sd = delta.mean(), delta.std()                                # population SD (ddof 0); the text does not say
    thr = mu * (1 + sd / (mu + eps))
    for i, dl in zip(idx[::-1], delta[::-1]):
        if dl > thr:
            return int(i - 1)
    return kdef


def estimate_k(X, rng, tau=TAU, variant_i=False):
    """Algorithm 1. Returns (k_hat, per-replicate list). variant_i: report k = i instead of i - 1 (§3.1(b))."""
    n = len(X)
    f = (lambda lam: k_from_spectrum(lam) + (1 if variant_i else 0))
    if n <= tau:
        k = f(spectrum(X))
        return k, [k]
    r = int(math.floor(10 * math.log2(n)))
    ks = [f(spectrum(X[rng.choice(n, tau, replace=False)])) for _ in range(r)]
    return int(round(float(np.mean(ks)))), ks


# ===================================================================================== §3.2 Leiden CPM
def zscored_weights(X):
    """W_ij = max((S_ij - mu)/sd, 0) over the unordered off-diagonal pairs; returns (i, j, w) with w > 0."""
    Xn = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    S = Xn @ Xn.T
    iu, ju = np.triu_indices(len(X), 1)
    s = S[iu, ju]
    z = (s - s.mean()) / s.std()
    keep = z > 0
    return iu[keep], ju[keep], z[keep], (float(z.mean()), float(z.std()))


def leiden_cpm(X, seed, gamma=1.0):
    import igraph as ig
    import leidenalg as la
    i, j, w, _ = zscored_weights(X)
    g = ig.Graph(n=len(X), edges=np.column_stack([i, j]).tolist(), directed=False)
    g.es["weight"] = w.tolist()
    p = la.find_partition(g, la.CPMVertexPartition, weights="weight", resolution_parameter=gamma, seed=seed,
                          n_iterations=-1)
    return np.array(p.membership), p, g


def cpm_quality(labels, i, j, w, gamma=1.0):
    """H = sum_c [ sum_{i<j in c} W_ij - gamma * n_c (n_c - 1) / 2 ] (independent of leidenalg)."""
    same = labels[i] == labels[j]
    inside = float(w[same].sum())
    n_c = np.bincount(labels)
    return inside - gamma * float((n_c * (n_c - 1) / 2).sum())


def leiden_knn(X, seed, k=15):
    import igraph as ig
    import leidenalg as la
    Xn = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    S = Xn @ Xn.T
    np.fill_diagonal(S, -np.inf)
    nb = np.argpartition(-S, k, axis=1)[:, :k]
    e = {(min(a, b), max(a, b)) for a in range(len(X)) for b in nb[a]}
    E = np.array(sorted(e))
    g = ig.Graph(n=len(X), edges=E.tolist(), directed=False)
    g.es["weight"] = np.maximum(S[E[:, 0], E[:, 1]], 0).tolist()
    p = la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=1.0, seed=seed,
                          n_iterations=-1)
    return np.array(p.membership)


# ===================================================================================== the run
def measures(y, lab):
    from sklearn.metrics import adjusted_rand_score, v_measure_score
    keep = lab >= 0
    return {"V_all": float(v_measure_score(y, lab)), "ARI_all": float(adjusted_rand_score(y, lab)),
            "k": int(len(set(lab[keep]))), "share_clustered": float(keep.mean())}


def noise_to_nearest(Z, lab):
    """Each HDBSCAN noise point takes the label of its nearest clustered point (Euclidean, in the clustering space)."""
    from sklearn.neighbors import NearestNeighbors
    out = lab.copy()
    c, nz = lab >= 0, lab < 0
    if nz.any() and c.any():
        nn = NearestNeighbors(n_neighbors=1).fit(Z[c])
        out[nz] = lab[c][nn.kneighbors(Z[nz], return_distance=False)[:, 0]]
    return out


def main():
    import bench_embed as BE
    import umap
    from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
    from sklearn.mixture import GaussianMixture
    models = ["FinLang/finance-embeddings-investopedia", "mukaj/fin-mpnet-base", "BAAI/bge-base-en-v1.5"]
    seeds = [BE.SEED + s for s in range(3)]
    dev = BE.device()
    D = BE.load_data()
    texts = {k: D[k]["text"].tolist() for k in ("T", "S_train", "S_val", "C")}
    y = np.asarray(D["T"]["label"].to_numpy())
    res = {"meta": {"n": int(len(y)), "true_k": int(len(set(y))), "seeds": seeds, "plan": "BENCH_CLUSTER.md",
                    "w": W, "tau": TAU, "eps": EPS, "k_default": KDEF}, "models": {}}
    for name in models:
        f = BE.embedder(name, BE.E_MODELS[name], dev)
        E = {k: f(v) for k, v in texts.items()}
        X = BE.at_dims(E, 256, BE.E_MODELS[name]["mrl"])["T"].astype(np.float64)
        row = {}
        for seed in seeds:
            rng = np.random.default_rng(seed)
            s = {}
            U = umap.UMAP(n_components=10, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=seed).fit_transform(X)
            for mcs in (30, 2):
                t0 = time.time()
                lab = HDBSCAN(min_cluster_size=mcs).fit_predict(U)
                s[f"H{mcs}"] = {**measures(y, lab), "sec": time.time() - t0}
                if mcs == 30:
                    s["H30nn"] = measures(y, noise_to_nearest(U, lab))
            t0 = time.time()
            kh, ks = estimate_k(X, rng)
            t_est = time.time() - t0
            s["khat"] = {"k_hat": kh, "rel_err": abs(kh - 20) / 20, "replicates": len(ks), "sd": float(np.std(ks)),
                         "k_hat_variant_i": kh + 1, "sec": t_est}
            t0 = time.time()
            s["SKM"] = {**measures(y, KMeans(kh, n_init=4, random_state=seed).fit_predict(X)), "sec": time.time() - t0 + t_est}
            t0 = time.time()
            s["SHAC"] = {**measures(y, AgglomerativeClustering(n_clusters=kh, linkage="ward").fit_predict(X)),
                         "sec": time.time() - t0 + t_est}
            t0 = time.time()
            lab, p, g = leiden_cpm(X, seed)
            i, j, w, _ = zscored_weights(X)
            s["LCPM"] = {**measures(y, lab), "sec": time.time() - t0,
                         "quality_leidenalg": float(p.quality()), "quality_independent": cpm_quality(lab, i, j, w)}
            del p, g, i, j, w
            t0 = time.time()
            s["LKNN"] = {**measures(y, leiden_knn(X, seed)), "sec": time.time() - t0}
            fits = {k: GaussianMixture(k, covariance_type="full", n_init=2, random_state=seed, reg_covar=1e-5).fit(U)
                    for k in BIC_K}
            kb = min(fits, key=lambda k: fits[k].bic(U))
            s["EMBIC"] = {**measures(y, fits[kb].predict(U)), "k_bic": kb}
            s["ORACLE"] = measures(y, KMeans(20, n_init=4, random_state=seed).fit_predict(X))
            row[str(seed)] = s
            print(name, seed, "k_hat", kh, {a: round(v["V_all"], 3) for a, v in s.items() if "V_all" in v}, flush=True)
        arms = [a for a in row[str(seeds[0])] if a != "khat"]
        row["mean"] = {a: {m: float(np.mean([row[str(sd)][a][m] for sd in seeds])) for m in ("V_all", "ARI_all", "k", "share_clustered")}
                       for a in arms}
        row["sd_V_all"] = {a: float(np.std([row[str(sd)][a]["V_all"] for sd in seeds], ddof=1)) for a in arms}
        row["k_hat"] = [row[str(sd)]["khat"]["k_hat"] for sd in seeds]
        res["models"][name] = row
        json.dump(res, open(OUT, "w"), indent=1)
    dec = {}
    for c in ("SKM", "SHAC", "LCPM"):
        d = {n: res["models"][n]["mean"][c]["V_all"] - res["models"][n]["mean"]["H30"]["V_all"] for n in models}
        dec[c] = {"minus_H30": d, "passes": bool(d[models[0]] >= 0.02 and any(np.sign(d[n]) == np.sign(d[models[0]]) for n in models[1:]))}
    win = [c for c in dec if dec[c]["passes"]]
    res["decision"] = {"candidates": dec, "winner": max(win, key=lambda c: res["models"][models[0]]["mean"][c]["V_all"]) if win else None}
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res["decision"], indent=1))


if __name__ == "__main__":
    main()
