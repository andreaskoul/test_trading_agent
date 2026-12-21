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

## Amendment 1 (2026-11-29, before any result): EM (Gaussian mixture) arms

Owner: "Instead of k means check e-means as well", read as EM clustering: a Gaussian mixture fitted by
expectation–maximisation. The first run was stopped before it printed or saved anything.

* **Why EM.** It gives soft assignments, elliptical clusters of unequal size, and can choose k by BIC. k-means
  assumes spherical, equal-variance clusters.
* **The arms**, sklearn `GaussianMixture`, 3 seeds, n_init 2, on the same projections as the other arms:

| Arm | Input | Covariance | k |
|---|---|---|---|
| EM | 256-d embedding | diagonal (full is 20 × 256² parameters) | 20 |
| U10EM | UMAP 10-d | full | 20 |
| T2EM | t-SNE 2-d (perplexity 30) | full | 20 |
| T2EM_bic | t-SNE 2-d | full | chosen by BIC from {10, 15, 20, 25, 30, 40} |
| U10EM_bic | UMAP 10-d | full | chosen by BIC from {10, 15, 20, 25, 30, 40} |

* **Measures.** The same V_all, plus the mean maximum posterior (how soft the assignment is).
* **Unchanged.** The decision rule (T2 against U10) stays as written. The EM arms are measurement, so a second winner
  cannot be picked after seeing results. A k-means-to-EM switch would be a new decision with its own rule.

## Amendment 2 (2026-11-29, before any result): e-means arms

Owner: "Search on the web for e means". The method is **e-means** (arXiv 2611.09501, 2026-11-06, from the Faiss
authors).
* **Read so far:** §3 (Algorithm 1, Eq. 2–7, Table 2) and Appendix H (revival), from the alphaXiv full text. The rest
  of the paper is unread.
* **What it is:** mini-batch k-means with EMA centroid sums and counts (Eq. 2–4), initialised from random data points.
  * The step α = 1 − γ is annealed on a cosine from α₀ down to 0.1·α₀ (Eq. 5).
  * Every five batches, clusters with count below 0.1 × the mean count are revived by splitting a donor drawn ∝ count.
    The donor's centroid is perturbed by ⊙[1 ± δ, …] with δ = 2⁻⁷ (BF16 epsilon), and its count is halved (App. H).
  * The final centroids are the last-epoch mean of the points assigned to each cluster.
  * Batch size and α₀ come from the paper's scaling laws (Table 2): B = 0.035 k^0.13 n^0.88 T^0.81, rounded to a power
    of 2 and capped at n; α₀ = min(0.824 k^−0.46 B^0.90 n^−0.45 T^−0.11, 1).
  * Here T = 3 epochs (the paper's headline budget), k = 20, n = 6,000, which gives B = 256 and α₀ ≈ 0.54.
* **Implementation.** `bench_tsne.emeans`, numpy, written from the text above. It has not been checked against the
  authors' library: the paper links a Faiss path, but I did not open it.
* **The paper's own limit.** It states its scaling laws are not optimal on very low-dimensional and tiny datasets
  (App. D.2). This set is tiny (n = 6,000) and includes 2-d inputs, so this is a test outside its tuned range.
* **Arms:**
  * **E** on the 256-d embedding;
  * **U10E** on UMAP 10-d;
  * **T2E** on t-SNE 2-d.

  Each has 3 seeds. Each is reported next to the k-means arm on the same input (KM, U10KM added, T2KM), with V_all and
  the final within-cluster MSE (e-means' own objective).
* **Unchanged.** The decision rule (T2 against U10) stays as written. These arms are measurement.
* **Implementation check** (synthetic Gaussian blobs, n = 6,000, k = 20, before any benchmark run):
  * **Against the paper's own comparator.** Lloyd from random initialisation, one run: e-means reaches the lower MSE
    in 8 of 10 seeds in each of three settings (d = 10, 256 and 64), with higher ARI (0.79–0.88 vs 0.73–0.82).
  * **Against sklearn's default k-means** (k-means++, 4 restarts), it is worse: ARI 0.85–0.87 vs 1.00 on separated
    blobs.
  * **The cause is a local minimum, not under-training.** 10 or 30 epochs do not help. Merged blobs (clusters of
    600 and 900 points) coexist with fragments (80–167 points), and the revival rule (count < 0.1 × mean) never
    fires on fragments that size.
  * **A planted fault is caught.** Leaving the sums undecayed drops ARI to 0.45.
* **Equal-effort arm added: KMr**, Lloyd from random initialisation, one run, on every input. The default KM
  (k-means++, 4 restarts) has more effort than e-means' single random-start run.

## Not claimed

* One labelled topic set (financial tweets), not crypto headlines; a clustering benchmark, not a forecasting test.
* In-project work only; not an outside review.
