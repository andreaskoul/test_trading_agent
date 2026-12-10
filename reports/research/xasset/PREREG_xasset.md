# xa-1: cross-asset crypto states and a deep cross-asset network for future volatility and returns

Pre-registration, written 2026-12-10, before any outcome of this study is computed. Development uses only
2020-02-01 – 2021-12-31, which is an open window that earlier studies have already read. The guard
(`research/crypto_news/guard.py`) refuses anything later until a committed lock exists.

## 0. Origin, delegation and what this study is not

**Owner request (2026-12-10, verbatim):** "also i'd like to create a cross asset bucket clusterinng and possibly train
a deep neural et on finding pattterns from past trading +news cross asset correletion to future vol + returns. lets
leverage the depth and complexity along withour max data to see if we ca find some edge to make profit. decide on my
behalf"

The owner delegated the design. Every choice below is Claude's, made before outcomes were seen. Each is marked
**[decision]** with its reason.

**Earlier reads this study must respect** (`RESEARCH_STATE.md` and `DATA_USE.md` on branch
`research/volforecast-20261128`; `DATA_USE.md` here):

* **vol-1** (daily volatility, 8 coins, 2022-01 – 2026-11). Its finding was that the HAR is near the ceiling of free
  daily data. Dynamic models help at 1–5 days.
* **sent-1** (crypto attention, implied-vol and positioning proxies) and **text-1** (headline sentiment). Neither
  adds anything to daily volatility at 1–31 days. Both name "a same-day (intraday) design" as the condition for
  reopening the question.
* **cn-1, cn-2, cn-1h, cn-2h and nb-1.** BTC/ETH returns at 15 min – 1 day from headline geometry, futures metrics
  and news-state buckets, all on 2022–24. No news cell passed. 2022–24 has now been read five times for BTC/ETH
  returns.
* **ne-1 and ne-2** (2020–21). No minute-scale price reaction to headlines.

**Why this is a different question (RESEARCH_STATE §1 rule 2):**
* It is intraday: hourly decisions at 1 h, 4 h and 24 h.
* It is cross-asset: 30 coins at a time, with the network attending across coins.
* Its return question is cross-sectional (which coins beat the others), not BTC/ETH timing.
* Its model class (a set transformer over coins) has not been read on these data.

The 24 h volatility cells are closest to vol-1's 1-day crypto question. They are disclosed as such, and their reuse of
2022–24 is counted in N.

**Not claimed:** a result here is a research finding, not a trading rule. A survivor goes to a sealed read
(2025 onward), only with the owner's sign-off, and then to a forward paper record. Nothing here changes the fund
(CLAUDE.md rule 13).

## 1. Questions

* **B, the cross-asset state buckets.** Does a cluster label of the market's cross-asset state predict future
  volatility or the market's return, beyond the benchmark?
* **D, the deep cross-asset network.** Does a network over the coins' recent trading, their news and the market's
  state forecast the following better than the benchmarks?
  * each coin's realised variance;
  * each coin's return relative to the other coins, well enough to trade a long-short book after costs.

**Secondary questions (measurement only):**
* Does depth matter? D against ridge and gradient-boosted trees on the same inputs.
* Does news matter? D against D without news.
* Does the cross-coin attention matter? D against D without attention across coins.
* Does better volatility pay? A volatility-targeted basket using D, against one using the benchmark.

## 2. Data

### 2.1 Bars

Binance spot 1-minute klines, USDT pairs, verified against Binance checksums at download (`binance_manifest.json` and
`binance_alts_manifest.json`; content checks in `news_buckets/ALTS_CHECK.md` and `crypto_news/BINANCE_CHECK.json`).

* Symbols: BTC, ETH and the 90 altcoins, less WBTC.
* **[decision] WBTC is excluded.** It is a wrapped claim on BTC, so its returns would restate BTC's.
* Range used: from 2019-07 for altcoin feature history. Decisions start 2020-02-01.
* **[decision] Decisions start 2020-02-01 because the headline population starts 2020-01-01.** The news features
  need 30 days of history.
