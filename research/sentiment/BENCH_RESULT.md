# Free local text models: benchmark result (2026-11-28)

Plan and decision rule: `BENCH_EMBED.md` (fixed before the run). Numbers are copied from `BENCH_RESULT.json`. The
benchmark used public labelled text only: twitter-financial-news topic (20 classes, 6,000 rows) and sentiment
(train → validation), and StockTwits-crypto (6,000 rows). Device: Apple MPS.

Environments:
* nine models ran in `requirements-nlp.txt` (transformers 5.24);
* nomic-embed-text-v1.5 and finbert-tone ran in `requirements-nlp4.txt` (transformers 4.46), because their code
  does not load under transformers 5.

## Track E — embeddings for geometry (all at 256 dimensions)

| Model | Texts/s | k-means V | UMAP→HDBSCAN V (share clustered) | Topic F1 | Sentiment F1 | Crypto F1 | 64-dim robustness | Mean rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **FinLang/finance-embeddings-investopedia** | 315 | 0.440 | 0.529 (0.69) | 0.736 | 0.779 | 0.425 | 0.98 | **3.2** |
| mukaj/fin-mpnet-base | 294 | **0.449** | 0.539 (0.65) | 0.722 | 0.777 | 0.430 | 0.99 | **3.2** |
| BAAI/bge-large-en-v1.5 | 96 | 0.396 | 0.517 (0.67) | 0.730 | 0.779 | 0.441 | 0.98 | 3.8 |
| nomic-embed-text-v1.5 | 203 | 0.404 | **0.565** (0.58) | 0.722 | 0.751 | 0.438 | 0.87 | 4.4 |
| BAAI/bge-base-en-v1.5 | 320 | 0.413 | 0.538 (0.60) | 0.716 | 0.770 | 0.435 | 1.00 | 4.4 |
| mxbai-embed-large-v1 | 118 | 0.395 | 0.529 (0.59) | 0.713 | 0.761 | 0.440 | 0.80 | 5.6 |
| snowflake-arctic-embed-m-v1.5 | 328 | 0.415 | 0.484 (0.65) | 0.721 | 0.733 | 0.414 | 0.78 | 7.0 |
| Qwen3-Embedding-0.6B | 54 | 0.397 | 0.511 (0.57) | 0.713 | 0.751 | 0.420 | 0.87 | 7.2 |
| ProsusAI/finbert (mean-pooled) | 197 | 0.314 | 0.465 (0.67) | 0.682 | 0.757 | 0.407 | 1.03 | 8.8 |
| ElKulako/cryptobert (mean-pooled) | 196 | 0.273 | 0.075 (1.00) | 0.573 | 0.673 | 0.689† | 0.95 | 8.8 |
| yiyanghkust/finbert-tone (mean-pooled) | 192 | 0.261 | 0.082 (1.00) | 0.628 | 0.761 | 0.393 | 0.99 | 9.6 |

† CryptoBERT was trained on StockTwits-crypto.

**Decision (registered rule).** FinLang and fin-mpnet tie on mean rank (3.2). The tie goes to throughput, so
**FinLang/finance-embeddings-investopedia** is chosen; fin-mpnet-base is the runner-up.
* No confidence intervals were computed. The gap between the two is within what one sample of 6,000 can separate.
* Licence: FinLang is CC-BY-NC-4.0, fine for this research. If a permissive licence is ever needed, bge-base-en-v1.5
  (MIT; rank 4.4; the fastest of the strong models) is the fallback.

What the table shows:
* The two **finance-tuned** embedders lead, as FinMTEB found for domain adaptation.
* FinBERT-family models are **weak embedders**, as FinMTEB reported. On the pipeline, CryptoBERT and FinBERT-tone
  collapse to near-single clusters (V 0.08, everything "clustered").
* For these models, a PCA to 64 dimensions keeps 98–100% of the 256-dimension clustering score. Native Matryoshka
  truncation to 64 keeps only 78–87% (mxbai, arctic, Qwen3, nomic). Matryoshka is not needed for the geometry.

## Track S — scalar sentiment score (P(bullish) − P(bearish))

| Scorer | Financial news macro-F1 / accuracy / AUC bull vs bear | Crypto (StockTwits) macro-F1 / accuracy / AUC |
|---|---|---|
| ProsusAI/finbert | 0.668 / 0.725 / **0.925** | 0.264 / 0.374 / 0.651 |
| yiyanghkust/finbert-tone | 0.661 / **0.748** / **0.925** | 0.277 / 0.383 / 0.581 |
| ElKulako/cryptobert | 0.366 / 0.603 / 0.716 | 0.705 / 0.705 / 0.995 † |
| FinLang embedding + linear probe (baseline) | **0.779** macro-F1 | 0.425 macro-F1 (5-fold) |

**Decision (registered rule).**
* **Equities and general financial news: the FinLang embedding plus a linear probe** (0.779 macro-F1). It beats
  both FinBERT variants (0.668 and 0.661), so under the rule a dedicated classifier is not worth running for the
  three-class label.
  * The probe was fitted on the same news-tweet distribution it is scored on; the FinBERTs were trained elsewhere
    (PhraseBank, analyst reports).
  * For a **continuous** bullish-minus-bearish score, the FinBERTs separate bullish from bearish very well
    (AUC 0.925). That is the quantity a daily sentiment average uses.
  * So FinBERT-tone (AUC 0.925, best accuracy 0.748) is kept as the **second registered scalar proxy**, not
    discarded.
* **Crypto: CryptoBERT** (0.705 macro-F1) under the rule, with its in-sample advantage disclosed.
  * It was trained on these posts, and its out-of-domain score on financial news is poor (0.366).
  * Our collector stores *news headlines*, not social posts, so the FinLang probe is carried as the second crypto
    proxy and the volatility study decides between them.

## Not claimed

* This ranks tools on public labels. It is not evidence that any sentiment or geometry feature predicts volatility.
  That is the later pre-registered study.
* Texts are tweets and posts; long articles were not tested.
* EmbeddingGemma (gated) was not tested.
* The StockTwits sample comes from the file's first 200,000 rows.
* The benchmark sample (seed 20261128) is one draw; no resampling intervals.
