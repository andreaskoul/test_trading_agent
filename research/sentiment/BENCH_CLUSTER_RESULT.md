# Alternatives to HDBSCAN — result (2026-11-29)

* Plan and decision rule: `BENCH_CLUSTER.md` (with Amendment 1), fixed before the run, commit 7a249c1.
* Record: `BENCH_CLUSTER_RESULT.json`; numbers are copied from its `mean`, `sd_V_all` and `k_hat` fields, rounded.
* Data: twitter-financial-news topic set, 6,000 rows, true k = 20. Three embedders, 3 seeds.

## Decision (registered): no candidate replaces HDBSCAN

Each candidate's V_all minus that of H30 (UMAP 10-d → HDBSCAN, min_cluster_size 30):

| Candidate | FinLang | fin-mpnet | bge-base | Passes (+0.02 on FinLang)? |
|---|---|---|---|---|
| Spectral k̂ → k-means | −0.052 | +0.009 | −0.009 | no |
| Spectral k̂ → Ward HAC | −0.043 | −0.037 | −0.049 | no |
| Leiden CPM (the paper's setting) | −0.004 | +0.024 | +0.033 | no (fails on FinLang) |

## Why the paper's method fails here

**The spectral estimator underestimates k badly.**
* k̂ is 6, 11 and 6–7 for FinLang, fin-mpnet and bge, against a true 20 (relative error 0.45–0.70). The spread
  across the 125 subsamples is SD 1.6–3.1.
* With k too small, k-means and Ward merge topics.
* This is the failure mode recorded in Amendment 1 before the run. Near λ₁ = 0 the window mean is tiny, so an early
  gap gets a huge δ, which raises the threshold and masks later gaps.
* The paper's datasets mostly have k ≤ 20 with clear blocks. Financial-tweet topics overlap more.

**Leiden CPM over-splits.** It finds 80–128 communities for a true 20. γ = 1 on z-scored weights keeps only pairs
more than one SD above the mean similarity, which fragments the graph.

## Measurement (not eligible under the rule, but informative)

Mean of 3 seeds, all points scored. ARI is in brackets; k is the number of clusters found.

| Method | FinLang | fin-mpnet | bge-base |
|---|---|---|---|
| H30 = UMAP → HDBSCAN(30) (incumbent) | 0.400 (0.111), k 36 | 0.404 (0.110), k 39 | 0.376 (0.066), k 40 |
| H30nn = the same, each noise point given its nearest cluster | 0.448 (0.244) | 0.442 (0.198) | 0.437 (0.194) |
| **Leiden, modularity on the 15-NN graph** | 0.431 (**0.246**), **k 23** | **0.450 (0.303), k 23** | 0.405 (**0.251**), **k 23** |
| H2 = HDBSCAN(2) (the paper's setting) | 0.417 (0.006), k 1,426 | 0.411 (0.007), k 1,424 | 0.414 (0.006), k 1,424 |
| EM, k by BIC on UMAP | 0.451 (0.121), k 80 | 0.447 (0.121), k 80 | 0.438 (0.118), k 80 |
| Oracle k-means, k = 20 (reference) | 0.442 (0.249) | 0.444 (0.266) | 0.426 (0.238) |

* **Leiden on the 15-NN graph is the best method that finds its own k.**
  * Without being told k, it finds 22.7–23.3 clusters for a true 20.
  * Its ARI equals or beats the oracle k-means on all three embedders: 0.246 / 0.303 / 0.251 against 0.249 / 0.266 /
    0.238.
  * Against H30 it gains +0.031 / +0.046 / +0.029 in V_all and +0.13 to +0.19 in ARI.
  * It was registered as measurement, so it cannot be adopted on this read.
* **HDBSCAN's own problem is its noise.** Simply giving each noise point the label of its nearest clustered
  neighbour raises V_all by 0.04–0.06 and doubles ARI. This is the cheapest repair.
* **V_all rewards over-splitting.**
  * HDBSCAN(2), with about 1,425 clusters and an ARI near 0, still scores V_all 0.41–0.42.
  * BIC-chosen EM sits at the top of its grid (k = 80) with a high V_all but a low ARI (0.12).
  * The registered primary measure therefore has a known bias toward many clusters. ARI and the k-error should sit
    beside it in any future rule.
* **Implementation checks on the real run.** leidenalg's CPM quality equals 2× the independent value on every run
  (ratios 2.0000000000000675, 2.0000000000000044, 1.999999999999985). The estimator ran its 125 subsamples per seed,
  as Algorithm 1 specifies for n = 6,000.

## What this means

* **Keep HDBSCAN for now.** None of the registered alternatives passes. The paper's spectral estimator does not
  transfer to overlapping financial topics.
* **The evidence points to two simple fixes,** to be tested in a fresh pre-registered read on a new labelled set,
  since this one is now seen:
  1. Leiden modularity on a k-NN cosine graph. It finds k close to the truth and reaches oracle-level ARI.
  2. HDBSCAN with noise assigned to the nearest cluster.
* That read should decide on ARI and the k-error as well as V_all.

## Not claimed

* One labelled topic set (financial tweets); not crypto headlines; clustering quality, not forecasting value.
* The authors' code was not read (their mirror was unreachable). The search-region and i − 1 readings are mine.
* No confidence intervals; three seeds give seed spread only.
* In-project work only; not an outside review.
