"""Benchmark of free local text models (BENCH_EMBED.md). Public labelled text only; no price data.

    ~/.fund-runner/venv-nlp/bin/python research/sentiment/bench_embed.py [models...]   # -> BENCH_RESULT.json
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "BENCH_RESULT.json")
SEED, N_SAMPLE = 20261128, 6000
DIMS = ("native", 256, 128, 64)
E_MODELS = {
    "nomic-ai/nomic-embed-text-v1.5": {"mrl": True, "prefix": "classification: ", "trust": True},
    "mixedbread-ai/mxbai-embed-large-v1": {"mrl": True},
    "Snowflake/snowflake-arctic-embed-m-v1.5": {"mrl": True},
    "Qwen/Qwen3-Embedding-0.6B": {"mrl": True},
    "BAAI/bge-base-en-v1.5": {"mrl": False},
    "BAAI/bge-large-en-v1.5": {"mrl": False},
    "FinLang/finance-embeddings-investopedia": {"mrl": False},
    "mukaj/fin-mpnet-base": {"mrl": False},
    "ProsusAI/finbert": {"mrl": False, "meanpool": True},
    "yiyanghkust/finbert-tone": {"mrl": False, "meanpool": True},
    "ElKulako/cryptobert": {"mrl": False, "meanpool": True},
}
S_MODELS = {   # label name (lower case) -> bearish / neutral / bullish
    "ProsusAI/finbert": {"negative": "bearish", "neutral": "neutral", "positive": "bullish"},
    "yiyanghkust/finbert-tone": {"negative": "bearish", "neutral": "neutral", "positive": "bullish"},
    "ElKulako/cryptobert": {"bearish": "bearish", "neutral": "neutral", "bullish": "bullish"},
}
LAB3 = ["bearish", "neutral", "bullish"]


def device():
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


# ===================================================================================== data
def load_data():
    from datasets import load_dataset
    rng = np.random.default_rng(SEED)
    T = load_dataset("zeroshot/twitter-financial-news-topic")["train"].to_pandas()
    T = T.iloc[rng.choice(len(T), min(N_SAMPLE, len(T)), replace=False)].reset_index(drop=True)
    Sd = load_dataset("zeroshot/twitter-financial-news-sentiment")
    s_map = {0: "bearish", 1: "bullish", 2: "neutral"}
    Str = Sd["train"].to_pandas()
    Sva = Sd["validation"].to_pandas()
    Str["y"], Sva["y"] = Str["label"].map(s_map), Sva["label"].map(s_map)
    # StockTwits-crypto is one xlsx (text, label 0/1/2 = bearish/neutral/bullish, CryptoBERT's coding); the first
    # 200,000 rows are read for speed (recorded), then a fixed sample
    xl = os.path.join(os.path.dirname(os.path.dirname(HERE)), ".cache", "sentiment", "stocktwits", "st-data-full.xlsx")
    C = pd.read_excel(xl, nrows=200_000)
    C = C[C["text"].astype(str).str.len() > 0]
    C = C.iloc[rng.choice(len(C), min(N_SAMPLE, len(C)), replace=False)].reset_index(drop=True)
    C["text"] = C["text"].astype(str)
    return {"T": T[["text", "label"]], "S_train": Str[["text", "y"]], "S_val": Sva[["text", "y"]],
            "C": C[["text", "label"]]}


# ===================================================================================== embeddings
def embedder(name, cfg, dev):
    """Load once; return a function texts -> float32 embeddings."""
    import torch
    if cfg.get("meanpool"):
        from transformers import AutoModel, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(name)
        mdl = AutoModel.from_pretrained(name).to(dev).eval()

        def f(texts):
            out = []
            with torch.no_grad():
                for i in range(0, len(texts), 64):
                    b = tok(texts[i:i + 64], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
                    h = mdl(**b).last_hidden_state
                    m = b["attention_mask"].unsqueeze(-1).float()
                    out.append(((h * m).sum(1) / m.sum(1)).cpu().numpy())
            return np.vstack(out).astype(np.float32)
        return f
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(name, device=dev, trust_remote_code=cfg.get("trust", False))
    return lambda texts: m.encode([cfg.get("prefix", "") + t for t in texts], batch_size=64, show_progress_bar=False,
                                  convert_to_numpy=True, normalize_embeddings=False).astype(np.float32)


def at_dims(Es, d, mrl):
    """All sets at dimension d. Matryoshka: truncate. Otherwise ONE PCA, fitted (labels unused) on T, S_train and C
    together and applied to every set, so a probe is trained and scored in the same basis (a separate PCA per set
    broke the sentiment probe in the smoke run: 0.755 native vs 0.44)."""
    first = next(iter(Es.values()))
    if d == "native" or d >= first.shape[1]:
        out = dict(Es)
    elif mrl:
        out = {k: v[:, :d] for k, v in Es.items()}
    else:
        from sklearn.decomposition import PCA
        p = PCA(n_components=d, random_state=SEED).fit(np.vstack([Es["T"], Es["S_train"], Es["C"]]))
        out = {k: p.transform(v) for k, v in Es.items()}
    return {k: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12) for k, v in out.items()}


def e_metrics(X_T, y_T, X_Str, y_Str, X_Sva, y_Sva, X_C, y_C):
    from sklearn.cluster import KMeans, HDBSCAN
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score, normalized_mutual_info_score, v_measure_score
    from sklearn.model_selection import cross_val_predict
    import umap
    r = {}
    vs, nm = [], []
    for s in range(5):
        lab = KMeans(20, n_init=4, random_state=SEED + s).fit_predict(X_T)
        vs.append(v_measure_score(y_T, lab))
        nm.append(normalized_mutual_info_score(y_T, lab))
    r["E1_kmeans_vmeasure"], r["E1_kmeans_nmi"] = float(np.mean(vs)), float(np.mean(nm))
    U = umap.UMAP(n_components=10, n_neighbors=15, min_dist=0.0, metric="cosine", random_state=SEED).fit_transform(X_T)
    h = HDBSCAN(min_cluster_size=30).fit_predict(U)
    keep = h >= 0
    r["E2_umap_hdbscan_vmeasure"] = float(v_measure_score(y_T[keep], h[keep])) if keep.sum() > 50 else 0.0
    r["E2_share_clustered"] = float(keep.mean())
    r["E2_n_clusters"] = int(len(set(h[keep])))
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000))     # standardised probe
    r["E3_topic_f1"] = float(f1_score(y_T, cross_val_predict(clf, X_T, y_T, cv=5), average="macro"))
    clf.fit(X_Str, y_Str)
    r["E3_sent_f1"] = float(f1_score(y_Sva, clf.predict(X_Sva), average="macro"))
    r["E3_crypto_f1"] = float(f1_score(y_C, cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000)),
                                                                      X_C, y_C, cv=5),
                                       average="macro"))
    return r


# ===================================================================================== track S
def s_scores(name, mapping, texts, dev):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name)
    mdl = AutoModelForSequenceClassification.from_pretrained(name).to(dev).eval()
    id2 = {i: mapping.get(l.lower()) for i, l in mdl.config.id2label.items()}
    P = []
    with torch.no_grad():
        for i in range(0, len(texts), 64):
            b = tok(texts[i:i + 64], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
            P.append(torch.softmax(mdl(**b).logits, -1).cpu().numpy())
    P = np.vstack(P)
    out = np.zeros((len(texts), 3))
    for i, l in id2.items():
        if l in LAB3:
            out[:, LAB3.index(l)] += P[:, i]
    return out, id2


def s_metrics(P, y):
    from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
    pred = np.array(LAB3)[P.argmax(1)]
    score = P[:, 2] - P[:, 0]
    bb = np.isin(y, ["bullish", "bearish"])
    auc = roc_auc_score((np.asarray(y)[bb] == "bullish").astype(int), score[bb]) if bb.sum() > 20 else None
    return {"macro_f1": float(f1_score(y, pred, average="macro", labels=LAB3)), "accuracy": float(accuracy_score(y, pred)),
            "auc_bull_vs_bear": float(auc) if auc is not None else None}


def crypto_labels(C):
    """StockTwits-crypto labels -> bearish/neutral/bullish (numeric 0/1/2 per the dataset card, or strings)."""
    v = C["label"]
    if v.dtype.kind in "iu":
        return np.asarray(v.map({0: "bearish", 1: "neutral", 2: "bullish"}).to_numpy(), dtype=object)
    return np.asarray(v.astype(str).str.lower().to_numpy(), dtype=object)


def main(only=None):
    dev = device()
    D = load_data()
    res = json.load(open(OUT)) if os.path.exists(OUT) else {"E": {}, "S": {}}
    res["meta"] = {"device": dev, "seed": SEED, "n": {k: len(v) for k, v in D.items()},
                   "crypto_label_values": sorted(map(str, D["C"]["label"].unique()))[:10]}
    yC = crypto_labels(D["C"])
    texts = {"T": D["T"]["text"].tolist(), "S_train": D["S_train"]["text"].tolist(),
             "S_val": D["S_val"]["text"].tolist(), "C": D["C"]["text"].tolist()}
    for name, cfg in E_MODELS.items():
        if only and name not in only:
            continue
        try:
            f = embedder(name, cfg, dev)
            t0 = time.time()
            E = {k: f(v) for k, v in texts.items()}
            n = sum(len(v) for v in texts.values())
            row = {"throughput_texts_per_s": n / (time.time() - t0), "native_dim": int(E["T"].shape[1]),
                   "mrl": cfg["mrl"]}
            for d in DIMS:
                Xs = at_dims(E, d, cfg["mrl"])
                row[str(d)] = e_metrics(Xs["T"], np.asarray(D["T"]["label"].to_numpy()), Xs["S_train"],
                                        np.asarray(D["S_train"]["y"].to_numpy(), dtype=object), Xs["S_val"],
                                        np.asarray(D["S_val"]["y"].to_numpy(), dtype=object), Xs["C"], yC)
            res["E"][name] = row
            print(f"E {name}: {row['throughput_texts_per_s']:.0f}/s, 256d V {row['256']['E1_kmeans_vmeasure']:.3f}, "
                  f"pipeline V {row['256']['E2_umap_hdbscan_vmeasure']:.3f}, sentF1 {row['256']['E3_sent_f1']:.3f}",
                  flush=True)
        except Exception as e:                                         # noqa: BLE001 (recorded, not hidden)
            import traceback
            res["E"][name] = {"error": repr(e)[:300], "trace": traceback.format_exc()[-1500:]}
            print(f"E {name}: ERROR {repr(e)[:200]}\n{traceback.format_exc()[-1200:]}", flush=True)
        json.dump(res, open(OUT, "w"), indent=1)
    for name, mp in S_MODELS.items():
        if only and name not in only:
            continue
        try:
            Pv, id2 = s_scores(name, mp, texts["S_val"], dev)
            Pc, _ = s_scores(name, mp, texts["C"], dev)
            res["S"][name] = {"labels": {str(k): v for k, v in id2.items()}, "S_val": s_metrics(Pv, np.asarray(D["S_val"]["y"].to_numpy(), dtype=object)),
                              "C": s_metrics(Pc, yC), "C_in_sample": name == "ElKulako/cryptobert"}
            print(f"S {name}: S_val {res['S'][name]['S_val']}, C {res['S'][name]['C']}", flush=True)
        except Exception as e:                                         # noqa: BLE001
            res["S"][name] = {"error": repr(e)[:300]}
            print(f"S {name}: ERROR {repr(e)[:200]}", flush=True)
        json.dump(res, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
