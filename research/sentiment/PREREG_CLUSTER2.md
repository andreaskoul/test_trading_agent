# Fresh test: Leiden on a k-NN graph, and HDBSCAN with noise reassigned, against HDBSCAN — pre-registration (2026-11-29)

Committed before any embedding of these data is computed. Owner, 2026-11-29: "Yes", to the proposal in
`BENCH_CLUSTER_RESULT.md`: test the two methods it found on a fresh labelled set before either replaces HDBSCAN.
Public labelled text only; no price data.

## 1. Why a fresh test

On the twitter-financial-news topic set, two methods looked better than the incumbent (UMAP → HDBSCAN). They were
measurement arms there, chosen after seeing that set, so they must be confirmed on data this project has not seen.

## 2. Data (frozen; sha256 of the files as downloaded 2026-11-29)

| Set | Source | Subsets in file | Classes per subset |
|---|---|---|---|
| 20 Newsgroups titles | `mteb/twentynewsgroups-clustering`, test.jsonl | 10 | 20 |
| Reddit titles | `mteb/reddit-clustering`, test.jsonl | 25 | 10–50 |
| StackExchange titles | `mteb/stackexchange-clustering`, test.jsonl | 25 | 10–41 |

* 3ed8e5a7376d0ecce068f4f66a2c9b32cf05a44019e2548f562bf97059d9dc14 (20NG)
* 075cf07c0159c3ec4144a058efcb28225fc51621b66b3bd3c5802b62b13aa734 (Reddit)
* 13fd4faaa4458417a47b290daaf62b1d5be275deff42555f68cc82e1ee9221bc (StackExchange)

**Tasks (fixed before any look at an outcome):**
* 20NG subsets 0, 3, 6 and 9 (1,000 / 4,303 / 7,606 / 10,909 titles); Reddit subsets 0–3; StackExchange subsets 0–3.
* That gives 12 tasks with true k between 12 and 50 (seen only as counts when the structure was inspected).
* A subset with more than 6,000 titles is cut to a sample of 6,000, drawn by index from
  `numpy.random.default_rng(20261129 + task number)`. The draw uses n only, never the labels.

**Known prior use.** Neveditsin et al. (arXiv 2511.19350) used these same three corpora. Their numbers are
aggregated over other datasets and embedders, and do not decide anything here.

## 3. Embeddings

FinLang/finance-embeddings-investopedia, mukaj/fin-mpnet-base and BAAI/bge-base-en-v1.5, all native-dimension and
L2-normalised. No PCA: the benchmark's PCA basis was fitted on the tweet sets. Device MPS; seeds 20261128 + 0, 1, 2.

## 4. Arms (implementations as in `cluster_alt.py`, tested by `test_cluster.py`)

| Arm | Definition | Role |
|---|---|---|
| H30 | UMAP 10-d (15 neighbours, min_dist 0, cosine) → HDBSCAN(min_cluster_size 30); noise is one cluster | incumbent |
| **NN** | H30, then each noise point takes the label of its nearest clustered point (Euclidean, UMAP space) | candidate 1 |
| **LK** | Leiden, modularity (RBConfiguration, resolution 1), on the symmetrised 15-nearest-neighbour cosine graph of the embedding, edge weight max(cos, 0), iterated to convergence | candidate 2 |
| ORACLE | k-means (k-means++, 4 restarts) with the true k | reference only |

## 5. Measures

Per task × embedder cell (mean over the 3 seeds):
* ARI over all points;
* V_all (noise counted as one cluster);
* k-error |k̂ − k| / k.

The earlier read showed V_all rewards over-splitting. **ARI is therefore primary**, and V_all and the k-error are
guards.

## 6. Decision rule

**Task level.** For each task, average the three embedder cells. This gives 12 paired task values per measure. The
embedders share a task, so cells are not independent.

A candidate C **replaces H30** only if all three conditions hold:
1. **ARI:** the one-sided Wilcoxon signed-rank test of ARI_C − ARI_H30 over the 12 tasks has **p ≤ 0.025**
   (0.05 / 2 candidates), and the median difference is > 0.
2. **V_all guard:** the mean of V_all_C − V_all_H30 over tasks is **> −0.01**.
3. **k guard:** the median k-error of C is **≤** that of H30. NN has H30's k by construction, so this condition is
   met trivially for NN.

**If both pass,** the one with the higher mean task ARI is adopted.
**If neither passes,** H30 stays.

The test is `scipy.stats.wilcoxon(…, alternative="greater")`, exact for n = 12. Twelve tasks can reach p ≤ 0.025
only if roughly 10 or more of the 12 differences favour the candidate. This is a demanding bar, stated before the run.

## 7. Guard

* `cluster_fresh.py read` refuses unless all of these hold:
  * this file and the code are committed;
  * the three data files match the hashes above;
  * `test_cluster.py` passes (including the decision-rule fixtures);
  * no `READ_CLUSTER2.lock` exists.
* It commits and pushes the lock before computing.
* This is a single read.

## 8. Not claimed

* Forum and Q&A titles, not crypto headlines. A method that clusters topics well is not shown to give useful
  volatility features.
* No confidence intervals beyond the rank test. The seeds give seed spread only.
* In-project work only; not an outside review.
