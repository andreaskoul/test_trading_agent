# Alternatives to HDBSCAN for clustering headline embeddings — benchmark plan (2026-11-29)

Fixed before the run. Owner, 2026-11-29: "Search the web or papers for alternative to hdbscan that beat it and
implement it with mathematical rigor." Public labelled text only; no price data; no spent window.

## 1. Literature (what was read, and how far)

* **Neveditsin, Lingras, Mago, arXiv 2511.19350 v2 (2025-11)** — "Scalable Parameter-Light Spectral Method for
  Clustering Short Text Embeddings". **Read in full** (alphaXiv full text, 1,424 lines).
  * **Method:** estimate k from the spectrum of L_sym = I − D^{−1/2} S D^{−1/2}, with S the rectified cosine
    similarity, then run k-means or Ward agglomerative clustering (HAC) with that k.
  * **Their Table 3** (6 datasets × 4 embedders, 248 pairs):

    | Method | ARI | NMI |
    |---|---|---|
    | Spectral k̂ + HAC | 0.380 | 0.593 |
    | Spectral k̂ + k-means | 0.353 | 0.593 |
    | Leiden | 0.277 | **0.616** (best NMI) |
    | HDBSCAN | 0.016 | 0.266 |

  * **Caveat:** their HDBSCAN used min_cluster_size = 2, a weak setting.
  * **Code not retrieved.** Their anonymised mirror is a JavaScript shell, and its file API answered HTTP 410. Two
    points of the text are ambiguous; they are resolved in §3.
* **AdaGraph, arXiv 2605.16320** (single author, preprint). Known only from a search summary: ARI 0.751 vs HDBSCAN
  0.464 on 20 Newsgroups. Not read and not implemented: a search summary is not a reading, and its tuning objective
  is its own index.
* **Saha, arXiv 2305.03144.** Known from a search summary only: HDBSCAN beat k-means on Amazon reviews, with noise
  inflating the score. It is the counter-evidence.
* **Pugachev & Burtsev, arXiv 2102.00541.** Known from a search summary only: k-means is best with known k. Not
  read.
* The searches were run 2026-11-29 (web search ×2, alphaXiv full text ×1). Nothing was blocked except the authors'
  code mirror.

## 2. What the earlier benchmark got wrong, and what this one fixes

`BENCH_TSNE_RESULT.md` compared HDBSCAN with k-means and EM **given the true k = 20**. HDBSCAN is not told k.
* Here every eligible method must find its own number of clusters.
* The true k = 20 enters only an **oracle reference row**, which cannot win.

## 3. Methods (all implemented in `cluster_alt.py`, tested in `test_cluster.py`)

Notation: X ∈ R^{n×d}, rows L2-normalised (`bench_embed.at_dims`), so S = X Xᵀ is the cosine matrix.

### 3.1 Spectral estimate of k (Neveditsin et al. §3.5, Algorithm 1)

1. **Affinity:** S_ij ← max(S_ij, 0), with S_ii = 1. The degree is D_ii = Σ_j S_ij ≥ 1 > 0, so D^{−1/2} exists.
2. **Normalised Laplacian:** L_sym = I − D^{−1/2} S D^{−1/2}, with eigenvalues 0 ≤ λ_1 ≤ … ≤ λ_n ≤ 2. It is
   symmetric positive semidefinite. By von Luxburg (2007), Proposition 4, the multiplicity of eigenvalue 0 equals the
   number of connected components of the graph S.
3. **Normalised differences** (1-based, window w):
   δ_i = |λ_i − λ_{i−1}| / ( (1/w) Σ_{j=i−w}^{i−1} λ_j + ε ), for i = w + 1, …, m, with m = ⌊n/2⌋.
4. **Threshold:** θ = E[δ] · (1 + σ[δ] / (E[δ] + ε)), with the mean and standard deviation taken over i = w+1..m.
5. **Search:** traverse i = m, m − 1, …, w + 1 and stop at the first δ_i > θ; then **k̂ = i − 1**. If no index
   qualifies, k̂ = k_default = 5.
6. **Sampling:** if n > τ, draw r = ⌊10 · log₂ n⌋ random subsets of size τ without replacement, and set k̂ to the
   rounded mean.
