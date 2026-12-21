# News-state buckets for BTC and ETH: pre-registration — DRAFT (2026-12-08)

Status: draft, revised 2026-12-08 (revision R1, §0). Nothing in it is locked. No outcome of this design has been
computed on any window. What has been read for it so far:
* development-window (2020-04-01 – 2021-12-31) BTC return standard deviations, for the rough power figures in §8;
* counts of coin-tagged headlines per coin and year (news only; no price), from the archives' own coin fields.

## 0. Revision R1 (2026-12-08, before any outcome of this design was computed)

The owner, 2026-12-08: "start the traininng of the regime clustering of coins buckets of price+newsembeddings given
future regime and test it . search for the top 3 diff ml algorithms to approach it , design the experiment and run
it"; then "i would thik of gaussiann kernels, contrastive learning and non linear dim reduction , but feel free to
explore the best from the web".

* §4: the supervised arm S is now **four algorithms**, three new families chosen from that search (Appendix A) and
  the owner's three directions, plus the drafted PLS map as the reference:
  * GMM-J (Gaussian kernels);
  * SupCon (contrastive learning);
  * sUMAP (non-linear dimension reduction);
  * PLS (reference).
* §7: the primary family is the C arm × 4 algorithms × 3 windows × {return, volatility}, **m = 24**, Holm within.
  The owner asked for the algorithms to be tested, so none is pre-selected on development.
* §4: fit months and record months, so that the records are out of fit.
* §9: the secondary families are cut to what is run (listed there).
* §12: the owner's instruction is read as authority to run the locked 2022–24 read once the development pass, the
  tests and the inspection are committed, without a further sign-off. A 2025 confirmation is not run without one.

## 0b. Revision R2 (2026-12-08, from the development pass; no validation data read)

The first development pass (stopped after 5 cells, log kept as `nb_dev_R1_stopped.log` in the data folder) showed a
defect in the volatility leg. g_k was the bucket mean of e_H = log RV − log h, but h is a mean forecast (smeared), so
e_H has a built-in offset: its development mean is −0.37 (1 h), −0.29 (4 h) and −0.31 (1 d). Every bucket then
passes |g| ≥ 0.05, and ĥ = h·exp(g) moves the forecast toward the median of RV. That raises QLIKE: at 1 h, scaling
every forecast by exp(mean e) takes the development QLIKE from 0.309 to 0.360.

The fix: g_k is measured on the scale QLIKE rewards, the bucket's mean of RV/h, relative to the mean over all scored
rows, so that a level bias common to all buckets is not counted as bucket skill (§6). ẽ, the learning target of the
algorithms, is unchanged: a constant offset does not change what they fit.

## 0c. Revision R3 (2026-12-08, before the lock; no validation data read)

The owner, 2026-12-08, on the training window ("only 2020, 2021" is "very small"): "i agree with all Ways to get more
training data. do them all". The four ways, as adopted:

1. **Annual expanding refit (primary).** For each test year Y in 2022, 2023, 2024, every model, standardisation, K,
   abstain threshold, record and choice is refitted on the development window 2020-04-01 – (Y − 1)-12-31, with the
   same fit-month / record-month split (odd / even calendar months), and scores year Y only. The 2022 models are
   the development pass's. The later refits run inside the locked read, by the locked code; they use only data
   before Y.
2. **BTC and ETH pooled (primary).** Each fit uses the BTC and ETH rows together. Each coin's state and targets are
   standardised by that coin's own development statistics, then the buckets are shared. Records pool both coins.
   For volatility, RV/h is divided by its mean over the coin's own scored record rows before pooling, so a level
   bias of either coin is not counted as bucket skill. Episodes for the K rule are counted per coin and summed;
   day shares are over all coin-days.
3. **Altcoins.** A separate pre-registered study after this read (alias table, per-coin tags, BTC and ETH inputs
   per O4). Pooling 90 altcoins here would let them dominate the fit and change the question.
4. **Moved split.** Folded into 1: the 2023 and 2024 test years are scored by models trained on 2020–22 and
   2020–23. The 2023–24 part of each primary cell is reported as a record.

