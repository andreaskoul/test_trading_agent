"""BENCH_TSNE.md: t-SNE against UMAP as the projection before clustering. Public labelled text only.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/bench_tsne.py    # -> BENCH_TSNE_RESULT.json
"""
import json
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


def v_all(y, lab):
    """V-measure over all points; HDBSCAN noise (-1) is one more cluster, so dropping points is not rewarded."""
    from sklearn.metrics import v_measure_score
    return float(v_measure_score(y, lab))


def scores(y, lab, Z=None, X=None, sub=None):
    from sklearn.metrics import v_measure_score
    keep = lab >= 0
    r = {"V_all": v_all(y, lab), "V_clustered": float(v_measure_score(y[keep], lab[keep])) if keep.sum() > 50 else 0.0,
         "share_clustered": float(keep.mean()), "n_clusters": int(len(set(lab[keep])))}
    if Z is not None:
        from sklearn.manifold import trustworthiness
        r["trust15"] = float(trustworthiness(X[sub], Z[sub], n_neighbors=15, metric="cosine"))
    return r


def tsne(X, seed, perp):
    from sklearn.manifold import TSNE
    return TSNE(n_components=2, perplexity=perp, metric="cosine", init="pca", learning_rate="auto",
                random_state=seed).fit_transform(X)


def umap_(X, seed, d):
    import umap
    return umap.UMAP(n_components=d, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=seed).fit_transform(X)


def main():
    from sklearn.cluster import HDBSCAN, KMeans
    dev = BE.device()
    D = BE.load_data()
    texts = {k: D[k]["text"].tolist() for k in ("T", "S_train", "S_val", "C")}
    yT = np.asarray(D["T"]["label"].to_numpy())
    sub = np.random.default_rng(BE.SEED).choice(len(yT), 2000, replace=False)
    res = {"meta": {"n": int(len(yT)), "seeds": SEEDS, "device": dev, "plan": "BENCH_TSNE.md"}, "models": {}}
    for name in MODELS:
        f = BE.embedder(name, BE.E_MODELS[name], dev)
        E = {k: f(v) for k, v in texts.items()}
        X = BE.at_dims(E, 256, BE.E_MODELS[name]["mrl"])["T"]
        row = {}
        for seed in SEEDS:
            s = {}
            t0 = time.time()
            s["KM"] = scores(yT, KMeans(K, n_init=4, random_state=seed).fit_predict(X))
            s["KM"]["sec"] = time.time() - t0
            for arm, d in (("U10", 10), ("U2", 2)):
                t0 = time.time()
                Z = umap_(X, seed, d)
                s[arm] = scores(yT, HDBSCAN(min_cluster_size=MCS).fit_predict(Z), Z, X, sub)
                s[arm]["sec"] = time.time() - t0
            for perp in (30, 10, 50):
                t0 = time.time()
                Z = tsne(X, seed, perp)
                sec = time.time() - t0
                arm = "T2" if perp == 30 else f"T2_p{perp}"
                s[arm] = scores(yT, HDBSCAN(min_cluster_size=MCS).fit_predict(Z), Z, X, sub)
                s[arm]["sec"] = sec
                if perp == 30:
                    s["T2KM"] = scores(yT, KMeans(K, n_init=4, random_state=seed).fit_predict(Z))
            row[str(seed)] = s
            print(name, seed, {a: round(v["V_all"], 3) for a, v in s.items()}, flush=True)
        arms = row[str(SEEDS[0])].keys()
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
