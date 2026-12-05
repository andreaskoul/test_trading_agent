"""FinLang 768-d embeddings of every unique headline in the four archives (research only).

    python -I research/crypto_news/embed.py        # resumable; writes $CRYPTO_DATA/emb/finlang/

Model: FinLang/finance-embeddings-investopedia (BERT-base, CLS pooling, L2-normalised; chosen in
research/sentiment/BENCH_RESULT.md), title only, max 64 tokens (registered: some katelabs headlines append a
summary). Oldest first (by earliest publication), then by key. Unique by `key` (sha1 of the lower-cased, whitespace-normalised title), so a title shared by archives is
embedded once. Shards of 20,000: keys_<i>.parquet + vec_<i>.npy (float16). A shard is written only when complete,
so a killed run resumes at the first missing shard. Every vector is checked to be finite with norm 1 ± 1e-3.
"""
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import news_load as NL  # noqa: E402

MODEL = "FinLang/finance-embeddings-investopedia"
SHARD = 20000
OUT = os.path.join(NL.ROOT, "emb", "finlang")


def main():
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(os.cpu_count())
    d = NL.load_all()
    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)]
    first = d.groupby("key")["published_utc"].min()
    u = d.drop_duplicates("key")[["key", "title"]].copy()
    u["first"] = u["key"].map(first)
    u = u.sort_values(["first", "key"])[["key", "title"]].reset_index(drop=True)   # oldest first: the
    # development window (2020-21) is complete after the first shards, so its work can start early
    os.makedirs(OUT, exist_ok=True)
    u.to_parquet(os.path.join(OUT, "all_keys.parquet"), index=False)
    m = SentenceTransformer(MODEL, device="cpu")
    m.max_seq_length = 64
    n = (len(u) + SHARD - 1) // SHARD
    print(f"{len(u)} unique titles, {n} shards", flush=True)
    for i in range(n):
        vp = os.path.join(OUT, f"vec_{i:03d}.npy")
        if os.path.exists(vp):
            continue
        part = u.iloc[i * SHARD:(i + 1) * SHARD]
        t = time.time()
        e = m.encode(part["title"].tolist(), batch_size=128, normalize_embeddings=True, show_progress_bar=False)
        nr = np.linalg.norm(e, axis=1)
        assert np.isfinite(e).all() and (np.abs(nr - 1) < 1e-3).all(), f"shard {i}: bad vectors"
        part[["key"]].to_parquet(os.path.join(OUT, f"keys_{i:03d}.parquet"), index=False)
        np.save(vp + ".tmp.npy", e.astype(np.float16))
        os.replace(vp + ".tmp.npy", vp)
        print(f"shard {i + 1}/{n}: {len(part)} in {time.time() - t:.0f}s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
