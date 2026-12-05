# Crypto headline geometry at intraday frequency (BTC, ETH): pre-registration — DRAFT (2026-12-05)

**Status: draft for the owner's sign-off. Not locked.** No price, return or volatility has been joined to any
headline. The only data read so far is the headline content check (`NEWS_CHECK.md`): counts, timestamps, sources and
a sample of titles. Research only: nothing under `fund/` changes and no desk reads this.

## 1. Question

Do headline embeddings, aggregated point in time per 15-minute candle, forecast BTC and ETH over the next 15 minutes,
1 hour, 4 hours and 1 day? Three representations of the same headlines are tested, in two stages:

* **Stage 1, news alone:** the news model against a model with no information (intercept only).
* **Stage 2, news on top of known features:** a market base M plus the news features, against M alone.

| | Representation | What it captures |
|---|---|---|
| **A1** | the 768-dimension FinLang vectors themselves | what is being written about, linearly |
| **A2** | a non-linear reduction (UMAP) of the same vectors | the same content on a curved low-dimensional map |
| **A3** | a Leiden cluster **state with memory**, and its extrinsic geometry and location | how the news is organised: how many topics, how concentrated, how fast they move, where the mass sits |

**What this is not.** The earlier project (`research/sentiment/`, branch `research/volforecast-20261128`) asked whether
the *tone* of daily headlines forecasts *daily volatility*, and found nothing (text-1, sent-1 in DATA_USE). This study
asks about *intraday returns and variance*, from the *content and organisation* of the news, not its tone.

## 2. Data (free; frozen at first use; sha256 manifests)

**News** (`research/crypto_news/news_load.py`; facts from `NEWS_CHECK.md`):

| Archive | Rows | Span | Timestamps | Licence | Role |
|---|---:|---|---|---|---|
| CryptoVision (Mendeley `wvjjxr8bxx` v2, raw file) | 188,431; 70,629 duplicate titles | 2017-08-17 – 2025-08-27 | seconds; CoinDesk and Cointelegraph rows rounded to the minute | CC BY 4.0 | **primary** |
| CryptoCompare feed (`maryamfakhari/crypto-news-coindesk-2020-2025`) | 229,172 | 2019-10-29 – 2025-02-01 | seconds | CC-BY-NC | replication (union) |
| CryptoPanic (`soheilrahsaz/cryptoNewsDataset`, commit a3cac04) | 248k (README) | 2017-09 – 2025-12-03 | seconds | CC0 | replication (union); **not yet extracted** (RAR) |
| katelabs (`katelabs/crypto-news-scored`) | 25,407 | 2026-02-01 – 2026-04-30 | published **and ingested** time | CC-BY-NC | sealed check with true availability times |

Facts checked before this plan, which shape it:

* **Why CryptoVision is primary.** It has six named outlets throughout, and its volume grows only about 1.5× from
  2019 to 2025 (0.33 to 0.62 headlines per candle). The CryptoCompare feed grows about tenfold, and its coin tags
  reveal how it was collected: **every** row in 2019–21 and 2025 is tagged ETH, against 36–41% in 2023–24. So its
  composition changes with the scraper's query. Geometry features (cluster sizes, dispersion) would move with that
  composition, not with the news.
* **News is sparse per candle.** In CryptoVision, 58–74% of 15-minute candles have no headline (2019–2025); for
  ETH-tagged headlines, 91–95%. So a per-candle clustering is impossible. Every representation carries memory over
  a longer window (§3), as the owner proposed.
* **Coin tags are not comparable across archives.** Primary features are therefore **market-wide** (all headlines).
  Coin-specific features are secondary. They come from one fixed rule on the title: `\b(bitcoin|btc)\b` and
  `\b(ethereum|ether|eth)\b`, case-insensitive.
* **Availability.** Only katelabs records when a headline became available. There, the lag after publication is
  3.4 / 11.8 / 15.3 / 27.4 minutes at the 10th / 50th / 90th / 99th percentiles, and never negative.
  * **Registered rule:** a headline is available at its publication time + L, with **L = 30 minutes (primary)**,
    which covers 99% of the measured lags. L = 15 and 60 minutes are secondary.
  * For katelabs, availability is its own `ingested_at`.
* **Survivorship.** All archives were scraped after the fact, so deleted articles are missing. This cannot be
  repaired, and it is disclosed.
* **Duplicates.** Exact duplicate titles (after whitespace normalisation, case-insensitive) are kept once, at their
  earliest availability time.

**Market** (Binance public data, `research/crypto_news/fetch_binance.py`; each zip checked against Binance's own
sha256 file):

* spot 1-minute klines, BTCUSDT and ETHUSDT, 2017-08-17 – 2026-10-31: open, high, low, close, volume, taker-buy volume;
* USD-M futures 5-minute metrics, from 2021-12: open interest, top-trader and account long/short ratios, taker
  long/short ratio;
