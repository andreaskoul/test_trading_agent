"""Recompute the hq-1 labelled sample (PREREG_headline_quality.md §2) and check it against data/labels.csv.

    CRYPTO_DATA=... CRYPTO_READ_LOCK=reports/research/news_buckets/LOCK.json python -I research/headline_quality/sample.py

Titles only (no prices). Exits non-zero if the draw does not reproduce the labelled ids, keys and titles.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import stream as ST  # noqa: E402

SEED, N = 20261210, 800
START, END = pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2024-12-31 23:59:59", tz="UTC")
LABELS = os.path.join(HERE, "data", "labels.csv")


def population():
    s, _ = ST.stream(0, until=END)
    return s[(s["avail"] >= START) & ~(s["dup_sim"] >= 0.94)].reset_index(drop=True)


def draw(s):
    idx = np.sort(np.random.default_rng(SEED).choice(len(s), N, replace=False))
    x = s.iloc[idx]
    return pd.DataFrame({"id": [f"h{j:03d}" for j in range(N)], "key": x["key"].values,
                         "year": x["avail"].dt.year.values, "title": x["title"].values})


def main():
    s = population()
    print(len(s), s.groupby(s["avail"].dt.year).size().to_dict())
    d = draw(s)
    lab = pd.read_csv(LABELS, keep_default_na=False)
    ok = (len(lab) == N and (lab["id"].values == d["id"].values).all() and (lab["key"].values == d["key"].values).all()
          and (lab["title"].values == d["title"].values).all() and (lab["year"].values == d["year"].values).all())
    print("sample reproduces labels.csv" if ok else "SAMPLE MISMATCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
