# Crypto headline geometry at intraday frequency (BTC, ETH): pre-registration — DRAFT (2026-12-05)

**Status: draft with the owner's decisions of 2026-12-05 (§8). Not locked.**
* It is locked after the implementation and the development pass (§6), before any validation or sealed number exists.
* No price, return or volatility has been joined to any headline. What has been read so far:
  * the headline content checks (`NEWS_CHECK.md`): counts, timestamps, sources, samples of titles, and the
    cross-archive timestamp comparison;
  * the market coverage check (`BINANCE_CHECK.md`): minutes present, gaps.
* Research only: nothing under `fund/` changes and no desk reads this.

## 1. Question

Do headline embeddings, aggregated point in time per 15-minute candle, forecast BTC and ETH over the next 15 minutes,
1 hour, 4 hours and 1 day? Four representations of the same headlines are tested, in two stages:

* **Stage 1, news alone:** the news model against a model with no information (intercept only).
* **Stage 2, news on top of known features:** a market base M plus the news features, against M alone.

| | Representation | What it captures |
|---|---|---|
| **A1** | the 768-dimension FinLang vectors, with memory | what is being written about, linearly |
| **A2** | a non-linear reduction (UMAP) of the same vectors, with memory | the same content on a curved low-dimensional map |
| **A3-loose** | a Leiden cluster **state** refit every 6 hours on 7 days of headlines, read against each candle's flow | how the news is organised: topics, concentration, movement, location |
| **A3-tight** | the same state, refit at every candle | the same, with no staleness between refits |

**What this is not.** The earlier project (`research/sentiment/`, branch `research/volforecast-20261128`) asked whether
the *tone* of daily headlines forecasts *daily volatility*, and found nothing (text-1, sent-1 in DATA_USE). This study
asks about *intraday returns and variance*, from the *content and organisation* of the news, not its tone.

## 2. Data (free; frozen at first use; sha256 manifests; private Hub store)

### News (`research/crypto_news/news_load.py`; facts from `NEWS_CHECK.md`)

| Archive | Rows used | Span | Timestamps | Licence |
|---|---:|---|---|---|
| CryptoVision (Mendeley `wvjjxr8bxx` v2, raw file) | 159,771 (cryptopanic.com rows excluded) | 2017-08 – 2025-08-27 | seconds; CoinDesk and Cointelegraph rounded to the minute | CC BY 4.0 |
| CryptoCompare feed (`maryamfakhari/crypto-news-coindesk-2020-2025`) | 229,172 | 2019-10-29 – 2025-02-01 | seconds | CC-BY-NC |
| CryptoPanic (`soheilrahsaz/cryptoNewsDataset`, commit a3cac04, joined CSV) | 122,458 (social posts excluded) | 2017-09 – 2025-12-03 | seconds, naive, **checked UTC** | CC0 |
| katelabs (`katelabs/crypto-news-scored`) | 25,407 | 2026-02-01 – 2026-04-30 | published **and ingested** | CC-BY-NC |

**Primary archive: the union of all four (owner, 2026-12-05).** Exact duplicate titles (lower-cased,
whitespace-normalised) are kept once, at their earliest availability. Near duplicates are removed as described in §3.

Unique titles in the union, by year of availability:

| | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (katelabs) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CryptoCompare | 1,587 | 10,189 | 11,508 | 21,472 | 40,260 | 107,807 | 3,913 | — |
| CryptoPanic | 380 | 381 | 8,027 | 13,884 | 22,767 | 37,189 | 33,991 | — |
| CryptoVision | 3,253 | 5,497 | 15,437 | 16,896 | 16,307 | 19,998 | 13,891 | — |
| **Total (per 15-min candle)** | 5,220 (0.15) | 16,067 (0.46) | 34,972 (1.00) | 52,252 (1.49) | 79,334 (2.26) | 164,994 (4.71) | 51,795 (1.48) | 25,407 |

Facts checked before this plan, which shape it:

* **CryptoPanic's times are UTC.** Of 6,548 titles it shares with outlet-stamped rows in CryptoVision, 6,308 agree
  to the second. Other outlets agree with each other at offset 0: CoinDesk, Cointelegraph, Decrypt, Blockworks,
  cryptonews.
* **CryptoVision's own cryptopanic.com rows are stamped 6 hours late** (366 of 418 matches). They are excluded, by
  URL domain, and CryptoPanic's own rows replace them.
* **CryptoPanic is half social posts.** 122,774 rows are twitter.com or reddit.com: 62–79% of the rows in 2020–23,
  and none in 2024–25. Posts are not news, so they are excluded by `sourceDomain`. This is the registered rule.
* **The union's composition changes.**
  * Before 2020 the union is too thin (515 titles in 2018). Hence the windows in §5.
  * The CryptoCompare feed was collected by query: **every** row in 2019–21 and 2025 carries the ETH tag, against
    36–41% in 2023–24.
  * Its 2024 volume (108k) is 2.7 times its 2023 volume.
  * Mitigations:
    * all A3 features and the intensities are standardised by their trailing 90 days;
    * the near-duplicate rule removes rewrites;
    * a secondary run uses the union **without** the CryptoCompare feed.
* **News is sparse per candle.** In 2020–21, 0.5–1.0 unique headlines per candle. A per-candle clustering is
  impossible. Every representation carries memory over a longer window (§3), as the owner proposed.
* **Coin tags are not comparable across archives.** Primary features are **market-wide**. Coin-specific features are
  secondary and come from one fixed rule on the title: `\b(bitcoin|btc)\b` and `\b(ethereum|ether|eth)\b`,
  case-insensitive.
* **Availability.** Only katelabs records when a headline became available. There, the lag after publication is
  3.4 / 11.8 / 15.3 / 27.4 minutes at the 10th / 50th / 90th / 99th percentiles, and never negative.
  * **Registered rule:** a headline is available at its publication time + L, with **L = 30 minutes (primary)**,
    which covers 99% of the measured lags. L = 15 and 60 minutes are secondary.
  * For katelabs, availability is its own `ingested_at`.
* **Survivorship.** All archives were scraped after the fact, so deleted articles are missing. This cannot be
  repaired, and it is disclosed.

### Market (Binance public data, `research/crypto_news/fetch_binance.py`)

* spot 1-minute klines, BTCUSDT and ETHUSDT, 2017-08-17 – 2026-10-31: open, high, low, close, volume, taker-buy volume;
* USD-M futures 5-minute metrics, from 2021-12: open interest, top-trader and account long/short ratios, taker
  long/short ratio;
