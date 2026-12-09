"""Mechanics of PREREG_headline_quality.md (hq-1): split, candidates, choice, threshold, contract, coverage.

Pure functions, so that the contract tests (test_hq.py) exercise the same code the fit and the application use.
"""
import glob
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import FeatureUnion, make_pipeline

INFORMATIVE = ("E", "B")
LABELS = ("E", "B", "D", "M", "A", "L", "P", "X")
SPLIT_SEED, CV_SEED, INSPECT_SEED = 20261211, 20261212, 20261213
N_HELD = 200
C_EMB = (0.03, 0.1, 0.3, 1, 3, 10)
C_TFIDF = (0.3, 1, 3, 10, 30)
ORDER = ("emb", "tfidf", "avg")
PREC_T, MIN_POS = 0.85, 30
CONTRACT = {"precision": 0.80, "recall": 0.50, "m_share": 0.05}


def target(labels):
    bad = sorted(set(labels) - set(LABELS))
    if bad:
        raise ValueError(f"unknown labels {bad}")
    return np.isin(np.asarray(labels), INFORMATIVE).astype(int)


def split(years, n_held=N_HELD, seed=SPLIT_SEED):
    """Boolean held-out mask: n_held rows, stratified by year (proportional, largest remainder), seeded."""
    years = np.asarray(years)
    u, cnt = np.unique(years, return_counts=True)
    q = cnt * n_held / len(years)
    k = np.floor(q).astype(int)
    for j in np.argsort(-(q - k), kind="stable")[: n_held - k.sum()]:
        k[j] += 1
    r = np.random.default_rng(seed)
    held = np.zeros(len(years), bool)
    for y, ky in zip(u, k):
        idx = np.flatnonzero(years == y)
        held[r.choice(idx, ky, replace=False)] = True
    return held


def tfidf_model(C):
    feats = FeatureUnion([
        ("w", TfidfVectorizer(lowercase=True, analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("c", TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True))])
    return make_pipeline(feats, LogisticRegression(C=C, max_iter=5000))


def emb_model(C):
    return LogisticRegression(C=C, max_iter=5000)


def _fit_predict(kind, C, Xe, T, y, tr, te):
    if kind == "emb":
        m = emb_model(C).fit(Xe[tr], y[tr])
        return m.predict_proba(Xe[te])[:, 1]
    m = tfidf_model(C).fit(list(np.asarray(T)[tr]), y[tr])
    return m.predict_proba(list(np.asarray(T)[te]))[:, 1]


def oof(kind, C, Xe, T, y, seed=CV_SEED):
    p = np.full(len(y), np.nan)
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(len(y)), y):
        p[te] = _fit_predict(kind, C, Xe, T, y, tr, te)
    return p


def choose(Xe, T, y):
    """Per model, C with the lowest OOF log-loss; then the candidate with the lowest OOF log-loss (ties in ORDER)."""
    grid = {}
    best = {}
    for kind, Cs in (("emb", C_EMB), ("tfidf", C_TFIDF)):
        grid[kind] = {}
        for C in Cs:
            p = oof(kind, C, Xe, T, y)
            grid[kind][C] = (float(log_loss(y, p, labels=[0, 1])), p)
        C = min(Cs, key=lambda c: (grid[kind][c][0], Cs.index(c)))
        best[kind] = {"C": C, "logloss": grid[kind][C][0], "p": grid[kind][C][1]}
    pa = (best["emb"]["p"] + best["tfidf"]["p"]) / 2
    best["avg"] = {"C": None, "logloss": float(log_loss(y, pa, labels=[0, 1])), "p": pa}
    chosen = min(ORDER, key=lambda k: (best[k]["logloss"], ORDER.index(k)))
    table = {k: {str(C): v[0] for C, v in g.items()} for k, g in grid.items()}
    return chosen, best, table


def threshold(p, y, prec=PREC_T, min_pos=MIN_POS):
    """Smallest t on a 0.01 grid with precision >= prec and >= min_pos predicted positives; None if none."""
    for t in np.round(np.arange(0.01, 1.0, 0.01), 2):
        k = p >= t
        if k.sum() >= min_pos and y[k].mean() >= prec:
            return float(t)
    return None


def wilson(k, n, z=1.6448536):
    if n == 0:
        return [None, None]
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def contract(keep, labels):
    """Held-out contract (§5) on boolean keep and the reader's labels. Returns (ok, metrics)."""
    keep = np.asarray(keep, bool)
    labels = np.asarray(labels)
    y = target(labels).astype(bool)
    tp, kept, pos = int((keep & y).sum()), int(keep.sum()), int(y.sum())
    prec = tp / kept if kept else 0.0
    rec = tp / pos if pos else 0.0
    m_share = float((labels[keep] == "M").mean()) if kept else 0.0
    met = {"n": int(len(y)), "kept": kept, "positives": pos, "tp": tp, "precision": prec, "recall": rec,
           "precision_ci90": wilson(tp, kept), "recall_ci90": wilson(tp, pos), "m_share_of_kept": m_share,
           "kept_by_label": {lab: int((labels[keep] == lab).sum()) for lab in LABELS}}
    ok = prec >= CONTRACT["precision"] and rec >= CONTRACT["recall"] and m_share <= CONTRACT["m_share"]
    return bool(ok), met


def coverage(expected_keys, scored_keys):
    """Keys expected but not scored (an input_defect if any)."""
    return sorted(set(expected_keys) - set(scored_keys))


def shards(emb_dir):
    """(keys, float32 vectors) per complete shard, in order."""
    for v in sorted(glob.glob(os.path.join(emb_dir, "vec_*.npy"))):
        k = pd.read_parquet(v.replace("vec_", "keys_").replace(".npy", ".parquet"))["key"].values
        X = np.load(v).astype(np.float32)
        if len(k) != len(X):
            raise RuntimeError(f"{v}: keys and vectors disagree")
        yield k, X


def vectors_for(keys, emb_dir):
    want = {k: i for i, k in enumerate(keys)}
    out = np.full((len(keys), 768), np.nan, np.float32)
    for k, X in shards(emb_dir):
        for j, kk in enumerate(k):
            i = want.get(kk)
            if i is not None:
                out[i] = X[j]
    missing = [keys[i] for i in np.flatnonzero(np.isnan(out).any(axis=1))]
    if missing:
        raise RuntimeError(f"input_defect: {len(missing)} labelled keys have no vector")
    return out


class Filter:
    """The frozen filter: kind, C, t, and the fitted models; score(titles, vectors) -> p."""

    def __init__(self, kind, C, t, m_emb=None, m_tfidf=None):
        self.kind, self.C, self.t, self.m_emb, self.m_tfidf = kind, C, t, m_emb, m_tfidf

    def score(self, titles, vectors):
        ps = []
        if self.m_emb is not None:
            ps.append(self.m_emb.predict_proba(vectors)[:, 1])
        if self.m_tfidf is not None:
            ps.append(self.m_tfidf.predict_proba(list(titles))[:, 1])
        return np.mean(ps, axis=0)
