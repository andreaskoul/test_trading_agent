# xa-2: the cross-asset network on long history, with the programme's news representations; one test on 2025-01 – 2026-11

Pre-registration, written 2026-12-10, before any outcome of this study is computed. **Status: draft.** It becomes
binding at the lock (§8). Every change before the lock is a dated amendment in §10, written before the outcome it
could affect. Development uses only data up to 2024-12-31. The guard (`research/xasset2/window.py`) refuses anything
later until a committed lock exists.

## 0. Origin, sign-off, delegation and what this study is not

**Owner messages (2026-12-10, verbatim):**
1. "we have long data or if not we can get much longer data totrain on, why are we just playing aroud with 2020,2021?
   also these are covid years so we have to have some more variety of market states"
2. "yes, use 2025 to now as the test window. also news should be preprocessed before entering the model, also in the
   daily cadles how do we aggregate news? also for each t how do we aggregate news to have some kind of memory ?"
3. "how can Memory is a set of fixed windows: 1 hour, 24 hours, 7 days, the 30-day baseline,  but he meaninng of nnews
   be remembered for only 24h . also for i.e. the longer windows that a lot of headlinens are includedd do we
   aggregate by median? by mean?"
4. "opaaa, you are way out of bounds, we shuold icorporate our nnews through the embeddings ad all the researchv we
   have done o nthem till now!!!!!"

An earlier owner message in this programme, which the news memory here follows (verbatim): "Sentiment memory is very
short for crypto, maybe giving it too long memory might conflict with the natural mechanism of belief propagation .."

**Sign-off for the test window.** The first sentence of message 2 answers Claude's question "Do you approve using
January 2025 to now as the follow-up study's one-time test window?" It is the owner's sign-off for one read of
2025-01-01 – 2026-11-30 by this study.
* **[decision] The test ends 2026-11-30 23:59:59 UTC,** the last complete month when this was written, so that
  Binance's monthly files are complete for every test day.

**Delegation.** xa-1's delegation ("decide on my behalf", `xasset/PREREG_xasset.md` §0) covers every other choice
here. Each is marked **[decision]** with its reason.

**Correction recorded (message 4).**
* Claude's first proposal for xa-2's news is withdrawn. It used an outside sentiment model, a new topic clustering
  and new half-lives, which departed from the programme's news research. It was never written to a file.
* xa-1's news inputs were also Claude's own simplification: counts, and a 16-component PCA of the last 24 hours'
  mean embedding. They are not the programme's representations. xa-1 is locked and is not changed. Its
  with-news against without-news result speaks only for that simplification.
* xa-2 uses only the established representations, unchanged (§2.4).

**Earlier reads of the test window** (`DATA_USE.md` here and on branch `research/volforecast-20261128`):
* vol-1 and sent-1 read crypto volatility for 8 coins through 2026-11-27.
* Neither ledger shows a crypto read of 2025+ returns.
* xa-2's volatility cells are therefore not the first look at this window's crypto volatility. Its return cells are.

**Data already on disk for the test window, unread by this line:**
* BTCUSDT and ETHUSDT 1-minute files through 2026-10, fetched for the crypto-news study, whose locked reads ended at
  2024-12-31;
* the four news archives, whose rows run into 2025–26;
* hq-1's informative flag for every title, every date (`PLAN_H1_reruns.md`), and the FinLang embedding of every
  title.

No news representation and no price quantity for 2025–26 has been computed. xa-2 reads them only under its lock.

**xa-1's sealed read.** xa-1 §6 sends its survivors to a sealed 2025+ read, with the owner's sign-off. The sign-off
above names xa-2's test.
* If xa-1 has a survivor, its sealed read needs its own sign-off.
* If that sign-off is given, the read runs under xa-2's lock, on the same window, with xa-1's locked code, and is
  listed in the same ledger row.

**Not claimed.** A result here is a research finding, not a trading rule. Nothing here changes the fund (CLAUDE.md
rule 13).

## 1. Questions

xa-1's questions, asked again with two changes. The training history is long: decisions from 2018, against xa-1's
2020-02. The test is on data no xa model has seen.

* **P, prices only.** Does the deep cross-asset network on prices alone (D-P) forecast the following better than the
  benchmarks?
  * each coin's realised variance;
  * each coin's return relative to the other coins, well enough to trade a long-short book after costs.
* **B, the market-state buckets.** Does a cluster label of the cross-asset price state predict volatility or the
  market's return beyond the benchmark?
* **N, the news add-on.** Does adding the programme's news representations to the same network (D-PN) improve on
  D-P?

**Secondary questions (measurement only, §7.4):**
* depth;
* cross-coin attention;
* the non-linearity of the news map;
* the archive mix;
* volatility sizing;
* breakdowns;
* the 1 h book;
* whether the long history helps (message 1).

## 2. Data

### 2.1 Symbols: Binance's registry, typed fields only (CLAUDE.md rule 1)

* **Registry.** Binance's `exchangeInfo` from `data-api.binance.vision` (`api.binance.com` refuses this location).
  * Fetched 2026-12-10, frozen at first use. sha256 `aaffffa65fde…` (the full value is in the manifest).
  * It has 3,766 symbols: 1,391 trading, and 2,375 with status BREAK (delisted). Each has a typed `baseAsset` and
    `quoteAsset`.
  * It lists 2025–26 listings by name only. No price after 2024 is fetched before the lock.
