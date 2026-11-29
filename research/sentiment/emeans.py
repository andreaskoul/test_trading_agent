"""BENCH_EMEANS.md: e-means (arXiv 2611.09501) vs k-means on the CryptoCompare headline embeddings.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/emeans.py embed   # -> .cache/sentiment/emeans/X.npy (sha in EMEANS_RESULT.json)
    ~/.fund-runner/venv-nlp/bin/python research/sentiment/emeans.py run     # -> EMEANS_RESULT.json
"""
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
CDIR = os.path.join(ROOT, ".cache", "sentiment", "emeans")
OUT = os.path.join(HERE, "EMEANS_RESULT.json")
KS = (64, 512, 4096)
SEEDS = [20261128 + s for s in range(3)]


def hparams(n, k, T):
    """Table 2 laws (same as bench_tsne.emeans_hparams)."""
    B = 0.035 * k ** 0.13 * n ** 0.88 * T ** 0.81
    B = int(min(2 ** round(math.log2(B)), n))
    return B, min(0.824 * k ** -0.46 * B ** 0.90 * n ** -0.45 * T ** -0.11, 1.0)


def _nearest(X, C, chunk=8192):
    lab = np.empty(len(X), dtype=np.int64)
    d2 = np.empty(len(X))
    cc = (C * C).sum(1)
    for i in range(0, len(X), chunk):
        x = X[i:i + chunk]
        D = (x * x).sum(1)[:, None] - 2 * x @ C.T + cc[None, :]
        lab[i:i + chunk] = D.argmin(1)
        d2[i:i + chunk] = D[np.arange(len(x)), lab[i:i + chunk]]
    return lab, np.maximum(d2, 0)


def emeans(X, k, seed, T=3, tau=0.1, eps=0.1, delta=2.0 ** -7):
    """Algorithm 1 of the paper, vectorised; identical arithmetic to bench_tsne.emeans."""
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    B, a0 = hparams(n, k, T)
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
    m = last >= 0
    cnt = np.bincount(last[m], minlength=k)
    sums = np.zeros((k, d))
    np.add.at(sums, last[m], X[m])
    has = cnt > 0
    C[has] = sums[has] / cnt[has][:, None]                 # last-epoch mean (clusters with no point keep the EMA one)
    lab, d2 = _nearest(X, C)
    return lab, C, B, a0, float(d2.mean())


def mse(X, C):
    """Mean squared Euclidean distance to the nearest centroid, float64 (the shared measure)."""
    return float(_nearest(np.asarray(X, np.float64), np.asarray(C, np.float64))[1].mean())


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def embed():
    import text_score as TS
    import bench_embed as BE
    os.makedirs(CDIR, exist_ok=True)
    H = TS.headlines("A")                                 # sha-checked raw archive
    titles = sorted(H["title"].unique())
    f = BE.embedder("FinLang/finance-embeddings-investopedia", BE.E_MODELS["FinLang/finance-embeddings-investopedia"],
                    BE.device())
    t0 = time.time()
    X = np.vstack([f(titles[i:i + 4096]) for i in range(0, len(titles), 4096)]).astype(np.float32)
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    p = os.path.join(CDIR, "X.npy")
    np.save(p, X)
    meta = {"n": int(len(X)), "d": int(X.shape[1]), "sha_X": sha(p), "embed_sec": time.time() - t0}
    json.dump(meta, open(os.path.join(CDIR, "X_meta.json"), "w"), indent=1)
    print(meta)


def run():
    from sklearn.cluster import KMeans, MiniBatchKMeans
    meta = json.load(open(os.path.join(CDIR, "X_meta.json")))
    p = os.path.join(CDIR, "X.npy")
    if sha(p) != meta["sha_X"]:
        raise SystemExit("X.npy differs from its recorded sha256")
    X = np.load(p)
    perm = np.random.default_rng(20261129).permutation(len(X))
    ntr = int(0.9 * len(X))
    Xtr, Xte = X[perm[:ntr]], X[perm[ntr:]]
    res = {"meta": {**meta, "n_train": int(len(Xtr)), "n_test": int(len(Xte)), "plan": "BENCH_EMEANS.md"}, "k": {}}
    for k in KS:
        rows = {a: [] for a in ("E3", "E1", "LR", "LP", "MB")}
        for seed in SEEDS:
            for a, T in (("E3", 3), ("E1", 1)):
                t0 = time.time()
                lab, C, B, a0, tr = emeans(Xtr, k, seed, T=T)
                rows[a].append({"train_mse": mse(Xtr, C), "test_mse": mse(Xte, C), "sec": time.time() - t0, "B": B,
                                "alpha0": a0, "dead": int(k - len(np.unique(lab)))})
            for a, init in (("LR", "random"), ("LP", "k-means++")):
                t0 = time.time()
                m = KMeans(k, init=init, n_init=1, algorithm="lloyd", max_iter=300, tol=1e-4, random_state=seed).fit(Xtr)
                rows[a].append({"train_mse": mse(Xtr, m.cluster_centers_), "test_mse": mse(Xte, m.cluster_centers_),
                                "sec": time.time() - t0, "iters": int(m.n_iter_),
                                "dead": int(k - len(np.unique(m.labels_)))})
            B = rows["E3"][-1]["B"]
            t0 = time.time()
            m = MiniBatchKMeans(k, batch_size=B, max_iter=3, n_init=1, random_state=seed, max_no_improvement=None,
                                reassignment_ratio=0.01).fit(Xtr)
            rows["MB"].append({"train_mse": mse(Xtr, m.cluster_centers_), "test_mse": mse(Xte, m.cluster_centers_),
                               "sec": time.time() - t0, "dead": int(k - len(np.unique(m.predict(Xtr))))})
            print(k, seed, {a: (round(v[-1]["test_mse"], 5), round(v[-1]["sec"], 1)) for a, v in rows.items()}, flush=True)
        mean = {a: {q: float(np.mean([r[q] for r in v])) for q in v[0]} for a, v in rows.items()}
        res["k"][str(k)] = {"runs": rows, "mean": mean,
                            "claim_supported": bool(mean["E3"]["test_mse"] <= mean["LR"]["test_mse"])}
        json.dump(res, open(OUT, "w"), indent=1)
    res["summary"] = {"k_supported": [k for k in KS if res["k"][str(k)]["claim_supported"]], "of": len(KS)}
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res["summary"]))


if __name__ == "__main__":
    {"embed": embed, "run": run}[sys.argv[1]]()