* funding rates, from 2020-01 (Binance's monthly files start there).
* Every zip is checked against Binance's own sha256 file.
* Binance changed its spot file timestamps from milliseconds to microseconds on 2025-01-01 (first microsecond file
  2025-01). The loader reads the unit from the magnitude, and a contract test covers the change.
* Coverage (`BINANCE_CHECK.md`): all 4,038 expected files are present and match. Every month from 2022 has at least
  99% of its minutes. The 33 gaps over 5 minutes are exchange outages, all before 2022.
  * **Rule:** a forecast whose target window contains a missing minute is dropped from scoring, and the count is
    reported.

**Store.** The data are in the private dataset `apollonas/fund-research-store`, as `crypto_news_raw`,
`crypto_binance` and `crypto_news_emb`. Their revisions are recorded in `STORE.json`.

## 3. Representations (all frozen on the development window; all point in time)

**Candle and information set.** UTC 15-minute candles; t is the candle's close. The information at t is every kept
headline with availability ≤ t. **Embedding:** FinLang/finance-embeddings-investopedia, 768 dimensions, title only,
at most 64 tokens, L2-normalised. This is the embedder chosen on fresh data in `BENCH_RESULT.md`. Recency weights
everywhere are w_i(t) = 2^(−(t − a_i)/h), where a_i is availability and h a half-life.

**Near duplicates (owner, 2026-12-05).**
* A headline is a near duplicate if **any** headline available strictly earlier, within the previous 24 hours, has
  cosine similarity ≥ θ with it (`stream.sim_prev`). Headlines with the same availability do not see each other.
  * Comparing against any earlier headline, not only kept ones, makes the rule independent of processing order.
* Near duplicates enter no representation except the echo feature below.
* **θ is fixed on the development window by reading, before the lock:**
  * 40 seeded pairs are drawn in each band [0.86, 0.88), [0.88, 0.90) … [0.98, 1.00];
  * θ is the lowest band edge at which at least 36 of 40 pairs report the same event.
  * The pairs and the judgement are saved in `DEDUP_CHECK.md`, and θ is written into this plan as a dated
    amendment.
* **Echo.** The share of near duplicates among all headlines in the window, as an exponentially weighted mean at
  1 h and 6 h. It is a flow feature of A3 and an extra feature of A1 and A2. The live-fund post-mortem found that
  recycled news behaves differently.

### A1: raw vectors with memory
* For each half-life h ∈ {1 h, 6 h, 24 h}:
  * the weighted mean vector m_h(t) = Σ w_i x_i / Σ w_i;
  * the intensity n_h(t) = Σ w_i.
* The shock m_1h − m_24h, and the echo share.
* Features: 3 × 768 + 768 + 3 + 2. With no headline in a window, the mean is the last available value and the
  intensity goes to 0.
* Model: ridge.

### A2: non-linear reduction
* UMAP: cosine, 15 neighbours, min_dist 0, **d = 10**.
  * It is fitted once, on a seeded sample of 100,000 kept development headlines (all of them if fewer), and then
    frozen.
  * New headlines are placed with `transform`.
* The same memory as A1 in the 10-dimension map: weighted mean and weighted variance per dimension, at each
  half-life; plus intensities and echo.
* PCA-10 on the same sample is the linear control. It tells whether the non-linearity is what matters.
* Models: ridge and gradient-boosted trees.

### A3: cluster state with memory (the owner's design, 2026-12-05)
Two timescales. A slow **state**, fitted on a long window, is the memory. The **flow** of each candle is read
against that state.

**The state S(τ).**
* It contains the kept headlines available in [τ − W, τ), with recency weights at h_s = 48 h.
* Clustering: Leiden (RBConfiguration, resolution 1) on the symmetrised 15-nearest-neighbour cosine graph, seed
  20261205. This is the method adopted in `CLUSTER2_RESULT.md`.
* Refit cadence:
  * **A3-loose:** W = 7 days, refit at τ ∈ {00, 06, 12, 18 UTC}. Between refits, new headlines are assigned to the
    nearest weighted centroid.
  * **A3-tight:** W = 7 days, refit at every candle (τ = t).
  * Secondary: W = 30 days, loose only (the tight version would cost about 50 times as much).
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

**The flow F(t)** for each candle, from the headlines that arrived in the candle, as exponentially weighted means at
h ∈ {1 h, 6 h}:
* intensity;
* echo share;
* novelty share: the share of headlines farther from every centroid than the development window's 95th percentile
  of assigned distances;
* attention surprise: the mean −log(mass) of the cluster each new headline is assigned to. This is the
  cross-entropy of the flow under the state's mass distribution: label-invariant, and equal to the KL divergence
  plus the flow's own entropy;
* inflow to the largest cluster;
* the mean distance of new headlines to the global centroid.

**Per candle.** The state features are carried forward from the last refit, by an as-of join with no look-ahead.
The flow features are computed at every candle. All A3 features are standardised by their trailing 90-day mean and
standard deviation, so level drift in archive volume does not enter.

**Models:** ridge and gradient-boosted trees, on about 35 features.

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
  2021-12, so they cannot be developed on 2020–21.

## 5. Samples, tests and verdicts

| Window | Span | Use |
|---|---|---|
| Development (open) | 2020-01-01 – 2021-12-31 | every choice: θ, hyper-parameter grids, UMAP and PCA fits, novelty threshold |
| **Validation (one locked read)** | **2022-01-01 – 2024-12-31** | the primary tests |
| **Sealed (one locked read, survivors only)** | 2025-01-01 – 2025-12-03 (union), and katelabs 2026-02-01 – 2026-04-30 | sign only |

**Earlier reads of these windows** (disclosed; DATA_USE rows text-1 and sent-1):
* 2022–24 crypto headlines from the CryptoCompare feed and Yahoo were read once, for daily volatility from tone.
* Binance prices for 2022 – 2026-11 were read for daily volatility forecasts.
* No intraday return or variance hypothesis from headline content has been read on any window. CryptoVision,
  CryptoPanic and katelabs have never been read against any market data in this programme.

**Fitting.** Expanding window from 2020-01-01, refit monthly. Hyper-parameters come from fixed grids, chosen on
development only:
* ridge penalty, 10^−2 … 10^5;
* trees: depth ∈ {3, 5}, learning rate 0.05, rounds by time-series validation, floor 50.

Fixed before the read is the scikit-learn early-stopping defect noted in `quant_trials/NOTES.log`: the internal
holdout is switched off explicitly.

**Primary family (owner, 2026-12-05: several horizons; m = 16; Holm at α = 0.05).**
* 4 representations (A1, A2, A3-loose, A3-tight) × 4 horizons (15 min, 1 h, 4 h, 1 day).
* Each: stage 2 (M + A_k against M), BTC log return, L = 30 min, ridge for A1 and trees for A2 and A3.
* Clark–West test for nested forecasts, with Newey–West HAC at lag H.

A cell **passes validation** if all four of these hold:
1. Holm p ≤ 0.05;
2. out-of-sample R² of M + A_k above that of M;
3. the gain has the right sign in at least 2 of 2022, 2023 and 2024;
4. a sign strategy on the stage-2 forecast, one unit long or short and rebalanced every H, makes money net of
   **5 bp per side**, and does not lose at **10 bp** (owner, 2026-12-05).

A passing cell goes to the sealed read, where the sign of the R² gain and the net result at 5 bp must hold in both
2025 and katelabs.

**Secondary (measurement; Holm within each family of representation × target × stage):**
* ETH and the ETH residual;
* the variance target (QLIKE ratio against M, Diebold–Mariano HAC);
* stage 1 (news alone);
* L = 15 and 60 minutes;
* W = 30 days;
* UMAP d ∈ {5, 20};
* the PCA-10 control;
* the union without CryptoCompare;
* CryptoVision alone;
* M+.

**Power (stated before the read).**
* Validation has about 105,000 candles: about 26,000 non-overlapping hours, but only 1,096 non-overlapping days.
* With Holm over 16 tests, the smallest p must be below about 0.0031.
* At 80% power that needs a correlation of the forecast increment with returns of about
  (2.74 + 0.84)/√N_eff:
  * about 0.022 at 1 hour (an R² gain of about 0.0005);
  * about 0.011 at 15 minutes;
  * about 0.11 at 1 day.
* So the 1-day cells can find only large effects. A null there is weak evidence. The intraday cells are well
  powered.

**Diagnostic.** The Bonferroni p over the programme's count of reads, as family E did.

## 6. Guard and lock

* **Contract tests on real fixtures** (`fund/tests` convention, CLAUDE.md rule 12):
  * no headline with availability after t enters any feature at t; a mutation that uses publication time fails it;
  * the state at τ uses no headline at or after τ;
  * the near-duplicate rule uses only earlier headlines, and keeps the earliest;
  * the Binance timestamp unit change in 2025;
  * the CryptoPanic exclusion rules.
* **Inspection before the read** (rule 11):
  * 20 random states, each with the top 5 titles of its 5 largest clusters, checked to see that the clusters are
    topics;
  * the near-duplicate pairs (`DEDUP_CHECK.md`).
* **Development pass.** Implementation checks and every registered choice, on 2020–21 only. No validation-window
  target is computed.
* **The read** runs only after a lock file is committed and pushed, recording the commit, the data store revisions
  and this plan's hash. Results are saved and committed before any gate exits non-zero.

## 7. Not claimed
* Publication times are the outlets' and the scrapers'. Except for katelabs, they are not checked against a
  point-in-time feed. L = 30 minutes is a guard, not a measurement.
* No market impact or funding cost is modelled beyond the per-side cost.
* In-project work only; not an outside review.

## 8. Owner decisions (2026-12-05)
1. **Primary archive:** the union of all archives, with near duplicates removed by cosine similarity within a day.
2. **Refit:** both a loose refit (every 6 hours) and a tight refit (every candle).
3. **Horizons:** all four horizons are in the primary family.
4. **Costs:** 5 bp per side, with 10 bp as the stress cost.
5. **Embedder:** FinLang 768. **Coins:** BTC and ETH. **Fastest horizon:** 15 minutes. **Store:** fund-research-store.

## 9. Dated amendments (development pass, before the lock; no market data read)

**A1 (2026-12-05): near duplicates need the same numbers; θ = 0.94.**
* *Round 1, as registered* (`DEDUP_CHECK.md`). 280 seeded pairs were read. No band reached 36 of 40, and precision
  falls at the top: 17 of 40 in [0.98, 1.00), against 36 of 40 in [0.88, 0.90). The failure class is recurring
  columns whose titles differ only in a date or a name, which FinLang places at cosine ≥ 0.98:
  * "Market Analysis Report (18 Oct 2021)" against "(19 Oct 2021)";
  * "Bitcoin News Roundup for May 20, 2020" against "May 21";
  * dated price analyses;
  * "Most Influential 2021: <name>" and "Top Blockchain University: <name>".

  Under the rule as written, θ = 1.00, which means no removal at all.
* *Amendment.* A headline is a near duplicate if an earlier headline within the previous 24 hours has cosine ≥ θ
  **and the same set of numbers in its title** (`stream.numkey`):
  * '1,000' = '1000' and '2.0' = '2';
  * a token that is not a single number, such as '3.1.2', is compared as written.

  Everything else in §3 is unchanged: the strictly-earlier window, the bands, and 36 of 40. Contract test:
  `test_near_duplicates_need_the_same_numbers`, which fails without the guard.
* *Round 2* (`DEDUP_CHECK_R2.md`). A fresh seed, 20261206, read from the top band down:

  | Band | Same event (of 40) |
  |---|---:|
  | [0.98, 1.00) | 40 |
  | [0.96, 0.98) | 37 |
  | [0.94, 0.96) | 37 |
  | [0.92, 0.94) | 34 |

  The bands below [0.92, 0.94) cannot change θ, so they were not read. **θ = 0.94.** At this θ, 1.23% of development
  headlines are near duplicates.
* *Residual error at θ.* The named list series ("Most Influential 2021", "Top Blockchain University") are still
  flagged: 6 of the 80 pairs read in [0.94, 0.98). They carry little content, and the error is disclosed.
* *Reader.* Claude, in session, with the criterion written into `DEDUP_JUDGED*.json`. The owner may re-read the pairs
  before the lock.
* *Owner's review (2026-12-06):* "Accept deduplication". θ = 0.94 with the numbers guard stands for the lock.

**A2 (2026-12-05): implementation details, fixed before any model is scored** (`build.py`, `evaluate.py`,
`dev_models.py`). No market outcome has been examined.
* *Maps (A2 representation).* PCA-10, UMAP-10, UMAP-5 and UMAP-20 are fitted on all 50,410 kept development
  headlines (fewer than 100,000), seed 20261205; hashes are in `DEV_REDUCE.json`.
  * Every headline, the fitting sample included, is placed with the frozen map's `transform`, in calendar-month
    batches, oldest first. UMAP's transform moves each new point against the fixed training map only, so a
    headline's coordinates carry no information from other new headlines.
  * G11 uses the first 5 PCA-10 axes.
* *A3 state runs.*
  * Fitted on the grid that starts 120 days before the scored window (warm-up for the trailing 90-day z and the
    24 h lags), and cached.
  * The novelty flag is set afterwards from the stored distance to the nearest centroid.
  * One BLAS thread per worker (operational only).
* *Novelty threshold.* q95 of the development flow's distance to the nearest centroid, per cadence
  (`DEV_STATE.json`): loose 0.574267; tight as recorded there.
* *A3 features.* 17 state features (G1–G11, with G4 and G8 as two each) plus 12 flow features (intensity, novelty
  share, surprise, inflow to the top cluster, distance to the global centroid, at 1 h and 6 h; and the echo share
  at 1 h and 6 h). All are z-scored by their trailing 90 days, with at least 30 days present.
* *A1 and A2 intensities.* log(1 + Σw), z-scored the same way. The weighted means are not z-scored.
* *Fitting.*
  * Expanding window; refit at the first candle of each calendar month. A training row t is used only once its
    target has ended (t + H ≤ refit time). Rows with any missing feature are not used.
  * Ridge: features standardised on the training rows; unpenalised intercept; the penalty α applies to the
    **mean** squared error, so the objective is (1/n)‖y − Xβ‖² + α‖β‖². Grid α ∈ {10⁻², …, 10⁵}.
  * Trees: LightGBM, depth d ∈ {3, 5} with 2^d − 1 leaves, learning rate 0.05, min_child_samples 500, no row or
    column subsampling, deterministic, one thread (see the note below). Rounds ∈ {50, 100, 200, 400, 800}; the number of rounds is a
    grid choice on the development window. There is no early stopping and no internal holdout.
  * *Note (2026-12-05, operational only).* The first development run used 4 threads. Sharing 4 cores with the
    embedding job, one fit took 207 s at 4 threads and 2.6 s at 1 thread, with bit-identical forecasts
    (`deterministic=True`). That run was stopped before any table was written and restarted at one thread; its
    forecasts would have been the same. `test_tree_threads_do_not_change_forecasts` checks the equality.
* *Development scoring.*
  * Training from 2020-01-01; forecasts for 2021-01 to 2021-12 from monthly refits.
  * For each horizon, all models are scored on the common rows where the target, M and every representation are
    defined.
  * The chosen hyper-parameter minimises out-of-sample MSE, separately for M with ridge, M with trees, and each
    M + A_k.
  * The hyper-parameters of a primary cell are reused in its secondary analyses: ETH, the residual, stage 1, L,
    W and the archive subsets.
* *Validation rows.* For each horizon, the rows where the target, M and all four primary representations are
  defined. The same rows are used for every cell of that horizon.
* *Sign strategy.*
  * One unit long or short on the sign of the stage-2 forecast, held H, rebalanced every H.
  * The net mean return per period is averaged over the H phase offsets, so no start time is chosen.
  * Costs: 5 bp per side on each change of position, so a flip costs two sides, and the first entry costs one.
  * *Note (2026-12-05, found in the development pass).* Steps are in time on the 15-minute grid; a candle without
    a forecast (outside the common rows) is flat. The first implementation stepped through the common rows, so
    each of their 14 gaps in 2021 shifted the phases. Fixed before the table was committed; the sign figures moved
    by at most 1.7 × 10⁻⁵ and nothing else changed. `test_sign_pnl_steps_through_time_not_rows`.

**A3 (2026-12-05): development pass results, before the lock** (`DEV_MODELS.md`, `.json`; `dev_placebo/`). Only
development data (2020–21) has been read; no validation-window target exists.
* *Values fixed by the development pass.* θ = 0.94 (A1). Novelty q95: loose 0.574267, tight 0.57391
  (`DEV_STATE.json`). Map hashes: `DEV_REDUCE.json`.
* *Chosen hyper-parameters, primary cells and their benchmarks* (minimum 2021 MSE; every other cell is in
  `DEV_MODELS.json`):

  | horizon | M, ridge α | A1, ridge α | M, trees | A2-umap10, trees | A3-loose, trees | A3-tight, trees |
  |---|---:|---:|---|---|---|---|
  | 15 min | 1 | 10 | depth 3, 50 | depth 3, 50 | depth 3, 50 | depth 3, 50 |
  | 1 h | 1 | 100 | depth 3, 50 | depth 3, 50 | depth 3, 50 | depth 3, 50 |
  | 4 h | 1 | 100 | depth 3, 50 | depth 3, 50 | depth 3, 50 | depth 3, 50 |
  | 1 day | 10 | 100 | depth 3, 50 | depth 3, 50 | depth 3, 50 | depth 3, 50 |

* *Observations, recorded before any decision on them.*
  1. **The rounds floor binds in every tree cell.** All 28 tree cells chose 50 rounds, the lowest in the grid; in
     every cell the 2021 MSE rises with the number of rounds, and depth 3 beats depth 5 in all but two. The tree
     benchmark M overfits at long horizons: 2021 R² −0.0039 at 4 h and −0.034 at 1 day, against +0.0022 and
     −0.0029 for M with ridge.
  2. **The tree test is not specific to headline content** (`dev_placebo/DEV_PLACEBO.md`). The real news features
     shifted by 365 days, which breaks their alignment with returns, beat M with trees about as strongly as the
     aligned ones (A3-loose: CW t 2.88 at 4 h and 2.66 at 1 day). Gaussian noise columns do not do this, so the
     route is persistence: trees split the training rows by period. A tree cell could meet conditions 1 and 2 of
     §5 without any headline information.
  3. **Long-horizon forecasts lean long** (2020–21 drift). Share of 2021 rows with a long position: at 1 day, M with
     ridge 100% and A3 with ridge (secondary) 100%; the primary cells 71–83%. At 4 h, the primary cells 65–86%.
     Condition 4 of §5 therefore carries part of the market's drift, not only the forecast's information.
* *Open: the owner's decision before the lock.* Observation 2 bears on the primary tests of 12 of the 16 cells.
  Until the owner decides, no lock is proposed for those cells.

**A4 (2026-12-06): the owner's answer to A3 observation 2, before the lock.** The owner, 2026-12-06: "Do all 3",
i.e. all three answers proposed on 2026-12-05 (placebo condition; ridge everywhere; the registered test reported).
Written before the development reruns it calls for, and before any validation-window target exists.
1. **Placebo condition (answer 1).**
   * *Condition 5 of §5*, for every primary cell: the cell's validation R² gain over its M,
     R²(M + A_k) − R²(M), exceeds the gain of each of four placebos M + S_j(A_k), j = 1, …, 4.
   * S_j shifts the cell's news features circularly by 52·j weeks over all rows from 2020-01-01 to 2024-12-31,
     so time of day and weekday are kept and only the alignment with returns is broken
     (`evaluate.placebo_shift`).
   * Each placebo is fitted exactly like its cell: the same model and chosen hyper-parameters, refits, training
     start and rows. Without any alignment effect, the aligned features beat all four with probability of about
     1/5; this is a filter on top of Holm, not a test of its own.
   * The sealed read is unchanged (no placebo there).
   * *Tree rounds.* The grid becomes {10, 20, 50, 100, 200, 400, 800} (floor lowered from 50 to 10, because the
     floor bound in every tree cell). Every tree cell is chosen again on 2020–21 by the same minimum-MSE rule; the
     rerun is recorded as `DEV_MODELS_A4.json` / `.md`. Ridge choices are unchanged (`DEV_MODELS.json`).
2. **Ridge everywhere (answer 2).**
   * The primary family adds ridge for A2-umap10, A3-loose and A3-tight at every horizon, each against M with
     ridge.
   * The family therefore has **28 cells**: A1 with ridge, and A2-umap10, A3-loose and A3-tight each with trees
     and with ridge, at 4 horizons. Holm over m = 28 at α = 0.05; conditions 1–5 apply to every cell.
   * Before the lock, the placebo is run on the development window for all 28 cells (shifts of 26, 52 and 78
     weeks over 2020–21; `DEV_PLACEBO_A4.md`). It is a diagnostic: it changes no choice.
3. **The registered test, reported (answer 3).**
   * The verdict of §5 as registered on 2026-12-05 is computed and reported in its own table: 16 cells, the A3
     choices (tree rounds floor 50), conditions 1–4, Holm over 16. Each cell's four placebo gains are shown
     beside it.
   * It is a record, not the decision. Only the A4 family decides which cells go to the sealed read.
4. **Power (restated for m = 28).**
   * The smallest p must be below about 0.0018 (one-sided z ≈ 2.91).
   * At 80% power, the correlation of the forecast increment with returns must be about (2.91 + 0.84)/√N_eff:
     about 0.023 at 1 hour, 0.012 at 15 minutes and 0.11 at 1 day.
   * Condition 5 lowers power further by an amount not computed here.
5. *Note (2026-12-06, before any rerun).* In the circular shift, rows within 52·j weeks of the start wrap with a
   period of the span rounded down to whole weeks, so the wrapped rows also keep their weekday (2020–21 is not a
   whole number of weeks; found by `test_placebo_shift_keeps_time_of_day_and_weekday`).

**A5 (2026-12-06): the A4 development reruns, before the lock** (`DEV_MODELS_A4.md`, `.json`; `DEV_PLACEBO_A4.md`,
`.json`). Only development data (2020–21, scored 2021) has been read; no validation-window target exists. These are
results of the rules A4 fixed; nothing in A4 is changed by them.
* *Tree choices of the A4 family* (minimum 2021 MSE on the grid from 10 rounds; depth, rounds):

  | horizon | M, trees | A2-umap10, trees | A3-loose, trees | A3-tight, trees |
  |---|---|---|---|---|
  | 15 min | 5, 20 | 5, 20 | 5, 20 | 3, 20 |
  | 1 h | 3, 20 | 3, 20 | 3, 20 | 5, 10 |
  | 4 h | 3, 10 | 5, 10 | 3, 10 | 3, 10 |
  | 1 day | 3, 10 | 5, 10 | 3, 10 | 3, 10 |

  Ridge choices are those of `DEV_MODELS.json` (the ridge rows of the rerun are identical). For the cells A4 adds,
  at 15 min / 1 h / 4 h / 1 day: A2-umap10 α 1 / 1 / 1 / 10; A3-loose 1 / 1 / 10 / 100; A3-tight 1 / 1 / 10 / 10⁵.
* *Observations, recorded before the lock.*
  1. **The new floor still binds in 14 of 28 tree cells**, 12 of them at 4 h and 1 day. From 20 rounds on, the 2021
     MSE does not fall as rounds are added in 53 of 56 (cell, depth) paths. The grid is A4's and is not changed
     again. The tree benchmark M improves at long horizons (2021 R² −0.00014 at 4 h and −0.0077 at 1 day, against
     −0.0039 and −0.034 with the old floor) and is still below M with ridge (+0.0022 and −0.0029).
  2. **The placebo route is still open for A3 with trees; ridge does not show it.** Of the 84 placebo fits (28 cells
     × shifts of 26, 52 and 78 weeks), Clark–West t ≥ 1.645 in 10, ≥ 2.33 in 2, ≥ 2.91 in none.
     * Ridge: 3 of 48 at ≥ 1.645 (largest 1.81), none at ≥ 2.33.
     * Trees: 7 of 36 at ≥ 1.645 and 2 at ≥ 2.33 (largest 2.79). All seven are A3 at 4 h and 1 day (7 of those
       12 fits).
     * The placebos of one cell share the cell's features and returns, so these counts are a reading, not a test of
       size.
  3. **Condition 5 does what it was written for on this window.** The aligned features beat all three placebos in
     7 of 28 cells, about the 1 in 4 expected by chance with three placebos. The only aligned cell with CW t above
     1.645 (A3-loose with trees at 1 day, t 2.05) is beaten by its own 78-week placebo (gain 0.0133 against
     0.0085), so it would fail condition 5.
  4. **1-day A3-tight with ridge chose α = 10⁵.** At that penalty its forecast barely moves: the aligned features
     and all three placebos give the same gain (−0.00046), so condition 5, which asks for a strictly larger gain,
     cannot hold. This is the choice the rule makes; it is not changed.
* *Dry run of `read.py` on 2020–21 (2026-12-06; `READ_dry.md`, `.json`, which record the code's sha256).* The same
  code as the validation read, on the development window (scored 2021, placebo shifts 26 / 52 / 78 weeks).
  1. **It reproduces the development pass.** Trees are identical in every cell. The streamed ridge
     (`evaluate.ridge_stream`) agrees with the in-memory ridge to 6e-14 relative. Clark–West t agrees to 2e-13 and
     the sign figures are identical, in both tables. The gate passed (2021: 34,560 kept headlines, 98.8% of the
     unique titles).
  2. **The first dry run found a difference, now removed** (`dry/READ_dry_1_float32cast.md`). It differed for
     A2-umap10 with trees at 4 h and 1 day (up to 3.7%), because `read.py` cast A1 and A2 to float32, while the
     development pass kept five float64 columns. The cast is removed. Forecast caches are keyed on the code.
  3. **On this window the registered test passes one cell, and condition 5 stops it.** A3-loose with trees at
     1 day (the A3 choice, 50 rounds) meets conditions 1–4: CW t 3.03, Holm p 0.019 over 16, sign +5.1 bp at 5 bp
     and +2.2 bp at 10 bp. Two of its three placebos gain more than it does (0.0249 and 0.0377, against 0.0142).
     The A4 family passes no cell. This is the window the choices were made on, so it is not evidence about news;
     it shows the registered test passing a cell that its own placebos beat.
  4. Runtime 27 minutes. The validation read is estimated at about 15–16 hours, most of it the tight state over
     2019-09 – 2024-12.

**A6 (2026-12-06): the secondary analyses, defined before any of them is coded or run; a correction to §4.** The
owner, 2026-12-06: "Accept deduplication. Plan and execute the secondary analysis per your recommendation (all with
stat rigor and depth)". The recommendation: the secondaries that reuse the primary features are read with the
primary family under one lock (lock 1); those that need new state runs or new data are defined here and read under
a second lock (lock 2). Written before any secondary model is fitted on any window and before any validation-window
target exists.
1. **Correction to §4 (M+).** Binance USD-M futures metrics start on **2020-09-01 for BTCUSDT** (2021-12-01 for
   ETHUSDT), not 2021-12. The earlier date was an unchecked assumption in `fetch_binance.py`, repeated in §4
   (`FUTURES_CHECK.md`; store `crypto_binance` cf0e8ec9). M+ is therefore developed on 2020-09-01 – 2021-12-31
   (scored 2021) and trained from 2020-09-01 in validation.
2. **Rules for every secondary family.**
   * *Measurement only.* No secondary cell goes to the sealed read, and no secondary result changes a primary
     choice or verdict.
   * *Families and Holm.* The families are listed below. Holm at α = 0.05 within each family; no correction across
     families. Each report states the number of families and of secondary tests, and the Bonferroni threshold over
     all of them (0.05 / N), as a diagnostic.
   * *Conditions.* Conditions 1–5 of §5 and A4 are computed for every cell where they are defined, with the same
     four placebos (news features moved by 52·j weeks, j = 1…4, over 2020-01-01 – 2024-12-31). A cell "meets all
     conditions" when every defined condition holds.
   * *Rows.* Per family and horizon: the candles where the family's target, its benchmark features and every
     representation of the family are defined. The same rows for every cell, benchmark and placebo of that family
     and horizon.
   * *Machinery.* As in A2 and A4: expanding window from 2020-01-01 (M+: 2020-09-01), refit at each month start,
     training rows only where the target has ended by the refit time, ridge (streamed) and one-thread trees.
   * *Hyper-parameters* come from the development window only. Where a family needs new choices, they are made on
     2020–21 (scored 2021) by the registered rule (minimum of the family's loss over the ridge grid 10⁻² … 10⁵ and
     the A4 tree grid) and recorded in `DEV_SECONDARY.json` / `.md` before the lock.
3. **Lock 1: read with the primary family (2022–24).** The seven cell types of A4 are: A1 with ridge; A2-umap10,
   A3-loose and A3-tight each with trees and with ridge.
   * **S1, news alone (stage 1), BTC: 28 cells** (seven cell types × four horizons). The forecast uses A_k alone,
     without M. The benchmark is the prevailing mean, the training-row mean of the target at each refit
     (Campbell and Thompson 2008, cited, not re-read here); A_k alone nests it. Clark–West with HAC lag H; gain is
     R² (vs a zero forecast) of A_k minus that of the prevailing mean; sign strategy on the stage-1 forecast;
     placebos are the shifted A_k alone. New hyper-parameter choices on 2020–21 (minimum 2021 MSE).
   * **S2, ETH: 28 cells.** Target: the ETH log return, defined as for BTC (entry to entry). Benchmark M_ETH: the
     base of §4 built from ETH's own candles. Cells M_ETH + A_k against M_ETH. Hyper-parameters: the BTC choices of
     the same cell (A4, `DEV_MODELS_A4.json` / `DEV_MODELS.json`); no new choice.
   * **S3, the ETH residual: 28 cells.** Target e = y_ETH − β_t·y_BTC over the same horizon. β_t is the OLS slope,
     with intercept, of ETH on BTC 15-minute log returns over the 2,880 candles ending at t, with at least 2,000
     complete pairs (else missing). Benchmark M_res: the BTC and ETH bases side by side (calendar columns once).
     Hyper-parameters: the BTC choices of the same cell. Sign strategy: one unit long or short the residual
     portfolio (ETH against β_t BTC, β_t fixed at entry), cost per side c·(1 + |β_t|) per unit of turnover.
   * **S4, the other maps: three families of 8 cells** (UMAP-5, UMAP-20, PCA-10; each with trees and with ridge, at
     four horizons), M + A2-map against M, BTC. Hyper-parameters: `DEV_MODELS.json` (ridge) and
     `DEV_MODELS_A4.json` (trees). **S4c, the non-linearity contrast: 8 tests**, UMAP-10 against PCA-10 with the
     same model and horizon: Diebold–Mariano on the difference of squared errors, HAC lag H, two-sided, Holm over 8.
     This is the test §3 asks of the PCA control.
   * **S5, variance: 28 cells.** Target: log realised variance over (t, t + H] (`market.targets`; RV ≤ 0 is
     missing). The models fit log RV; the variance forecast is h = exp(f)·s, where s is the mean of exp(residual)
     over the training rows of that refit (Duan's smearing, 1983; cited, not re-read). Loss: QLIKE(RV, h) =
     RV/h − log(RV/h) − 1, which ranks forecasts consistently when RV is a noisy proxy (Patton 2011; cited, not
     re-read). Cells M + A_k against M. Test: one-sided Diebold–Mariano on QLIKE(M) − QLIKE(M + A_k), HAC lag H.
     Between nested models this test is conservative under the null (Clark and McCracken 2001; cited, not
     re-read): a rejection is not overstated, power is lower. Gain: 1 − mean QLIKE(M + A_k) / mean QLIKE(M).
     Conditions 1, 2 (gain > 0), 3 (gain > 0 in at least 2 of 3 years) and 5 (gain above each placebo's gain);
     condition 4 is not defined. New hyper-parameter choices on 2020–21 (minimum 2021 mean QLIKE, smearing
     included), for M and for each cell type.
   * Lock 1 has 8 secondary families and 144 secondary tests.
4. **Lock 2: defined now, coded after the lock-1 read, read under a second lock.** The code for these families
   will be written after lock-1 results exist; only the definitions below bind it, and any change is a dated
   amendment that says when it was written. The five cell types here are A1 with ridge, A2-umap10 with trees and
   with ridge, and A3-loose with trees and with ridge; A3-tight is left out (about 13 hours of state per variant).
   Hyper-parameters are the A4 choices of the same cell unless stated.
   * **L = 15 and L = 60 minutes: two families of 20 cells.** The stream is rebuilt with that delay; θ, the maps,
     the G11 axes and the novelty thresholds are those of L = 30.
   * **W = 30 days: one family of 8 cells** (A3-loose with trees and with ridge). The novelty threshold is
     recomputed on 2020–21 for W = 30 by the rule of §3; hyper-parameters are chosen on 2020–21 by the registered
     rule.
   * **The union without CryptoCompare, and CryptoVision alone: two families of 20 cells.** Near duplicates are
     recomputed within the subset by the rule of §3 (θ = 0.94); the maps, axes and novelty thresholds are those of
     the union.
   * **M+ (BTC).** M+ is M plus, as of t: the change in log open interest over 1 h, 4 h and 1 day; log open-interest
     value relative to its 30-day mean; the logs of the two top-trader ratios and of the account long/short
     ratio; the log of the 1-hour mean of the taker long/short volume ratio; the last settled funding rate and
     the mean of the last three. A metrics row stamped s is used at t only if s ≤ t − 5 min; a funding settlement
     only if its time is ≤ t. Exact duplicate rows are dropped; blank or non-positive values are missing and are
     carried forward at most one hour. Families: M+ against M (trees and ridge, four horizons: 8 cells), and
     M+ + A_k against M+ (seven cell types: 28 cells). Both trained from 2020-09-01; hyper-parameters chosen on
     2020-09-01 – 2021-12-31 (scored 2021) by the registered rule.
   * Lock 2 has 7 families and 124 tests.
5. **Before lock 1.** Contract tests on fixtures, each shown to fail on a planted fault: β and the residual use
   only candles ending at or before t; the residual sign strategy charges both legs; smearing and QLIKE; the
   direction of the Diebold–Mariano statistic; the prevailing mean trains only on ended targets. Then the
   development choices for S1 and S5, and a dry run of the whole lock-1 read on 2020–21, inspected against the
   development forecasts.

**A7 (2026-12-06): how the lock-1 secondaries are implemented, their development choices, and the dry run; written
before any validation-window target exists.** Nothing here changes a definition of A6; items 1–3 state where the
code is more specific than A6's text.
1. **S3 cost, as implemented.** Each period of the sign strategy holds pos units of ETH against −pos·β units of BTC,
   with β the value at the period's entry. The cost is c·|Δpos| on the ETH leg plus c·|Δ(pos·β)| on the BTC leg.
   Entering or leaving from flat therefore costs c·(1 + |β|), as A6 says. Holding the same sign over consecutive
   periods also pays c·|Δβ| for re-hedging the BTC leg, which A6 did not mention. Where β is missing the position
   is flat (`evaluate.sign_pnl(hedge=…)`; `test_hedged_sign_strategy_charges_both_legs`).
2. **Rows and benchmarks.** The registered table keeps conditions 1–4 and has no placebos (A4.3). S4c reads the
   UMAP-10 forecasts of the primary family and the PCA-10 forecasts of S4 PCA-10, on the rows where the BTC target, M
   and both maps are defined; its only defined condition is condition 1 (Holm over 8 on the two-sided p), and the
   report gives the direction. S1's benchmark is the prevailing mean, which needs no hyper-parameter. S5's benchmark
   M uses the S5 choice for M (A6 §3: choices "for M and for each cell type").
3. **Engineering that does not change a forecast.** Each forecast is a job computed once, in a pool of four
   one-thread workers, and cached under a directory keyed on the code. The tight state run saves each chunk as it
   finishes and resumes from them; a chunk's result does not depend on where chunks are cut
   (`test_state_checkpoints_resume_to_the_same_result`).
4. **Contract tests and the mutation check** (CLAUDE.md rule 12; A6 §5). New tests in `test_crypto_news.py`:
   * β and the residual use only candles ending at or before t;
   * the hedged sign strategy charges both legs;
   * smearing and QLIKE;
   * the direction of the Diebold–Mariano statistic, and the purge in the prevailing mean;
   * per-dtype rows and placebo row maps equal the plain frames;
   * the read's families, jobs and rows;
   * every kind of forecast job, computed on synthetic data;
   * the whole read end to end on synthetic data (one horizon), with a planted signal that passes exactly its own
     two primary cells, and a feature gap whose placebo image is scored, which fails the gate;
   * the state run resumes to the same result.

   `mutation_check.py` plants 26 faults; each must make its test fail with the expected exception. All 26 are
   caught. 23 fail an assertion. Three fail another way, which is the failure the read itself would show:
   * a placebo row map that ignores missing rows: a LinAlgError (NaN rows enter the cross-products);
   * a stage-1 job looked up as a benchmark: a KeyError;
   * every family scored on the primary rows: the read's own quality gate (forecasts missing on scored rows).

   Two faults in the harness were found and fixed on the way.
   * It let the test module keep the original `state` module, so the two state mutations failed for an unrelated
     reason (a PicklingError). It now replaces every loaded reference to the module, and counts only the expected
     exception.
   * It let the read's own exit (SystemExit, raised by the quality gate) stop the harness instead of counting it.
5. **Development choices for S1 and S5** (`DEV_SECONDARY.json`, `.md`; 100 minutes). Read before any validation
   target exists. Two consequences of the registered rule are recorded here so that the read is not read wrongly:
   * *S1.* Every tree cell chose (3, 10), the smallest of the grid. Nine of the 16 ridge cells chose α = 10⁵, the
     largest. Such a forecast is the prevailing mean in all but name: on 2021, in all nine, it differs from it by
     at most 3.7e-7 (under 1e-5 of the target's sd), and it is long in 100% of candles. For such a cell the gain is
     about 0, condition 5 cannot hold (the placebos give the same forecast), and the sign strategy is buy-and-hold
     in the sign of the training mean, so condition 4 there measures the market's drift, not news.
   * *S5.* Several choices sit at an edge of the grid: 800 rounds (the most) for M and the three tree cells at
     15 min, and α = 0.01 (the least) for M at 15 min and for A3 with ridge at 15 min, 1 h and 4 h. M + A1 with ridge
     cannot reproduce M at any penalty, because the penalty shrinks M's coefficients with A1's: at 15 min the best
     grid point's mean QLIKE is 1.15 times M's. Smearing behaves as intended: for M, mean RV/h is 0.99–1.05 on 2021.
6. **Dry run of the whole lock-1 read on 2020–21** (`READ_dry.md`, `.json`; code sha256 c841f29c…; 708 forecasts in
   55 minutes on four workers). Scored 2021, placebo shifts 26 / 52 / 78 weeks. Inspected for content (rule 11).
   * *The first attempt stopped at its first S1 job*, before anything was scored: the stage-1 marker was looked up as
     a benchmark. It is fixed, and the two read tests of item 4 that run the read itself were added.
   * *It reproduces the development pass wherever one exists.* 142 forecasts have a development counterpart. The 72
     tree forecasts are identical; the ridge forecasts agree to 6.0e-14 (returns) and 1.9e-13 (log variance),
     relative. The primary family's aligned and placebo gains agree with `dev_placebo` to 4.4e-16. Every S1 and S5
     cell has the R², Clark–West t, QLIKE ratio, Diebold–Mariano t and row count of `DEV_SECONDARY.json`.
   * *ETH and the residual have no development counterpart; their content was checked.*
     * β over 2021: median 1.04, 1–99% 0.79–1.27, defined on every candle. It equals a direct OLS fit at 40 random
       candles to 2.0e-14.
     * The residual carries 28–38% of ETH's variance, by horizon. Its correlation with the BTC return is −0.08 to
       0.02; ETH's own is 0.79–0.85.
     * M_ETH differs from M in every non-calendar column.
     * The S3 sign figures equal a hedged recomputation exactly, and differ from the unhedged one.
   * *Rows and gate.* Every family keeps at least 97.1% of the 35,039 candles (the primary rows at 1 day: 34,030).
     The gate passed (2021: 34,560 kept headlines). None of the seven representations has a gap on 2020–21. A
     placebo forecast must exist on every scored row, so a gap in 2022–24 whose placebo image is a scored candle
     would fail the gate, after the records are saved.
   * *What it shows on this window.* This is the window the choices were made on, so it is not evidence. No cell of
     the primary family or of any secondary family meets all its conditions. The registered table again passes only
     A3-loose with trees at 1 day, the cell its own placebos beat (A5).
   * *Runtime.* The validation read is estimated at about 19–21 hours: about 13 for the tight state over
     2019-09 – 2024-12, and about six times the dry run's forecasting.

**A8 (2026-12-07): lock 2 compares each cell with its benchmark fitted with the cell's own hyper-parameters. Written
after the lock-1 read, before any lock-2 code is written and before any lock-2 model is fitted on any window.** The
owner, 2026-12-07: "Option 1, amend lock 2 and proceed". The reason comes from lock-1 outcomes, which this amendment
therefore follows rather than precedes. In `RESULTS_lock1.md` and `POSTHOC_shrink.json` (exploratory, not
registered), the ridge penalty also shrinks the benchmark's coefficients. Of the seven Holm-significant lock-1 ridge
cells whose penalty exceeds their benchmark's, six gain no more than the benchmark fitted alone at the cell's penalty.
No lock-1 verdict changes; no lock-2 outcome exists.
1. **The decision comparison.** In every lock-2 family, a cell X + A_k (X is M or M+) is compared with X fitted with
   the same model and the same hyper-parameters as the cell: the same α for ridge, the same depth and rounds for
   trees. In the family M+ against M, M is fitted with the M+ cell's hyper-parameters. Conditions 1–3 are computed
   against this benchmark. Conditions 4 and 5 do not depend on the benchmark (condition 5 compares the cell with each
   placebo, both against the same benchmark), so they are as in A6.
2. **The A6 comparison is kept as a record.** Every cell also reports its gain, Clark–West statistic, p and Holm p
   (within the family) against the benchmark at the benchmark's own choice, as in lock 1. It decides nothing.
3. **Everything else is A6 §2, §4 and §5.** That covers families and cell types, hyper-parameter sources (the
   choices made on 2020–21 for W = 30 and M+ use the cell's own loss, as registered), rows, the four placebos, Holm
   within each family and the Bonferroni diagnostic over 124 tests. It also covers the quality gate and the order of
   work: development choices and contract tests, then a dry run inspected for content, then lock 2, then the
   validation read. Where the code is more specific than A6, the next amendment says so before lock 2.

**A9 (2026-12-07): how lock 2 is implemented, its development choices, and the dry run; written before lock 2 and
before any lock-2 model is scored on 2022–24.** Nothing here changes a definition of A6 §4 or A8.
* Items 1–6 state where the code is more specific than their text.
* Item 7 makes A6 §2's row rule explicit for placebos, after the first dry run showed where it binds.
* Item 8 records input files parsed past the allowed end.
* Item 9 corrects A8, and item 10 adds a record that decides nothing.
* Items 11–14 record the choice-file check, the tests, the development choices and the dry run.
1. **M+ as implemented** (`mplus.py`; files chosen from the manifest by typed path).
   * *Point in time.* Every metrics quantity at t is read at x = t − 5 min on the 5-minute grid, so a row stamped
     s enters at the first candle close t ≥ s + 5 min. The funding columns at t use settlements with time ≤ t.
   * *Cleaning.* Exact duplicate rows are dropped. Duplicate stamps with different values, and stamps off the
     5-minute grid, are an `input_defect`. A stamp absent from the file is a missing value.
   * *Carry-forward.* A missing value takes the last valid value of at most 12 stamps (one hour) before it. The
     changes in log open interest over 1 h, 4 h and 1 day are differences of carried-forward values at x and at
     x − h.
   * *Means.* The 30-day mean of the open-interest value is over the valid values of the 8,640 stamps ending at x,
     and needs at least 4,320 of them (15 days). The 1-hour taker mean is over the valid values of the 12 stamps
     ending at x, and is missing when none is valid.
   * *Funding is signed.* A negative funding rate is a real value, so A6's non-positive rule applies to the six
     metrics columns and not to the funding rate. A blank rate is missing.
   * *A data artefact the rule keeps.* On 2021-05-22 the open interest is constant at 26,167.781 from 00:00 to
     04:20, zero from 04:25 to 05:10, then rises from 2,772 at 05:15 to 28,197 at 05:40 (the real file is the
     fixture `fixtures/futures/BTCUSDT-metrics-2021-05-22.csv`; `FUTURES_CHECK.md` counts the zeros). The zeros are
     missing; the ramp is positive, so it is used, and the one-hour change at 05:30 is −0.92. It is left as it is:
     the rule was fixed before it was seen, and it is in the development window.
2. **Archive subsets.** The subset is chosen by the typed `archive` field before exact duplicates are dropped, so an
   exact copy of a CryptoCompare title in CryptoVision is CryptoVision's own headline in the subset (A6 says this
   of near duplicates only).
3. **The state window.** W reaches the state run through `build.state_run`, `build.a3_frame` and
   `build.build_news`. The state cache key gains `_W30` only when W ≠ 7, so lock-1 keys are unchanged.
4. **Training starts and benchmarks.** M is trained from 2020-01-01. In M+ against M, both M and M+ are trained
   from 2020-09-01 (A6 §4: "both trained from 2020-09-01"); M+ + A_k and M+ also from 2020-09-01. A8's decision
   benchmark is X with the cell's own hyper-parameters. The A6 record benchmark is:
   * M at M's A4 choice for L = 15, L = 60, W = 30 and the two subsets;
   * M from 2020-09-01 at M's A4 choice for M+ against M (that choice was made with M trained from 2020-01-01);
   * M+ at M+'s own development choice for M+ + A_k.
5. **Condition 5 for M+ against M.** The placebos move news features; this family has none, so condition 5 is not
   defined there (A6 §2: conditions are computed where they are defined). Its cells meet all conditions with
   conditions 1–4.
6. **Order of work and the quality gate** (`read2.py`).
   * The news variants (L = 30 for M+ + A_k, L = 15, L = 60, the two subsets, W = 30) are built and forecast one at
     a time, because one A1 matrix is about 2.2 GB. Benchmarks and M+ against M are forecast first.
   * The gate fails if any of these holds:
     * at some horizon, candles with a target and M are under 95% of the window's candles;
     * at some horizon, a family's rows at t are under 94% of the candles;
     * at some horizon, a family's scored rows are under 99% of their expected count (item 7);
     * a forecast is missing on a scored row;
     * a variant's kept headlines in a scored year are under 80% of the expected count.
   * Expected counts: the §2 table for the union streams (L = 15, L = 30, L = 60, W = 30), and `DEV_LOCK2.json` for
     the subsets.
   * *How the counts are dated.* §2 counts unique titles by year of publication; `DEV_LOCK2.json` counts them by
     year of availability (L = 30). The two differ by at most 2 titles a year (union 2021: 34,971 by availability,
     34,972 by publication). Both were reproduced exactly from the archives by their own rule.
   * The development script counted titles for 2019–2026. These are counts only, as in §2's table, which already
     reports 2025 and 2026. No headline content and no market data from 2025–26 was read.
   * Order: lock check, then the choice files (new, item 11), then the inputs; compute; write `READ2_<mode>.json` and
     `.md`; in validation mode commit and push them; then the gate, which exits non-zero if it fails.
7. **Scored rows and placebo images.** A6 §2 scores every cell, benchmark and placebo of a family on the same
   rows. Lock 1 took the rows where the target, the benchmark and the family's representations are defined at t. Every
   placebo image of those rows was defined (its gate found no missing forecast), so that rule was enough there.
   * *What the first lock-2 dry run showed.* The gate failed for the two subsets only. All 40 failures were "a
     forecast is missing on a scored row": 5 cells × 4 horizons for each of the CryptoCompare-free stream and
     CryptoVision. At t, both subsets have 34,674 rows of 35,039 candles at 1 h in 2021. But they cover parts of 2020
     thinly, and the placebo images move 2021 rows into those parts. There a subset's features are undefined: A1 and
     A2 need a headline within about the last 30 hours, and A3 needs 30 nodes in its window. The read wrote its records,
     then stopped at its gate, as designed. The dry run is on 2021, the development window.
   * *The rule as implemented* (`read2.family_rows`). A family's scored rows are the candles where the target, the
     benchmark's features and each representation are defined at t **and at each placebo image** (EV.placebo_index on
     the read's grid, at every registered shift). Families without placebos keep lock 1's rule.
   * *Expected rows* (CLAUDE.md rule 3). The scored rows of the subsets are checked against
     `EXPECTED_ROWS_lock2.json`, which `checks/expected_rows_lock2.py` computes with the read's own builder, masks and
     row rule. It reads the subsets' headlines and features, and only whether the BTC target and M are defined at each
     candle: no return, no forecast, no score. Every other family's scored rows are checked against its own rows at t.
     Both checks need at least 99%.
   * *Counts.* Rows at 1 h, scored / at t:

     | mode | CryptoCompare-free | CryptoVision |
     |---|---:|---:|
     | dry (2021; shifts 26, 52, 78 weeks) | 34,192 / 34,674 | 20,028 / 34,674 |
     | validation (2022–24; shifts 52, 104, 156, 208 weeks) | 104,464 / 105,187 | 82,576 / 105,187 |

     All four horizons are in the file. In 2022–24 the subsets' rows at t are lock 1's primary rows (105,187 at
     1 h). CryptoVision's cells are scored on 78.5% of them, which lowers their power. The rows are fixed by coverage
     before any lock-2 model is scored. The validation counts were computed under lock 1's committed lock (end
     2024-12-31), which already allowed reading 2022–24; the script reads no return, forecast or score.
8. **Files opened past the allowed end.** The futures loaders (`futures_check.metrics`, `.funding`, called by
   `mplus.load`) parse every file in the store, through November 2026 for metrics and October 2026 for funding. They
   check only that the expected columns exist, then `mplus.load` drops every row after the guard's allowed end before
   cleaning. The spot loader has worked the same way since lock 1. `binance_load.klines` parses every monthly file
   and drops duplicate time stamps; `market.candles` keeps only candles up to the end, and `market.targets` drops every
   target that ends after it. No value after the allowed end enters a feature, a target, a score or a printed line.
   This is recorded because the guard's text says "nothing after the development window is computed", and parsing
   a file is reading it.
9. **A correction to A8.** A8 says that six of the seven lock-1 ridge cells gain no more than the benchmark fitted
   at the cell's penalty. The count is five of seven (`RESULTS_lock1.md`, corrected in a57afb59). The decision rule
   of A8 does not depend on the count.
10. **A directional record (decides nothing).** After the lock-1 read the owner asked how often the long/short calls
   are right and whether they beat a coin flip given what was known. The exploratory answers on lock-1 outputs are
   in `POSTHOC_direction.md` and `POSTHOC_regimes.md` (not registered; no verdict rests on them; no lock-2 choice
   uses them). Every lock-2 cell now also records (`evaluate.direction`):
   * the hit rate (sign of the forecast = sign of the return; returns of exactly 0 left out);
   * the hit rate expected if the calls were unrelated to the outcome, given the share of long calls and of rises
     (the yardstick of Pesaran and Timmermann 1992; cited from memory, not re-read);
   * the Newey–West t (lag H) of P(up | long) − P(up | short), one-sided, with Holm within the family;
   * the same for the decision benchmark, and the cell's hit minus the benchmark's with a one-sided HAC t;
   * the gross mean of sign(forecast) × return, before costs.
   Positions at successive candles overlap when H > 15 min. None of this enters a condition.
11. **The read checks the choice files.** Lock 1 recorded the sha256 of its choice files but did not compare them at
   read time. Lock 2 names `DEV_MODELS.json`, `DEV_MODELS_A4.json`, `DEV_SECONDARY.json`, `DEV_STATE.json`,
   `DEV_LOCK2.json` and `EXPECTED_ROWS_lock2.json`, and the read refuses to start if one is missing from the lock or
   differs from it.
12. **Contract tests and the mutation check** (CLAUDE.md rule 12; A6 §5). New tests in `test_crypto_news.py`, on
    real fixtures where the fault is in real data (`fixtures/futures/`: four Binance metrics days and two funding
    months):
    * M+ reads metrics 5 minutes before t and funding settled by t, including a settlement exactly at a candle;
    * duplicates, non-positive values and the one-hour carry-forward (the 284 duplicate rows of 2020-09-27, the zero
      open interest of 2021-05-22, and the 5 h 20 min gap after 2021-02-19 20:00);
    * the 30-day mean is trailing and needs 15 days;
    * the archive subset comes before exact and near duplicates, and unknown archives are refused;
    * W passes through to the state run, and W = 7 keys are unchanged;
    * read2's families, jobs and hyper-parameters, the per-benchmark training starts, and the choice-file check;
    * the directional record, against statsmodels' Newey–West OLS, with a shuffled control;
    * read2 end to end on synthetic data (one horizon, 31 tests), with:
      * a signal planted in CryptoVision's A2-umap10 that passes exactly that variant's two A2-umap10 cells;
      * a planted gap of three days (2020-02-01 to 02-03) in CryptoVision's A3-loose features. Its placebo images
        remove 479 scored rows, counted in the test by plain date arithmetic, not by the read's index function. Every
        CryptoVision cell must be scored on exactly the rows at t less those 479, with every forecast finite;
      * an expected-rows count that is too high, and a variant with too few kept headlines. Each fails the gate after
        the record is written.

    `mutation_check.py` now plants 57 faults (26 from A7, 31 new); each must make its test fail with the expected
    exception, and where that exception is the read's gate, with the gate's own message for the fault. All 57 are
    caught, and the clean tree passes every named test (the code of commit 8ee6d1ca). Of the 31 new faults, 28 fail an
    assertion. Three fail another way:
    * keeping exact duplicate rows raises the module's own `InputDefect`;
    * dropping the placebo-image rule stops the read at its gate with "a forecast is missing on a scored row";
    * ignoring the expected rows stops it with "scored rows < 99% of".

    A failure control of that matching (`checks/mutation_harness_control.py`): the expected-rows mutant, asked for
    another gate message, is reported as WRONG REASON; asked for its own, it is caught.
13. **Development choices** (`DEV_LOCK2.json`, `.md`; `dev_lock2.py`, 1,271 s; 2020–21, scored 2021, the
    registered rule: minimum 2021 MSE over the ridge grid 10⁻² … 10⁵ and the A4 tree grid). Read before any
    lock-2 model is fitted on 2022–24. The 2021 numbers are diagnostics on the window of the choice, not evidence.
    * *W = 30 state.* 2,923 states, none undefined; median 1,525 headlines and 12 clusters per state (W = 7: 386
      and 7); novelty threshold (q95 of "far") 0.55774 (W = 7: 0.574267). The development rows equal lock 1's
      development rows for A3-loose at every horizon.
    * *Choices.* W = 30: ridge α 1, 1, 10, 10⁵ and trees (3, 20), (3, 50), (3, 20), (3, 10) at 15 min, 1 h, 4 h,
      1 day. M+: ridge α 1, 1, 1, 10 and trees (5, 10), (5, 10), (3, 10), (3, 10). M+ + A_k: as listed in
      `DEV_LOCK2.md`; 8 of the 12 tree cells chose (3, 10), the smallest point of the grid, and no ridge cell
      chose an end of the grid.
    * *One choice at the end of the grid.* W = 30 with ridge at 1 day chose α = 10⁵, the largest. Its 2021 R² equals
      that of M at the same α (−0.00334 both): at that penalty the news coefficients are about zero, as for S1 in
      A7. Under A8 this cell is compared with M at α = 10⁵, so its gain is about 0 and conditions 1–3 are very
      unlikely to hold. That is a consequence of the registered rule, recorded so the read is not misread.
    * *Diagnostics.* M+ against M at the same hyper-parameter has a 2021 Clark–West t of 1.56 to 3.39 over the
      eight cells; W = 30 and M+ + A_k range from −1.38 to 3.34 and from −1.90 to 4.79. These are the numbers the
      choices were made on.
14. **Dry run** (`READ2_dry.md`, `.json`). It ran without a lock on 2021, the development window, on the code of
    commit 8ee6d1ca (code sha256 2fa5470e…), in 2,278 s. It is not evidence. The first dry run, on the code before
    item 7, stopped at its gate (item 7). Its record is kept in `dry/READ2_dry_1_placebo_rows.*`.
    * *Gate: passed.* At 1 h:
      * rows at t are 34,674 of 35,039 candles for the news families, and 34,389 for the two M+ families (M+'s
        columns are missing on about 0.5% of 2021's candles);
      * scored rows equal the expected count exactly, for both subsets at every horizon (CryptoCompare-free 34,192;
        CryptoVision 20,028), and equal the rows at t for every other family;
      * kept headlines in 2021: the union streams 34,560 (L = 60: 34,559) of 34,971 expected; CryptoCompare-free
        23,315 of 23,471; CryptoVision 15,555 of 15,636.
    * *Content* (CLAUDE.md rule 11).
      * `checks/dry2_compare.py`: 91 dry forecasts have a development counterpart. Trees are identical, and ridge
        agrees to 9.6·10⁻¹³ of the forecast's sd. Failure control: one W = 30 tree forecast, moved by one part in a
        million, makes the check exit 1 and name the file.
      * The subset streams, opened on the real archives through 2021. CryptoVision's holds only CryptoVision rows
        (24,751). The CryptoCompare-free stream holds CryptoVision (24,298) and CryptoPanic (9,380) and no
        CryptoCompare row; KateLabs has no row before 2022. In the union, CryptoVision has 24,290 rows, fewer than
        alone because the union assigns exact copies to CryptoCompare (item 2).
      * M+ at the candle 2021-06-15 12:00, recomputed from the raw Binance files: metrics at 11:55 and 10:55, and the
        funding settlements of 06-14 16:00, 06-15 00:00 and 06-15 08:00. All seven columns checked equal the read's
        to 10⁻¹².
      * Against the first dry run, L = 15, L = 60, W = 30, M+ against M and M+ + A_k are identical cell by cell.
        Only the two subsets changed, as their rows did.
    * *The 2021 numbers.* They come from the window on which every hyper-parameter was chosen, so they show that the
      machinery runs, not that anything works.
      * M+ against M: Holm p ≤ 0.05 in 7 of 8 cells. All conditions hold in 2 (4 h ridge, 1 d trees). Of the
        others, four fail condition 4 (the sign strategy), one condition 3 (the periods), and 1 d ridge condition 1
        (Holm p 0.060). The Clark–West t of 1.56 to 3.39 repeats the development diagnostic of item 13.
      * W = 30: all conditions in 1 cell of 8 (4 h A3-loose trees). M+ + A_k: 1 of 28 (1 h A3-tight trees).
      * L = 15, L = 60 and the two subsets: none (CryptoVision has one cell with Holm p ≤ 0.05).

**A10 (2026-12-07): the M+ families are scored where M+ is defined. Written after the first lock-2 validation read
was stopped, and before any lock-2 score exists.** Nothing else in A6 §4, A8 or A9 changes.
1. **What happened.** The read under `LOCK2.json` (commit afb05fae) prints, before it forecasts anything, the share
   of 2022–24 candles at which each M+ column is defined. The top-trader ratios were defined at 70.92%, the taker
   ratio at 88.3% and the account ratio at 98.27%; the other columns were at 99.86% or more. The two M+ families need
   every M+ column, so their rows at t would fall far below the gate's 94% of the candles. The gate would then have
   failed, but only after every family had been scored and the records committed. The read was stopped (SIGTERM)
   while it was still forecasting the benchmarks and M+. It had written no record and computed no score. Its cached
   forecasts (`feat/read_lock2_validation_2fa5470e464d/`) were not opened, and the read below does not use them: its
   code has another hash, so it has another cache directory. Its log is kept in the data directory
   (`read2_validation_attempt1_stopped.log`), not in the repository.
2. **The cause is in the source.** In Binance's daily metrics files, the top-trader long/short ratios (accounts and
   positions) are blank (`""`) for most of 2022, and the taker ratio is blank for January–April 2022. The rows and
   the open interest are present. Examples are `BTCUSDT-metrics-2022-03-15` (all 288 rows blank in those three
   columns, now a fixture) and `-2022-08-15` (the top-trader ratios blank all day). `MPLUS_COVERAGE.md`
   (`checks/mplus_coverage.py`) gives the share of each column by month. The share of 15-minute candles at which all
   ten M+ columns are defined is 99.2% in 2021, 12.8% in 2022, 100.0% in 2023 and 99.7% in 2024. In 2022 the defined
   candles are mostly in June (79%) and December (56%). The gap begins in mid-December 2021 (95.4% that month), in
   the development window.
   * *Why it was not seen before the lock.* `FUTURES_CHECK` (2026-12-06) checked these files on 2020-09 to 2021-12
     only, and nothing checked M+'s coverage in 2022–24 against what the read needs (CLAUDE.md rule 3). A9 item 7
     added an expected-rows count for the subsets only.
3. **The owner's decision** (2026-12-07; answer to a question with four options: score M+ where defined; read the
   news families only and record M+ as not evaluable; redesign M+ without the gapped columns; hold): "Score M+ where
   defined". The question gave the M+ families' share of 2022–24 as "~74%". The count below, from coverage, is the
   correct one.
4. **The rule.**
   * The M+ families (M+ against M; M+ + A_k) are scored where every M+ column is defined, which is A6 §2's row rule
     unchanged.
   * What changes is the gate. For these two families, the rows at t are checked against a count computed from
     coverage before the read (at least 99%; `read2.COVERAGE_FLOOR`, `EXPECTED_ROWS_lock2.json` "rows_at_t"), and not
     against 94% of the candles. Their scored rows are checked against the same file's "rows", as for the subsets.
     Every other family keeps A9's gate.
   * This is a change to the gate made to unblock this read, and it is recorded as such. The 94% floor exists to
     catch unexplained loss. Here the loss is explained by the source and counted in advance, and any further loss
     still fails the gate.
   * M+'s columns, its development choices (2020–21, where its coverage is 99.2% in 2021), the hyper-parameters, the
     conditions and the comparisons are unchanged.
5. **What it costs.** The counts at 1 h, computed by `checks/expected_rows_lock2.py` before the read, scored / at t /
   candles: M+ against M 74,531 / 74,531 / 105,215; M+ + A_k the same (its placebo images are all defined). That is
   70.8% of the candles; the news families have 105,187 rows at t (99.97%). All four horizons are in the file.
   * By year at 1 h: 4,475 rows in 2022 (June 2,285, December 1,665, May 415, January 99, September 11), 35,016 in
     2023 and 35,040 in 2024 (counted with the read's row terms; the sum is the file's count).
   * Condition 3 asks for a positive gain in each of 2022, 2023 and 2024. For these two families the 2022 gain rests
     on those 4,475 candles, mostly June and December, so it is a small-sample estimate. The power of every test in
     these families is lower than A6 assumed. No number for that loss of power was computed.
6. **Checks of this change** (CLAUDE.md rule 12).
   * A new real fixture, Binance's `BTCUSDT-metrics-2022-03-15` (zip sha256 afcad624…, as in the store manifest). The
     test `test_mplus_blank_2022_fields_are_missing_and_leave_the_m_plus_rows` checks that blank fields are missing,
     never zero and never an error, and that the day leaves the M+ rows.
   * The end-to-end test gets an 11-day M+ gap, which leaves the M+ families at 82% of the candles. They pass with
     their count from coverage. They fail the gate, after the record is written, with a count that is too high, and
     with no count (the 94% floor).
   * Three new mutations, all caught: the floor ignored for the M+ families; their coverage check never failing;
     blank fields read as 1.
   * `mutation_check.py` now plants 60 faults (26 from A7, 34 new). All 60 are caught, and the clean tree passes
     every named test (the code of commit d6771dfb). The full test file passes, 38 of 38.
   * The dry run again on this code (`READ2_dry.*`, code sha256 eaee79b9…, 2,299 s) passed its gate. The M+
     families' 34,389 rows at t at 1 h equal their count from coverage. Every cell, row count, headline count and
     summary equals the A9 dry run (kept as `dry/READ2_dry_2_before_A10.*`), and `checks/dry2_compare.py` again
     reproduces all 91 development forecasts.
7. **The lock.** `LOCK2_A10.json` replaces `LOCK2.json` for the read. It names the new code commit, the plan with
   this amendment, the same store revisions and the choice files, with the new `EXPECTED_ROWS_lock2.json`.
   `LOCK2.json` stays in the repository as the record of the first lock. No read under it produced a score.

**A11 (2026-12-08): a correction to A10 item 5, written after the lock-2 read.** No rule, code, lock or record
changes.
1. **What A10 says.** A10 item 5 says: "Condition 3 asks for a positive gain in each of 2022, 2023 and 2024." That
   misstates the rule. §5's condition 3 is "the gain has the right sign in at least 2 of 2022, 2023 and 2024", and
   A6 §2 applies §5's conditions to every secondary family. The locked code implements §5 (`read.py`, `3_periods`:
   at least two of the three years with a gain above zero), and the lock-2 read used that code.
2. **How it was found.** While reading the outcome, after the read. Three of the four M+-against-M cells that meet
   all conditions have a negative 2022 gain (`READ2_validation.json`, `gain_by_period`).
3. **What A10 item 5 should say.** For the two M+ families, the 2022 gain rests on 4,475 rows at 1 h, mostly June and
   December, so 2022 carries little weight. A cell in these families can meet condition 3 on 2023 and 2024 alone. The
   rest of item 5 stands.

---

# Amendment H1 (2026-12-09): the same study rerun on informative headlines only

This file is the original plan, carried over verbatim (sha256 in `CARRY_OVER.json`), with this amendment appended.
The amendment is `reports/research/headline_quality/PLAN_H1_reruns.md`, including its Clarifications C1, C2 (C2: where the admission rule is computed) and C3 (C3: nb-1h stops at its development gate). It was
committed (88d01a48) before any H1 code change or output, and is binding here in full. In short:

* **Input:** `news_load.load_all` keeps only the titles that the frozen hq-1 filter marks informative. The switch is
  the `HQ.json` file in the data root `/home/user/crypto_data_hq`. Everything downstream is recomputed by this
  study's own code. Records go to this directory.
* **The read cost:** a further read of 2022–24. A primary cell counts in N, and can pass, only with rule-3 power
  P ≥ 0.5. Power is computed at N\* = 147, and the actual N = 95 + the cells spent. Every other cell is measurement
  or a precision estimate.
* **No 2025 data** is read. Nothing goes to a sealed read without the owner's sign-off.