* 2025 and later are not read: altcoin files for 2025 were never fetched, and BTC/ETH 2025 is reserved.

### 2.2 Hourly aggregation (frozen at first use)

Each minute bar k has a 1-minute log return:
* r_k = log(close_k / close_{k−1}), if bar k−1 exists (the previous minute);
* otherwise r_k is missing.

Each UTC hour h = [h, h+1h) has:

| quantity | definition |
|---|---|
| minutes | bars present in the hour |
| close | close of the last bar in the hour |
| rv | Σ r_k² |
| rv_down | Σ r_k² over r_k < 0 |
| zero_share | share of r_k equal to 0 |
| qvol | Σ quote volume |
| trades | Σ trades |
| taker | Σ taker-buy quote volume |

Hourly files are written once per symbol and month, from the verified zips, with sha256 in a manifest. Recorded months
are never recomputed. A decision time t is the top of an hour. It uses only hours that end at or before t, so it uses
only minute bars with open_time < t. This is checked by the future-invariance contract test in §8.

### 2.3 Universe, point in time

**[decision]** At the start of each month m, a symbol is eligible if all of the following hold:
1. Its first minute bar is at least 60 days before m.
2. The share of zero 1-minute returns over the 30 days before m is at most 0.5. This excludes tick-bound prices.
3. It ranks in the top 30 by median daily quote volume over the 30 days before m, among symbols meeting 1 and 2.
4. It is not LUNAUSDT from 2022-05-01. The ticker was reused for a new chain on 2022-05-28; the old chain trades as
   LUNC, which is a separate symbol here.

The universe is fixed for the month.

**Disclosed limit (selection).** The 90 altcoins were chosen in 2026 by their 2020–24 headline counts
(`fetch_binance_alts.py`), which is hindsight. Collapsed coins are kept (LUNA, FTT), and rule 3 is point in time
within the set, but it cannot remove the set's own selection. Long-short results are read with this in mind.

### 2.4 News

* **Source.** The kept headline stream of the crypto-news study at latency L = 30 min (`stream.py`, as in cn-1's
  primary), after the near-duplicate rule (θ = 0.94).
* **Informative flag.** hq-1's frozen informative flag (`headline_quality/`).
* **Coin tags.** As in `headline_quality/coins.py`: the union of the archives' typed coin fields. CryptoCompare
  categories count only where the code appears in another archive's coin-only field.

Defined for each coin and window:
* n_inf: informative headlines tagged with the coin;
* n_all: all kept headlines tagged with the coin.

Defined for the market:
* the informative headline count;
* the 16-component PCA of the mean FinLang embedding of the informative headlines in the last 24 h. The PCA is fitted
  once on development headlines.

**[decision]** Binance futures metrics and funding are not used. They exist for BTC/ETH only and start 2020-09, and
cn-2 already measured them.

## 3. Features at decision time t

Write σ30 for the coin's mean hourly rv over the 30 days before t. All features are scale-free across coins, except
the two level features (marked "level").

**Per coin (29):**

| group | features |
|---|---|
| returns | log returns over 1, 4, 24, 72 and 168 h, each divided by √(σ30·w) |
| relative volatility | log(rv_w / (w·σ30)) for w = 1, 4, 24 and 168 h; log σ30 (level) |
| downside share | rv_down / rv over 24 h |
| abnormal activity | log quote volume over 1 h and 24 h against the 30-day mean per hour; trades over 24 h likewise |
| taker share | taker share − 0.5 over 1 h and 24 h |
| relative to the market | the coin's 24 h and 168 h return minus the equal-weight (EW) universe's, normalised as above |
| co-movement | 168 h beta and correlation to the EW universe; 168 h correlation to BTC |
| news | log1p n_inf over 1, 24 and 168 h; n_inf over 24 h against its 30-day mean; log1p n_all over 24 h; n_all over 24 h against its 30-day mean |
| size and age | log 30-day mean quote volume (level); log age in days, capped at 365 |

