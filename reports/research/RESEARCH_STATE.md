# Research state (2026-11-29)

Read this before proposing a test. It answers three questions:
1. Has this been tested, and may it be tested again?
2. Which data are still fresh?
3. What have we learnt about the data themselves?

**Sources.** Each line is compiled from the study's own result file (named in the register) and the programme's
working notes. Numbers are copied from those records and rounded to the digits shown. Where a record sits on an
unmerged branch, the branch is named.

**Not claimed.** This file is a summary, not a new result. Where a summary and a record disagree, the record wins.
It is in-project work only, not an outside review.

**Companion files.**
* `DATA_USE.md`: the append-only ledger of every read.
* `DESIGN_RULES.md`: the admission bar, power and cost hurdles.
* `PROTOCOL_fund.md`: what actually trades.

---

## 1. Rules for not testing twice

1. **A spent window is spent for its family of hypotheses.** Re-reading it for the same family, or a near variant,
   is p-hacking. A variant counts as "near" when it uses the same data, a similar signal and the same target.
2. **A new hypothesis may read a spent window only if all three hold:**
   * it is genuinely different;
   * it is pre-registered;
   * the earlier reads are disclosed in the plan (this was done for the volatility proxies and headline text on
     2022–26).

   The admission bar still counts every read (`DESIGN_RULES.md` §2).
3. **A "failed" read with low power is "not shown", not "no effect".** A question closed for low power may reopen
   only with materially more data or a sharper test. A fresh look at the same data does not qualify.
4. **Development leads are not evidence.** In this programme, development gains have repeatedly reversed out of
   sample (§3.2). Only a sealed read or a forward record decides.
5. **Before proposing anything, find it in §2.** If it is there, the "reopen only if" column says what would justify
   a new test.

---

## 2. Register of questions tested

Verdict key:
* **Closed:** the read is spent and the answer was no.
* **Adopted:** in the fund or the research pipeline.
* **Forward:** being recorded live; a verdict is due.
* **Open:** a read is unspent or blocked.

### 2.1 Stock selection and return signals (S&P 500 / 400)