**Year-sign check under refits.** "The same sign in the 2020 and the 2021 record months" becomes: the same sign in
the first and the second half (by time) of the record-month rows of the fit window. On 2020–21 the halves are close
to the two years.

**Families after R3.** Primary (m = 24, unchanged): BTC, arm C, 4 algorithms × 3 windows × {return, volatility},
pooled annual refit. Secondary (measurement; Holm within each): ETH scored by the same pooled models; Mk, N and C-U
arms (pooled annual refit); the 52-week placebo (pooled refit models); and **fit-once BTC-only** (the R1/R2 design,
development models frozen, its rules as run in the R2 development pass). N is unchanged (95).

**Mechanics of the read under R3 (written before the lock, before any validation row is read).**
* Each test year is scored by its own models, so d̄ (§7) is the mean position over that year's scored rows. The
  three yearly series are joined, and the p-value, the Holm step and conditions 1–6 use the joined 2022–24 series.
  The fit-once family keeps d̄ over the whole window, as in R1/R2.
* A refit that finds no admissible K holds no position that year: its periods enter the joined series with zero
  position (z = 0 for returns, no adjustment for volatility). They count towards n and are not a positive year
  under condition 4.
* Condition 2 compares a primary cell with the market-only arm of the same algorithm and window, pooled and refitted
  the same way. Power (condition 6) is the pooled development pass's (`DEV_POOLED.json`, BTC record months, N = 95).
* Placebo: the BTC news columns (and n24) are taken from 364 days earlier; the market columns, the targets and the
  model of that test year are kept.
* The refitted models of 2023 and 2024 are saved, and their sha256 is in the records.
* Integrity: the development rows of the build through 2024 must equal the development build, states and the grid
  targets (y, rv, h) of each window, to 1e-6, with the same missing pattern. A failure fails the gate.
* The dry run (`read_buckets.py --dry`) uses development data only: it refits on 2020-04 – 2020-12 and scores 2021.

## 1. Question

**Idea 1 (owner, 2026-12-08).** Describe each moment by the state of the news about a coin. Group past moments into
buckets, and record what followed each bucket: return, volatility, risk. Freeze the buckets, assign new moments out
of sample, and bet only when a moment lands in a bucket chosen on the fit window.

**Idea 2 (owner, 2026-12-08).** Do the same with a combined state: the coin's current and recent price state
concatenated with its recent news state, projected onto the directions that predict future return and volatility
before it is bucketed.

**What is new relative to `PREREG_crypto_news.md` (locks 1 and 2).**
* Those reads scored every candle (out-of-sample R², QLIKE). A forward bias present in a few states only is diluted
  there. Here the bets are selective: flat outside chosen buckets.
* Their cluster states (A3) were refit every few hours, and their features were invariant to cluster labels. Here the
  buckets are fitted once on the fit window and keep their identity and their outcome record.
* Their models were refit monthly on all candles. Here a bucket's outcome record comes from the fit window only.
* Idea 2 is close to their stage 2 (market base M plus news features, ridge and trees). The new parts are the
  supervised projection, the buckets and the selective bets. So every result is judged against the same pipeline run
  on price state alone (§7, condition 2).

## 2. Data (all already in `apollonas/fund-research-store`; revisions pinned at the lock)

* **News:** `crypto_news_raw`, `crypto_news_emb` (FinLang 768, title only), `crypto_news_models` (the UMAP-10 map
  fitted once on the 50,410 kept development headlines, seed 20261205).
* **Kept headlines and timing:** as in `PREREG_crypto_news.md` §3: near duplicates removed at θ = 0.94; a headline
  is usable from availability + L, with **L = 30 minutes**.
* **Coin tags:** the archives' own coin fields (`news_load`: `btc`, `eth`). A headline tagged with both counts for
  both coins.
* **Market:** `crypto_binance`: BTCUSDT and ETHUSDT 1-minute spot klines.
* Nothing from 2025 or later is read under this plan except the confirmation windows of §10, and only for a cell
  that survives the 2022–24 read (§12, O1).

## 3. The state at a decision time t

Every input is known at t. Each dimension is standardised by its development-window mean and standard deviation,
then frozen.