* **USDT pairs** are the symbols with `quoteAsset` = USDT that have a folder in Binance's archive. There are 793.
  25 archive folders are not registry symbols. They are recorded and not used.
* **Daily klines, for the universe only.**
  * Monthly 1d files from 2017-08 to 2024-12: 19,073 files of 538 pairs, each checked against Binance's checksum.
  * Script: `research/xasset2/fetch_daily.py`. Manifest: `<ROOT>/xasset2/daily_manifest_2024-12.json`.
* **Minute klines, for the bars.** For every symbol in the universe in any month, plus the 60 days before its first
  such month (feature history), as in xa-1 §2.1. The checksums and the manifest are as in xa-1.
* **Funding and the shorting venue are not modelled,** as in xa-1. This is a disclosed limit.
  * **[decision]** No typed registry covers delisted perpetuals. The futures registry
    (`www.binance.com/fapi/v1/exchangeInfo`) lacks LUNAUSDT, MATICUSDT and SRMUSDT, for example.
  * Perpetual names differ from spot names (1000SHIBUSDT for SHIB).

### 2.2 Hourly aggregation

As xa-1 §2.2, with the same code (`research/xasset/hourly.py`). It is extended to the new symbols and months. Hourly
files are written once and never recomputed.

### 2.3 Universe, point in time

At the start of each month m, a symbol is eligible if all of the following hold:
1. Its registry `quoteAsset` is USDT.
2. Its first daily bar is at least 60 days before m, and it has daily bars on at least 27 of the 30 days before m.
3. **[decision] It is not pegged.** The standard deviation of its daily log returns over the 60 days before m is at
   least 0.25 × BTC's over the same days.
   * This excludes stablecoins and fiat pairs by their behaviour, not their names.
4. **[decision] It is not a duplicate exposure.** The absolute correlation of its daily log returns with every
   higher-volume symbol that meets 1–3 is below ρ\* = 0.97, over the 60 days before m.
   * This excludes wrapped and leveraged tokens (for example WBTC, BETH and the UP/DOWN tokens) by behaviour.
   * Distinct large coins rarely exceed 0.95.
   * The rule is checked on development before any model is fitted (§6.1). The pairs it excludes are listed.
     A wrong exclusion is fixed by an amendment before the lock.
5. **[decision] Ticker reuse.** A gap of 7 days or more in its daily bars restarts its history: rule 2 counts from
   the restart. This handles LUNA's reuse in 2022-05 without a name.
6. It ranks in the top 30 by median daily quote volume over the 30 days before m, among the symbols meeting 1–5.

**Rules 1, 3 and 4 are replaced by amendment A4 (§10), and rule 2 by amendment A6.** Both were written before any model was fitted: A4 after the §6.1 check, A6 after comparing the minute download with the universe.

* The universe is fixed for the month.
* Months with fewer than 10 eligible symbols have no decisions.
* The registry includes delisted pairs, so xa-1's hindsight-selection limit (its §2.3) does not apply.

### 2.4 News: the programme's representations, unchanged

