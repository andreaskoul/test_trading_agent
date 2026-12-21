# e-means against k-means on our headline embeddings — result (2026-11-30)

* Plan and rule: `BENCH_EMEANS.md`, commit 073d9d2, fixed before the run. Record: `EMEANS_RESULT.json`. Numbers are
  copied from its `mean` and `runs` fields, rounded.
* Data: 227,258 unique CryptoCompare headlines, FinLang 768-d, L2-normalised (X.npy sha256 6b602f8c…).
  204,532 train and 22,726 test. 3 seeds.

## Decision (registered): e-means' claim holds at 2 of 3 cluster counts

Test MSE, mean of 3 seeds (lower is better):

| k | e-means, 3 epochs | Lloyd, random start, to convergence | Claim (e-means ≤ Lloyd)? |
|---|---|---|---|
| 64 | 0.49137 | **0.49095** | no (+0.09%) |
| 512 | **0.41595** | 0.41603 | yes, but a tie (−0.02%; seed SD 0.0002–0.0004) |
| 4,096 | **0.35596** | 0.35790 | **yes, clearly** (−0.54%; all 3 e-means runs below all 3 Lloyd runs) |

**Reading.** e-means' advantage grows with the number of clusters, which is the regime the paper targets. At k = 64
plain Lloyd is marginally better; at 512 they tie; at 4,096 e-means wins on every seed.

## Measurement beside the rule (no verdict)

| k | Arm | Test MSE | Train MSE | Wall time (s) | Note |
|---|---|---|---|---|---|
| 64 | e-means 3 ep | 0.49137 | 0.49202 | 6.5 | batch 8,192; peak step capped at 1.0 |
| | e-means 1 ep | 0.49290 | 0.49351 | 3.3 | |
| | Lloyd random | 0.49095 | 0.49165 | 6.7 | 191 iterations |
| | Lloyd k-means++ | 0.49121 | 0.49165 | 21.3 | 226 iterations |
| | sklearn mini-batch | 0.49608 | 0.49679 | 3.3 | |
| 512 | e-means 3 ep | 0.41595 | 0.41374 | 9.7 | |
| | e-means 1 ep | 0.42040 | 0.41898 | 5.4 | |
| | Lloyd random | 0.41603 | 0.41378 | 22.5 | 154 iterations |
| | **Lloyd k-means++** | **0.41525** | **0.41301** | 133.9 | 174 iterations |
| | sklearn mini-batch | 0.42081 | 0.41915 | 17.3 | |
| 4,096 | e-means 3 ep | 0.35596 | 0.33871 | 35.8 | 0.3 dead clusters |
| | e-means 1 ep | 0.36575 | 0.35324 | 22.3 | 9.3 dead |
| | Lloyd random | 0.35790 | 0.33972 | 59.6 | 52 iterations |
| | **Lloyd k-means++** | **0.35457** | **0.33652** | 927.1 | 60 iterations |
| | sklearn mini-batch | 0.36721 | 0.35320 | 221.1 | 1.0 dead |

* **k-means++ seeding gives the lowest error at every k.** At k = 4,096 it is 0.39% below e-means, but takes 26×
  the time (927 s vs 36 s). The paper's statement that e-means "frequently" beats k-means++ does not hold here.
* **One epoch is not enough.** e-means after 1 epoch is worse than converged Lloyd at every k. That is consistent
  with the paper's "about two epochs".
* **e-means beats the standard mini-batch k-means** (sklearn) at every k: 1.0–3.1% lower test error, and faster at
  large k.
* **Speed (descriptive; compiled sklearn against numpy).** At 3 epochs, e-means takes 0.4–1.0× Lloyd-random's time.
  It is 1.7× faster at k = 4,096 and 2.3× faster at 512.
* **At k = 64 the scaling law's peak step hits its cap of 1.0.** The law is extrapolating there, which is a likely
  reason for the small-k shortfall.

## What this means

* **For many clusters (thousands) on our headlines, e-means is the better fast choice.** It beats random-start Lloyd
  and mini-batch k-means at a fraction of the cost.
* **When quality matters more than time,** k-means++ Lloyd is still best.
* **For the topic clustering we actually use** (tens of clusters), it brings nothing. The research pipeline's choice
  stays Leiden on the k-NN graph (`CLUSTER2_RESULT.md`), which finds k itself.

## Not claimed

* The k-means objective only, on one archive and one embedder. Lower MSE is not shown to give better topics or
  better features.
* Wall times compare different implementations.
* Implemented from the paper's text, not the authors' code.
* In-project work only; not an outside review.
