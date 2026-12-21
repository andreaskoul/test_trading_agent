# t-SNE vs UMAP, and k-means vs EM vs e-means, for clustering headlines — result (2026-11-29)

* Plan and decision rule: `BENCH_TSNE.md` (amendments 1–2), fixed before the run.
* Record: `BENCH_TSNE_RESULT.json`. Numbers are copied from its `mean` and `sd_V_all` fields, rounded to 3 digits.
* Data: twitter-financial-news-topic, 6,000 labelled tweets, 20 topics. Three embedders, 256-d PCA basis, 3 seeds.
* **Measure V_all:** V-measure against the topics over all points, with noise counted as one more cluster.

## Decision (registered): t-SNE does not replace UMAP

| Embedder | UMAP 10-d → HDBSCAN | t-SNE 2-d → HDBSCAN | Difference |
|---|---|---|---|
| FinLang (pick) | 0.400 | 0.376 | **−0.025** |
| fin-mpnet | 0.404 | 0.391 | −0.013 |
| bge-base | 0.376 | 0.363 | −0.013 |

The rule needed +0.02 for FinLang; t-SNE is lower for all three.
* **t-SNE then HDBSCAN is also fragile.** At perplexity 10 or 50, HDBSCAN on the t-SNE map collapsed to 2–3 clusters
  for fin-mpnet and bge (V_all 0.01–0.05).
* **t-SNE leaves half the points as noise** (share clustered 0.50–0.54, against 0.62–0.70 for UMAP).
* **Local neighbours:** t-SNE keeps them slightly less well than UMAP 10-d (trustworthiness 0.91–0.92 vs 0.94).
* **The t-SNE seeds gave identical maps** (PCA initialisation; spread 0.000). Its ± is therefore not a seed spread.

## Measurement: which clustering step, on which map

V_all, mean of 3 seeds:

| Input → clustering | FinLang | fin-mpnet | bge-base |
|---|---|---|---|
| 256-d → k-means (k-means++, 4 restarts) | **0.442** | 0.444 | **0.426** |
| 256-d → k-means (random start, 1 run) | 0.426 | **0.452** | 0.398 |
| 256-d → EM, diagonal | 0.336 | 0.385 | 0.385 |
| 256-d → e-means | 0.420 | 0.440 | 0.390 |
| UMAP 10-d → HDBSCAN (current pipeline) | 0.400 | 0.404 | 0.376 |
| UMAP 10-d → k-means | 0.434 | 0.448 | 0.423 |
| UMAP 10-d → EM, k = 20 | 0.434 | 0.449 | 0.415 |
| UMAP 10-d → EM, k by BIC | **0.441** (k = 40) | 0.448 (k = 40) | **0.435** (k = 40) |
| UMAP 10-d → e-means | 0.423 | **0.452** | 0.430 |
| t-SNE 2-d → k-means | 0.424 | 0.428 | 0.413 |
| t-SNE 2-d → EM, k = 20 | 0.434 | 0.431 | 0.417 |
| t-SNE 2-d → EM, k by BIC | 0.440 (k = 25) | 0.436 (k = 37) | 0.428 (k = 35) |
| t-SNE 2-d → e-means | 0.419 | 0.420 | 0.414 |

The seed spreads are 0.001–0.022. The arms within about 0.01 of each other are not separable.

What the table shows (measurement, not a registered decision):
* **HDBSCAN is the weak step, not the projection.** On the same UMAP map, the two methods that assign every point
  (k-means, EM) score 0.03–0.05 higher than HDBSCAN on all three embedders. HDBSCAN leaves 30–38% of points as
  noise.
* **The projection adds little for topics.** Plain k-means on the 256-d embedding (0.426–0.444) is as good as any
  map → clustering pair.
* **EM (Gaussian mixture):**
  * It is worst on the raw 256-d embedding with diagonal covariance (0.34–0.39).
  * On a 2-d or 10-d map it matches k-means.
  * With k chosen by BIC it is among the best (0.428–0.441). On UMAP, though, BIC picked k = 40, the top of the
    grid, so the preferred k may be larger still.
  * On the t-SNE map its assignments are much softer (mean max posterior 0.80–0.83, against ≥ 0.99 on UMAP):
    t-SNE clusters overlap.
* **e-means:**
  * On the 256-d embedding it reaches the same within-cluster MSE as single-run random-start Lloyd (0.762 / 0.818 /
    0.794 vs 0.762 / 0.818 / 0.794), in about a seventh of the time of sklearn's default k-means (0.04 s vs 0.25–0.31 s).
  * It never beats k-means++ with restarts on V_all.
  * On the 10-d UMAP map its MSE is worse than random-start Lloyd for two of three embedders. The paper warns about
    low-dimensional data.
  * Its advantage is speed at scale (millions of vectors, GPU), which 6,000 headlines do not need.

## What this means

* **Keep UMAP; do not switch to t-SNE.** t-SNE is a visualisation tool here: lower scores, fragile under HDBSCAN, and
  unable to place new headlines (sklearn).
* **Revisit the clustering step.** If the geometry features are ever built, the HDBSCAN step costs about 0.03–0.05
  V_all against k-means or BIC-chosen EM on the same map. That comparison was measurement here; adopting it needs its
  own decision rule.
* **e-means is a fair, fast k-means solver**, but it brings nothing at this data size.

## Not claimed

* One labelled topic set of financial tweets; not crypto headlines, and not a forecasting test. The geometry
  features themselves are untested.
* No confidence intervals. The seed spread is not sampling error.
* e-means was implemented from the paper's text (§3, App. H); the rest of the paper and the authors' code were not
  read.
* In-project work only; not an outside review.