**News block, n_t (21 dimensions).** From the kept headlines tagged with the coin and usable by t:
* the recency-weighted mean of their UMAP-10 coordinates, at half-lives 24 hours and 7 days (20 dimensions);
* log intensity (the weighted count at a 24-hour half-life), as a trailing 90-day z-score (1 dimension).
* The state is undefined if the weighted count at 24 hours is below 5. An undefined state means no bet.

**Market block, m_t (11 dimensions).** From 15-minute candles ending at or before t:
* log returns over the last 1 hour, 4 hours, 1 day, 7 days and 30 days. When the lagged candle falls in an
  exchange outage, its close is the last close before it (R1: without this, 1.1% of development hours were
  undefined, below the 99% gate of §11; found from coverage counts, before any outcome);
* HAR log realised variance over 1 hour, 1 day and 1 week (`market.base`), and over 30 days;
* log volume relative to its 30-day mean;
* the taker-buy share.

**Combined block, c_t = [n_t, m_t].** Each block is divided by the square root of its number of dimensions, so the
two blocks carry equal total variance.

## 4. Buckets (fitted once on the development window, then frozen)

**Arms.** A state source (N: news only, Mk: market only, C: combined), crossed with a fitting method. Every method
is fitted on the development rows only, per window H, on the standardised state x and the development targets
ỹ = (y_H − ȳ_dev)/sd and ẽ = e_H/sd (§5; development sds). The future-regime class is the development tercile of ỹ
crossed with the tercile of ẽ (9 classes).
* **U (unsupervised):** k-means (k-means++, 50 starts, seed 20261208) on x.
* **S, four supervised algorithms:**
  * **GMM-J, Gaussian kernels.** A Gaussian mixture on the joint vector [x, w·(ỹ, ẽ)], with w chosen so that the
    target block carries the same total variance as the state block. Diagonal covariances, 10 starts, seed
    20261208. A new state is assigned by its posterior over components given x alone: the mixture's x-marginal,
    which needs no target. This is cluster-weighted modelling: each bucket is a joint regime of state and outcome.
  * **SupCon, contrastive learning.** An encoder (x → 64 → 64 → 8, ReLU, output on the unit sphere) trained with the
    supervised contrastive loss of Khosla et al. (2020) on the 9 future-regime classes. Temperature 0.1, batches
    of 512, Adam (learning rate 10⁻³, weight decay 10⁻⁴), 3,000 steps, seed 20261208, CPU, deterministic. Then
    k-means on the embedding.
  * **sUMAP, non-linear dimension reduction.** UMAP fitted with the 9 classes as its target (umap-learn
    `fit(X, y)`: categorical target metric, target weight 0.5), 5 components, 30 neighbours, min_dist 0,
    random_state 20261208. New states are placed with the frozen map's `transform`. Then k-means on the embedding.
  * **PLS, the drafted reference.** Partial least squares with 2 components from x to (ỹ, ẽ), then k-means on the
    two scores.

  Each algorithm's hyper-parameters are fixed here and not tuned. Only K is chosen, by the rule below.

**Fit months and record months (R1).** A supervised method scored on its own training rows shows its training labels
in the records. sUMAP is the extreme case: a training state's nearest neighbour is itself. So the development window
is split by calendar month:
* **fit months A** (odd months: April 2020 is even, so A = May, July, … of 2020 and January, March, … of 2021): every
  algorithm, its standardisation of the targets, the 9-class cut points and the k-means centroids are fitted on A;
* **record months B** (the even months): bucket outcome records (§6), abstain thresholds, the year-sign check and
  the development μ of the power table come from B, assigned exactly as validation states are, from x alone.

The frozen model fitted on A is the one applied to 2022–24. The state standardisation (§3) and the K rule use all
development rows; neither uses an outcome.

**Number of buckets (outcome-free rule).** K is the largest value in {3, …, 12} for which every bucket has:
* at least 10 episodes in the development window, where an episode is a maximal run of consecutive days whose
  00:00 UTC state falls in the bucket; and
* at least 5% of development days.

This rule guards against the main risk: a bucket that is one historical episode in disguise.

**Abstaining.** A state farther from its nearest centroid than that bucket's development 95th percentile of
distances is assigned to no bucket. For GMM-J, a state whose x-marginal log density under its assigned component is
below that component's development 5th percentile is assigned to no bucket. No bet is made, and the volatility
forecast stays at HAR.