7. **Constants (the paper's defaults):** w = 3, τ = 1,000, ε = 10⁻¹⁰, k_default = 5.

The two ambiguities in the text, resolved here:
* **(a) The search region.** The text says "upper half (i > n/2)", but its stated reason ("we do not expect the
  number of clusters to exceed half the sample size") and its Figure 1 ("first half of the spectrum") both point to
  i ≤ n/2. The first half is used.
* **(b) i or i − 1.** A jump between λ_{i−1} and λ_i means that i − 1 eigenvalues lie below it. With k components
  there are k near-zero eigenvalues and the first large one is λ_{k+1}, so k̂ = i − 1. The reading k̂ = i is reported
  as a variant.

### 3.2 Leiden with the Constant Potts Model (Traag et al. 2011, 2019; the paper's configuration)

* **Weights:** the off-diagonal cosines are z-scored over all unordered pairs, then rectified:
  W_ij = max((S_ij − μ) / σ, 0).
* **Graph:** an undirected weighted graph on the pairs with W_ij > 0.
* **Objective:** Leiden maximises the CPM quality H = Σ_c [ Σ_{i<j ∈ c} W_ij − γ · n_c (n_c − 1) / 2 ], with
  γ = 1 (the paper's default). leidenalg 0.10.2, igraph 0.11.8, seed per run, iterated to convergence
  (n_iterations = −1).
* **Variant (measurement):** Leiden with modularity on the symmetrised 15-nearest-neighbour cosine graph,
  resolution 1.

### 3.3 The arms

| Arm | Input | Finds k itself? | Role |
|---|---|---|---|
| H30 = UMAP 10-d → HDBSCAN(min_cluster_size 30) | UMAP | yes | **incumbent** (BENCH_EMBED E2) |
| H2 = the same, min_cluster_size 2 | UMAP | yes | the paper's setting |
| H30nn = H30, each noise point given the label of its nearest clustered point (UMAP space) | UMAP | yes | HDBSCAN without the noise penalty |
| SKM = spectral k̂ → k-means (k-means++, 4 restarts) | 256-d | yes | candidate |
| SHAC = spectral k̂ → Ward HAC | 256-d | yes | candidate |
| LCPM = Leiden CPM on the z-scored cosine graph | 256-d | yes | candidate |
| LKNN = Leiden modularity on the 15-NN graph | 256-d | yes | measurement |
| EMBIC = Gaussian mixture, k by BIC over {10, 15, 20, 25, 30, 40, 60, 80} | UMAP 10-d | yes | measurement |
| ORACLE = k-means with the true k = 20 | 256-d | **no** | reference only |

Data and seeds: the twitter-financial-news topic set (6,000 rows, 20 topics); FinLang, fin-mpnet and bge-base at the
256-d PCA basis; seeds 20261128 + 0, 1, 2.

## 4. Measures

* **V_all:** the V-measure (equal to NMI with the arithmetic normalisation) over all points, with noise counted as
  one cluster.
* **ARI over all points:** the paper's headline measure.
* **k̂** and its relative error |k̂ − 20| / 20.
* **Share clustered** and **wall time.**

## 5. Decision rule

* **Eligible:** only methods that find k themselves (SKM, SHAC, LCPM).
* **Winning condition:** a candidate replaces H30 as the clustering step only if its mean V_all over 3 seeds exceeds
  H30's by **at least 0.02 for FinLang**, and the difference has the same sign for at least one of the other two
  embedders.
* **More than one winner:** the one with the higher FinLang mean V_all is chosen.
* **No winner:** H30 stays.
* Everything else is measurement.

## 6. Mathematical checks (`test_cluster.py`; each must be able to fail)

1. **Spectrum.** For any non-negative symmetric S with positive degrees, L_sym has eigenvalues in [0, 2]; the
   smallest is 0, with eigenvector D^{1/2}𝟙.
2. **Components.** For a block-diagonal S with k disconnected blocks, exactly k eigenvalues are 0 (within 10⁻⁹) and
   λ_{k+1} is bounded away from 0.
3. **Estimator on exact structure.** On k ∈ {3, 8, 20} blocks of points with zero cross-block cosine, the estimator
   returns k̂ = k exactly.
4. **CPM objective.** The CPM quality computed independently from §3.2 equals leidenalg's `quality()` on the same
   partition (relative 10⁻⁹).
5. **z-scoring.** The off-diagonal z-scores have mean 0 and SD 1 before rectification.
6. **Mutations:** k̂ = i instead of i − 1; forward instead of reverse traversal; the window mean including λ_i; the
   upper-half search region; a missing rectification. Each must make a test fail, and a clean copy must pass.

## 7. Not claimed

* One labelled topic set (financial tweets), not crypto headlines; clustering quality, not forecasting value.
* The paper's code was not read; the two resolutions in §3.1 are mine.
* No confidence intervals; three seeds give seed spread only.
* In-project work only; not an outside review.

## Amendment 1 (2026-11-29, before the run): what the checks established

* **leidenalg's CPM `quality()` is exactly 2H.** It sums over ordered pairs:
  H_la = Σ_{i≠j}(W_ij − γ)·δ(c_i, c_j) = 2H. This was checked on the found partition and on five random partitions
  (ratio 2.000000000). The maximiser is unchanged.
* **σ[δ] is the population SD (ddof 0).** The paper does not say which.
* **A known property of the estimator.** A jump off a near-zero background has a near-zero window mean, so its δ is
  huge (about 3·10⁷ in a fixture). That one value inflates E[δ] and σ[δ], and can mask every later jump. The reverse
  search then returns the near-degenerate gap.
  * On real embeddings, λ_1 = 0 and λ_2 is small, which risks an underestimate of k. The paper reports this
    behaviour for classic eigengaps (k̂ < 5).
  * It is recorded here before any result; no change follows.
* **The checks.** `test_cluster.py` has 10 checks, all passing. A clean copy passes, and 7 of 7 planted faults are
  caught: k = i, forward traversal, a window that includes λ_i, upper-half search, no rectification, the unnormalised
  Laplacian, and the unrectified z-score.
