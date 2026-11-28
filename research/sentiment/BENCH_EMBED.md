# Choosing a free local text model for the news and sentiment layer — benchmark plan (2026-11-28)

Owner's ruling (2026-11-28): local and free; find the best; consider FinBERT variants. This is a tool choice made
on public labelled text. It reads no price data, so it spends no sample and needs no lock. The metrics and the
decision rule are fixed here, before anything runs (`bench_embed.py`).

## Two roles, two tracks

* **E — geometry.** Embeddings for clustering and geometric features (dispersion, drift, novelty), truncated
  Matryoshka-style, then a non-linear projection (UMAP) and clustering (HDBSCAN).
* **S — scalar sentiment.** A calibrated bullish/bearish score per text, averaged daily.

The FinBERT family are sentiment classifiers, so they enter track S. They also enter E as mean-pooled encoders,
because FinMTEB found FinBERT a weak embedder: average 0.4205 and clustering 0.2833, against 0.6301 and 0.5725 for
bge-large-en-v1.5 (Tang–Yang 2025, Table 1, read directly). That is confirmed or refuted here, not assumed.

## Candidates (all free and local)

| Track | Model | Size | Matryoshka | Licence |
|---|---|---|---|---|
| E | nomic-ai/nomic-embed-text-v1.5 (prefix "classification: ") | 137M | yes | Apache-2.0 |
| E | mixedbread-ai/mxbai-embed-large-v1 | 335M | yes | Apache-2.0 |
| E | Snowflake/snowflake-arctic-embed-m-v1.5 | 109M | yes | Apache-2.0 |
| E | Qwen/Qwen3-Embedding-0.6B | 596M | yes | Apache-2.0 |
| E | BAAI/bge-base-en-v1.5 | 109M | no | MIT |
| E | BAAI/bge-large-en-v1.5 (FinMTEB's best small model) | 335M | no | MIT |
| E | FinLang/finance-embeddings-investopedia (finance-tuned bge) | 109M | no | CC-BY-NC-4.0 |
| E | mukaj/fin-mpnet-base (finance-tuned) | 109M | no | not stated |
| E, S | ProsusAI/finbert | 110M | no | CC-BY-NC-SA-4.0 |
| E, S | yiyanghkust/finbert-tone | 110M | no | not stated |
| E, S | ElKulako/cryptobert | 125M | no | MIT |

Not testable here: google/embeddinggemma-300m is gated, and this Mac holds no Hugging Face login. Fin-E5 (7B) is too
slow for a nightly CPU/MPS job.

## Data (public, labelled, MIT)

* **T:** zeroshot/twitter-financial-news-topic, 20 topics. A fixed sample of 6,000 rows, seed 20261128.
* **S:** zeroshot/twitter-financial-news-sentiment, bearish/bullish/neutral. Train split to fit the probes; the
  validation split to score them.
* **C:** ElKulako/stocktwits-crypto, crypto posts with labels. A fixed sample of 6,000.

  **CryptoBERT was trained on this dataset.** Its scores on C are in-sample and flagged; its fair test is S.

## Metrics (track E): native dimension, then 256, 128 and 64

Matryoshka models are truncated and re-normalised. Other models use PCA fitted on the same sample, so every model is
shown at the dimensions the pipeline uses.

* **E1 clustering:** k-means with k = 20 on T. V-measure (FinMTEB's metric) and NMI, mean over 5 seeds.
* **E2 the pipeline itself:** UMAP (10 components, 15 neighbours, min_dist 0, cosine, seed fixed), then HDBSCAN
  (min_cluster_size 30). V-measure on clustered points, plus the share clustered.
* **E3 linear probe:** standardised features, then logistic regression; macro-F1. Topic on T (5-fold); sentiment on S (train to validation);
  crypto on C (5-fold).
* **E4 throughput:** texts per second on this Mac, MPS, batch 64.

**Decision (E):** the best mean rank over E1, E2 and E3 at 256 dimensions. Ties go to throughput. Robustness, the
ratio E1@64 / E1@native, is reported; it enters the decision only if two models are within 0.01 of each other.

## Metrics (track S)

Each classifier's labels are mapped to bearish/neutral/bullish. Score = P(bullish) − P(bearish).

On S validation and on C:
* macro-F1 and accuracy;
* the AUC of the score for bullish against bearish.

**Baseline:** a logistic probe on the best E model. A dedicated classifier has to beat it to be worth running.

**Decision (S):** the best macro-F1 on S validation for equities news, and on C for crypto (CryptoBERT's in-sample
advantage disclosed). Separate scorers for the two are allowed.

## Not claimed

* Tweet-length texts only. Headlines are similar; long articles are not tested.
* A public label set is not the fund's objective. The choice is a tool, not evidence that sentiment predicts volatility.
  That is the later pre-registered study.
* Point-in-time caveat: every candidate was trained on text from after 2022. For **forward** stockpiled news that is
  harmless. For historical text it would leak hindsight (Point-in-Time Encoders for Earnings Calls, 2026, abstract
  read only).