* funding rates, from 2020-01 (Binance's monthly files start there).
* Binance changed its spot file timestamps from milliseconds to microseconds on 2025-01-01 (first microsecond file
  2025-01). The loader reads the unit from the magnitude, and a contract test covers the change.
* Coverage (`BINANCE_CHECK.md`): all 4,038 expected files are present and match Binance's checksums. Every month
  from 2022 has at least 99% of its minutes. The 33 gaps over 5 minutes are exchange outages, all before 2022; the
  longest is 2018-02-08/09, about 33 hours. **Rule:** a forecast whose target window contains a missing minute is
  dropped from scoring, and the count is reported.

## 3. Representations (all frozen on the development window; all point in time)

**Candle and information set.** UTC 15-minute candles; t is the candle's close. The information at t is every
headline with availability ≤ t. **Embedding:** FinLang/finance-embeddings-investopedia, 768 dimensions, title only,
L2-normalised. This is the embedder chosen on fresh data in `BENCH_RESULT.md`. Recency weights everywhere are
w_i(t) = 2^(−(t − a_i)/h), where a_i is availability and h a half-life.

### A1: raw vectors with memory
* For each half-life h ∈ {1 h, 6 h, 24 h}:
  * the weighted mean vector m_h(t) = Σ w_i x_i / Σ w_i;
  * the intensity n_h(t) = Σ w_i.
* The shock m_1h − m_24h.
* Features: 3 × 768 + 768 + 3. With no headline in a window, the mean is the last available value and the intensity
  goes to 0.
* Model: ridge.

### A2: non-linear reduction
* UMAP: cosine, 15 neighbours, min_dist 0, **d = 10**.
  * It is fitted once, on a seeded sample of 100,000 development-window headlines (fewer if fewer exist), and then
    frozen.
  * New headlines are placed with `transform`.
* The same memory as A1 in the 10-dimension map: weighted mean and weighted variance per dimension, at each
  half-life.
* PCA-10 on the same sample is the linear control. It tells whether the non-linearity is what matters.
* Models: ridge and gradient-boosted trees.

### A3: cluster state with memory (the owner's design, 2026-12-05)
Two timescales. A slow **state**, refit on a long window, is the memory. The **flow** of each candle is read against
that state.

**The state S(τ),** refit every 6 hours at τ ∈ {00, 06, 12, 18 UTC}:
* It contains the headlines available in [τ − W, τ), with **W = 7 days (primary)**, and recency weights at h_s = 48 h.
  W = 30 days is secondary.
* Clustering: Leiden (RBConfiguration, resolution 1) on the symmetrised 15-nearest-neighbour cosine graph, seed
  20261205. This is the method adopted in `CLUSTER2_RESULT.md`.
* Cluster identities are not stable between refits. So every feature is **invariant to labels**, or uses a
  Hungarian match of centroids with cosine ≥ 0.8.

**Extrinsic geometry and location of the state.** All are recency-weighted and computed at τ:

| # | Feature | Meaning |
|---|---|---|
| G1 | exp(entropy of cluster masses) | effective number of topics |
| G2 | Herfindahl index of masses | concentration of attention |
| G3 | mass-weighted mean (1 − cos to own centroid) | spread within topics |
| G4 | mean and minimum centroid-to-centroid distance | separation of topics |
| G5 | G4 mean / G3 | how distinct the topics are |
| G6 | participation ratio of the weighted covariance | effective dimension of the news |
| G7 | 1 − cos(global centroid at τ, at τ − 24 h) | drift of the news's location |
| G8 | mass in clusters with no match at τ − 24 h; mass lost | topic births and deaths |
| G9 | mass-weighted drift of matched centroids | how fast topics move |
| G10 | 24 h growth of the largest cluster's mass | concentration velocity |
| G11 | the global centroid projected on 5 frozen PCA axes (fitted on development headlines) | where the news is |

**The flow F(t)** for each candle, from the headlines that arrived since the last state, as exponentially weighted
means at h ∈ {1 h, 6 h}:
* intensity;
* novelty share: the share of headlines farther from every centroid than the development window's 95th percentile
  of assigned distances;
* attention shift: the KL divergence of the flow's cluster distribution from the state's mass distribution;
* inflow to the largest cluster;
* the mean distance of new headlines to the global centroid.

**Per candle.** The state features are carried forward from the last refit, by an as-of join with no look-ahead.
The flow features are computed at every candle. All A3 features are standardised by their trailing 90-day mean and
standard deviation, so level drift in archive volume does not enter.

**Models:** ridge and gradient-boosted trees, on about 30 features.

## 4. Targets and the market base

**Entry and targets.**
* A forecast at t is traded at the open of the first 1-minute bar after t. There is no further delay beyond L.
* Horizons H ∈ {15 min, 1 h, 4 h, 1 day}.
* Return targets: the log return of BTC; the log return of ETH; and, secondary, ETH minus β·BTC, with β over the
  trailing 30 days.
* Variance target: the sum of squared 1-minute returns over H.

**Market base M** (stage 2). Fitted with the same machinery and the same refits:
* lagged returns over 15 min, 1 h, 4 h and 1 day;
* HAR terms of realised variance (1 h, 1 day, 1 week);
* log volume relative to its 30-day mean;
* taker-buy share;
* hour-of-day and weekday;
* **M+ (secondary, from 2022):** funding rate, change in open interest, long/short ratios. Futures metrics start in
  2021-12, so they cannot be developed on 2018–21.

## 5. Samples, tests and verdicts

| Window | Span | Use |
|---|---|---|
| Development (open) | 2018-01-01 – 2021-12-31 | every choice: hyper-parameter grids, UMAP and PCA fits, novelty threshold |
| **Validation (one locked read)** | **2022-01-01 – 2024-12-31** | the primary tests |
| **Sealed (one locked read, survivors only)** | 2025-01-01 – 2025-08-27 (CryptoVision), and katelabs 2026-02 – 2026-04 | sign only |

**Earlier reads of these windows** (disclosed; DATA_USE rows text-1 and sent-1):
* 2022–24 crypto headlines were read once, for daily volatility from tone.
* Binance prices for 2022 – 2026-11 were read for daily volatility forecasts.
* No intraday return or variance hypothesis from headline content has been read on any window.

**Fitting.** Expanding window, refit monthly. Hyper-parameters come from fixed grids, chosen on development only:
* ridge penalty, 10^−2 … 10^5;
* trees: depth ∈ {3, 5}, learning rate 0.05, rounds by time-series validation, floor 50.

Fixed before the read is the scikit-learn early-stopping defect noted in `quant_trials/NOTES.log`: the internal
holdout is switched off explicitly.

**Primary tests (m = 3; Holm at α = 0.05).** One per representation:
* stage 2 (M + A_k against M);
* BTC log return, H = 1 hour, L = 30 min, trees for A2 and A3 and ridge for A1;
* Clark–West test for nested forecasts, with Newey–West HAC at lag H.

A representation **passes validation** if all four of these hold:
1. Holm p ≤ 0.05;
2. out-of-sample R² of M + A_k above that of M;
3. the gain has the right sign in at least 2 of 2022, 2023 and 2024;
4. a sign strategy on the stage-2 forecast, one unit long or short, makes money net of 5 bp per side, and does not
   lose at 10 bp.

A passing representation goes to the sealed read, where the sign of the R² gain and the net result at 5 bp must hold
in both 2025 and katelabs.

**Secondary (measurement; Holm within each family of representation × target × stage):**
* every horizon;
* ETH and the ETH residual;
* the variance target (QLIKE ratio against M, Diebold–Mariano HAC);
* stage 1 (news alone);
* L = 15 and 60 minutes;
* W = 30 days;
* UMAP d ∈ {5, 20};
* the PCA-10 control;
* the CryptoCompare and CryptoPanic union archive;
* M+.

**Power (stated before the read).**
* Validation has about 26,000 non-overlapping hours.
* A 1-hour gain is detectable at 80% power if the correlation of the forecast increment with returns is about
  0.017, which is an R² gain of about 0.0003.
* An economically useful edge is bigger than that, so a null here is informative. A pass at that size would still
  need the cost check.

**Diagnostic.** The Bonferroni p over the programme's count of reads, as family E did.

## 6. Guard and lock

* **Contract tests on real fixtures** (`fund/tests` convention, CLAUDE.md rule 12):
  * no headline with availability after t enters any feature at t; a mutation that uses publication time fails it;
  * the state at τ uses no headline at or after τ;
  * the Binance timestamp unit change in 2025;
  * the duplicate rule keeps the earliest availability.
* **Inspection before the read** (rule 11): 20 random states, each with the top 5 titles of its 5 largest clusters,
  checked to see that the clusters are topics.
* **The read** runs only after a lock file is committed and pushed, recording the commit, the data manifests and
  this plan's hash. Results are saved and committed before any gate exits non-zero.

## 7. Not claimed
* Publication times are the outlets' and the scrapers'. Except for katelabs, they are not checked against a
  point-in-time feed. L = 30 minutes is a guard, not a measurement.
* No market impact or funding cost is modelled beyond the per-side cost.
* In-project work only; not an outside review.

## 8. Open for the owner before lock
1. Primary archive: CryptoVision (stable composition) as proposed, or the union of all archives (denser, but its
   composition shifts).
2. The state window W = 7 days and refit every 6 hours. The alternative is a rolling refit each candle, which costs
   about 24× the compute.
3. Primary horizon: 1 hour.
4. Costs: 5 bp per side (futures taker); 10 bp as stress.