**Per-coin sequence, for D only.** The last 24 hourly steps of five channels:
* the hourly return / √σ30;
* log(rv / σ30);
* abnormal hourly volume;
* taker share − 0.5;
* log1p n_inf.

**Market state S_t, the bucket inputs (12):**
1. EW 24 h return;
2. EW 168 h return;
3. abnormal EW volatility (log EW rv over 24 h against its 30-day mean);
4. mean pairwise correlation of hourly returns over 168 h;
5. the same over 24 h, minus item 4;
6. the 168 h absorption ratio (largest eigenvalue share);
7. cross-sectional dispersion of 24 h returns divided by EW 24 h volatility;
8. breadth (share of coins up over 24 h);
9. BTC 24 h return minus the EW altcoins' 24 h return;
10. abnormal EW quote volume over 24 h;
11. abnormal informative headline count over 24 h;
12. EW taker share − 0.5 over 24 h.

**Market context m_t, for D and the trees.** S_t, plus:
* hour-of-day and day-of-week as sine and cosine;
* the news PCA-16;
* a no-news flag.

**Coverage rule.** A coin's features at t are defined if all of the following hold:
* the last hour has ≥ 50% of its minutes;
* the last 24 h and the last 168 h each have ≥ 90%;
* σ30 is defined (≥ 90% of minutes over 30 days).

**[decision]** The bars are loose enough that a Binance maintenance outage of up to 2 h does not remove a day of rows.

## 4. Targets, for H ∈ {1, 4, 24} h

* **Variance:** RV_{i,t,H} = Σ hourly rv over [t, t+H). The modelled quantity is y = log(RV / (H·σ30)).
* **Return:** R_{i,t,H} = log close_{t+H−1h} − log close_{t−1h}.
* **Residual return:** R minus the EW mean of the scored coins at t. It is divided by √(H·σ30) and winsorised at ±5
  for training only.

A target is defined if [t, t+H) has ≥ 90% of its minutes and RV > 0.

## 5. Models

All models are fitted on expanding windows that end 24 h before the first forecast (the purge).

* **V0, the volatility benchmark.** A pooled HAR-X by OLS, one per horizon. It regresses y on:
  * the four relative-volatility features and log σ30;
  * log EW rv over 24 h and log BTC rv over 24 h;
  * hour-of-day dummies (23) and day-of-week dummies (6).

  Variance forecasts are exp(ŷ)·H·σ30, times the Duan smearing factor (the mean of exp(residual) in training).
* **R-lin, ridge.** On the 29 per-coin features plus m_t, one model per target. The penalty is chosen from 10^k,
  k = −2…4, on the last 15% of the training span (time-ordered, with the purge).
* **R-gbm, LightGBM.** The same inputs. Fixed settings: 31 leaves, learning rate 0.05, at least 500 rows per leaf,
  feature and bagging fractions 0.8, bagging every round. The number of rounds (≤ 2,000) is set by early stopping on
  the last 15% of the training span.
* **B, the buckets.** k-means with k = 6 (k-means++, n_init = 50, seed 0) on S_t, standardised by development means
  and standard deviations.
  * The centroids are fitted once on development rows and frozen. For the inner development evaluation they are
    fitted on rows up to 2021-06-30.
  * Out-of-sample labels go to the nearest centroid.
  * **[decision] k = 6 is fixed rather than searched,** so the buckets add no selection.
  * B-vol is V0 plus five bucket dummies.
  * B-ret forecasts the next-H EW return by the training mean of that return in the current bucket.