**Source.** The crypto-news headline stream (`research/crypto_news/stream.py`), as in cn-1, cn-1h and xa-1:
* the union of the four archives (the owner's primary choice, 2026-12-05);
* availability is publication + 30 minutes (katelabs: its own `ingested_at`);
* exact duplicates are kept once;
* near duplicates are removed at θ = 0.94 (PREREG_crypto_news amendment A1, accepted by the owner).

**Informative headlines only.** The hq-1 flag, through the H1 input switch (`news_load` with `HQ.json`): scores
sha256 `79dd51d2…`, threshold 0.61. The owner asked for this in every news test from 2026-12-09.

**Embedding.** FinLang/finance-embeddings-investopedia, 768 dimensions, title only, L2-normalised. It is the embedder
chosen on fresh data (`research/sentiment/BENCH_RESULT.md`).

**Representations.** Code: `research/crypto_news/features.py` and `state.py`. The fitted models in `<ROOT>/models/`
are reused unchanged, and their sha256 are recorded in the lock.
* **Market A2-umap10** (PREREG_crypto_news §3, A2). On the frozen UMAP-10 map (`umap10.pkl`):
  * the recency-weighted mean and variance per dimension, and the intensity, at half-lives of 1 h, 6 h and 24 h;
  * the echo share at 1 h and 6 h.
* **Market A3-loose** (§3, A3; the owner's design of 2026-12-05).
  * The Leiden cluster state is built over 7 days at 48 h recency weights. It is refit at 00, 06, 12 and 18 UTC, with
    RBConfiguration resolution 1 on the 15-nearest-neighbour cosine graph, seed 20261205.
  * Its features are G1–G11, plus the flow features at 1 h and 6 h. Each is standardised by its trailing 90 days.
* **Per coin, A2-umap10. This is the only extension.**
  * It is the same computation (`features.mean_memory` with variances, and `features.echo`), over the informative
    headlines tagged with the coin.
  * Tags come from the archives' coin-only typed fields, as in the H1 identification (`headline_quality/coins.py`).
  * They are matched to universe symbols through the registry's typed `baseAsset`.
* **Grid.** Every representation is computed on the crypto-news study's 15-minute candle grid and read at each hourly
  decision time t, which is a candle close. Every value is therefore the established representation at t.
* **[decision] A1 and A3-tight are not used.**
  * A1 is the linear representation (768 dimensions per half-life). It entered only ridge in cn-1 and is too wide for
    the network's context.
  * A3-tight costs about 50 times A3-loose (PREREG_crypto_news §3).

**Memory and aggregation, as the owner asked (messages 2 and 3).** This is the established design:
* **The memory at t.** Each headline available by t has weight 2^(−age/h), with h = 1 h, 6 h and 24 h. The memory is
  short, as in the owner's earlier message. The slow memory is the A3 state over 7 days, at 48 h weights.
* **Aggregation within a memory.** The recency-weighted mean (and variance) of the embedding coordinates, and the
  intensity, which is the sum of the weights. No median is used.
* **With no headline,** the mean keeps its last value, and the intensity decays towards 0.
* **The 24 h horizon** is decided at 00:00 UTC and reads the same memories at 00:00. There are no daily candles.

**News coverage in the test window.** Taken from the archives' date ranges only:
* CryptoCompare ends 2025-02-01, CryptoVision 2025-08-27 and CryptoPanic 2025-12-03;
* katelabs covers 2026-02-01 – 2026-04-30 and has no development rows;
* no archive covers 2025-12-04 – 2026-01-31 or 2026-05-01 – 2026-11-30.

**[decision] The N cells are scored only at news-covered decision times.** A decision time t is covered if at least
one archive was live on each of the 7 days before t. An archive is live on a day if it has at least one headline that
day.
* The rule uses archive presence, not content.
* The 7 days match the A3 state's window.

## 3. Features at decision time t

* **Prices.** xa-1 §3 without its news items:
  * 23 features per coin;
  * a 24 × 4 sequence per coin (xa-1's sequence without the n_inf channel);
  * market state S_t: xa-1's 12 items less item 11 (11 items);
  * context m_t: S_t plus hour-of-day and day-of-week as sine and cosine.
* **News (D-PN only).**
  * Per coin, appended to each coin's features: the A2 block of 65 values (10 means, 10 variances and 1 intensity at
    each of 3 half-lives, plus 2 echo shares).
  * Market, appended to m_t: the market A2 block (65) and the A3-loose block.
* **Coverage rule:** as xa-1 §3.

## 4. Targets

As xa-1 §4: the variance and the residual return for H ∈ {1, 4, 24} h.

## 5. Models

As xa-1 §5 and its amendment A2, unless stated:
* **V0, R-lin, R-gbm.** Price inputs only.
* **B.** k-means with k = 6 on the 11-item S_t.
* **D-P.** xa-1's D on price inputs only.
  * Development grid: d ∈ {32, 64} × L ∈ {1, 2}. The choice is the lowest mean stop-span loss over 3 seeds on the
    inner span (§6.2).
  * An ensemble of 5 seeds.
* **D-PN.** D-P with the news blocks of §3.
  * **[decision] It uses D-P's chosen configuration,** with no search of its own, so the news comparison holds the
    architecture fixed. 5 seeds.
* **Secondary arms, 3 seeds each:**
  * D-PnoX: D-P with L = 0.
  * D-PN-pca: D-PN with the frozen PCA-10 (`pca10.pkl`) in place of UMAP-10 everywhere. This is the established
    linear control.
  * D-PN-noCC: D-PN on the union without CryptoCompare (CryptoPanic and CryptoVision). This is the established
    archive-mix check.
  * D-P-2020: D-P trained only on decisions from 2020-02-01 (xa-1's start). This tests message 1.

## 6. Windows

* **Development (open).** Decisions from the first month with at least 10 eligible symbols to 2024-12-31.
  * **6.1 Universe check, before any model is fitted.** `DEV_UNIVERSE.md` records:
    * eligible counts per month;
    * the pairs excluded by rules 3–5, with their correlations;
    * a sample of excluded and kept symbols, inspected (CLAUDE.md rule 11).
  * **6.2 Inner evaluation.** Decisions 2022-01-01 – 2024-12-31, with annual refits on 2022-01-01, 2023-01-01 and
    2024-01-01. Each refit is fitted on all decisions from the start to the refit time less 24 h.
    * Every selection is made here. The power inputs (§7.3) come from here.
    * **It starts only after xa-1's read record is committed.** xa-1 is reading 2022–24 under its lock now.
* **Dry run.** The test's code on 2024-01-01 – 2024-12-31, with quarterly refits. It checks the pipeline and the gate
  only. Its content is inspected (CLAUDE.md rule 11).
* **Test (locked, once).** Decisions 2025-01-01 – 2026-11-30; the 24 h targets end 2026-11-30 23:59:59.
  * Quarterly refits on 2025-01-01, 04-01, 07-01 and 10-01, and 2026-01-01, 04-01, 07-01 and 10-01: 8 refits.
  * Each refit is fitted on all decisions from the start to the refit time less 24 h.
* **Order after the lock,** all by the locked code:
  1. Fetch the 2025-01 – 2026-11 daily klines.
  2. Compute the universe by the locked rule.
  3. Fetch the minute klines of the locked universe.
  4. Compute the news representations with the frozen fits.
  5. Check the content contracts and coverage.
  6. Run the read.

## 7. Evaluation

### 7.1 Statistics

As xa-1 §7.1: QLIKE and its Newey–West statistic; rank IC; the E1 long-short book with hysteresis; costs h_L = 7 bp
and h_R = 10 bp per side; the B-ret timing book. Funding is not modelled (§2.1).

### 7.2 Primary cells (deciding, subject to the power gate)

Fifteen cells. Holm over the fifteen. The programme bar is α = 0.10 / N\*, with N\* = 97 + 15 = 112: one-sided
p ≤ 0.000893 (z ≥ 3.124).

| cell | comparison | test (one-sided) | further conditions |
|---|---|---|---|
| P-vol-1, P-vol-4, P-vol-24 | D-P against V0 | QLIKE statistic > 0 | (a) QLIKE ratio ≤ 0.99; (b) statistic > 0 in both 2025 and 2026 |
| B-vol-1, B-vol-4, B-vol-24 | B-vol against V0 | QLIKE statistic > 0 | as above |
| P-ret-4, P-ret-24 | E1 on D-P's forecasts | net at h_L > 0 | (a) net at h_R ≥ 0; (b) net at h_L > 0 in both years; (c) mean rank IC > 0 |
| B-ret-4, B-ret-24 | B-ret against the training mean | Clark–West t > 0 | (a) timing-book net at h_R > the EW basket held long; (b) R² gain > 0 in both years |
| N-vol-1, N-vol-4, N-vol-24 | D-PN against D-P, at covered times | QLIKE statistic > 0 | (a) QLIKE ratio ≤ 0.99; (b) statistic > 0 in both years' covered times |
| N-ret-4, N-ret-24 | E1 on D-PN minus E1 on D-P, per period, at covered times | difference of nets at h_L > 0 | (a) D-PN's own net at h_R ≥ 0; (b) difference > 0 in both years |

A cell passes if all of the following hold:
* its Holm-adjusted p ≤ 0.05;
* its raw p meets the programme bar;
* every further condition holds.

2026 means 2026-01 – 2026-11.

### 7.3 Power gate (DESIGN_RULES §3)

As xa-1 §7.3, from the inner evaluation (§6.2):
* SE_test = SE_inner × √(n_inner / n_test);
* P = Φ(δ / SE_test − 3.124), where δ = ½ × the inner estimate.

**Cells with P ≥ 0.5 are confirmatory and count in N.** The others are precision estimates, with xa-1's decision
rules (its §7.3, and A2 item 11 for B-ret).

The N cells' n_test counts covered times only. That count is known only after the lock. So their SE_test uses the
covered share of 2025-01 – 2026-11 computed from the archives' date ranges (§2.4), which is known now.

### 7.4 Secondary families (measurement only; Holm within each; nothing admitted)

* **S1, depth.** D-P against R-lin and R-gbm: volatility at 3 horizons, and returns.
* **S2, cross-coin attention.** D-P against D-PnoX.
* **S3, the non-linearity of the news map.** D-PN against D-PN-pca. This is the contrast of PREREG_crypto_news S4c.
* **S4, the archive mix.** D-PN-noCC against D-P on 2025-01-01 – 2025-08-27. Over this span, CryptoPanic and
  CryptoVision are both live, as in development.
* **S5, does volatility pay?** As xa-1 S4, with D-P, V0 and unscaled.
* **S6, breakdowns:**
  * BTC/ETH against altcoins;
  * by year;
  * by bucket;
  * by archive-mix period: 2025-01; 2025-02 – 08-27; 08-28 – 12-03; katelabs 2026-02 – 04.
* **S7, the 1 h book.** As xa-1 S6.
* **S8, the long history.** D-P against D-P-2020: volatility at 3 horizons, and E1 at 4 h and 24 h.

## 8. Gates, contracts and records

* **Quality gate.** The read saves, commits and pushes its records first. It then exits non-zero (CLAUDE.md rule 9) if
  any of the following holds. **The first condition is replaced, and the last made precise, by amendment A7 (§10).**
  * in any year, scored rows are < 98% of the eligible coin-hours for any horizon;
  * any test month has fewer than 25 eligible symbols;
  * any refit has a non-finite forecast, or any model's forecasts are constant within a refit;
  * the frozen hourly files differ from their manifest;
  * a frozen news model file differs from the lock's sha256;
  * a loaded title has no hq-1 flag (the H1 rule);
  * an informative test-window headline lacks a UMAP coordinate or an A3 assignment.
* **Contract tests** (`research/xasset2/test_xasset2.py`). Each has a planted fault that it must catch, and the catches
  are recorded:
  * **universe point in time:** eligibility for month m is unchanged when every daily bar from m on is altered;
  * **peg and duplicate rules:** on synthetic series (a stablecoin, a wrapped copy, a ±3× leveraged copy, two
    distinct coins at correlation 0.9);
  * **ticker reuse:** the gap rule;
  * **per-coin memory:**
    * it equals `mean_memory` run on the coin's headline subset;
    * it is unchanged at t when headlines available after t are altered (the planted fault moves availability
      earlier);
  * **hourly read:** the value read at hour t equals the 15-minute candle value at t;
  * **carried over:** xa-1's tests for the shared code (future invariance, purge, costs, hysteresis, Newey–West and
    Holm).
* **Lock (`LOCK.json`).** It records:
  * the code sha256;
  * the registry and manifest sha256;
  * ρ\* and the development choices;
  * the B centroids;
  * the sha256 of `umap10.pkl`, `pca10.pkl` and `g11_axes.npy`, and of the hq-1 scores;
  * the power table and the confirmatory cells;
  * the end, 2026-11-30 23:59:59.

  A `DATA_USE.md` row is added with the lock. It names the owner's sign-off.

## 9. What would and would not count

* **An edge is a passing P-ret or B-ret cell:** a book that earns more than 7 bp per side on 2025–26 at the
  programme's bar, is not negative at 10 bp, and is positive in both years. Funding is not modelled, so a pass goes
  to a forward paper record that includes funding before any other use.
* **A passing N cell** is evidence that the programme's news representations add to prices in this network.
* **A passing volatility cell** is a better risk forecast, not profit by itself. S5 shows whether it pays as sizing.
* **Development numbers are leads, not evidence.** The power gate halves them before use.

**Expectation, stated before any outcome.**
* Volatility cells: a small gain over V0 at 1 h and 4 h, as in xa-1's development.
* Return cells: a precision estimate near zero after costs.
* N cells: near zero. No news cell passed on 2022–24 in cn-1, cn-2, cn-1h, cn-2h or nb-1.
* S8 tests the owner's view that more history and more market states help. It is reported either way.

## 10. Amendments (dated; before the lock)

**A1 (2026-12-10, mechanism only; no outcome computed).** The crypto-news code that xa-2 reuses has its own guard
(`research/crypto_news/guard.py`, open to 2021-12-31 unless `CRYPTO_READ_LOCK` names a committed file). Development
runs it with `CRYPTO_READ_LOCK=reports/research/xasset2/OPEN_WINDOW.json`, whose end is 2024-12-31 23:59:59: a period
already read under committed locks (listed in the file). The file opens nothing in 2025 or later; the test read uses
xa-2's lock. Contract tests for the per-coin news block (§2.4) were added to `TESTS.md` before any news is computed.

**A2 (2026-12-10, mechanics written with the code; no model fitted, no outcome computed).**
1. **Age feature.** xa-1 counted a coin's age from its first minute file. xa-2 counts it from the coin's history start
   under rule 5 (its first daily bar after its last gap of 7 days or more before the month), which the universe record
   stores per month. A reused ticker (LUNA in 2022-05) therefore starts young.
2. **Rows without news (D-PN and its arms).** The arms train on D-P's rows. The established representations exist
   from 2020-01-01: cn-1h's runs, reused unchanged. Recomputing the A3 state from 2017 would be a new run on another
   archive mix, because CryptoCompare starts 2019-10-29.
   * The news flag (appended to m_t) is 1 at a decision time t that has the representations and is covered (§2.4);
     otherwise it is 0, and the standardised news blocks are 0.
   * The news blocks' standardisation comes from training rows with the flag on.
   * The flag is 0 for decisions before 2020-01-01 and at uncovered test times. It is a missing-data indicator, as
     xa-1's no-news flag was.
3. **Covered, exactly.** "The 7 days before t" are the 7 UTC calendar days before t's day. A day is live if any
   archive has a title (any title: presence, not content) whose availability (as in the stream) falls on it.
4. **Block sizes.** Per coin, 65 values (`features.a2`). Market: A2 65 values and A3-loose 29 values: 17 state
   items, intensity and 4 flow means at 1 h and 6 h, and 2 echo shares. Plus the flag.
5. **D-PN-noCC.** The stream, the H1 coin tags (fields and vocabulary) and the coverage use only CryptoPanic and
   CryptoVision rows. `news2.py --archives cryptopanic,cryptovision` refuses any other subset.

**A3 (2026-12-10; the first universe run stopped on its input contract before writing anything; no universe was
seen).** The daily reader refused `KLAYUSDT-1d-2024-10`. That file has two rows stamped in microseconds, for 2024-10-29
and 2024-10-30, after the pair's last trading day. Both have zero trades and zero volume, and one has its close time
before its open time.
* A scan of all 19,073 daily files found 5 rows with any anomaly (a microsecond stamp, a close time before the open
  time, a day outside the file's month, or zero trades). They are these 2 and one zero-trade row each in BCCUSDT
  (2018-11-20), BCHDOWNUSDT and BCHUPUSDT (2021-04-14).
* **Rule.** A daily row is a bar only if its number of trades (a typed column) is at least 1. Zero-trade rows are
  dropped and listed in the universe record.
* On the remaining rows the contract is unchanged: a microsecond stamp before 2025, or a close time before the open
  time, is an input_defect.
* In the test window, Binance's documented switch to microseconds (2025-01-01) is handled by the locked reader.

**A4 (2026-12-10; the §6.1 universe check; before any model is fitted, and no target or forecast computed).** The first
universe check (`DEV_UNIVERSE_A3.md`) read the exclusion and kept lists against the registry and the symbols' names. It
found three faults in rules 1, 3 and 4. Names were used only for this reading; no rule reads a name.

1. **Leveraged tokens kept.** BTCDOWN (2021-07), LINKDOWN (2020-10) and XRPDOWN (2021-01) entered the universe in a
   month in which their correlation with the underlying was below 0.97. These tokens are typed: the registry's
   `permissionSets` contains LEVERAGED for 40 USDT pairs, all of them UP/DOWN tokens, and for no other USDT pair.
   * BEAR (2020-04) also entered the universe. It is an untyped inverse token, with ρ = −0.92 and β = −2.15 to BTC.
2. **Pegged assets kept.** EUR (2023-09) and TUSD (2018-11) passed rule 3 in one month each, while BTC's own volatility
   was low.
   * Their sd ratios to BTC were 0.258 and 0.286.
   * The month before, the same test had found them pegged.
3. **Distinct coins excluded.** Rule 4 excluded 31 symbols that are neither leveraged nor claims, in 1 to 4 months
   each: 29 distinct coins, plus AGIX and OCEAN in their 2024 merger. Each had a correlation of 0.970–0.990 with another
   coin: ADA with LTC (0.973), JOE with AVAX (0.990), MANA with SAND (0.986), and others.
   * The design's premise, "distinct large coins rarely exceed 0.95", is false. Of the 122 development pair-months at
     ρ ≥ 0.97 (typed leveraged tokens removed), 81 are neither a claim nor two claims on one underlying.
   * No correlation threshold separates a wrapped claim from a distinct coin. WBETH has a month at 0.981 to ETH, and
     JOE has a month at 0.990 to AVAX.

**Rules.** Rules 1, 3 and 4 of §2.3 are replaced as follows. Rules 2, 5 and 6 are unchanged.
* **1'.** As rule 1, and the registry's typed `permissionSets` must not contain LEVERAGED. A pair without that typed
  field is an `input_defect` (CLAUDE.md rule 1). The registry is the frozen file whose sha256 the daily manifest records.
* **3'.** As rule 3, and the 60-day test must not have failed at any of the 12 previous month starts since the
  symbol's current history began (rule 5).
  * Only failures of the test count. An exclusion carried forward does not extend itself.
* **4'.** The symbols meeting 1', 2, 3' and 5 are taken in decreasing order of median daily quote volume over the 30
  days before m. Each symbol s is compared with every higher-volume symbol o already kept. The comparison uses the 60
  days before m, after both restarts, and needs at least 40 common days. Symbol s is excluded in any of three cases:
  * **a. It is a claim on o.** The range (max − min) of log(C_s / C_o) is at most 0.03, and s's median quote volume is
    at most 0.05 × o's.
  * **b. It is an inverse product of o.** The correlation of daily log returns is at most −0.80.
  * **c. It is a leveraged product of o.** The correlation is at least 0.95, and the beta of s's returns on o's is at
    least 2.
  * Correlation alone never excludes a symbol. The comparison is with kept symbols only, so an excluded product cannot
    exclude a coin. (BEAR has a higher volume than ADA, and ρ = −0.90 to it.)

**Basis.** `DEV_UNIVERSE_PAIRS.md`, written by `research/xasset2/universe_pairs.py`, covers every pair of symbols meeting
1', 2, 5 and the 60-day peg test, in every development month: 2,334,433 pair-months.
* **(a)** On the claims on their underlying (WBTC on BTC; BETH and WBETH on ETH; ANT on ETH from 2024-01, Aragon's
  redemption), the log ratio's range is at most 0.0242, and the volume ratio is at most 0.0057.
  * Two claims on one underlying reach 0.0267. Each is also compared with the underlying itself.
  * The smallest range among all other pairs is 0.0370: OCEAN on AGIX in the 2024-07 merger month. That is a
    convergence to a conversion ratio, not a claim, and the rule keeps it.
  * ETH on BTC has its smallest range, 0.0479, in 2023-09, BTC's calmest window. Its smallest volume ratio is 0.1050.
    The volume condition keeps a large coin from being read as a claim if it tracks another tightly in a calm window.
* **(b)** Every development pair with ρ ≤ −0.80 involves BEAR (2020-04).
* **(c)** Among pairs with ρ ≥ 0.95, β is at most 1.736 (FET on BTC, 2020-04), except BULL on BTC (3.301).
* **(3')** The file lists all 56 lapses (TUSD, GBP, AUD, PAXG, GHST, EUR). Each lapse is a month in which a symbol passes
  the 60-day test within 12 months of failing it.
  * GHST is a coin whose early bonding-curve months failed the test. It is held out until 12 months after its last
    failure (2022-11). `DEV_UNIVERSE.md` records whether the memory removed any symbol from a top 30.

The thresholds were set on this development distribution, as §2.3 provides. No model has been fitted, and no target or
forecast has been computed. The test window's universe is computed by the same rules after the lock.

**Not claimed.** The rules are checked on 2018–2024 only.
* A claim whose ratio drifts by more than 3% in 60 days, or a leveraged or inverse product outside these bounds, would
  enter the test universe.
* `DEV_UNIVERSE.md` lists every exclusion by kind, for each month, so that the test universe can be read the same way
  after the read.

**A5 (2026-12-10; before any xa-2 model is fitted; no xa-2 panel, target or forecast computed).** These are the
development mechanics of §5–§7 where the text leaves a detail open, or uses two words for one thing. None changes a
registered test, cell, window or cost.

1. **The grid criterion.** §5 says "the lowest mean stop-span loss over 3 seeds on the inner span (§6.2)". "Stop-span"
   is a slip. §5 adopts xa-1 §5, whose criterion is the validation loss on the inner evaluation span. A stop span lies
   inside its refit's training span, not on the inner span. The criterion is:
   * For each configuration, each inner refit (2022-01-01, 2023-01-01, 2024-01-01) and each of seeds 0, 1 and 2, the
     network's loss on the decisions that refit forecasts: the calendar year that starts at the refit.
   * The loss is xa-1's multi-task training loss (`models.eval_loss`): the weighted mean squared error of the six
     targets, standardised by that fit's own training statistics.
   * The choice is the configuration with the lowest mean of its nine losses. A tie goes to the first configuration in
     the order (32, 1), (32, 2), (64, 1), (64, 2).
2. **Ensembles in development.** For each inner refit:
   * D-P's five-seed ensemble uses seeds 0–2 of the chosen configuration from the grid, and fits seeds 3 and 4;
   * D-PN fits seeds 0–4 with D-P's chosen configuration;
   * each secondary arm fits seeds 0–2.
3. **B's centroids.** As xa-1 §5, they are fitted once and frozen.
   * For the inner evaluation, they are fitted on the decision times of the first inner refit's training span (decisions
     to 2022-01-01 less 24 h). They are used unchanged by all three inner refits.
   * For the lock and the test, they are fitted on all development decision times, to 2024-12-31.
   * The dry run uses the lock's rule. Its B cells are therefore in-sample and are not read as results (xa-1 A2 item 12).
4. **Inner cells and the power table (§7.3).**
   * The inner cells are computed once, on the pooled forecasts of the three refits. Each decision from 2022-01-01 to
     2024-12-31 is forecast by the refit that starts its year.
   * n_inner is the cell's pooled count of time points.
   * n_test counts the hours of 2025-01-01 – 2026-11-30 as xa-1's `n_read` counts them: H-hour volatility and B-ret
     cells use the hours less H; E1 cells use the number of H-hour periods.
   * For the N cells, n_test is n_test of the matching P cell times the covered share.
     * The covered share is the fraction of the test window's UTC days whose 7 previous days all lie inside an
       archive's date range (§2.4).
     * `dev2.py` computes the share from the dates printed in §2.4 and records it.
   * The inner conditions are reported by year (2022, 2023 and 2024). The power gate does not use them.
5. **Order and compute.**
   * `dev2.py` refuses to run until xa-1's read record (`reports/research/xasset/READ_validation.json`) is committed.
   * If the inner pass's run time requires fewer seeds or refits, that change is a further amendment before the lock,
     decided on run time alone, as in xa-1 A2 item 13.

**A6 (2026-12-10; found by comparing the minute download with the universe; before any model is fitted, and no target
or forecast computed).** The minute archive lists no file for BCHABCUSDT in 2019-12, which is a universe month. Its
daily bars end on 2019-11-28: 28 traded days in November and none in December. Rule 2 admitted it because rule 2
allows 3 missing days in 30.
* `DEV_UNIVERSE_LASTDAY.md` (`research/xasset2/universe_lastday.py`, run on the A4 universe) lists every member-month
  whose daily bars stop before or during its month.
  * Of the 2,194 member-months, BCHABC 2019-12 is the only one without a bar on the day before m.
  * Six members stop trading during their month: BCC 2018-11, BCHSV 2019-04, LEND 2020-10, LUNA 2022-05, RNDR 2024-07
    and MATIC 2024-09. These stops come after the decision, so they are data, and those members stay.
* **Rule 2'.** As rule 2, and the symbol has a daily bar on the day before m (the last of the 30 days). A symbol that
  stopped trading before m is not eligible.
* In development the rule turns away 14 symbol-months; `DEV_UNIVERSE.md` lists them. Only one changes a universe: in
  2019-12, BCHABC leaves and ICX enters. The other 13 were not in the A4 universe.
* **Checks.**
  * The contract test gained two fixture symbols and two planted faults: the rule turned off, and the last-day bar read
    on day m (a look-ahead). Both are caught.
  * The independent raw-file check (`check_universe_sample.py`) gained check 4: every member has a traded bar on the day
    before its month.
    * On the A4 universe it fails on exactly "2019-12 BCHABCUSDT" (the failure control).
    * On the A6 universe it passes: 2,459 checks, 0 mismatches.
* **Minute data.** `fetch_min.py` was rerun on the A6 universe. Every month that ICX needs was already on disk,
  because ICX was a member in 2019-06 – 2019-11. The rerun found 3,191 needed pairs, 3,184 of them listed by
  Binance; all 3,184 were verified, none was fetched, and 7 are not listed (the delistings above, and ERD 2020-09).

**A7 (2026-12-10; written with `read2.py`, before any xa-2 model is fitted and before any xa-2 coverage count, target
or forecast is computed; xa-2's hourly bars are not yet built).** The read's gate, the test window's news run and the
precision rules of the N cells.
1. **Coverage gate (§8, first condition).** It is replaced by xa-1's A1 item 2, conditions (a)–(c). Each is checked per
   year of the read's window and per horizon (dry run: 2024; test: 2025 and 2026):
   * **(a) Unexplained loss.** Scored rows fall short of expected rows by more than 0.1% of eligible coin-hours, or a
     scored row is not expected. Expected rows come from xa-1's `panel.expected`, called by `panel2.coverage`.
   * **(b) Data sufficiency.** Scored rows are < 95% of eligible coin-hours.
   * **(c) Universe size.** A month of the read window has fewer than 25 eligible symbols. This is unchanged.

   **Reason.** xa-2's panel applies xa-1's coverage rules through xa-1's code. xa-1 found on its development counts that
   exchange-wide outages remove whole decision days through the 24 h coverage rule. A 98% rule therefore fails on
   outages, not on defects (xa-1 A1). The same rules meet the same outages here. This is decided before any xa-2
   coverage count exists. Rows outside the read window are not scored by the read, so its gate does not cover them.
2. **The test window's news run (§2.4; §6, step 4).** After the lock, `news2.py` runs with the locked code from
   2024-12-31 23:00 to 2026-11-30 23:59:59. It runs twice: on the union of the archives, and on CryptoPanic and
   CryptoVision (`--archives`). The folders are `news/20241231_20261130` and `…_nocc`.
   * A run's hours are after its start, so its first decision time is 2025-01-01 00:00.
   * `build.grid` starts each run's 15-minute grid 120 days before its start. So the 90-day trailing z-scores and the
     7-day A3 states have full history at the first decision time. The loose A3 refits fall at 00, 06, 12 and 18 UTC
     in every run.
   * The read takes each decision time's values from the run that covers it. That is the development run to
     2024-12-31 23:00, which is frozen at first use and never recomputed, and the test run after it.
   * The test run computes its own A3 state. `--require-cache` applies to the development run only.
3. **Placement (§8, last condition).** `news2.py` records in its manifest the kept headlines available in the run's
   window that have either of these defects:
   * per map (UMAP-10 and PCA-10), no finite coordinate;
   * no A3 assignment, although the state in force at their arrival was defined. A headline arriving in (τ, next τ]
     belongs to the state at τ. That state is defined when at least 30 kept headlines are available in
     [τ − 7 days, τ). This is `state.MIN_NODES`, the representation's own rule.

   Headlines that arrive while the state is undefined have no assignment by design, and their A3 features are NaN.
   They are counted for the record and do not fail the gate. As registered, the condition would fail at every archive
   gap of §2.4, for example in the first days of 2026-02 after the 2025-12-04 – 2026-01-31 gap. That reason is known
   now.
   * The gate fails if any recorded count is above 0 in any news run the read uses.
   * The hq-1 condition is enforced where titles are loaded. `news_load.hq_filter` stops with an input_defect when a
     scoreable title has no hq-1 score, and it checks the scores' sha256 against `HQ.json`. The gate compares each
     run's recorded hq-1 sha256, and the scores file on disk, with the lock.
4. **Precision rules of the N cells (§7.3).** xa-1 had no N cells. Its rules apply as follows.
   * **N-vol:** the volatility rule on the QLIKE statistic. Upper 95% bound < 0: stop. Lower bound > 0: propose a
     powered read on new data. Otherwise: measurement only.
   * **N-ret:** the return rule on the per-period difference of nets at covered times. Upper bound of the difference
     at h_L < 0: stop. Lower bound of the difference at h_R > 0: propose a powered read on new data. Otherwise:
     measurement only. `study2.n_ret_cell` records the h_R difference.
5. **Input refusals before anything is computed (CLAUDE.md rule 2).** `read2.py` refuses to run in any of these
   cases:
   * a news file differs from its run's manifest;
   * a news run has no placement counts;
   * in the test, a development universe month differs from the lock's.

   `panel2.load_hourly` already refuses on an hourly file that differs from its manifest. As in xa-1, the gate also
   fails if a development hourly file's manifest entry differs from the lock's.
6. **The lock (§8) also records:**
   * the development universe (the months to 2024-12) and the development hourly manifest entries, which the test
     compares with;
   * the confirmatory cells from `DEV2.json`.
7. **Checks** (`test_xasset2.py`).
   * The new placement test has six planted faults, and each is caught by value:
     * the window is ignored;
     * the window's end is excluded;
     * an arrival is read under its own τ;
     * τ is included in the state's window;
     * the assignment is not checked;
     * a row with one finite coordinate passes.
   * The N-ret test gained two planted faults for the h_R difference: taken against D-P's h_L net, and taken over
     every period. Both are caught by value.

**Note N1 (2026-12-12, after the lock; recorded before any 2025–26 minute file, hourly bar, news representation,
target or forecast was fetched or computed; changes nothing in the read).** The locked universe rule admits seven
symbols in the test window that are not crypto-native by their names: PAXG (2025-11 – 2026-10, 12 months) and XAUT
(2026-06 – 2026-11, 6 months), which are gold-backed; SNDKB, SPCXB and CRCLB (from 2026-09) and SOXLB (2026-11), which
appear to be tokenized equities (SOXLB a leveraged equity fund); and 币安人生 (2026-05), a pair with a non-ASCII name.
* Binance's registry gives them the same typed fields as BTC (status TRADING, permissions SPOT and MARGIN, no
  LEVERAGED). Rule 1 (CLAUDE.md) forbids selecting by name, and no typed field separates them, so the locked rule's
  result stands and the read runs on it unchanged (`TEST_UNIVERSE.md`).
* Any result without these symbols would be computed after the lock and is labelled post-hoc wherever it is reported.