| Question | Verdict | Key out-of-sample figure | Spent data | Reopen only if | Record |
|---|---|---|---|---|---|
| Technical entry timing (support/resistance levels, follow-through gate) | Closed | Levels no better than placebo; gate −19.7 bp/wk (t −0.58) on 2022–25 | 2012–25 news-gap events | Intraday bars or options positioning (new data) | `technicals_backtest.md` |
| News-embedding return models (31 names) | Closed | Holm p = 1 for all three on 2022–25 | 2018–25, 31-name panel | A forward test on live headlines | `quant_trials/DECISION.md` |
| Ready-made transformers on factors (MASTER, TFT, Chronos-2, Timestral) | **MASTER 5-day adopted as a forward book**; others closed | MASTER h5 IC 0.020, t 3.07, Holm 0.013; the rest fail | 2013–25 S&P 500 | — | `quant_trials/SP500_TRANSFORMERS.md`, `SP500_TIMESTRAL.md` |
| Cross-firm thesis signals (sympathy reversal, customer→supplier, Lazy Prices…) | Closed | S&P 400 sympathy passed validation (Holm 0.032), then failed the sealed 2026 read (wrong sign) | 2022–25 and Jan–Sep 2026 for these hypotheses | A new idea on forward months from 2026-11 | `p8/FAMILY_H_RESULT.md` (branch `research/p8-family-h`) |
| Earnings continuation and hard 8-K at the fund's entry | Closed | SUE IC 0.025, p 0.24; hard 8-K p 0.18 | 2022–25 | Forward only | `p8/E_VALIDATION.md` |
| Soft news at the fund's entry (rule A) | Closed: STOP | +11.4 bp, p 0.09; desk agreement 58% < 60% | 8-K 2022–25 + Finnhub 2026-05..10 | — | `p8/E_SOFT_READ.md` |
| Hard news, precision estimate | Measured | Pooled 10-day +3.8 bp [−8.0, +15.5]; about break-even after costs | 2016–25 8-K, Finnhub 2025-11..2026-10 | — | `p8/HARD_NEWS.md` |
| Tree search over stock models (114 + 251 configurations) | Closed, except IPCA | Best combination IC 0.022 missed Holm; MASTER 0.033 on the same weeks stays best. IPCA passed only on S&P 400 current members (survivorship) | **The 2009–25 S&P 500 price panel is spent for stock-selection searches** | New data (not prices) | `research/tree/` (branches `research/tree-search`, `research/tree-phase2`, `research/tree-layer3`) |
| Broad-universe trees book (point-in-time rebuild) | Forward test registered | IC 0.0196 (t 3.44); book Sharpe 0.56 at 5 bp, ≈ 0.03 at realistic cost | 2017–25 broad universe | Only a low-turnover construction | `research/tree/LAYER3_LOG.md` |
| Stock-book exploitation (hysteresis, covariance book, MASTER horizons and architecture, insiders, 13F, post-earnings drift, cross-asset trend sleeve) | Closed | None beat the incumbent on 2020–25 walk-forward | 2020–25 | — | `LAYER3_LOG.md` (Layers 4–5) |
| Regime ideas (17), incl. news homogeneity, HMM, factor momentum | Closed except one | **Momentum switched off in panic**: US t 1.72; international t 2.72, Holm 0.007 → forward record | US 2000–25 and international 1992–2025 for these hypotheses | — | `research/regime/REPORT.md` (PR #155) |
| Risk-field ideas (text peers, local stationarity, HARQ, jumps, semibeta, skew, stat-arb…) | Closed except intraday beta | **Intraday-bar beta: −33% MSE (t 7.6) → adopted as the hedge**; same-day news contagion is real but intraday-only (about 8 bp, below costs) | Risk-field OOS reads 1 and 5. OOS 6, OOS 7 and the round-9 confirmation are unspent | — | `research/riskfield/REPORT.md` (PR #157) |
| FINRA short-volume ratio | Forward (record absent) | OOS t −1.88, book +2.1%/yr at 2 bp, Sharpe 0.49 | 2020–25 | — | `riskfield/REPORT.md`. **No forward record exists yet** (`RESULT_CAPITAL.md`) |
| Send orders at 15:30 instead of the close when the stock has moved the other way that day (last-half-hour reversal) | Closed: measurement only | Fund's 82 stocks 2023–Oct 2026: +0.54 bp an order [0.03, 1.05], all of it from 2023; 2024–26 not distinguishable from zero | 30-min bars of these stocks 2023-01 – 2026-12; S&P 500 2026-10 – 12 | — | `research/closetiming/` |
| Earnings-announcement premium | Open | Failed development (−5%/yr) | Out-of-sample read unspent | — | `research/sharpe/` |
| Trade post-mortem rules (novelty, lot age, crowding) | Forward | Read on or after 2027-03-06 | In-sample lots | — | `research/postmortem/` (PR #203) |
| **Sparse ETF basis per stock, re-selected every 4 weeks (AMF / NEUSS adapted): hedging primary, one-week prediction secondary** | **Planned (draft)**: needs owner decisions on the confirmatory window and data | Papers: contemporaneous out-of-sample R² 0.31–0.33 vs FF5 0.20–0.21 (explanation, not forecast); one-week prediction R² 0.018 (2019 only) | None yet. Development 2016–19; proposed confirmatory 2026-01..11 (open question) | — | `research/amf/PLAN_AMF.md` |

### 2.2 Market exposure and risk

| Question | Verdict | Key out-of-sample figure | Spent data | Reopen only if | Record |
|---|---|---|---|---|---|
| 1.3×/0.7× SPY on the 200-day trend | **Adopted (fund core)** | 1927–2026: 12.2% vs 9.7%/yr at the same vol, Sharpe 0.58 vs 0.45. The edge decays: about +0.7%/yr since 2000, +0.4% on SPY 2016–26 | CRSP 1927–2026 for exposure rules | — | `research/exposure/` |
| Adaptive or ensemble exposure rules (fixed-share, vol target, panic switch on the core) | Closed | Europe/Japan/Asia −0.032 Sharpe vs the 200-day rule; US fast adaptation p 0.094 | Three regions 1993–2025; US 1929–2026 | — | `research/sharpe/PREREG.md` (PR #162) |
| 2× fund for the core's excess instead of margin | Proposed to the owner | +0.25%/yr (HAC SE 0.08); no weeks above the 1.9× gross cap | 2020–25 fund, 1927–2026, 2006–26 | — | `research/sharpe/RESULT_CAPITAL.md` (PR #190) |
| Halt and re-entry rule | **Adopted (trend re-entry)** | "Never resume" 3.4% vs no halt 12.2%/yr; trend re-entry Sharpe +0.04 (not significant), drawdown −46% vs −75% | 1927–2026 halt study | — | `research/halt/` |
| Leveraged intraday index strategies (TrendSpider SSO and its mirror, intraday SPY momentum) | Closed | SSO replica 7.6%/yr vs SPY 16.2% on 2016–22; intraday momentum −7.5%/yr after its sample | 2016–26 for index timing | — | `research/trendspider/` (branch `research/trendspider-critique`) |
| Earnings-inclusive stop width and size scalar | Shadow; go-live gate failed on the halt | QLIKE t 9.2 (5 days); position variance 0.915 (t 9.5) | 2020–25 | Gate re-check **2026-12-05** | `research/eventrisk/`, `GATE_20261128.md` |
| Macro-day variance (Fed, CPI, employment report) | Closed | No extra variance in hedged returns | 2020–25 | — | `research/eventrisk/` |
| Prediction-market exposure limits; thesis-scoring calibration | Open (sample too small) | Needs ≥ 30 events / ≥ 150 closed lots | — | Scheduled 2027-02-13 / 2027-01-16 | `research/eventrisk/PLAN.md` |

### 2.3 Volatility forecasting (stocks, ETFs, indices, crypto)

| Question | Verdict | Key out-of-sample figure | Spent data | Reopen only if | Record |
|---|---|---|---|---|---|
| Dynamic or retrained models vs the fund's volatility rule at 22 days (stops) | Closed: inconclusive, precision estimate | Gain −0.0009 (t −0.12); registered power 0.008 | **2022-01 → 2026-11, all four classes, for volatility-forecast hypotheses** | — | `research/volforecast/RESULT_VOL.md` (this branch) |
| The same at 1–5 days | Measured | Equal-weight combination beats the fund's rule for ETFs, indices and crypto (t 2.4–3.3); fixed-share combination best for stocks (1 day t 4.45) but loses in fresh 2026 | Same | — | Same |
| Predicting forecast-error size (noise) | Measured: helps | Noise-scaled intervals: stocks 0.988 (t 2.50), crypto 0.968 (t 2.11) | Same | — | Same |
| Crypto proxies (Wikipedia attention, Fear & Greed, GDELT, implied vol DVOL, funding / open interest / long-short) | Closed: rejected | All proxies 5% worse (t −1.67); no family helps | Crypto 2022-01 → 2026-11 for proxy features | A same-day (intraday) design | `research/sentiment/RESULT_SENT.md` |
| Headline-text sentiment (CryptoBERT, FinBERT-tone, FinLang probe) and news volume | Closed: rejected | CryptoBERT 1 day 1.0015 (worse); nothing survives Holm; about 1% at 31 days, from 2024 only | Crypto 2022–24 for headline-text features; both archives | A news-to-volatility fine-tuned scorer, intraday timing, or stocks from the fund's own archive | `research/sentiment/RESULT_TEXT.md` |

### 2.4 Text tools (embedders, scorers, geometry)

| Question | Verdict | Key figure | Spent data | Record |
|---|---|---|---|---|
| Best free local embedder | **FinLang/finance-embeddings-investopedia** (fin-mpnet tied) | Mean rank 3.2; finance-tuned models lead | twitter-financial-news topic and sentiment, StockTwits-crypto | `research/sentiment/BENCH_RESULT.md` |
| Best scalar sentiment scorer | FinLang probe (equities), FinBERT-tone (second); CryptoBERT for crypto, but it misreads news headlines | FinLang probe F1 0.779; FinBERT AUC 0.925 | Same | Same; `DEV_TEXT_NOTES.md` |
| Matryoshka truncation vs PCA | PCA is enough | PCA to 64 dims keeps 98–100%; native truncation 78–87% | Same | `BENCH_RESULT.md` |
| t-SNE vs UMAP before clustering | Closed: UMAP better | t-SNE −0.025 V (FinLang); fragile; cannot place new points | Topic set | `BENCH_TSNE_RESULT.md` |
| e-means (arXiv 2611.09501) and EM Gaussian mixture | Measured: no gain at this size | e-means = single random-start k-means, 7× faster | Topic set | `BENCH_TSNE_RESULT.md` |
| e-means at scale on our 227k CryptoCompare headline embeddings | Claim holds at 2 of 3 k | Test MSE vs converged random-start Lloyd: k 64 +0.09% (worse), k 512 tie, k 4,096 −0.54% (all seeds). k-means++ Lloyd is best at every k, but 26× slower at 4,096. Beats sklearn mini-batch at every k | 227k headline embeddings (no labels, no market data) | `EMEANS_RESULT.md` |
| Spectral eigengap k estimate + k-means / Ward; Leiden CPM (arXiv 2511.19350) | Closed | k̂ 6–11 for a true 20; CPM over-splits to 80–128 clusters | Topic set | `BENCH_CLUSTER_RESULT.md` |
| **Leiden on a 15-nearest-neighbour cosine graph vs HDBSCAN** | **Adopted for the research geometry pipeline** | ARI better in 12/12 unseen tasks (Wilcoxon p 0.00024); mean ARI 0.410 vs 0.225; above k-means given the true k (0.373) | MTEB 20NG subsets 0/3/6/9, Reddit 0–3, StackExchange 0–3 | `CLUSTER2_RESULT.md` |

### 2.5 Cross-asset and ETF work

| Question | Verdict | Note | Record |
|---|---|---|---|
| Cross-asset information flow 1962–2002 | **Open, sealed** | Commodity breadth gate fails (2 of 10 needed); the registered null has zero power for the short-lag hypotheses; the fix is the owner's call | `research/xasset_flow/` (PR #200) |
| ETF information flow; ETF trend-momentum forward shadow | Pre-registered, not read | FX basket and DBB fall below the $20M/day floor (UUP passes); first forward mark 2026-12-31 | branch `research/etf-prereg-20261125` |

---

## 3. What the evidence says about the data

These are stylised facts, each backed by at least one out-of-sample read above. They are the priors any new design
should start from.

### 3.1 Signal and noise

1. **Returns are close to unforecastable cross-sectionally; second moments are forecastable.**
   * The best stock-selection signals reach a rank IC of about 0.02–0.03 (MASTER 5-day 0.020–0.033; trees 0.020).
   * By contrast, intraday bars cut beta forecast error by 33%, an earnings-aware variance beats the fund's rule at
     t 9, and forecast-error size itself is predictable (ρ ≈ 0.18).
   * Design implication: put new data and model effort into risk (variance, beta, stop widths, sizing) before
     direction.
2. **Costs, not signals, bind.**
   * The broad trees book has Sharpe 0.56 at 5 bp, 0.12 at 14 bp and ≈ 0.03 at realistic cost: turnover of 48% a
     week eats about 8%/yr gross.
   * Decile spreads are dead at real cost. Only low-turnover constructions (no-trade regions, hysteresis) can carry
     a weak signal.
   * The measured execution cost is about 1 bp a side, against the 5 bp registered.
3. **Development gains shrink to zero out of sample.**
   * The tree search's development lead over MASTER reversed in the holdout.
   * The pooled volatility model was best in development and 1.69× worse out of sample.
   * Fundamentals had development t 2.29 and an out-of-sample increment of 0.000. SDF shrinkage failed the same way.
   * Treat any development edge below about t 3 as noise selected by search.
4. **2020–21 is a regime, not evidence.** COVID drove the development gains in the news-embedding, volatility and
   stock-model studies. Results that need 2020 should be discounted.
5. **The fund is mostly its core.**
   * With the 1.3× core and the 1.9× gross cap, the stock book is about 0.22 of gross.
   * Fund Sharpe plateaus at about 0.88–0.90, whatever the book's size.
   * Sharpe > 1 needs a book with Sharpe ≥ 0.83, two independent books ≥ 0.59, or a smaller core (owner policy).
   * Allocation tests have only 8–25% power.

### 3.2 News and text

6. **News text adds little beyond prices, for both returns and volatility.**
   * Embedding return models failed.
   * Hard news is near break-even after costs, and soft news stopped.
   * Crypto proxies and headline sentiment add nothing to realised variance at 1–31 days.
   * What news does carry is fast: same-day contagion is strong (t 24.9) but intraday and small (about 8 bp).
7. **The informative events are scheduled.**
   * Earnings days are the variance events (pooled multiple about 15–18× a normal day).
   * Unscheduled 8-K days barely move prices (12% above no-news days).
   * Macro days (Fed, CPI, employment report) carry no extra variance in hedged returns.
   * Earnings drift lasts about 10–40 sessions, so multi-month holds have no support.
8. **Sentiment direction is not volatility direction in crypto.** Abnormally bullish news precedes higher variance,
   as much as bearish news does. The equity "bad news → volatility" asymmetry does not carry over.
9. **Crypto implied vol mostly restates realised vol.** Even BTC and ETH with their own DVOL gain at most about 1%.
10. **Finance-text topics overlap; they are not density blobs.**
    * HDBSCAN discards 30–40% of headlines as noise.
    * The spectral eigengap sees no structure (k̂ 6–11 for 20).
    * k-NN-graph community detection (Leiden) recovers topics best.
    * V-measure rewards over-splitting, so judge clusterings by ARI and k-error.

### 3.3 Volatility

11. **Volatility is persistent, and the HAR on realised variance is near the ceiling of free daily data.**
    * Dynamic, intraday and adaptive models help at 1–5 days in every asset class, not at 22–55.
    * The fund's 22-day stop rule could not be beaten detectably (precision 0.008 power).
12. **Close-to-close and realised variance differ systematically**, so a κ mapping is needed. Overnight and
    early-close effects must be handled explicitly: half-days must be truncated at 13:00.

### 3.4 Market exposure

13. **The 200-day trend edge is real but decaying.** It holds over a century (+2.5%/yr at the same vol), about
    +0.4–0.7%/yr since 2000, and weakly outside the US (it lags in Japan). Faster, adaptive or ensemble versions do
    not beat it.
14. **Intraday index-timing strategies die after their sample.** This covers TrendSpider SSO and intraday SPY
    momentum. Published back-tests in this family should be assumed overfitted (PBO 0.65 for the SSO replica).
15. **Momentum crashes in panic regimes.** Switching it off in panic (falling market and high volatility) holds
    internationally. The live AI books load 0.5–0.9 on momentum, so read their weekly ICs with the momentum factor's
    week in mind.

### 3.5 Data integrity: failure patterns seen more than once

16. **Survivorship leaks hide in innocuous files.**
    * Availability of a current-membership file predicted past returns (IC +0.015).
    * The "broad" universe excluded current members (indicator IC +0.028, t 9.4).
    * The S&P 400 panel is current members only.
    * yfinance closes cover only 69–97% of member-days.
    * Use the Alpaca point-in-time panel (98–100% from 2016), and apply a survivorship contract to every new input.
17. **Timestamps lie.**
    * SEC's bulk file mixes UTC and Eastern encodings, which put 21.5% of earnings events a day late. Use the live
      API.
    * Finnhub serves articles 1.5–3 hours late.
    * Third-party archives change composition over time: the CryptoCompare feed grew tenfold with a new outlet mix.
    * Use abnormal-to-trailing values, never raw levels or counts.
18. **Paper results overstate money.** Paper NAV ignores margin cost (1.4–2.7%/yr). Leveraged ETFs carry a real
    drag (SSO about 1.75%/yr).
19. **Power is usually the binding problem.**
    * The 22-day volatility primary had power 0.008.
    * The cross-asset joint-block null has zero power for short lags. A block bootstrap that keeps cross-correlations
      up to its block length destroys power for lagged predictive tests, so use a predictor-fixed or decoupled null.
    * Compute power before every read (`DESIGN_RULES.md` §3).

---

## 4. Which data are still fresh

| Data | Status |
|---|---|
| **Forward weeks from each record's start** (fund from 2026-10-28; S&P forward books from 2026-10-29; tree forward from 2026-12-05) | Fresh. This is the only clean evidence for stock selection now |
| S&P 500 prices 2009–2025 | Spent for stock selection. 2022–25 had 37 locked reads by 2026-11-02 (`DESIGN_RULES.md`), and more since (`DATA_USE.md`) |
| S&P 500 Jan–Sep 2026 | Spent by the thesis-tree sealed read. Its reuse as a holdout for new research is an open owner question |
| Volatility, all classes, 2022-01 → 2026-11 | Spent for volatility forecasting and crypto proxy features |
| Crypto headlines 2022–24 | Spent for headline-text features. 2025+ has no free archive; the collector records from 2026-11-28 (about a year needed) |
| Stock headlines | Fund's Finnhub archive from 2026-07-30 (`apollonas/fund-news-archive`); usable for a historical-style test around 2027-07 |
| Exposure rules: CRSP 1927–2026; three regions 1993–2025 | Spent for exposure and adaptive-core rules |
| Cross-asset 1962–2002 | **Sealed and unread** (gate fails) |
| Risk-field OOS 6, OOS 7, round-9 confirmation; earnings-announcement-premium OOS | Unspent |
| Labelled text: twitter-financial-news topic and sentiment, StockTwits-crypto | Seen (benchmarks); not fresh for model or clustering choice |
| MTEB clustering: 20NG subsets 1, 2, 4, 5, 7, 8; Reddit 4–24; StackExchange 4–24 | Unread. A same-distribution replication only |

---

## 5. Forward records and their read dates

| Record | First record | Read / decision |
|---|---|---|
| **Earnings-inclusive stop width and size scalar** (shadow) | 2026-11-16 | Gate re-check **2026-12-05** |
| **Halt trend re-entry** | halt from 2026-11-24 | First possible resume after the **2026-12-02** close (if SPY is above its 200-day mean) |
| ETF trend-momentum shadow | — | First mark 2026-12-31 |
| Thesis-scoring calibration | — | 2027-01-16 if ≥ 150 closed lots |
| Prediction-market limits | — | 2027-02-13 if ≥ 30 events |
| Trade post-mortem rules | 2026-11-30 | On or after 2027-03-06 |
| LLM thesis forward predictions (R5 → R3) | 2026-10-15 | About March 2027, after the Q4 season |
| Price-factor ideas: half size when opposed; weekly reversal in volatile names (precision estimates) | 2026-12-30 cohort, once merged | Once, on or after 2028-01-08 (`research/pricefactor/PREREG.md`) |
| Shadow books | 2026-10 | First judgement mid-April 2027 (3× the longest horizon) |
| Lifecycle book 26-week look; intraday-beta hedge reversion check | 2026-10-28 / 2026-11-16 | About 2027-04-28 / at 26 scored weeks |
| S&P forward AI books (MASTER h5, h20, Chronos-2, ensemble, ridge control) | 2026-10-29 | Stop rule at 26 weeks, review at 52 |
| Momentum panic switch | 2026-11-12 | Loss avoided per panic episode |
| Tree forward test (paired, 104 weeks) | 2026-12-05 | 104 weeks |
| Crypto headline collector | 2026-11-28 | About a year before any text study |
| FINRA short-volume book | **missing**: announced, never recorded | Needs building |
| IPCA forward book | not built | Owner decides |

---

## 6. Where the open avenues are, ranked by the evidence above

1. **Risk over direction.** These are the only repeatedly robust out-of-sample gains:
   * earnings-aware variance and stop widths (gate on 2026-12-05);
   * noise-scaled intervals;
   * short-horizon volatility combinations.
2. **Low-turnover construction** for existing weak signals (no-trade regions, hysteresis). The signal exists, and
   cost is what kills it.
3. **New data, not new models, for stock selection.** The price panel is spent. The candidates are:
   * the fund's own news archive (2027);
   * intraday bars;
   * options;
   * buying point-in-time data (the second-book framework says to propose this rather than run another
     underpowered free-data test).
4. **Forward evidence.** Most remaining decisions are dated in §5. Waiting for them is the cheapest information.