* **D, the deep cross-asset network (PyTorch, CPU).** For each decision time t, the input is the set of scored coins.
  1. Each coin gets an embedding: an MLP on its 29 features, plus a dilated 1-D convolution on its 24 × 5 sequence.
     Both have width d.
  2. The market context modulates each embedding by FiLM: γ(m_t) ⊙ e + β(m_t).
  3. L pre-norm transformer layers (4 heads, feed-forward 2d, dropout 0.1) attend across coins, with no coin identity
     or position.
  4. Six linear heads predict y for H = 1, 4 and 24 h and the normalised residual return for H = 1, 4 and 24 h.
  * Loss: mean squared error over the defined targets.
  * Optimiser: AdamW (learning rate 1e-3, weight decay 1e-4). Batch: 32 decision times.
  * Early stopping: patience 3 on the last 15% of the training span; at most 25 epochs.
  * Seeds: an ensemble of 5, averaged.
  * Variance forecasts are smeared as for V0, with residuals from the early-stopping span.
  * **Development grid:** d ∈ {32, 64} × L ∈ {1, 2}. The choice is the lowest mean validation loss (the training loss)
    over 3 seeds on the inner evaluation span.
  * **[decision] A set transformer over coins with market gating,** because the only deep model this programme has
    adopted is MASTER, which has the same shape over stocks (`quant_trials/SP500_TRANSFORMERS.md`). Features are
    hand-aggregated at several horizons, rather than a long raw sequence, so that a CPU can fit the refits.
* **D-noNews:** D with every news input set to zero, in training and in forecasting; 3 seeds.
* **D-noX:** D with L = 0 (no attention across coins; the market gating is kept); 3 seeds.

## 6. Windows

* **Development (open):** decisions from 2020-02-01 to 2021-12-31.
  * Inner fit: decisions to 2021-06-30. Inner evaluation: decisions from 2021-07-02 (after the purge) to 2021-12-31.
  * Every selection in §5 is made on the inner evaluation span. Its results are open, and they are the power inputs
    of §7.3.
* **Dry run:** the read's code on 2021-01-01 – 2021-12-31, with quarterly refits from 2020-02-01. It checks the
  pipeline and the gate only, and its content is inspected (CLAUDE.md rule 11).
* **Validation read (locked, once):** decisions from 2022-01-01 to 2024-12-31 (24 h targets end 2024-12-31 23:59).
  * Refits on each quarter's first day: 12 refits, each on all decisions from 2020-02-01 to the refit time less 24 h.
  * D's selected configuration and every rule are frozen in the lock.
* **Sealed read:** 2025 onward, only for survivors and only with the owner's sign-off. Altcoin files for 2025 would
  have to be fetched then.

## 7. Evaluation

### 7.1 Statistics

* **QLIKE** for variance forecasts F: L = RV/F − log(RV/F) − 1.
* **Volatility statistic.** For a cell (model M against benchmark M0):
  1. At each decision time t, take the mean over scored coins of L(M0) − L(M).
  2. Over t, take the mean of that series.
  3. Compute a Newey–West t with lag max(H, 24) and a one-sided p.
* **Rank IC.** The Spearman correlation at each t between the predicted and realised residual return, averaged over t,
  with a Newey–West t (lag H).
* **The long-short book E1, for H = 4 and 24 h.** Rebalancing is every H, on aligned times (00:00, 04:00, … UTC; or
  00:00).
  1. Rank the scored coins by predicted residual return.
  2. Enter longs from the top quintile and shorts from the bottom quintile.
  3. Hysteresis: a long is held until its rank falls below the median, and a short until its rank rises above it.
  4. Each side is equally weighted to 1.
  5. Gross result per period: mean long return − mean short return.
  6. Cost: c × Σ|Δw| over both legs (entering costs one side, a flip two).
  7. Net = gross − cost. The statistic is the mean net per period, with a Newey–West t (lag 5).
* **Costs (DESIGN_RULES §1, restated for crypto perpetuals).**
  * h_L = 7 bp per side: the Binance USD-M taker fee of 5 bp plus 2 bp half-spread for top-30 coins.
  * h_R = 10 bp per side.
  * **[decision]** Shorts need perpetuals, so the live trade is the perpetual. Funding is not modelled: altcoin funding
    data were not fetched. This is a disclosed limit.
