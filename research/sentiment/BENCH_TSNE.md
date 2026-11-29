# t-SNE against UMAP as the projection before clustering — benchmark plan (2026-11-29)

Fixed before the run. Owner, 2026-11-29: "Can you try tsne for clustering?" Public labelled text only, no price
data, no spent window. It extends track E of `BENCH_EMBED.md`, where UMAP (10 components) then HDBSCAN was the
registered geometry pipeline.

## What t-SNE is, and the known caveats

t-SNE keeps local neighbourhoods. It does not keep distances between clusters, cluster sizes or density, and its
picture depends on the perplexity. sklearn's implementation:
* has no transform for new points;
* is practical only at 2–3 components (Barnes–Hut).

Whether those caveats cost anything for clustering headlines is the empirical question here.

## Data and embeddings

* The track-E topic set: twitter-financial-news-topic, 20 labelled topics, the same 6,000-row sample (seed 20261128,
  `bench_embed.load_data`).
* Three embedders: FinLang/finance-embeddings-investopedia (the pick), mukaj/fin-mpnet-base and BAAI/bge-base-en-v1.5.
  Each goes through the benchmark's 256-dimension PCA basis (`bench_embed.at_dims`).

## Arms (each with 3 seeds: 20261128 + 0, 1, 2)

| Arm | Projection | Clustering |
|---|---|---|
| KM | none (256-d) | k-means, k = 20 |
| U10 (registered baseline) | UMAP 10-d, 15 neighbours, min_dist 0, cosine | HDBSCAN, min_cluster_size 30 |
| U2 | UMAP 2-d, same settings | HDBSCAN 30 |
| **T2** | **t-SNE 2-d, perplexity 30, cosine, PCA init, learning rate auto** | **HDBSCAN 30** |
| T2KM | the same t-SNE | k-means, k = 20 |

Robustness (reported, not decisive): T2 at perplexity 10 and 50.

## Measures

* **V_all**, the decisive measure: V-measure against the 20 topics over **all** points, with HDBSCAN noise counted as
  one extra cluster. Dropping hard points as noise is not rewarded.
* V on the clustered points only, the share clustered and the number of clusters, as in the earlier benchmark.
* Trustworthiness at 15 neighbours (sklearn), on a fixed 2,000-point subsample: how well the projection keeps local
  neighbours.
* Wall time.

## Decision rule

t-SNE replaces UMAP in the geometry pipeline only if **T2's mean V_all over the 3 seeds exceeds U10's by at least
0.02 for FinLang, and the difference has the same sign for at least one of the other two embedders.** Otherwise UMAP
stays.

Two caveats apply even if t-SNE wins:
* **New points.** A point-in-time feature pipeline must place each day's new headlines into the map without seeing
  the future. sklearn t-SNE cannot do this, so a win would still need openTSNE (which has a transform) and a fresh
  check.
* **Uncertainty.** No confidence intervals are computed. Three seeds measure seed spread only, not sampling error.

## Not claimed

* One labelled topic set (financial tweets), not crypto headlines; a clustering benchmark, not a forecasting test.
* In-project work only; not an outside review.