## 5. Decision times and targets (the three windows)

| Window H | Decision times (UTC) | Positions held over |
|---|---|---|
| 1 hour | every hour | (t, t + 1 h] |
| 4 hours | 00, 04, 08, 12, 16, 20 | (t, t + 4 h] |
| 1 day | 00:00 | (t, t + 1 day] |

The periods tile the window without overlap. Entry is at the open of the first 1-minute bar after t
(`market.targets`).

* **Return:** y_H, the log return from entry at t to entry at t + H.
* **Volatility:** v_H, the log of realised variance over (t, t + H] (sum of squared 1-minute returns).
* **HAR benchmark:** h_H, the forecast of v_H by the crypto_news S5 machinery on M's HAR terms. It uses an
  expanding window from 2020-01-01, a monthly refit and the log link with smearing.
* **Volatility surprise:** e_H = v_H − log h_H.
* **Risk state (record only):** the tercile of e_H, with cut points from the development window.

## 6. Outcome record, shrinkage and choice (development window only)

For each arm, bucket k and window H, on the development decision times of the record months B:
* m_k: the mean of y_H − ȳ_dev, where ȳ_dev is the development mean at that window. This is excess over drift, so
  a bull market does not make every bucket "long".
* g_k (R2): the log of the bucket's mean of RV/h, relative to the mean of RV/h over all scored record-month rows:
  g_k = log(mean_k(RV/h) / mean(RV/h)). The year-sign check uses the same quantity within each year.
* Their Newey–West standard errors (lag 5 periods; for g_k by the delta method, se(mean RV/h) / mean RV/h).
* **Shrinkage (empirical Bayes).** Each mean is shrunk toward 0 by τ² / (τ² + s_k²), where
  τ² = max(0, var_k(m_k) − mean_k(s_k²)). If τ² = 0, every bucket shrinks to 0 and nothing is chosen.

**Chosen for return bets, with side = sign of the shrunk mean,** if both hold:
* |shrunk m_k| exceeds the bucket's expected cost per period. That cost is 2 × 5 bp × (development entries into k ÷
  development periods in k) at that window, so persistent buckets are cheaper to hold.
* The raw mean has the same sign in the 2020 and the 2021 record months.

**Chosen for volatility,** if both hold:
* |shrunk g_k| ≥ 0.05 (about 5% in variance);
* the raw mean has the same sign in the 2020 and the 2021 record months.

If nothing is chosen for a cell, that cell makes no bet. It is reported as "no bucket chosen" and cannot pass.

## 7. Bets, statistics and the decision

**Return bets (validation).**
* Position d_t = the side of the chosen bucket containing the state at t, else 0.
* Net per period: r_t = d_t(exp(y_t) − 1) − c·|d_t − d_{t−1}|, with c = 5 bp per side (10 bp as the stress cost).
* **Statistic μ_R:** the mean over all periods with a defined state of (d_t − d̄)(exp(y_t) − 1) − c·|d_t − d_{t−1}|.
  * d̄ is the mean position over the window. This is the constant-exposure placebo baseline of DESIGN_RULES rule
    5: a strategy with the same net long share but no timing earns 0, so market drift cannot pass.
  * The net per bet period and the absolute net are records and condition 3.

**Volatility (validation).**
* Forecast ĥ_t = h_t·exp(shrunk g_k) if t's bucket is chosen, else h_t.
* **Statistic μ_V:** the mean over periods of QLIKE(RV_t, h_t) − QLIKE(RV_t, ĥ_t). It is positive if the buckets
  improve on HAR.
* **Economic record:** always-long BTC sized to a volatility target (exposure = min(2, σ*/√forecast), σ* the
  development median), with ĥ against h. Recorded: net at 5 bp, Sharpe ratio, maximum drawdown and turnover.

**Inference.** p = the larger of:
* the one-sided Newey–West p (lag 5 periods);
* a stationary bootstrap p (mean block 10 periods, 100,000 draws, seed 20261208).