* **The timing book for B-ret.** Each period, the position on the EW basket is +1 or −1, the sign of the bucket's
  training mean. The cost is c × |Δposition|.

### 7.2 Primary cells (deciding, subject to the power gate)

Ten cells. Holm within the family. The programme bar is α = 0.10 / N\*, with N\* = 95 + 10 = 105, so one-sided
p ≤ 0.000952 (z ≥ 3.105).

| cell | comparison | test (one-sided) | further conditions |
|---|---|---|---|
| D-vol-1, D-vol-4, D-vol-24 | D against V0 | QLIKE statistic > 0 | (a) QLIKE ratio D/V0 ≤ 0.99; (b) statistic > 0 in at least 2 of 2022, 2023 and 2024 |
| B-vol-1, B-vol-4, B-vol-24 | B-vol against V0 | QLIKE statistic > 0 | as above |
| D-ret-4, D-ret-24 | E1 on D's forecasts | net at h_L > 0 | (a) net at h_R ≥ 0; (b) net at h_L > 0 in at least 2 of the 3 years; (c) mean rank IC > 0 |
| B-ret-4, B-ret-24 | B-ret against the training-mean forecast | Clark–West t > 0 | (a) timing book net at h_R > the EW basket held long; (b) R² gain > 0 in at least 2 of the 3 years |

A cell passes if its Holm-adjusted p ≤ 0.05, its raw p meets the programme bar, and every further condition holds.

### 7.3 Power gate (DESIGN_RULES §3)

This is done before the lock, from the inner evaluation span. For each cell:
* the plausible effect δ is ½ × the inner estimate;
* SE is the inner Newey–West standard error × √(n_inner / n_read);
* P = Φ(δ/SE − 3.105).

**Cells with P ≥ 0.5 are confirmatory and count in N.** The others are precision estimates (DESIGN_RULES §6). Their
95% interval is reported with these decision rules:
* For return cells:
  * upper bound < 0 at h_L: stop;
  * lower bound > 0 at h_R: propose a powered read on new data;
  * otherwise: measurement only.
* For volatility cells, the same rule on the QLIKE statistic, with 0 as the hurdle. They do not count in N.

The power table is committed with the lock.

### 7.4 Secondary families (measurement only; Holm within each; nothing admitted)

* **S1, depth.**
  * Volatility: D against R-lin and against R-gbm (QLIKE statistic, 3 horizons each).
  * Returns: rank IC and E1 net at h_L for R-lin and R-gbm.
* **S2, news.** D against D-noNews: the QLIKE statistic at 1, 4 and 24 h, and E1 net at 4 and 24 h.
* **S3, cross-asset attention.** D against D-noX, on the same measures as S2.
* **S4, volatility pays?** An EW basket held long, scaled each day at 00:00 UTC to a 60% annualised target with the
  1-day variance forecast, capped at 2× and with cost h_R. Report the Sharpe ratio and net return for D, V0 and
  unscaled.
* **S5, breakdowns.** BTC/ETH against altcoins; by year; by bucket.
* **S6, the 1 h book.** E1 at H = 1 h (rebalanced hourly).
* **S7, coin groups (no training).** Each day at 00:00 UTC:
  1. Cluster the universe into 5 groups by average linkage on the trailing 30-day correlation.
  2. Signal: minus (the coin's 24 h return − its group's mean).
  3. Trade the E1 book on that signal.

## 8. Gates, contracts and records

* **Quality gate.** The read saves, commits and pushes its records first, then exits non-zero (CLAUDE.md rule 9) if
  any of the following holds:
  * in any year, scored rows for any horizon are < 98% of the eligible coin-hours;
  * any month has fewer than 25 eligible symbols;
  * any refit has a non-finite forecast;
  * any model's forecasts are constant within a refit;
  * the frozen hourly files differ from their manifest.
