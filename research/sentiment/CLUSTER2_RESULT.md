# Fresh test: Leiden on a k-NN graph replaces HDBSCAN — result (2026-11-29)

* Plan: `PREREG_CLUSTER2.md`, commit a8bb3d2. Lock: `READ_CLUSTER2.lock`, commit c44aa92, pushed before computing.
* Record: `CLUSTER2_RESULT.json`. Numbers are copied from its `task_values` and `decision`, rounded.
* Data: 12 title-clustering tasks (20 Newsgroups, Reddit, StackExchange; MTEB), unseen in this project; true k from
  12 to 50. Three embedders, 3 seeds.

## Decision (registered): adopt Leiden on the 15-nearest-neighbour cosine graph (LK)

| Condition | HDBSCAN + noise to nearest (NN) | **Leiden kNN (LK)** |
|---|---|---|
| ARI better than H30 in | 11 of 12 tasks | **12 of 12 tasks** |
| One-sided Wilcoxon p (bar 0.025) | 0.00073 | **0.00024** (the minimum possible, 1/4096) |
| Median ARI gain | +0.103 | **+0.185** |
| Mean V_all gain (guard > −0.01) | +0.019 | **+0.083** |
| Median k-error (guard ≤ H30's 0.43) | 0.43 (equal by construction) | **0.42** |
| Passes | yes | **yes** |

Both candidates pass. The rule adopts the one with the higher mean task ARI: **LK, 0.410** against NN 0.320.

## Means over the 12 tasks

| Method | ARI | V_all | Median k-error |
|---|---|---|---|
| H30 = UMAP → HDBSCAN(30) (old) | 0.225 | 0.491 | 0.43 |
| NN = H30, noise to nearest | 0.320 | 0.510 | 0.43 |
| **LK = Leiden, 15-NN graph** | **0.410** | **0.574** | 0.42 |
| Oracle k-means with the true k (reference) | 0.373 | 0.539 | 0 |

* **LK beats k-means given the true k** on mean ARI (0.410 vs 0.373), in 10 of 12 tasks.
* **LK under-counts on the tasks with more topics.** On StackExchange 2 (k = 32) it finds about 13 clusters. Its
  k-error is therefore no better than HDBSCAN's, although its partitions agree far better with the labels.
* **This confirms the tweet-set measurement** (`BENCH_CLUSTER_RESULT.md`) on unseen data, with a larger margin.

## What it changes

For the headline-geometry pipeline (research only), the clustering step becomes **Leiden modularity (resolution 1)
on the symmetrised 15-NN cosine graph**, in place of UMAP → HDBSCAN. No UMAP step is needed for clustering.
Nothing under `fund/` changes.

## Process defect (disclosed)

* **What failed.** The read computed and saved all 36 cells. It then crashed at the final `json.dump`: `decide()`
  returned numpy booleans, which `json` cannot serialise.
* **What was saved.** The file was cut inside the `decision` block, after the cells and `task_values`. The cut file
  is kept as `CLUSTER2_RESULT_truncated.json`.
* **How the decision was recovered.** It was computed from the intact cells by the committed, unchanged `decide()`.
  * The task values recomputed from the cells equal the saved ones exactly (asserted).
  * NN's p-value equals the one the crashed run had already written (0.000732).
  * No cell was recomputed.
* **The fix.** `decide()` now casts to `bool`, and the fixture test serialises its output.

## Not claimed

* Forum and Q&A titles, not crypto headlines. Better topic clusters are not shown to give useful volatility features.
* A rank test over 12 tasks, with seed spread only within a task.
* In-project work only; not an outside review.