**Primary family (m = 24):** arm C, BTC, the four S algorithms × the three windows × {return, volatility}. Holm
within the family. The admission level comes from DESIGN_RULES rule 2: α = 0.10 / N, with N fixed at the lock (§12,
O2).

**A cell passes if all of these hold:**
1. Its Holm-adjusted p is at or below the admission level.
2. **News adds:** μ of the C arm is above μ of the Mk arm with the same algorithm (the same pipeline on price
   state alone), as a point estimate.
3. Return cells: the absolute net per period of the bets is above 0 at 5 bp and at least 0 at 10 bp.
   Volatility cells: the economic record is reported, but it is not a condition.
4. μ is above 0 in at least 2 of 2022, 2023 and 2024.
5. At least 40 bet periods (return) or 40 adjusted periods (volatility), from at least 10 distinct episodes.
6. The committed power table gives P ≥ 0.5 (DESIGN_RULES rule 3). A cell below that becomes a precision estimate
   (rule 6, §8) and cannot pass.

The co-primary all-data estimate of rule 5 does not apply: buckets, sides and thresholds are chosen on the fit
window, so fit and holdout are not exchangeable.

## 8. Power (rule 3) and precision estimates (rule 6)

* P = Φ(δ/SE − z), where:
  * δ = ½ × the development estimate of μ, the usual haircut;
  * SE = σ·√(D/n), with σ, D (the variance inflation from persistence) and n (the expected validation periods)
    measured on development;
  * z is the admission z after the Holm step for the smallest p.
* The table is committed with the development choices, before the lock.

**Rough scale, before the development pass.** Validation σ equal to development σ (BTC: 80.4 bp per hour, 160.5 bp
per 4 hours, 376.9 bp per day), bets in 40% of periods and D = 1. Smallest net timing edge detectable at 80% power:

| window | periods (2022–24) | bet periods | SE | at α = 0.10/45, Holm 24 (z 3.74) | Holm 6 (z 3.37) |
|---|---:|---:|---:|---:|---:|
| 1 hour | 26,304 | ~10,500 | ~0.8 bp | ~3.7 bp per hour | ~3.4 bp |
| 4 hours | 6,576 | ~2,630 | ~3.1 bp | ~14 bp per 4 hours | ~13 bp |
| 1 day | 1,096 | ~440 | ~18 bp | ~82 bp per day | ~76 bp |

Testing four algorithms instead of one raises the detectable edge by about 9%.

So the 1-day cells will very likely be precision estimates, not pass/fail reads, unless development shows a very
large effect.

**Precision rule for a cell with P < 0.5,** on the 95% interval of μ:
* upper bound below 0: stop;
* lower bound above 0 at the stress cost: propose a powered read on new data;
* otherwise: measurement only.

## 9. Controls, placebos and secondary families (measurement; Holm within each family)

