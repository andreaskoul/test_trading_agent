"""Scores of PREREG_TEXT.md §3: every unique headline of archives A and B under CryptoBERT, FinBERT-tone and the
FinLang probe. No price or volatility data is read here.

    ~/.fund-runner/venv-nlp4/bin/python -I research/sentiment/text_score.py freeze   # hash the raw archives (rule 4)
    ~/.fund-runner/venv-nlp4/bin/python -I research/sentiment/text_score.py score    # -> .cache/sentiment/text/scores_{A,B}.parquet
"""
import hashlib
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TDIR = os.path.join(ROOT, ".cache", "sentiment", "text")
MAN = os.path.join(HERE, "TEXT_MANIFEST.json")
RAW = {"A": "raw/cryptocompare.csv", "B": "raw/yahoo_btc_title.csv"}
EXPECT = {"A": "d17b24d672c6e343ce43e267c2ab5c37438edbb88004d8548e626ba28bd2339c",      # PREREG_TEXT.md §2
          "B": "1a44a24fcec107b2601ed226ca6053ed9e9ca8cba101418e24ba7e5c3457ff49"}
SEED = 20261128
LAB3 = ["bearish", "neutral", "bullish"]
SCORERS = {"CB": ("ElKulako/cryptobert", {"bearish": "bearish", "neutral": "neutral", "bullish": "bullish"}),
           "FT": ("yiyanghkust/finbert-tone", {"negative": "bearish", "neutral": "neutral", "positive": "bullish"})}
FL = "FinLang/finance-embeddings-investopedia"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def man():
    return json.load(open(MAN)) if os.path.exists(MAN) else {"files": {}}


def save(m):
    json.dump(m, open(MAN, "w"), indent=1, sort_keys=True)


def checked(rel):
    p = os.path.join(TDIR, rel)
    m = man()
    if rel not in m["files"] or not os.path.exists(p) or sha(p) != m["files"][rel]:
        raise SystemExit(f"{rel}: missing or sha256 differs from TEXT_MANIFEST (rule 4)")
    return p


def headlines(arch):
    """Typed fields only: A published_on (UTC) + title + source; B time_unix (UTC) + title. One row per (UTC day,
    title); empty titles dropped (§3)."""
    p = checked(RAW[arch])
    if arch == "A":
        D = pd.read_csv(p, usecols=["id", "published_on", "title", "source"], low_memory=False)
        t = pd.to_datetime(D["published_on"], utc=True)
    else:
        D = pd.read_csv(p, usecols=["time_unix", "title"], low_memory=False)
        t = pd.to_datetime(pd.to_numeric(D["time_unix"], errors="coerce"), unit="s", utc=True)
        D["source"] = "yahoo"
    if t.isna().any():
        raise SystemExit(f"archive {arch}: {int(t.isna().sum())} rows without a parseable timestamp (typed defect)")
    out = pd.DataFrame({"ts": t, "title": D["title"].astype(str).str.strip(), "source": D["source"].astype(str)})
    out = out[(out["title"].str.len() > 0) & (out["title"].str.lower() != "nan")]
    return dedup(out)


def assign_day(ts):
    """UTC calendar day of a tz-aware timestamp: [d 00:00, d + 1 00:00) -> d (tz-naive)."""
    return ts.dt.tz_convert("UTC").dt.tz_localize(None).dt.normalize()


def dedup(out):
    """One row per (UTC day, title): syndicated copies on the same day count once (§3)."""
    out = out.copy()
    out["day"] = assign_day(out["ts"])
    return out.sort_values("ts").drop_duplicates(["day", "title"], keep="first").reset_index(drop=True)


def classifier(name, mapping, texts, dev):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(name)
    mdl = AutoModelForSequenceClassification.from_pretrained(name).to(dev).eval()
    id2 = {i: mapping.get(l.lower()) for i, l in mdl.config.id2label.items()}
    if sorted(v for v in id2.values() if v) != sorted(LAB3):
        raise SystemExit(f"{name}: labels {mdl.config.id2label} do not map onto {LAB3} (typed defect)")
    P = []
    with torch.no_grad():
        for i in range(0, len(texts), 128):
            b = tok(texts[i:i + 128], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
            P.append(torch.softmax(mdl(**b).logits.float(), -1).cpu().numpy())
    P = np.vstack(P)
    out = np.zeros((len(texts), 3))
    for i, l in id2.items():
        out[:, LAB3.index(l)] += P[:, i]
    return out


def finlang_probe(texts, dev):
    """The benchmark's E3 probe (bench_embed.e_metrics): StandardScaler + LogisticRegression(C=1) on the native
    FinLang embedding of twitter-financial-news-sentiment train (0 bearish, 1 bullish, 2 neutral)."""
    from datasets import load_dataset
    from sentence_transformers import SentenceTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    m = SentenceTransformer(FL, device=dev)
    enc = lambda x: m.encode(x, batch_size=128, show_progress_bar=False, convert_to_numpy=True).astype(np.float32)  # noqa: E731
    tr = load_dataset("zeroshot/twitter-financial-news-sentiment")["train"].to_pandas()
    y = tr["label"].map({0: "bearish", 1: "bullish", 2: "neutral"}).to_numpy()
    E = enc(tr["text"].astype(str).tolist())
    E /= np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-12)
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000, random_state=SEED)).fit(E, y)
    X = enc(texts)
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    Pr = clf.predict_proba(X)
    cls = list(clf.classes_)
    return np.column_stack([Pr[:, cls.index(l)] for l in LAB3]), {"train_rows": int(len(tr)), "classes": cls}


def freeze():
    m = man()
    for arch, rel in RAW.items():
        h = sha(os.path.join(TDIR, rel))
        if h != EXPECT[arch]:
            raise SystemExit(f"{rel}: sha256 {h} is not the registered {EXPECT[arch]}")
        m["files"][rel] = h
    save(m)
    print("frozen:", {k: v[:12] for k, v in m["files"].items()})


def score():
    import torch
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    m = man()
    m.setdefault("scores", {})
    for arch in ("A", "B"):
        H = headlines(arch)
        uniq = pd.Index(H["title"].unique())
        texts = uniq.tolist()
        print(f"archive {arch}: {len(H):,} headline-days, {len(texts):,} unique titles", flush=True)
        cols = {}
        meta = {}
        for k, (name, mp) in SCORERS.items():
            t0 = time.time()
            P = classifier(name, mp, texts, dev)
            cols.update({f"bear_{k}": P[:, 0], f"neu_{k}": P[:, 1], f"bull_{k}": P[:, 2]})
            print(f"  {k}: {len(texts) / (time.time() - t0):.0f}/s", flush=True)
        t0 = time.time()
        P, meta["FL"] = finlang_probe(texts, dev)
        cols.update({"bear_FL": P[:, 0], "neu_FL": P[:, 1], "bull_FL": P[:, 2]})
        print(f"  FL: {len(texts) / (time.time() - t0):.0f}/s", flush=True)
        S = pd.DataFrame(cols, index=uniq)
        out = H.join(S, on="title")
        rel = f"scores_{arch}.parquet"
        p = os.path.join(TDIR, rel)
        out.to_parquet(p, index=False)
        m["scores"][rel] = sha(p)
        m.setdefault("score_meta", {})[arch] = {"headline_days": int(len(out)), "unique_titles": int(len(texts)),
                                                 "first": str(out["ts"].min()), "last": str(out["ts"].max()),
                                                 "device": dev, **meta}
        save(m)
        print(f"  wrote {rel} {m['scores'][rel][:12]}", flush=True)


if __name__ == "__main__":
    {"freeze": freeze, "score": score}[sys.argv[1]]()