* **Contract tests (`research/xasset/test_xasset.py`, run before the lock and the read).** Each test has a planted
  fault that it must catch, and the catches are recorded.
  * **Future invariance:** features at t are unchanged when every bar from t on is altered. The planted fault reads
    the bar at t.
  * **Purge:** no training target window overlaps a forecast's decision time.
  * **Universe point in time:** eligibility for month m is unchanged when every bar from m on is altered.
  * **Cost accounting:** a known position path gives the known cost.
  * **Book hysteresis:** a fixed path is checked.
  * **Newey–West t and Holm:** checked against reference values.
* **Lock (`LOCK.json`).** It records:
  * the code sha256;
  * D's chosen configuration and the other development choices;
  * the bucket centroids;
  * the hourly manifest sha256;
  * the power table and which cells are confirmatory;
  * the read end, 2024-12-31 23:59:59.

  A `DATA_USE.md` row is added with the lock, before the read.
* **Development records:** `DEV.json` and `.md`, with every inner-span number for every model.

## 9. What would and would not count as an edge

* **An edge is a passing D-ret or B-ret cell.** That is a cross-sectional or timing book that earns more than 7 bp per
  side on 2022–24 at the programme's bar, is not negative at 10 bp, and is positive in at least 2 of the 3 years.
  Its next step is the sealed 2025 read, with the owner's sign-off.
* **A passing volatility cell is a better risk forecast, not profit by itself.** S4 shows whether it pays as sizing.
* **Development numbers are leads, not evidence** (RESEARCH_STATE §1 rule 4). The power gate halves them before use.

**Expectation, stated before any outcome.** The programme's stylised facts say that second moments are forecastable
and returns nearly not, and that costs bind (RESEARCH_STATE §3.1). The prior for the return cells is therefore a
precision estimate near zero. The prior for the volatility cells is a small gain over V0 at 1 h and 4 h.

## Amendment A1 (2026-12-10, before any model was fitted and before any 2022–24 data was read)

**What was seen.** The development panel was built for 2020-02 – 2021-12. Coverage counts only were examined; no
model or outcome statistic was computed.

**What it showed.**
* Exchange-wide Binance outages remove whole decision days for every coin, because of §3's 24 h coverage rule. Days
  affected: 2020-02-19/20, 2020-04-25, 2020-06-28, 2020-12-21/22, 2021-04-20, 2021-04-25 and 2021-08-13.
* Scored rows are 97.6–99.0% of eligible coin-hours (2020 at 24 h: 97.64%). §8's 98% rule would therefore fail on
  outages, not on defects.
* The universe in 2020-02 – 2020-08 has 20–26 symbols, because the zero-return rule excludes tick-bound coins. Every
  month from 2020-10 on has 30.

**Changes.**
1. **The last-hour coverage rule (§3)** "≥ 50% of its minutes" becomes **"≥ 30 valid 1-minute returns"**. This makes
   the 1 h volatility feature always defined.
2. **The first gate condition (§8)** "scored rows < 98% of eligible coin-hours" is replaced by three conditions, each
   checked per year and per horizon:
   * **(a) Unexplained loss.** Expected rows are the eligible coin-hours that the coverage rules alone admit
     (`panel.expected`, computed from minute and return counts with no prices, by a code path separate from the
     features and targets). The gate fails if scored rows fall short of expected rows by more than 0.1% of eligible
     coin-hours, or if any scored row is not expected. On 2020–21 the shortfall is 0 in every year and horizon.
   * **(b) Data sufficiency.** The gate fails if scored rows are < 95% of eligible coin-hours.
   * **(c) Universe size.** The gate fails if the read window has a month with fewer than 25 eligible symbols. This
     condition is unchanged, and it applies to the read window only.

**Reason.** A coverage gate should catch pipeline losses, which (a) checks exactly. Exchange outages are data, and (b)
bounds them.

## Amendment A2 (2026-12-10, before the dry run, before the lock and before any 2022–24 data was read)

**What had been seen.** The development pass was running. Its log had printed the grid's mean inner losses (the
selection criterion of §5). No cell statistic of the inner evaluation span had been read.

