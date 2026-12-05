"""A2 maps and the G11 axes, fitted once on the development window and frozen (PREREG_crypto_news.md §3, A2).

    python -I research/crypto_news/dev_reduce.py fit THETA     # fits, saves $CRYPTO_DATA/models/*, writes DEV_REDUCE.json

Sample: kept development headlines (avail in 2020-01-01 .. 2021-12-31, sim_prev24 < theta), a seeded sample of
100,000 (all of them if fewer). Maps: UMAP d = 10 (primary), 5 and 20 (secondary): cosine, 15 neighbours,
min_dist 0, random_state 20261205. PCA-10 on the same sample is the linear control; its first 5 axes are the G11
location axes. Every headline, the fitting sample included, is later placed with the frozen map's transform, in
calendar-month batches, oldest first (place()).
"""
import hashlib
import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import news_load as NL  # noqa: E402
import stream as STR  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "crypto_news")
MODELS = os.path.join(NL.ROOT, "models")
DEV_START = pd.Timestamp("2020-01-01", tz="UTC")
DEV_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
SEED = 20261205
N_FIT = 100_000
UMAP_D = (10, 5, 20)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fit(theta):
    import umap
    from sklearn.decomposition import PCA
    st, X = STR.stream(until=DEV_END)
    dev = st[(st["avail"] >= DEV_START) & (st["sim_prev24"] < theta)]
    rng = np.random.default_rng(SEED)
    pick = np.sort(rng.choice(len(dev), min(N_FIT, len(dev)), replace=False))
    Vs = X[dev["row"].values[pick]]
    os.makedirs(MODELS, exist_ok=True)
    out = {"theta": theta, "dev_kept": int(len(dev)), "n_fit": int(len(pick)), "seed": SEED, "models": {}}
    pca = PCA(10, random_state=SEED).fit(Vs)
    p = os.path.join(MODELS, "pca10.pkl")
    pickle.dump(pca, open(p, "wb"))
    np.save(os.path.join(MODELS, "g11_axes.npy"), pca.components_[:5].astype(np.float32))
    out["models"]["pca10"] = {"sha256": sha(p), "explained_variance_ratio": pca.explained_variance_ratio_.round(5).tolist()}
    out["models"]["g11_axes"] = {"sha256": sha(os.path.join(MODELS, "g11_axes.npy"))}
    for d in UMAP_D:
        t0 = time.time()
        um = umap.UMAP(n_components=d, metric="cosine", n_neighbors=15, min_dist=0.0, random_state=SEED).fit(Vs)
        p = os.path.join(MODELS, f"umap{d}.pkl")
        pickle.dump(um, open(p, "wb"))
        out["models"][f"umap{d}"] = {"sha256": sha(p), "fit_seconds": round(time.time() - t0, 1)}
        print(d, out["models"][f"umap{d}"], flush=True)
    json.dump(out, open(os.path.join(REP, "DEV_REDUCE.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


def load(name):
    return pickle.load(open(os.path.join(MODELS, f"{name}.pkl"), "rb"))


def place(model, st, X):
    """Coordinates of every headline in st under a frozen map, in calendar-month batches, oldest first."""
    Z = np.empty((len(st), model.n_components), np.float32)
    month = st["avail"].dt.strftime("%Y-%m").values
    for m in pd.unique(month):
        ix = np.where(month == m)[0]
        Z[ix] = model.transform(X[st["row"].values[ix]])
    return Z


if __name__ == "__main__":
    {"fit": lambda: fit(float(sys.argv[2]))}[sys.argv[1]]()