* **Market alone:** the Mk arm with each S algorithm (24 cells; also condition 2's comparator).
* **News alone (idea 1):** the N arm with each S algorithm (24 cells).
* **Combined, unsupervised:** C-U (6 cells).
* **Placebo:** the frozen C buckets with the news block taken from t − 52 weeks in the validation window (24 cells).
  It should fail.
* **ETH:** the C arm with ETH-tagged news and ETH's market block, each S algorithm; ETH return and ETH log RV
  (24 cells).
* **Records for every arm:**
  * K, the share of periods bet, turnover and the abstain share by year;
  * each bucket's validation mean next to its development record (calibration);
  * the risk-tercile hit rate of the chosen volatility buckets.
* **Dropped in R1, before any outcome:** the all-news state, the annual refit and the ETH − β·BTC target.

## 10. Samples and earlier reads (disclosed)

| Window | Span | Use |
|---|---|---|
| Development (open) | 2020-04-01 – 2021-12-31 decision times; state history from 2019-10 | every choice in §3–§6 and the power table |
| Validation (one locked read) | 2022-01-01 – 2024-12-31 | the primary family |
| Confirmation (survivors only; O1) | 2025-01-01 – 2025-12-03, and katelabs 2026-02-01 – 2026-04-30 | sign of μ and net at 5 bp, in each |

**2022–24 is not fresh for these targets.**
* BTC and ETH returns and log variance on 2022–24 were read against news features by crypto_news lock 1 (A1–A3,
  stages 1 and 2) and lock 2.
* Volatility of 8 coins, BTC and ETH included, was read by ledger rows vol-1 and sent-1 on 2022-01 – 2026-11-27,
  and by text-1 (headline text) on 2022–24.
* **So the 2025 window is not fresh for volatility either.** It is fresh only for news-based hypotheses about
  returns.
* This design was written after those nulls. Its selective betting was motivated by them, and by the exploratory
  `POSTHOC_regimes.md`.
* The bucket question itself has not been read on any window.

## 11. Guard, tests and lock

* **Contract tests on real fixtures, each shown to fail on a planted fault:**
  * no headline usable after t enters n_t (mutation: publication time without L);
  * centroids, abstain thresholds, the projection and the records use development rows only (mutation: one
    validation row);
  * the abstain rule;
  * episode counting;
  * the shrinkage formula;
  * the cost on position changes (identity: always long at zero cost equals the mean of exp(y) − 1);
  * d̄ is computed over the scored window and nothing else;
  * each S algorithm assigns a validation state from x alone (mutation: a target leaks into the assignment);
  * refitting with the same seed gives the same buckets (determinism);
  * the bootstrap p of a series with mean 0 is near 0.5, and of a series shifted by 5 standard errors is near 0.
* **Inspection before the lock (rule 11),** for each C-arm bucket of each S algorithm:
  * its episode dates;
  * the 10 most-weighted headlines on its 3 most central days;
  * its mean market state.

  Written to `INSPECT_BUCKETS.md` and read before the lock.
* **Development pass:** K, centroids, thresholds, projections, records, choices and the power table, all on
  2020–21 → `DEV_BUCKETS.json` / `.md`. No validation target is computed.
* **Quality gate:**
  * a defined state at ≥ 99% of decision times;
  * rows equal to those expected per window.

  Records are saved and committed before any non-zero exit.
* **The read** runs only after a committed and pushed `LOCK.json` records the commit, the code hash
  (`research/news_buckets/`), this plan's hash and the store revisions. Its DATA_USE row is added with the lock.

## 12. Owner decisions

**Decided by the owner, 2026-12-08:**
* **O1:** (a). 2022–24 is the locked validation read. A surviving cell is confirmed on 2025, and on what exists of
  2026. The only 2026 news held is katelabs, 2026-02-01 – 2026-04-30 (25,407 headlines). The katelabs dataset on
  the Hub has no later file (checked 2026-12-08).

  Confirmation is sign only, as in `PREREG_crypto_news.md` §5: the sign of μ and the net at 5 bp must hold in each
  confirmation window.
  * 2025's archive mix thins during the year: CryptoCompare ends 2025-02-01, CryptoPanic 2025-08-27, CryptoVision
    2025-12-03.
  * Katelabs is a single archive whose news has never entered a fitted state.
  * Volatility in both windows was read by vol-1 and sent-1. So a volatility confirmation there is not fresh; a
    return confirmation is.
* **O3:** C-S, the combined state with the supervised projection, is the primary arm.
* **O4:** coin-tagged headlines. For the altcoin plan, the owner adds information flow from other coins: BTC's and
  ETH's news and price states as inputs to each altcoin's state.

* **O2 and O5 (owner, 2026-12-08: "seems like you know what to do", read as accepting both recommendations):**
  * **O2:** DESIGN_RULES rule 2. α = 0.10/N, with Holm within the family. With N = 45 and 6 tests, the smallest p
    must be ≤ 0.00037 (z 3.37). N is fixed from the combined ledger at the lock.
  * **O5:** the crypto_news reads are now in `DATA_USE.md` on this branch, as rows cn-1 (counts in N) and cn-2
    (measurement only; N unchanged). The rows from `research/volforecast-20261128` (vol-1, sent-1, text-1) are
    combined when the branches are merged, before the lock.

**N at the lock (2026-12-08).** The ledger counts each primary hypothesis of a locked read (the "n read" column):
DESIGN_RULES' N = 38 on 2026-10-31 is rows 4–10 (35) plus E-val (2) and E-soft (1). Since then: vol-1, sent-1 and
text-1 (1 each), clust-2 (2), crypto_news lock 1 (cn-1: its primary family of 28 cells) and this read (24 cells).
**N = 38 + 3 + 2 + 28 + 24 = 95**; α = 0.10/95 = 0.00105; with Holm over 24, the smallest p must be ≤ 4.4 × 10⁻⁵
(z 3.92). The figure of 45 in O2 counted cn-1 and this read as one each, against the ledger's own convention. The
development power table is computed with N = 95.

## 13. Not claimed

* Nothing here is shown to make money. The development records are in-sample by construction.
* The buckets are not claimed to be topics or regimes in any deeper sense. They are regions of a state space with a
  development outcome record.
* Publication times are the outlets' and the scrapers'. L = 30 minutes is a guard, not a measurement.
* No market impact or funding cost is modelled beyond the per-side cost.
* This is an in-project draft by an AI session. No separate session or person has reviewed it.

## 14. Next, separately: altcoins

The 1-minute spot klines of 90 coins that the news tags often: `research/news_buckets/fetch_binance_alts.py`,
2019-07 – 2024-12, Binance checksums, delisted coins included. Checked 2026-12-08 by `alts_check.py`
(`ALTS_CHECK.md`): 3,808 of 3,808 zips, 165,268,352 bars, no failure (grid, duplicates, bar consistency, prices,
taker volume). Records the altcoin plan must handle:

* **Reused tickers.** LUNAUSDT has no bars from 2022-05-13 00:39 to 2022-05-31 06:00; the bars after the gap are taken
  to be the new Terra token (from memory of Binance's renaming, not checked here; the alias table confirms it).
  FTTUSDT has no bars from 2022-11-15 04:29 to 2023-09-22 08:00 (311 days). A dated alias table is needed for these
  and for LUNC, MATIC to POL, and BTT.
* **Exchange-wide outages.** The same gaps appear across most symbols: 2021-08-13 (54 symbols), 2021-04-25, 285
  minutes (48), 2020-12-21 (46), 2021-09-29 (28). Months 2019-08 and 2021-04 are at 98.9% for 22 and 48 symbols.
  Decision times that fall in a gap have no entry bar.

A per-coin or pooled version of this design gets its own plan.

## Appendix A. Search record for the algorithms (R1, 2026-12-08)

Access is `search-summary` for every row: only the search engine's summaries were read; no page was opened.

| Query | What the summaries pointed to | Used for |
|---|---|---|
| "statistical jump model market regime detection features Nystrup Mulvey" | Shu, Yu and Mulvey (arXiv 2402.05272): jump models in place of HMMs, penalty chosen on validation Sharpe; sparse jump models | considered; not used (its states are unsupervised; noted for the altcoin plan) |
| "supervised clustering SHAP values gradient boosting regimes" | arXiv 2510.08737 (SHAP-based supervised clustering); Lundberg et al. 2019 credited with the idea | considered; not used |
| "market regime clustering … hidden Markov model k-means Wasserstein" | Horvath, Issa and Muguruza (arXiv 2110.11848): Wasserstein k-means against moment k-means and an HMM | considered; not used (clusters return distributions, not a news state) |
| "cryptocurrency regime classification news embeddings price features …" | fragmentary; nothing on this exact design | none |
| "supervised contrastive learning financial time series market regime embedding clustering" | theses applying supervised contrastive learning to market states; contrastive embeddings then clustering | SupCon |
| "UMAP supervised dimension reduction target labels transform new data documentation" | umap-learn docs: `fit(X, y)`, `transform` for new data, categorical target metric, target weight 0.5; a 2026 study finds it weaker for continuous targets | sUMAP, with 9 classes instead of a continuous target |
| "Gaussian mixture model market regimes cluster-weighted modeling joint input output mixture regression finance" | arXiv 2205.00605 (Gaussian clusters with local linear maps, for regimes); GMM regime papers | GMM-J |

* The supervised contrastive loss is Khosla et al. (2020, arXiv 2004.11362), cited from memory and not re-read.
* The umap-learn arguments were checked against the installed package (0.6.0), not the web page.
* Searches stopped at these seven queries. Nothing here claims these algorithms are the best for this question.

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
