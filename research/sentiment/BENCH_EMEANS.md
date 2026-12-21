# e-means against k-means on our own headline embeddings, at scale — plan (2026-11-29)

Fixed before the run. Owner, 2026-11-29: "Yes", to testing e-means (arXiv 2611.09501) on our real data.

* **Data:** the CryptoCompare headline archive (archive A of `PREREG_TEXT.md`, raw sha256 in `TEXT_MANIFEST.json`).
  It has 227,258 unique titles, embedded with FinLang/finance-embeddings-investopedia at its native dimension and
  L2-normalised.
* **No market data and no labels.** No window is spent.
  * The headline-text read (`READ_TEXT.lock`) used sentiment scores of these titles.
  * This study uses their geometry only, for an objective (k-means MSE) that involves no target.

## 1. The claim under test

The paper says e-means "converges to lower losses than Lloyd". It reaches Lloyd's converged test MSE in about two
epochs, and needs no tuning (§1, §3, Table 2). The paper's own limits are:
* its scaling laws are not tuned for low-dimensional or tiny data (App. D.2);
* the earlier benchmark here (n = 6,000) was tiny.

This test is in the paper's regime: n ≈ 2·10⁵, d = 768, k up to 4,096.

## 2. Design

* **Split:** a fixed random 90/10 train/test split of the unique titles (numpy seed 20261129). The draw uses
  indices only.
* **Cluster counts:** k ∈ {64, 512, 4096}. **Seeds:** 3 (20261128 + 0, 1, 2).
* **Arms:**

| Arm | Definition |
|---|---|
| **E3** | e-means, T = 3 epochs. Batch size and peak step come from the paper's laws (Table 2), with n the train size. Random initialisation; revival every 5 batches at τ = 0.1; last-epoch-mean finalisation. Implementation `emeans.py`, equal to `bench_tsne.emeans` (tested) |
| E1 | the same, T = 1 epoch (laws re-evaluated at T = 1) |
| LR | Lloyd k-means, random initialisation, one run to convergence: sklearn `KMeans(init="random", n_init=1, algorithm="lloyd", max_iter=300, tol=1e-4)` |
| LP | the same with k-means++ initialisation (`n_init=1`) |
| MB | sklearn `MiniBatchKMeans` with e-means' batch size, k-means++ init, `max_iter=3` epochs, `n_init=1`. The standard mini-batch baseline |

* **Measures** (all recomputed in float64 by one shared function):
  * train MSE and test MSE, the mean squared distance to the nearest final centroid;
  * wall time;
  * Lloyd's iterations to convergence;
  * dead clusters: the number of centroids with no train point.

## 3. Decision rule (per k; mean over 3 seeds)

* **e-means' claim is supported at k** if E3's **test MSE ≤ LR's converged test MSE**. That is the paper's stated
  comparison: random-init Lloyd, run to convergence.
* **Reported beside it (no verdict):** E3 against LP (the stronger seeding) and against MB, the train MSE, and the
  time.
* **The study's summary** is the number of k values, out of 3, at which the claim is supported.
* **Wall times compare different implementations.** sklearn runs compiled code; e-means here is numpy with BLAS
  matrix products. Speed is therefore descriptive only.

## 4. Checks

* `emeans.emeans` (vectorised) returns exactly the labels and centroids of `bench_tsne.emeans` (the loop version
  already checked on synthetic blobs) on a fixture: same seed, a tolerance of 1e-9.
* The shared MSE function is checked against a hand-computed example.

## 5. Not claimed

* One archive and one embedder, and the k-means objective only. Fewer or better clusters are not shown to give
  useful features.
* The authors' code was not used.
* In-project work only; not an outside review.
