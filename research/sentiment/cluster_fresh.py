"""PREREG_CLUSTER2.md: the fresh, single read of Leiden-kNN (LK) and HDBSCAN-noise-to-nearest (NN) against H30.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/cluster_fresh.py read    # -> CLUSTER2_RESULT.json
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cluster_alt as CA  # noqa: E402

DDIR = os.path.join(ROOT, ".cache", "sentiment", "cluster_fresh")
FILES = {"20ng": "3ed8e5a7376d0ecce068f4f66a2c9b32cf05a44019e2548f562bf97059d9dc14",
         "reddit": "075cf07c0159c3ec4144a058efcb28225fc51621b66b3bd3c5802b62b13aa734",
         "stackex": "13fd4faaa4458417a47b290daaf62b1d5be275deff42555f68cc82e1ee9221bc"}
TASKS = [("20ng", 0), ("20ng", 3), ("20ng", 6), ("20ng", 9)] + [("reddit", i) for i in range(4)] + \
        [("stackex", i) for i in range(4)]
CAP = 6000
MODELS = ["FinLang/finance-embeddings-investopedia", "mukaj/fin-mpnet-base", "BAAI/bge-base-en-v1.5"]
SEEDS = [20261128 + s for s in range(3)]
ALPHA = 0.05 / 2
LOCK_REL = "research/sentiment/READ_CLUSTER2.lock"
BRANCH = "research/volforecast-20261128"
CODE = ["research/sentiment/" + f for f in ("PREREG_CLUSTER2.md", "cluster_fresh.py", "cluster_alt.py", "test_cluster.py")]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def subsample(n, t):
    """Index draw that depends on n and the task number only (never on labels)."""
    if n <= CAP:
        return np.arange(n)
    return np.sort(np.random.default_rng(20261129 + t).choice(n, CAP, replace=False))


def load_task(t):
    name, sub = TASKS[t]
    p = os.path.join(DDIR, name, "test.jsonl")
    if sha(p) != FILES[name]:
        raise SystemExit(f"{name}: sha256 differs from PREREG_CLUSTER2 §2")
    rows = [json.loads(l) for l in open(p)]
    r = rows[sub]
    s, y = np.asarray(r["sentences"], dtype=object), np.asarray(r["labels"], dtype=object)
    ix = subsample(len(s), t)
    return s[ix].tolist(), y[ix]


def decide(task_vals):
    """task_vals: {arm: {"ARI": [12], "V": [12], "kerr": [12]}} -> PREREG §6 verdicts for NN and LK."""
    from scipy.stats import wilcoxon
    H = task_vals["H30"]
    out = {}
    for c in ("NN", "LK"):
        C = task_vals[c]
        d = np.asarray(C["ARI"]) - np.asarray(H["ARI"])
        p = float(wilcoxon(d, alternative="greater").pvalue) if np.any(d != 0) else 1.0
        dv = float(np.mean(np.asarray(C["V"]) - np.asarray(H["V"])))
        kc, kh = float(np.median(C["kerr"])), float(np.median(H["kerr"]))
        cond = {"ari_wilcoxon_p": p, "ari_median_diff": float(np.median(d)), "ari_pass": p <= ALPHA and np.median(d) > 0,
                "v_mean_diff": dv, "v_pass": dv > -0.01, "kerr_median": kc, "kerr_median_H30": kh,
                "k_pass": c == "NN" or kc <= kh, "ari_mean": float(np.mean(C["ARI"]))}
        for b in ("ari_pass", "v_pass", "k_pass"):          # numpy bools broke json.dump in the 2026-11-29 read
            cond[b] = bool(cond[b])
        cond["passes"] = bool(cond["ari_pass"] and cond["v_pass"] and cond["k_pass"])
        out[c] = cond
    win = [c for c in out if out[c]["passes"]]
    out["adopted"] = max(win, key=lambda c: out[c]["ari_mean"]) if win else "H30 (incumbent stays)"
    return out


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def read():
    why = []
    if git("status", "--porcelain", "--", *CODE).stdout.strip():
        why.append("uncommitted code or plan")
    if os.path.exists(os.path.join(ROOT, LOCK_REL)) or not git("cat-file", "-e", f"origin/{BRANCH}:{LOCK_REL}").returncode:
        why.append("READ_CLUSTER2.lock exists")
    for name, h in FILES.items():
        if sha(os.path.join(DDIR, name, "test.jsonl")) != h:
            why.append(f"{name} hash differs")
    if subprocess.run([sys.executable, "-I", os.path.join(HERE, "test_cluster.py")], capture_output=True).returncode:
        why.append("test_cluster.py fails")
    if why:
        raise SystemExit("refusing:\n  " + "\n  ".join(why))
    head = git("rev-parse", "HEAD").stdout.strip()
    with open(os.path.join(ROOT, LOCK_REL), "x") as f:
        json.dump({"locked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": head}, f)
    if git("add", LOCK_REL).returncode or git("commit", "-q", "-m", "Fresh clustering read: READ_CLUSTER2.lock (the read starts)").returncode \
            or git("push", "-q", "origin", BRANCH).returncode:
        raise SystemExit("could not commit/push the lock; nothing was computed")
    run(head)


def run(head):
    import umap
    from sklearn.cluster import HDBSCAN, KMeans
    import bench_embed as BE
    dev = BE.device()
    res = {"commit": head, "plan": "PREREG_CLUSTER2.md", "cells": {}}
    embedders = {}
    for m in MODELS:
        embedders[m] = BE.embedder(m, BE.E_MODELS[m], dev)
    for t in range(len(TASKS)):
        texts, y = load_task(t)
        k_true = len(set(y))
        for m in MODELS:
            X = embedders[m](texts).astype(np.float64)
            X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
            cell = {}
            for seed in SEEDS:
                U = umap.UMAP(n_components=10, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=seed).fit_transform(X)
                lab = HDBSCAN(min_cluster_size=30).fit_predict(U)
                arms = {"H30": lab, "NN": CA.noise_to_nearest(U, lab), "LK": CA.leiden_knn(X, seed),
                        "ORACLE": KMeans(k_true, n_init=4, random_state=seed).fit_predict(X)}
                for a, l in arms.items():
                    r = CA.measures(y, l)
                    r["kerr"] = abs(r["k"] - k_true) / k_true
                    cell.setdefault(a, []).append(r)
            key = f"{t}:{TASKS[t][0]}{TASKS[t][1]}|{m}"
            res["cells"][key] = {"n": len(texts), "k_true": k_true,
                                 **{a: {q: float(np.mean([r[q] for r in v])) for q in ("ARI_all", "V_all", "kerr", "k", "share_clustered")}
                                    for a, v in cell.items()}}
            c = res["cells"][key]
            print(f"{key}: n {len(texts)} k {k_true} | ARI H30 {c['H30']['ARI_all']:.3f} NN {c['NN']['ARI_all']:.3f} "
                  f"LK {c['LK']['ARI_all']:.3f} (k {c['LK']['k']:.0f}) OR {c['ORACLE']['ARI_all']:.3f}", flush=True)
            json.dump(res, open(os.path.join(HERE, "CLUSTER2_RESULT.json"), "w"), indent=1)
    tv = {}
    for a in ("H30", "NN", "LK", "ORACLE"):
        tv[a] = {q: [float(np.mean([res["cells"][f"{t}:{TASKS[t][0]}{TASKS[t][1]}|{m}"][a][src] for m in MODELS]))
                     for t in range(len(TASKS))] for q, src in (("ARI", "ARI_all"), ("V", "V_all"), ("kerr", "kerr"))}
    res["task_values"] = tv
    res["decision"] = decide(tv)
    res["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(res, open(os.path.join(HERE, "CLUSTER2_RESULT.json"), "w"), indent=1)
    print(json.dumps(res["decision"], indent=1))


if __name__ == "__main__":
    {"read": read}[sys.argv[1]]()