**Implementation details fixed here.** These are the code's choices where §5–§7 leave a detail open. None changes a
registered test, cell, window or cost.

1. **D's training subsample (compute).** Each D fit trains on every second decision time of its fit span, with all
   coins at those times. The early-stopping span is used whole. This holds for the grid, the five-seed ensemble and
   both ablations. V0, B, R-lin and R-gbm use every training decision. Reason: CPU time; the validation refits have up
   to 3.4 times the inner fit's rows.
2. **D's other details.**
   * Gradient norms are clipped at 1.0.
   * An epoch counts as an improvement only if the stop loss falls by more than 1e-6.
   * Inputs are standardised on the fit span, and each target by its fit-span mean and standard deviation.
   * The ensemble forecast is the mean of the members' standardised outputs. The smearing factor comes from the
     ensemble's residuals on the stop span.
3. **Missing inputs.**
   * In R-lin, R-gbm and D, a non-finite feature, state or context value becomes the training mean (0 after
     standardisation). Standardised inputs are clipped at ±5.
   * A bucket label goes to the nearest centroid over the finite state coordinates. The squared distance is divided by
     the number of coordinates used.
4. **R-lin.** The registered grid 10^k, k = −2…4, is scaled by n/100: λ = 10^k·n/100 on standardised inputs, so the
   grid does not shrink with the sample size. The chosen penalty is refitted on the whole training span. Duan smearing
   uses its training residuals.
5. **R-gbm.** Early stopping has a patience of 50 rounds. The model used is the one trained on the fit span, at its
   best round; it is not refitted on the whole span. Smearing uses its stop-span residuals.
6. **The 15% span** (R-lin's penalty, R-gbm's rounds, D's early stopping). t_s is the 85th percentile of the training
   rows' decision times. The fit span is t ≤ t_s − 24 h and the stop span is t ≥ t_s.
7. **E1 book.**
   * Only coins with a defined H-target at the rebalance time are ranked. A held coin that drops out is closed, and
     its weight counts in the turnover.
   * The quintile is max(1, ⌊n/5⌋) coins. Ties keep coin order.
   * A long is kept while its rank (0 = best) is < n/2, and a short while its rank is ≥ n/2.
   * With fewer than 5 ranked coins the book is flat for that period, and closing is charged.
   * Turnover is Σ|w_new − w_old| over the target weights.
8. **B-ret.**
   * The EW return is the mean next-H log return of the coins scored at that horizon.
   * A training mean of exactly 0 goes long.
9. **S4.**
   * The basket is the coins scored at 24 h at each 00:00 UTC.
   * Its 1-day variance combines the coins' variance forecasts with the trailing 168 h correlation of hourly returns,
     at equal weights.
   * Leverage = min(2, 0.60/√365 ÷ basket σ). The cost is h_R × |Δleverage|, from 0 at the start.
   * It is reported for D's forecasts, V0's forecasts and unscaled (leverage 1).
10. **S7.**
    * The groups are formed on the coins scored at 24 h at each 00:00 UTC.
    * Correlation uses the trailing 720 hourly returns. The distance is 1 − correlation, with average linkage and 5
      groups ("maxclust").
    * The book is E1 at H = 24 h, at h_L and h_R.
11. **Primary family and precision rule.**
    * Holm runs over all ten primary cells, whatever their power. This is the conservative reading of "Holm within the
      family".
    * B-ret's registered statistic (Clark–West) carries no cost. Its precision rule is:
      * upper 95% bound < 0: stop;
      * lower bound > 0 and the timing book's net at h_R above the long basket's: propose a powered read on new data;
      * otherwise: measurement only.
12. **Dry run.** B's centroids are fitted on all development decisions (2020-02-01 – 2021-12-31), the rule the lock
    uses. The dry run's B cells are therefore in-sample and are not read as results.
13. **Seeds and refits** stay as registered: 5 seeds for D, 3 for each ablation, 12 quarterly refits. A change for
    compute, if the dry run's timing requires one, would be a further amendment before the lock, decided on run time
    alone.
