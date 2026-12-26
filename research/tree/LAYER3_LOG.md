# Layer 3: process log

*One entry per step, written when the step is done. Plan: `PHASE3_PLAN.md`. Registrations: `PREREG.md`.*

## Step 1 — power calculation (2026-11-12, before any layer-3 registration)

**What was done.** Weekly rank ICs of the two cleanest out-of-sample series in the project were decomposed into
cross-sectional sampling noise (about 1/√N) and time variation (`LAYER3_POWER.json`):

| Series | Weeks | Names | Mean IC | sd of weekly IC | Share of variance from time variation |
|---|---:|---:|---:|---:|---:|
| IPCA, S&P 400 read | 353 | 332 | 0.0183 | 0.174 | 90% |
| MASTER, S&P 500 2020–2025 | 303 | 463 | 0.0326 | 0.183 | 94% |

**Finding.** The noise in a mean IC is almost all the market's week-to-week variation in what pays, not the number
of names. Power at one-sided α 0.025 (Holm's first step with two finalists), Newey–West inflation 1.1:

| Read | True IC 0.015 | True IC 0.02 |
|---|---:|---:|
| 350 weeks, 330 names | 31% | 50% |
| 350 weeks, 1,000 names | 33% | 53% |
| 465 weeks (2017–2025), 1,000 names | 42% | 65% |

**Correction to the plan.** `PHASE3_PLAN.md` L3.1 said the broad universe cuts the standard error "by about √3".
That was wrong: it cuts it by about 3%. Power comes from weeks. The broad universe is still the right next sample,
for a different reason: it is fresh and survivorship-free. The read window is moved to 2017–2025 (the first year
with a full year of history in Alpaca's bars), which raises power for a true IC of 0.02 from 53% to 65%.

**Consequence for the policy.** Even a real IC of 0.02 fails a two-finalist read about a third of the time. A failed
read of a candidate with a strong prior (IPCA, the trees) is weak evidence against it; forward weeks remain necessary.

## Step 2 — exploitation round and overfitting diagnostics launched; universe build started (2026-11-12)

**Agents (development data only, each with `STATE.json`):**
* **X4_exploit:** fixed-weight combinations of validated pieces (MASTER + IPCA, + trees, + short volume) and the
  no-trade band against plain deciles; IPCA against its declared control on 2013–2019. Weights written into its plan
  before scoring.
* **X5_overfit:** probability of backtest overfitting (CSCV), deflated Sharpe ratio and shrunk ICs for each branch,
  then a calibration check: would they have predicted which of the six finalists survived? Output: a mechanical
  selection rule for later reads.

**Universe (coordinating session, data for the sealed read):**
* Symbols: 33,565 Alpaca US-equity assets (active and inactive) read; 22,507 dropped for exchange (not NYSE, NASDAQ,
  AMEX); 1,390 dropped as ETF or test issue by Nasdaq Trader's typed flags; **9,668 kept**.
* Daily bars 2016–2025 downloading in 194 chunks of 50 symbols, resumable.
* `panel_broad.py` written: applies the registered eligibility rule each session (top 1,500 by 63-session dollar
  volume, price above $5, 252 sessions of history, read names excluded). To share code with the S&P 400 panel,
  `panel400.build` was refactored into `fields()`; the S&P 400 panel was checked **bit-identical** before and after
  (SHA-1 of every array), so the phase-2 read is unaffected.

## Step 2a — exploitation round result (X4, development data, 2026-11-12)

* **No combination beats its best single piece by more than noise.** The best blend (MASTER + IPCA + trees, equal
  thirds) has IC .0247 against .0236 for the trees alone.
* **IPCA does not beat its declared control** on 2013–2019: +.0017 over the Fama-MacBeth ridge on the same 24
  characteristics (t 0.23), rank correlation 0.70. This is the control check the phase-2 finalist rule skipped. It
  weakens the reading of IPCA's S&P 400 pass as evidence for the IPCA method specifically: the ridge may do as well.
* **The no-trade band is the one robust gain:** +1.0 to +1.5%/yr on fast single signals (t 2.0–2.65), little on blends,
  negative on the slow short-volume signal.
* **Consequence for the registered read (L3.1):** none; candidates and controls were fixed before this result. The
  read reports IPCA against the ridge as a paired difference, which will show whether the gap stays at zero.

## Step 2b — overfitting diagnostics result (X5, development data, 2026-11-12)

* **PBO and the deflated Sharpe ratio would not have predicted which finalists survived** (rank correlations with
  retention +0.32, −0.20, −0.09). The best deflated Sharpe (the SDF, 0.995) kept 23%; IPCA, with the worst PBO (0.75),
  passed.
* **Why:** selection inside every branch was noise (PBO about 0.5; the in-sample best never beat the branch median out
  of sample). Survival depended on whether a branch's level was real, which these tools do not measure.
* **What did line up:** the shrunk IC forecast holdout IC better than the raw IC; finalists chosen by mean IC kept
  78–82%, those chosen by t over a higher-IC sibling kept −2% to 41%. Six points, found after looking.
* **Adopted (PREREG Layer 3, Amendment 2):** choose by mean IC, never t; rank by shrunk IC; at most two finalists with
  controls; report PBO and the deflated Sharpe ratio, not gate on them. For the pending read, power at the shrunk IC
  is about 70% for the trees and 42% for IPCA, so a failed IPCA read was registered in advance as uninformative.

## Step 3 — news: size and cost (2026-11-12)

**What was done.** `news_probe.py` counted every 2019 Alpaca (Benzinga) article for 25 names drawn with a fixed seed
from the development panel's mid-2019 members (69 API calls; no text kept; `N4_news/PROBE.json`).

| | Value |
|---|---|
| Articles per name per year | mean 116, median 57, range 23–1,027 |
| Articles with a summary | 0%: headlines only for this period |
| Estimate, S&P 500 2015–2025 | about 640,000 headlines, 15,000 API calls, about 85 minutes at the rate limit |
| Text volume | about 16 million headline tokens |

**Cost.** Dictionary features (counts, novelty, Loughran–McDonald tone) cost nothing beyond the download. Embedding
16 million tokens with a small embedding model would cost well under a dollar at typical list prices (not checked
against the current OpenRouter price list), so even the embedding step is cheap; the LLM budget is not the constraint.

**Decision.** Go. The download shares the Alpaca rate limit with the universe bars, so it starts after them. Then one
agent builds and tests the N4 branch on the development years as an increment over MASTER, saving every
configuration's predictions (Amendment 2). Coverage caveat: one name in the sample has 1,027 articles and the median
has 57, so news features will be sparse for most names in most weeks.

## Step 4a — universe download repaired; read script fixed before the panel exists (2026-11-13)

* **Download.** The first bars run saved 122 of 191 chunks; 69 got a non-200 answer, spread evenly through the run
  (rate limiting, not bad symbols). `fetch_broad.py` now retries a failed request four times (5, 15, 45, 90 s) and
  resumes from the saved chunks. No saved chunk is re-downloaded.
* **Read script.** `read3.py` was written and committed **before the broad panel was built**. It runs exactly the
  Amendment 1 test: candidates and controls as registered, seeds 0-2, years 2017-2025, broad names scored,
  Newey-West t at 4 lags, Holm across L3a and L3b; `READ3.lock` records each candidate's start and refuses a second
  read. Coverage (`read3.py panel`) is checked before any prediction is scored.
* **Checks.** The D-trees library's disk cache is off by default (`X1_combine/lib.py` `DISK = None`), and every
  in-memory cache is keyed by the panel's arrays or cleared each call. No development fit can leak into the read.

## Step 5 — fourth wave launched: four agents, development data only (2026-11-13)

Owner's request: continue exploring and exploiting with several agents, deep learning welcome. Registered first
(PREREG Layer 3, Amendment 3), then launched, each with `STATE.json` and every configuration's predictions saved:

| Branch | What it explores | Control | Why this, now |
|---|---|---|---|
| Q1_seqnet | GRU/LSTM, temporal convolution, time-axis transformer on 60-session histories + rich characteristics, rank/IC losses | B_arch's MLP | B_arch's networks saw only 5 characteristics, 6 epochs, MSE (best IC .016); the trees reach .0236 with 27 inputs, so the gap may be inputs and training, not architecture |
| Q2_xsattn | attention across names within a week (set transformer, MASTER-style), market-state mixture of experts | the same network without the module | one week is a natural set; listwise losses fit it |
| Q3_rankgbm | learning-to-rank boosted trees (LambdaRank / pairwise), monotone constraints, DART, horizon averaging | D trees, 5-session target | the trees are the best development model; ranking objectives match the IC metric |
| Q4_portfolio | nonlinear covariance shrinkage, mean-variance long/short, turnover penalty, volatility-managed scaling, drawdown control | decile book + no-trade band | X4: construction (the band) was the one robust gain; Sharpe and drawdown live here |

No candidate from this wave gets a sealed read without a later amendment naming fresh data. Q1-Q3 are judged by the
Amendment 2 rule (mean IC, years positive, shrunk IC); Q4 by net Sharpe with drawdown no worse than its control.

## Step 6 — literature review of preprocessing (L1); two pipeline faults found and fixed before the read (2026-11-13)

**What was done.** One agent read the published preprocessing choices for machine-learning return models (Gu-Kelly-Xiu
2020, Chen-Pelger-Zhu, MASTER, the Qlib benchmarks, Bryzgalova-Lerner-Lettau-Pelger, Jensen-Kelly-Pedersen, Poh et al.
and others; access labels and the search log in `L1_lit/REPORT.md`) and compared them with our code.

**Findings acted on now.**
1. *Development-panel survivorship* (checked here, not taken on the relay): 241 of 738 ever-eligible names have no
   price; 23.5% of eligible name-weeks lack a target. Disclosed in PREREG Layer 3, Amendment 4. Repair is a separate,
   later job (Alpaca bars for the missing names, 2016 on), queued after the downloads.
2. *Look-ahead in the broad universe filter*: the $5 rule read adjusted closes. Fixed by Amendment 4 (unadjusted
   prices for eligibility), before the panel exists.
3. *Delisting returns dropped*: reported as a bound (Amendment 4), with IC by size tercile.

**The bars download, diagnosed.** The 69 failed chunks were not rate limits: the bars endpoint answers 400 "invalid
symbol" for some asset symbols (CUSIP-like ids, `*_DELISTED` renames). The fetch now drops such a symbol, records it,
and retries the chunk.

**Queued from the review (development data, each to be registered with its control before scoring):** rank or
winsorise the five base characteristics; missing-value indicators for the long-window features; per-stock volatility
scaling of sequence inputs (Q1); 10 seeds for network finalists.

## Step 7 — L1 findings fed to each leaf (2026-11-13)

Each running agent (Q1-Q4) received the findings that bear on its branch, as optional variants to be added to its plan
before scoring, plus the survivorship caveat and the seed-noise rule (re-score a nominated candidate with seeds 0-9).
The same text, per branch, is in `L1_lit/FEED.md`, so a successor agent resuming after a limit gets it too. The news
branch (N4, not started) has its notes there: missing-news weeks as an explicit state, increment over MASTER, size
terciles.

## Step 8 — Q4 portfolio construction result (development data, 2026-11-13)

* **No construction beats the no-trade band** on the same signal by more than noise (30 rows; best vol-matched
  paired t 0.72). The band stays the construction rule; no candidate nominated.
* **Mean-variance with Ledoit-Wolf 2020 shrinkage carries real information**: gross Sharpe about 1.0 on the trees
  against the band's 0.56. But it trades too much to keep it net of 5 bp; with an L1 no-trade region, net Sharpe 0.64
  vs 0.35. The branch agent declined to nominate it: added after seeing results, k at a grid edge, fails on the other
  three signals in 2013-2016, and drifts net long without a hedge. Linear shrinkage does as well gross: the gain is
  the covariance, not the nonlinear shrinkage.
* **Volatility-managed scaling** helps trees and IPCA, hurts MASTER and the blend (all |t| ≤ 0.4). **Drawdown rule**:
  lower raw drawdown, same Sharpe.
* **Both books earn in calm weeks** and in middle-volatility names, not in volatile periods or names.
* **What to carry forward.** The covariance-aware book is the one lead worth a registered test: fix k and the hedge
  in advance, test it on all four signals at once, and judge it on fresh weeks.

## Step 9 — ledger fault fixed; Q3 interim (2026-11-13)

* **Fault (reported by the Q3 agent, confirmed in the code):** `state.py` rewrote every branch's `STATE.json`,
  including running agents', and crashed Q3's bookkeeping once (no result lost: `RESULTS.jsonl` and predictions are
  written separately). It also chose "best" by t, against Amendment 2, and never cleared "name: spec" plan entries
  from pending. Fixed: the script now only reads branch files (checked: checksums of every `STATE.json` unchanged by a
  rebuild); best = highest mean IC (mean increment for track N, net Sharpe for Q4) among configurations positive in at
  least 5 of 7 years. Q1 and Q2 were told to re-check their state files.
* **Q3 interim (5 of 16 scored):** no ranking objective beats squared-error trees. Control .0216; RankNet .0206;
  LightGBM L2 .0204; monotone .0192; LambdaRank (quintile grades) .0171. Second batch running, including the two
  literature variants (native NaN; ranked Z).

## Step 10 — adjusted bars complete (2026-11-13)

* All 191 chunks saved; no failed chunk. 379 symbols rejected by the bars endpoint as invalid and dropped
  (`chunks/_dropped.json`): CUSIP-like ids of contingent value rights, escrow and similar non-trading lines, and
  `*_DELISTED` renames. The first five chunks held only such symbols, so they are empty. The `*_DELISTED` renames are
  the one real loss (delisted names whose bars Alpaca does not serve under that symbol); counted in the read.
* Unadjusted bars (Amendment 4, eligibility only) downloading now; then the panel, its coverage check, and the read.

## Step 11 — Q3 ranking trees result (development data, 2026-11-13)

* **No learning-to-rank objective, constraint or ensemble variant beats squared-error trees on a ranked target.**
  19 rows. Best `ens_ctrl_mh_huber` (rank average of the control, multi-horizon LightGBM and Huber LightGBM): IC
  .0222 vs .0216, paired difference +.0006, Newey-West t +0.48. Shrinkage factor 0: the configurations are not
  distinguishable from one another.
* **Ranking losses**: one-sided LambdaRank loses (.0171, .0154) because NDCG weights the top of the list while the
  long/short book uses both ends; a two-sided version ties (.0214). Monotone constraints hurt (t -1.76). Bigger trees
  hurt (t -1.46): D's low-capacity settings are near the optimum.
* **Literature variants** (native NaN, ranked Z): no gain.
* **Seed check**: 10 seeds move the control by .0001 and lgb_mh by .0005, about the size of the best edge.
* **Huber loss** gives the best decile net (+1.7 %/yr) at a lower IC; a tail effect, not a ranking gain. Noted as a
  construction-side lead, not tested.
* **Consequence**: the trees branch is saturated on these 25 inputs; further gains must come from new information
  (news, survivorship-repaired data, other universes), not from loss or ensemble engineering.

## Step 12 — broad panel built and checked (2026-11-13)

* Two build bugs: empty chunk files (only invalid symbols) made the price table non-numeric; and an earlier run's exit
  status was hidden by a pipe into `tail`. Fixed (numeric cast, empty files skipped, exit code captured).
* **Coverage** as designed: 1,500 eligible names every Thursday 2017-2025, 3,684 distinct; 17.3% inactive at Alpaca;
  16.2% stop trading before December 2025. Survivorship loss: 59 `*_DELISTED` symbols.
* **Content check found bad prints** (AQB $0.144 on 8 shares between $528 and $530): 95 targets beyond ±100%.
  Amendment 5, before any prediction: books earn the clipped target; the rank-IC test is unchanged.
* **Next: the registered read** (L3a IPCA vs ridge, L3b trees vs 5-session trees), once.

## Step 13 — the registered L3.1 read (broad survivorship-free universe, 2017-2025, 455 weeks, 1,500 names a week)

**Both candidates pass (Holm, alpha 0.05).** Out-of-sample: fitted only on rows whose target ended before each year.

| | IC | t | p (one-sided) | years positive | decile book net %/yr (Sharpe) | band book net %/yr (Sharpe) |
|---|---:|---:|---:|---:|---:|---:|
| L3b trees, 4 horizons (candidate) | .0249 | 4.41 | 5e-6 | 9/9 | 6.3 (0.65) | 5.6 (0.62) |
| trees, 5-session target (control) | .0237 | 4.15 | — | 9/9 | 7.2 (0.72) | 6.4 (0.68) |
| L3a IPCA (candidate) | .0173 | 3.11 | 9e-4 | 9/9 | 2.2 (0.22) | 2.5 (0.28) |
| Fama-MacBeth ridge, 24 characteristics (control) | .0224 | 4.04 | — | 9/9 | 6.5 (0.65) | 6.0 (0.65) |

Books: stock long/short only, gross 1, beta-hedged, 5 bp a side, target clipped at ±100% (Amendment 5).

* **Replication, on data with delisted names.** The trees pass at about 70% registered power, so this counts as
  evidence for them. Keeping delisting returns changes no IC by more than .0001.
* **Controls.** The 4-horizon trees beat their 5-session control by +.0012 IC (t 1.18; not significant). IPCA trails
  the ridge by .005 (t −2.04), as on development data: the information is in the characteristics, not IPCA's method.
* **Not a small-name effect.** Trees IC by dollar-volume tercile .032 / .019 / .024. The smallest tercile is
  strongest, so trading costs there need checking before the book is traded.
* **The band does not help here** (6.3 → 5.6 %/yr for the candidate), unlike on development data.
* **A process fault.** In the trees read, the books call failed on a module-name clash (`lib`). The books were
  recomputed from the saved read predictions with the same code; the IC test was unaffected.
* **Against the owner's bar** (net Sharpe > 1, out of sample): no stock book reaches it alone. Best book 0.72; the
  whole fund on 2020-2025 is 0.94 (`OOS_RETURNS.json`).

## Step 14 — Q2 attention across names result (development data only, 2026-11-13)

* **No module beats its ablation.** The nominated pair at seeds 0-9: pooling −0.0007 (t −0.41). Self-attention on the
  best network −0.0033 (t −1.76). The market-state gate −0.0035; MASTER's input gate 0.
* **The best network** (no module; listwise IC loss, 4 uniform heads, width 128) ties the trees on development data
  (.0237 vs .0236, t 0.02). Its weekly ICs correlate 0.94 with the trees': the same signal, re-learned, not a new one.
* **What mattered**: the loss (a listwise IC loss beats squared error by .008); raw return history as an input hurts
  (−.020).
* **Out-of-sample status**: none. The network is a development result. It is not a diversifier for the trees (IC
  correlation 0.94), so it is not a route to a higher Sharpe; no read requested.

## Step 15 — combination check and policy round (2026-11-13)

**Combination check** (`combo_check.py`, `COMBO_CHECK.json`; descriptive, both series already read, 2020-2025):

| Broad book cost | Broad book Sharpe | Correlation with fund | Fund + broad book, equal-risk rule | Upper bound (best weight, ex post) |
|---|---:|---:|---:|---:|
| 5 bp | 0.75 | 0.07 | **1.09** (25.9 %/yr) | 1.16 |
| 10 bp | 0.55 | 0.07 | **1.03** (24.6 %/yr) | 1.05 |
| 20 bp | 0.13 | 0.07 | 0.92 | 0.94 |

The fund alone: 0.94 (21.0 %/yr on these weeks). The broad book is close to uncorrelated with the fund (0.07; 0.16
with its stock book), so it diversifies. Whether the bar of 1 is cleared depends on the true cost of trading the broad
names: measure it before anything else.

**Tree after the policy (PREREG Layer 3, Amendment 6):**

```
root: weekly cross-sectional stock selection + S&P core
├── EXPLOIT (out-of-sample evidence)
│   ├── trees, broad universe ── PASSED L3.1 (IC .0249, t 4.41)
│   │   ├── E1 cost study: broad half-spreads from SIP quotes ── running
│   │   └── E2 combined fund (core + MASTER + broad trees, equal risk) ── forward only, needs the owner's go-ahead
│   ├── IPCA ── passed twice (S&P 400, broad); trails its ridge control ── no further spend
│   └── MASTER, S&P 500 fund ── 0.94 out of sample (2020-25) ── traded
├── EXPLORE (development data)
│   ├── Q5_rl  RL construction (Moody-Saffell RRL, PPO, EIIE, differentiable Sharpe) ── launched
│   ├── N4_news  headlines 2015-2025 ── downloading; branch on completion
│   ├── Q1_seqnet  sequence nets ── finishing (best dev .0225)
│   └── R1 survivorship repair of the development panel ── queued
└── CLOSED this layer: Q2 attention (no), Q3 ranking trees (no), Q4 construction (band stays; covariance book = lead)
```

## Step 16 — E1 cost study: what the broad names cost to trade (2026-11-13)

Quoted half-spread one second before 15:59 ET, on 12 seeded days in 2019-2025, every eligible name (`COST_STUDY.json`):

| Universe | Names × days | Quoted | Median half-spread | Mean | 90th percentile |
|---|---:|---:|---:|---:|---:|
| S&P 500 panel names | 6,046 | 99% | 1.4 bp | 2.3 bp | 4.4 bp |
| Broad names, all | 18,000 | 88% | 4.2 bp | 6.4 bp | 11.5 bp |
| Broad, smallest dollar-volume third | 5,999 | 78% | 6.2 bp | 9.4 bp | 17.9 bp |
| Broad, middle third | 6,001 | 90% | 4.2 bp | 6.2 bp | 10.6 bp |
| Broad, largest third | 6,000 | 96% | 2.7 bp | 4.2 bp | 7.8 bp |

**Reading against the combination check** (Sharpe 1.09 at 5 bp, 1.03 at 10 bp, 0.92 at 20 bp; interpolation, not
measured):
* **Spread alone** (mean 6.4 bp): about 1.07.
* **With the same cushion the S&P 500 assumption carries** (5 bp charged against a 2.3 bp mean spread, ×2.2; so
  about 14 bp for broad names): about 0.99.
* So the combined fund sits **at the bar, not clearly above it**. Impact and the unquoted 22% of the smallest third
  are not in these numbers.
* **Implication:** the smallest dollar-volume third carries the highest IC (.032) and the highest cost (9.4 bp mean).
  A cost-aware broad book (e.g. trading only the two larger thirds, or size-scaled cost in construction) is the
  natural next exploitation. It was found after looking at spent data, so it can only be judged forward.

## Step 17 — lead's decision: test the combined fund on 2026 (2026-11-13)

**The owner's question:** "can't we split the history data to train and test?" Answer: we do, but each test set can be
read once. For the combination, 2020-2025 and 2017-2025 are spent. Re-splitting them would test ideas that came from
looking at them. The one unused stretch is January-November 2026: no backtest of this combination has touched it.

**Decision (lead):** register H7 (PREREG Layer 3, Amendment 7) before any 2026 price exists here.
* **Arms:** combined fund, full broad book (H7a) and cost-aware broad book, top two dollar-volume thirds (H7b).
* **Costs:** 14 bp for broad names, from the cost study.
* **Training:** everything up to 2025; test once on 2026; Holm across the two arms.
* **Power:** registered as low (about 10-20%), so a fail is not a rejection. Forward weeks extend the same test.
* **Roles:** the coordinating session fetches the 2026 data (redacting wrapper, frozen at first fetch) and runs the
  one scored read. One build agent (H7_build) builds the refits and prediction files and is barred from computing
  any 2026 statistic.

## Step 18 — Q5 reinforcement-learned construction result (development data only, 2026-11-13)

* **No RL policy beats both controls; nothing nominated.** Best: Moody-Saffell online differential-Sharpe RRL on
  the trees signal, net Sharpe 0.43 vs the band's 0.31 (vol-matched +0.82 %/yr, t 1.50), but behind the covariance
  book `mvnl_nt` (0.74). It loses on MASTER (t −2.16). With 24 candidates, a best t of 1.5 is what noise produces.
* **Overfitting is the story**: batch-Sharpe RRL reaches in-sample Sharpe 1.25-1.93 and 0.03-0.38 walk-forward; the
  per-asset networks (EIIE, end-to-end) are negative walk-forward. About 200 training weeks cannot support them.
* **What the one modest learner learned**, consistently on two signals: a slightly wider exit band, a tilt away from
  high-volatility names, lower exposure when dispersion or recent IC is high. A fixed wider band alone ties. These
  overlap with the L2 survey's rank-hysteresis rule, which is the cleaner, parameter-free version to register.
* **Consequence**: the covariance-aware book (`mvnl_nt`) stays the construction lead; RL closed for this layer.

## Step 19 — Q1 sequence networks result (development data only, 2026-11-13)

* **No: sequence encoders add nothing measurable.** The best (GRU on 60 sessions + D's 27 inputs, IC loss) has IC
  .0206 at 10 seeds (.0225 at 3), +.0003 (t 0.05) over the same network without the encoder, and does not beat the
  trees (−.0030 vs the multi-horizon trees). The gain over the old network control (+.0065, t 1.19) comes from
  inputs and loss.
* **A blend with the trees** (50/50 ranks, reported, not selected) has IC .0237: no gain over the trees alone (.0236).
* **Fourth wave closed.** Q1 sequence nets, Q2 attention, Q3 ranking trees and Q5 RL find nothing over the trees.
  Q4 leaves the covariance book as the construction lead. The trees on these 25-27 price inputs are the ceiling of
  model engineering here. Remaining gains are in cost and construction (L2: rank hysteresis, decay, neutralisation)
  and in new information (news, industry-relative features).

## Step 20 — two reviews merged; fifth wave launched (2026-11-13)

**Inputs:** the L2 practitioner survey (Numerai, Kaggle write-ups, Quantpedia, Robot Wealth) and the L3 literature
review (JKMP, Novy-Marx-Velikov, Frazzini-Israel-Moskowitz, Dai et al., Ehsani-Harvey-Li and others). Both are
in-project readings, with access labels.

**Lead's synthesis.** Both say the same thing: for a fast reversal-heavy signal, net Sharpe is decided by
construction and cost, not by the forecast.
* JKMP: net Sharpe 0.94 → 1.38 by learning weights under costs, with turnover 0.76 → 0.32 a month.
* Novy-Marx-Velikov: a buy/hold spread lifts industry-relative reversal from net 0.16 to 0.35 %/month.
* Quantpedia: weekly reversal −31 bp a week net on 1,500 names, +29 on 100.

So the fifth wave (Amendment 8) is three development branches on cost, information and risk:
* **Q6_trade:** a square-root cost model first, then hysteresis, decay and partial trading toward the Ledoit-Wolf aim.
* **Q7_features:** industry-relative and announcement-masked reversal, short-run industry momentum, and horizon by
  turnover.
* **Q8_neutral:** partial and sector neutralisation.

**Planning haircut adopted** (McLean-Pontiff, Chen-Velikov): expect the broad trees book to earn about 0.7× its
out-of-sample Sharpe forward. On that haircut, the independent-books projection is √(0.94² + (0.7 × 0.55)²) = 1.02 to
√(0.94² + (0.7 × 0.75)²) = 1.08. In `COMBO_CHECK.json` the equal-risk rule realised about 0.05 below that formula, so
roughly 0.97-1.03 at measured costs [reasoning; ignores the fund's own decay]. (Corrected the same day: a first draft
of this line said 0.96-1.0, an arithmetic slip.)
Sharpe > 1 therefore needs the construction gains, not just the combination.

## Step 21 — Q8 neutralisation result (development data only, 2026-11-13)

* **No neutralisation earns a place.** Partial neutralisation (p 0.5) and within-sector ranking cut the sd of weekly
  IC by about 20% and 35% and cut decile drawdowns, but always cost mean IC. The decile Sharpe gains (trees 0.15 →
  0.32; MASTER −0.26 → −0.11) are insignificant (t 0.31, 0.93) and sit in 2013-16 only. The band book does not
  improve. IPCA is hurt (t −1.59).
* **Ehsani-Harvey-Li's rule is unstable here**: the trees decision flips between 2013-16 and 2017-19, and applying it
  made trees worse.
* **Useful descriptive fact**: the trees signal correlates −0.55 with beta and −0.30 with volatility; 41% of its
  cross-sectional variance is explained by beta, size, volatility and sector. Low-beta/low-vol tilts are much of what
  the model learned.
* **Keep as a risk lever only**, not a return source. The book construction rule is unchanged.

## Step 22 — Q7 industry features result, and a leak finding (development data only, 2026-11-13)

* **No feature gain.** Industry-relative reversal, short-run industry momentum and earnings-masked reversal add
  nothing to the trees: F1 −0.0009 (t −0.42); F2 +0.0010 over the multi-horizon trees (t 0.71), which reverses to
  −0.0009 on names with a sector code. Horizon by volume tercile (H1) −0.0017; it is untested in its registered form,
  because the proxy is share volume, not turnover.
* **Leak finding (important beyond Q7).** Whether a name appears in `.cache/p8/gics.json`, which is built from
  *today's* S&P 500/400 lists, predicts its 2013-2019 returns: the indicator alone has weekly IC +0.0149 (t 3.85).
  Any model input or grouping whose *availability* depends on current index membership carries survivorship
  information. Q7 declared a covered-subset check in advance and caught it.
  * **Q8** used sector dummies with a "missing" group, so its N1/N2 rows may carry the same leak. They showed no gain
    anyway.
  * **Unaffected:** the out-of-sample whole-fund figures (`OOS_RETURNS.json`, `COMBO_CHECK.json`). The fund's S0
    construction does not use sectors.
  * **Queued audit A1:** list every model and read whose inputs come from current-membership files (gics.json, the
    P8 events/sector fields, the S&P 400 current list) and check whether a missingness indicator or group entered.
    Owner of the fix: the coordinating session.
* **Consequence**: the trees on price inputs remain the model; feature engineering on industry adds nothing on large
  caps at a weekly horizon.

## Step 23 — Q6 trading-less result; fifth wave closed (development data only, 2026-11-13)

* **Square-root cost model built and tested.** K 0.5 is anchored on JKMP and Frazzini-Israel-Moskowitz; ADV comes
  from Yahoo consolidated dollar volume. That is a disclosed departure: FINRA share volume cannot give dollars.
  * At $10M, S&P 500 names cost about the flat 5 bp.
  * At $100M the band's impact triples and its Sharpe halves.
* **No rule beats the covariance book `mvnl_nt` on trees.** It scores 0.70 under the square-root model at $10M and
  0.65 at $100M. The best registered candidate is rank hysteresis T1 (enter at the 10% tails, exit outside 30%): 0.45
  vs the band's 0.38 (vol-matched t 1.31). It cuts turnover by a third at no gross cost and keeps 0.34 at $100M. It
  also helps IPCA (t 1.35). Gârleanu-Pedersen partial trading fails everywhere. Nothing is significant.
* **Fifth wave closed** (Q6, Q7, Q8). Development data show a consistent pattern:
  * cost-saving construction helps a little (hysteresis, the covariance book with a no-trade region);
  * neutralisation and industry features do not.
* **What goes forward** (to be registered as forward-only constructions alongside H7, never chosen on 2026 data):
  the broad trees book under (i) deciles, as H7 registers, (ii) rank hysteresis 10/30 and (iii) the covariance book
  with an L1 no-trade region, all under the square-root cost model with the broad names' own spreads and ADV. Only
  forward weeks can judge them on the broad universe; the development panel's low costs understate the savings.

## Step 24 — H7: the 2026 read of the combined fund (2026-11-14; out of sample, 43 weeks, 8 Jan - 29 Oct 2026)

**Process disclosure.** The read ran once, with the script committed in c8528d3, but not when intended. A patch adding
a dry-run mode failed its own assertion and left the script unchanged; the next command, meant as a dry run on 2025
weeks, therefore executed the registered read. Nothing was seen before it, the code is the committed code, and
`H7.lock` holds the time. The result stands as the one read.

**Test (Holm, α 0.05): neither arm passes.** Registered power was 10-20%; a fail is not a rejection.

| Arm | Increment over the fund, %/yr | t | p (one-sided) | Holm |
|---|---:|---:|---:|---|
| H7a full broad book, k 0.59 | +13.0 | 1.76 | 0.039 | fail (needs 0.025) |
| H7b top two dollar-volume thirds, k 0.53 | +10.4 | 1.36 | 0.087 | fail |

**"Broken" rule: not triggered.** Broad trees IC 2026 = .042 (t 2.85); increments positive.

**Reported, 2026 (43 weeks; short, noisy):**

| | % per year | Net Sharpe | Worst fall |
|---|---:|---:|---:|
| Broad trees book alone (14 bp), all names | +22.0 | 1.65 | −5.0% |
| Broad trees book alone, top two thirds | +19.6 | 1.34 | −7.7% |
| Fund alone (S&P core + MASTER book, 5 bp) | −1.5 | −0.10 | −11.9% |
| Combined, H7a | +11.5 | 0.76 | −11.5% |
| Combined, H7b | +8.9 | 0.60 | −12.2% |
| S&P 500 (same weeks) | +7.3 | | |

* **The broad trees signal held up on fresh data**: IC .042, about its 2024-2025 level; positive in every
  dollar-volume third (.049 / .037 / .040). Turnover is 42% a week.
* **The fund alone lost money in 2026** while the S&P gained 7.3 %/yr: MASTER's IC was .003 (t 0.17). Either the
  MASTER book stopped working this year or the 1.3×/0.7× core whipsawed; the split is not yet computed.
* **The cost-aware arm (H7b) did worse than the full book**: dropping the least liquid third lost more signal than
  it saved in cost, at 14 bp.
* **Against the owner's bar**: the combined fund's 2026 net Sharpe is 0.76, below 1. The broad book alone is 1.65 over
  43 weeks; its standard error is about 1.1, so this is not evidence of a Sharpe above 1.
* **Next (registered path):** the same pipeline runs on forward weeks as the extension of H7. Separately, the fund's
  2026 loss needs a decomposition (core vs MASTER book) before anything else is built on MASTER.

## Step 25 — after H7: decomposition, pooled evidence, forward design (2026-11-14; descriptive, all data already read)

**Where the fund's 2026 loss came from** (43 weeks; `H7_DECOMP.json`):

| Piece | % per year | Note |
|---|---:|---|
| S&P 500 | +7.3 | |
| Core sleeve (1.3×/0.7×, net of financing) | +1.4 | whipsaw: at 1.3× through the February-March fall (−12% in six weeks), at 0.7× for the first two rebound weeks (+3.9%, +3.1%), back to 1.3× on 9 April; plus financing on the 0.3 |
| MASTER book | −2.9 | IC .003 (t 0.17) |
| Fund | −1.5 | |

* **MASTER is not shown to be broken.** Its 2026 IC is z = −1.18 against its own 2020-2025 weeks, and its book return
  is z = −0.83. Its history is lumpy by year (.048, .006, .025, .050, .003, .066, then .003). One weak year in three
  is its normal pattern.
* **The core's shortfall is the known cost of a trend rule in a V-shaped year.** It is the owner's policy
  instrument (rule 17), so there is nothing to tune.

**Pooled out-of-sample evidence on the broad trees book** (498 weeks, 2017-2026):

| Cost | % per year | Net Sharpe ± s.e. | 2017-2021 | 2022-2026 |
|---|---:|---:|---|---|
| 5 bp | +7.9 | 0.79 ± 0.32 | weak (−4 to +2 %/yr) | strong (+6 to +26) |
| 14 bp (measured level) | +3.8 | 0.37 ± 0.32 | negative every year | positive every year |

* **The signal itself is solid** (IC .0264, t 4.93; yearly ICs all positive, rising from about .015 to about .04).
* **The book is not, at measured costs:** 42% weekly turnover × 14 bp costs about 6 %/yr. The last five years would
  clear any bar; the full decade does not. Whether 2022-2026 is a regime or a trend is unknown. This is the planning
  haircut made concrete.
* **So the next gain is cost.** Amendment 9 registers the forward comparison of deciles against rank hysteresis and
  the covariance book, as paired differences, which forward weeks can resolve (the level of a Sharpe they cannot).

**Launched:** F-build (forward pipeline, no installation), A1 (audit of current-membership inputs). **Waiting:** news
download (619 of about 850 names), then N4.

## Step 26 — state checkpoint before a context compaction (2026-11-14 14:10 UTC)

**Survivorship-repair check (R1, measured now).** Of the 241 ever-eligible S&P 500 names with no price in the
development panel, only 45 have Alpaca bars on or before 2019 (44 with ≥ 252 sessions). They would fill 27,776 of
the 99,885 eligible-but-unpriced name-days in 2016-2019 (28%). The rest (196 names) are absent from Alpaca entirely,
largely names acquired or delisted before 2016-2019 trading, or served under renamed `*_DELISTED` symbols. Alpaca
alone cannot repair the gap; a partial repair (2016-2019, 28% of the missing name-days) is possible and would give a
bound on the bias, not a fix.

**Agents in flight (each with its own state file; resume with SendMessage after any limit):**

| Agent | Job | State |
|---|---|---|
| P11 | Protocol 11 shadow, branch `fund/protocol-11-shadow`, worktree `.claude/worktrees/p11`; no push/merge by the agent; coordinator reviews, runs tests, merges in the weekend window, updates the runner | nothing committed yet; **priority, must merge before Mon 2026-11-16** |
| F-build | `h9_forward.py` (Amendment 9 forward books F0/F1/F2), RUNBOOK; no install; never compares constructions | `F_forward/STATE.json` |
| N4 | news branch (dev ≤ 2019, increment over MASTER, availability-leak check first) | `N4_news/STATE.json` |
| A1 | read-only audit of current-membership leaks | report pending |

**Policy plan for the next layer (to register as Amendment 10 when P11 is merged; launch then, to keep the usage
budget for P11):**
* **Exploit: Q9_horizon, turnover by target horizon.** The binding constraint on the broad trees book is cost (42%
  weekly turnover; Sharpe 0.79 at 5 bp vs 0.37 at 14 bp, 2017-2026). For a rank book, turnover ≈ k·√(2(1 − ρ)), with
  ρ the week-on-week rank autocorrelation of the score (Grinold-Kahn). Training on longer targets raises ρ; Blitz et
  al. 2023 report 3-12-month ML targets more reliably net positive after 2004.
  * **Configurations:** D trees on 21- and 63-session targets and mixes {5, 21, 63}, with deciles and with hysteresis
    10/30.
  * **Measures:** net Sharpe under the square-root cost model at the S&P cost and at a broad-like 14 bp, IC on y5,
    ρ, and turnover.
  * **The registered frontier:** IC lost vs turnover saved.
* **Explore: Q10_timing, liquidity-provision timing (Nagel 2012).** Reversal-heavy books are paid more when
  liquidity is scarce. If the conditional Sharpe SR_t rises with lagged dispersion or VIX, the mean-variance exposure
  is w_t ∝ SR_t/σ_t, the opposite sign to inverse-variance scaling (Q4 mixed; Q5's RL learned "lower exposure when
  dispersion high").
  * **Test:** regress weekly book returns and squared returns on lagged dispersion, causal and expanding window.
  * **Rule:** fixed a priori, exposure = clip((SR_hat_t/σ_hat_t)/mean, 0.5, 2).
  * **Controls:** constant exposure, and Moreira-Muir inverse variance.
  * **Scope:** development data, then forward.
* **R1:** partial survivorship repair for 2016-2019 from Alpaca (45 names), only to bound the bias on the leading
  models.
* **Owner decisions pending:** installing a weekly forward job; a fund-level volatility target (rule 17).

**Out-of-sample scoreboard (for reference):**
* fund 2020-2025 Sharpe 0.94;
* broad trees signal IC .0264 (t 4.93), 2017-2026;
* broad trees book Sharpe 0.79 at 5 bp, 0.37 at 14 bp;
* H7 2026: increments +13.0 %/yr (t 1.76) and +10.4 (t 1.36), no Holm pass; combined fund 2026 Sharpe 0.76; fund
  alone −0.10 (core whipsaw, MASTER IC .003, within its history).

## Step 27 — the A1 audit, and Amendment 10 (2026-11-14 ~16:30 UTC)

**A1 (read-only audit, `A1_audit/REPORT.md`).** The material new finding concerns our own broad universe. It excludes
current S&P 400 members and the S&P 500 panel names in every year, which is hindsight. The excluded names are 28.9%
of a point-in-time top 1,500, and being excluded predicts y5 with IC +0.028 (t 9.4): these are tomorrow's index
joiners. The "survivorship-free" label of Amendment 1 is therefore wrong, now corrected by dated amendment.
* The sign of the effect on the trees' IC and book is unknown in advance. Levels are probably biased down.
* The M2 IPCA S&P 400 pass has a Holm margin (≈ 0.0004 IC) smaller than the plausible survivor inflation (+0.0012 on
  the S&P 500 analogue): annotated not robust.
* Fund-side results (S0 construction) are unaffected. The live desks are unaffected.
* Broad-universe attrition is near zero in 2017, 2023 and 2024, which suggests missing delistings; to be counted
  against SEC Form 25 filings.

**Amendment 10 (registered before any of it is computed):**
* the correction above;
* R2, a point-in-time rebuild of the broad book's 2017-2026 out-of-sample record, with the mechanical rule that the
  point-in-time figure replaces the quoted one whichever way it moves;
* a survivorship contract for every new input (availability-indicator |t| < 2 on development data);
* Q9_horizon and Q10_timing as planned in step 26.

R2 launched; Q9/Q10 wait for the Protocol 11 merge. The step-26 timestamp-only changes to 19 branch STATE.json files
(an `updated` field rewritten) were reverted: content unchanged.

## Step 28 — fund-level volatility target: already tested; no new test (2026-11-14)

The owner approved a pre-registered test of a fund-level volatility target. Before registering it, the coordinator
found that it was already tested on 2026-11-10 (`research/sharpe/`, read once):
* **Exposure rule.** w = clip(16% ÷ σ21, band), daily, on Ken French daily data 1993-2025. Sharpe:
  * Europe: 0.40, against 0.49 for the 200-day rule and 0.40 for buy and hold;
  * Japan: 0.10, against 0.11 and 0.15;
  * Asia Pacific ex Japan: 0.36, against 0.53 and 0.39.
* **On the stock book (2020-2025).** The volatility-targeted book (C5) scored −0.01 Sharpe against plain deciles,
  p 0.62: a fail.

Those samples are spent for exposure rules. A second test on them would be a selection on known outcomes. **Decision:**
* no new registered test;
* the coordinator's suggestion of it as an open option was an error;
* the one untested form, a volatility scale on top of the 200-day core at whole-fund level, is added as a reported
  (not tested) item to the scheduled gross-and-overlay sizing study of Sat 2026-11-21;
* a clean test would need forward data or an untouched market.

## Step 29 — Protocol 11 merged; news and liquidity-timing branches closed (2026-11-14)

* **Protocol 11 (shadow only)** merged as PR #168 and the runner reinstalled. The coordinator added time caps to its
  two runner steps before merging. Q9 and Q10 were launched after the merge.
* **N4 news:** no candidate. Best increment over MASTER +0.0007 (t 0.43); news added to the D trees −0.0071.
* **Q10 timing (Nagel):** no pass, and every point estimate is negative. The book's mean return does not rise with
  lagged dispersion or volatility on 2013-2019 (slopes of the wrong sign, t ≈ −0.5); only its variance does. The
  base book's Sharpe in the 2015-2019 test window is 0.005, so the test had little to time.

## Step 30 — point-in-time broad universe (R2): the quoted figures fall (2026-11-14)

As registered, these replace the pooled figures for the broad trees book. All are book level, 2017-2026, spent and
descriptive.

| | Hindsight | Point in time |
|---|---|---|
| IC | .0264 | **.0196** (t 3.44) |
| Sharpe at 5 bp flat | 0.79 | **0.56** |
| Sharpe at 14 bp flat | 0.37 | **0.12** |
| Sharpe under the forward cost model (half-spread by tercile + square-root impact at $10M) | 0.02 | **0.03** |

Two readings:
1. **The signal is real but smaller.** About 40% of the earlier IC came from smaller names that the point-in-time top
   1,500 replaces with tomorrow's index joiners.
2. **Under realistic costs the decile book is worth about nothing in either universe.** Its turnover of 45-48% a
   week costs 8-10 %/yr against gross returns of 8-10 %/yr.

The only constructions that can rescue it are those that trade far less. In the forward pipeline's mechanical
backfill (cost only, not returns) over 2025-2026, the covariance book with a no-trade region costs 0.6 %/yr against
13.9 %/yr for deciles, and hysteresis 6.1. Delistings are also still missing in 2016-2017 and 2023-2024 (Alpaca),
so a residual survivor bias remains in those years.

## Step 31 — longer horizons (Q9): hysteresis is the cheaper way to cut turnover (2026-11-19)

Development data. Longer targets (21 and 63 sessions, and the {5,21,63} mix) raise the score's week-on-week rank
correlation (0.80 → 0.89) and cut decile turnover from 45% to 26-33% a week. But they lose IC (0.0236 → 0.0146 at 63
sessions). Rank hysteresis alone cuts turnover to 17% at no IC cost. Stacked on hysteresis, longer horizons save only
4-7 more points and every one trails the reference, paired. The registered rule selects the reference with
hysteresis (net Sharpe 0.16 at 14 bp, 0.45 under S&P square-root costs). Nothing new is nominated.

The forward record already carries the reference with hysteresis and the covariance book. Grinold-Kahn's
turnover law orders the configurations, but its k is not constant (it falls as ρ rises).

The forward-job build and the Q9 agent were stopped by the usage limit on 2026-11-14 and resumed on 2026-11-19.

## Step 32 — disk cleanup (owner: delete obsolete trials), 2026-11-19

Free disk rose from 2.1 to 10 GB. Deleted, all regenerable or belonging to closed branches, with every result already
recorded in git:
* `quant-tf/.cache/quant_trials/chronos2_ft_2012..2025` and `softmax_diag_c2ft` (6.8 GB): fine-tuned Chronos-2
  checkpoints of a trial with no pass. Its scores are kept in `sp500_tf_chronos2.npz`, and the live research job
  uses its own copies in `~/.fund-runner/cache/spx_models`.
* `.cache/tree/preds/{Q1_seqnet, Q2_xsattn, Q3_rankgbm, Q5_rl, Q7_features, Q8_neutral, N4_news}` (closed branches).
* `.cache/tree/r2/{pit,hind}_panel.npz`, `*_dvd.npy`, probe scripts (rebuilt by `R2_pit/r2.py build`).
* The forward agent's scratch dry-run copy.

Kept:
* every input to the forward test (`y2026`, `broad`);
* MASTER and tree scores;
* the construction leads (Q4, Q6), Q9 and R2 predictions.

## Step 33 — Layer 4 exploit: the fund's stock book cannot be improved by construction (2026-11-19)

On 2020-2025, whole fund, no candidate passes (Holm, smallest p 0.175). The incumbent stays.
* Construction changes cut cost but lower the Sharpe: hysteresis −0.02, covariance book −0.09, MASTER horizon
  ensemble −0.07, MASTER + trees −0.10.
* Unlike the broad book, MASTER's S&P 500 book costs only 2 %/yr, so cost is not its binding constraint. The trees
  add a weaker, correlated signal (score correlation 0.41).
* A bigger book (×2) is the only positive arm: +0.05 Sharpe, p 0.18, not significant, and worse in 2026.
* Sizing by the pre-2020 rule would have dropped the book entirely (MASTER's development book Sharpe was −0.16).
  The book's 2020-2025 value was not predictable before 2020: a caution for the forward record.

## Step 34 — Layer 4 explore: no diversifier passes; the margin cost of the leveraged core is a lead (2026-11-19)

* **Cross-asset trend sleeve:** failed its one read (ΔSharpe +0.115, p 0.154; DSR 0.62). The sleeve alone earned a
  Sharpe of 0.13 in 2020-2025.
* **Overnight-intraday:** rejected, because its only data source carries a survivorship leak (availability t 3.52).
* **Descriptive, after the read:** the fund scaled to 0.707 with no sleeve has Sharpe 0.998, against 0.937. Margin
  financing of the 1.3× core at rf + 2.43% costs Sharpe.
  * This is a reused window, not a test.
  * It points to the capital-efficient core question already scheduled for 2026-11-21: the same exposure financed
    more cheaply (2× daily-reset fund or futures-like financing) against margin.
  * It is not grounds to change the exposure; exposure is owner policy.

## Step 35 — Layer 5: post-earnings drift fails its development gate (2026-11-19)

* **The drift book alone** earns +0.46 %/yr net (Sharpe 0.22) on 2013-2019. Its whole-fund increment is −0.10 %/yr
  (t −0.24). No read.
* **A structural finding for every additive book:** with the core at 1.3×, the fund sits at the 1.9 gross cap, so an
  extra book gets about 2% of its size in up-trend weeks. New signals can enter only *inside* the existing stock
  book (ranked with MASTER), or after the gross used by the core is freed (the capital-efficient core study,
  2026-11-21).

## Step 36 — Layer 5: insider trading fails its development gate; a CIK-map defect found (2026-11-19)

* **Opportunistic insider trading** adds nothing to MASTER on 2013-2019. Both combinations are negative, positive in
  1 of 7 years. No read.
* **Data-integrity finding:** `ciks.json` maps some reused tickers to their *current* owner, not the historical
  issuer, e.g. XOM, APA, BBT→Berkshire Hills, COG→Alpha Metallurgical, BBBY→Overstock.
  * Earlier users of that map: N1 fundamentals (failed), R2's rename grouping, and parts of P8.
  * Their CIK-keyed inputs may be wrong for those names. None of them produced a pass, so no claimed result
    depends on it.
  * The verified map is in `L5_insider/cik_map_dev.json` (checked against the typed issuer trading symbol); future
    branches should use it.

## Step 37 — Layer 5: ownership breadth fails its development gate (2026-11-19)

The 13F breadth change adds +0.0012 IC to MASTER (t 0.27) on 2014-2019; alone its IC is +0.007 (t 0.88). No read.

Layer 5's three new-data branches (insider trading, ownership breadth, post-earnings drift) all fail at the
development gate. On these large caps, MASTER already absorbs what free, dated corporate-filing signals offer at a
weekly horizon. The MASTER architecture branch (retraining) is still running.

## Step 38 — the architecture branch was idle; restarted (2026-11-19 18:58 UTC)

From 16:30 to 18:50 UTC the three architecture workers slept through the trading-window pause. Its removal had been
relayed to the agent but not applied, so each 2-hour relaunch did no work. The pause is removed from both `run.py` and
`arch.fit`, and three workers run continuously at nice 15.

Stage 1 progress: 2 of 15 fits done (A1 and A2, seed 0). Checkpoints: base, A3 and A4 seed 0. Estimate: about 6 MPS
hours for stage 1, about 21 for stage 2 if two variants pass.

## Step 39 — MASTER architecture screen: no variant passes; seed noise dominates (2026-11-20)

Development: train ≤ 2017, score 2018-2019 (99 weeks), 3 seeds each. The gate needs a paired IC increment over the
base with NW t ≥ 1.0 and positive in both years.

| Variant | IC 2018-19 | Increment (t) | 2018 / 2019 | Gate |
|---|---:|---|---|---|
| base MASTER | .0147 | n/a | .0133 / .0161 | n/a |
| A1 lookback 20 | .0122 | −.0025 (−0.25) | −.0063 / +.0014 | fail |
| A2 richer market gate | .0141 | −.0006 (−0.07) | +.0075 / −.0089 | fail |
| A3 rank-correlation loss | .0230 | +.0083 (0.52) | +.0115 / +.0049 | fail (t) |
| A4 multi-horizon heads | .0228 | +.0081 (0.40) | +.0197 / −.0038 | fail |

* Stage 2 does not run.
* The decisive observation is seed noise. The base's three seeds score .019, .003 and .008 on the same weeks, a spread
  larger than any variant's increment. 99 weeks cannot separate architecture changes of +.008.
* This is exactly the case for ensembling (Layer 5, E), which now gets the GPU. As registered, E uses the base
  architecture (no variant passed).
* Base reproduction: its weekly correlation with the as-run 2018 MASTER is 0.89. The as-run 5-seed panel scores .021
  in 2018, against .013 for the 3-seed base, again pointing to seed count.

## Step 40 — MASTER grid ensembling fails its development gate; MASTER exploitation closed on development data (2026-11-20)

The 20-model grid ensemble scores .0111 against .0140 for the as-run 5-seed d256 β5 (increment −.0029, t −0.33). The
d_model 64 configurations have no 2019 signal and dilute it. No stage 2; 2020-2025 was not read.

**Coordinator's extrapolation (descriptive).** Fitting IC(k) ≈ IC∞ − a/k to the as-run seed curve (.0065 at 1 seed,
.0140 at 5) gives IC∞ ≈ .0159. So 10 seeds would add about +.001 over today's 5, which 99 development weeks cannot
detect (t ≈ 0.1). A 10-seed run is not registered.

With the architecture screen (step 39), every registered way to improve MASTER itself has now failed on development
data: lookback, market gate, rank loss, multi-horizon heads, grid ensembling. MASTER stays as it is.

## Step 41 — intraday beta (B1) as MASTER's hedge: no improvement; corrected package reproduces it (2026-11-20)

The comparison was built by the parallel research session (its HEDGE-01 package) and run here on the local caches. It
covers the reused window 2020-2025 and is descriptive.

| | Return | Excess Sharpe |
|---|---|---|
| MASTER + B1 hedge | 21.24 %/yr | 0.809 |
| MASTER + incumbent hedge | 21.69 %/yr | 0.814 |

* The difference is −0.44 %/yr (HAC SE 0.36), and the 95% bootstrap interval of the Sharpe difference is −0.033 to
  +0.023.
* MASTER's decile book is already near beta-neutral (mean beta about 0, weekly hedge correlation 0.98).
* B1 coverage was below 90% in 167 weeks, because the intraday data holds current members only.
* Decision: no change to MASTER's hedge. B1's live use on the 7B book (Protocol 10) is a different book and test.

The first package needed three fixes: the date index, the `panel` module clash, and a negative T-bill rate on
2020-03-26. The corrected package (31 tests) was rerun end-to-end here, and it reproduces the first run bit for bit:
`RESULT.json` metrics equal and `WEEKLY.csv` identical.

## Step 42 — whole-fund variance regimes (RISK-02): fails; reproduced here (2026-11-20)

This is the parallel session's registered test on the committed weekly ledger (reused 2020-2025), rerun here: 24
tests pass and every number matches.
* 247 origins, January 2021 to November 2025.
* High/low state ratio of next-4-week variance 1.166 (HAC t 0.84; the gate needs ≥ 1.40 and t ≥ 2).
* EWMA vs trailing-52 QLIKE: 0.3538 vs 0.3801 (t 1.54; the gate needs t ≥ 2).
* The EWMA gain is concentrated in 2021 (+0.144) and 2025 (+0.043); it is negative in 2022-2024.

Coordinator's note: the target is the mean of four squared *weekly* returns, a very noisy proxy, so this test had low
power by construction. A daily whole-fund series (5 observations a week) would be the cheap way to reach power before
any component-level model.

## Step 43 — Layer 6: regime models fail narrowly; literature map; T1 amended before scoring (2026-11-20)

* **T2 (development, 2015-2019):** the Gaussian HMMs time the MASTER book in the right direction every year (+1.5 and
  +1.7 %/yr), but with Sharpe-difference z 1.35 and 1.30 against 2.0. The Markov-switching regression loses. No read.
  * This is a near miss, not a pass. Respecifying it on the same development data would be a forking path.
  * A clean way to test it is a forward-only registration, where no historical read is spent: proposed to the owner,
    not registered.
* **T3, the literature map:**
  * most closed nodes tested the best published version, or the gap cannot flip the result;
  * the open ones are AIPM-style transformers (they need monthly characteristic data we lack), the MASTER rank loss
    (power), and the covariance book at equal *risk* (forward only);
  * proposals: a capital-efficient core, calendar-month seasonality, Lazy Prices, and text-network peers.
* **T1** was amended before any score: centred features, plus factor-momentum and mean-variance benchmarks
  (Guo-Huang-Li-Yu).

## Step 44 — Layer 6 T1: complexity timing fails clearly (2026-11-20)

The Kelly-Malamud-Zhou random-feature ridge timing of the MASTER book loses on development data to constant exposure
(z −0.89) and to factor-momentum timing (z −0.50). The bootstrap null gives p 0.58-0.68. The ridgeless "virtue of
complexity" does not appear: validation picked low complexity every year. No read.

**Layer 6 overall:** none of the three timing families (complexity ridge, HMM regimes, Markov-switching on IC)
passes. The HMMs are the only ones pointing the right way (z ≈ 1.3, 5 of 5 years). A structural reason they all
struggle: the development MASTER book has a negative mean (Sharpe −0.16), so a long-only exposure clip at 0 spends
half its weeks out of the market. Development data are a poor training ground for timing a book whose edge appeared
only after 2019. Timing MASTER will have to be learned forward, on new weeks.

N for any future Layer 6 DSR: 162 + 56 + 3 = 221.

## Step 45 — the money question: a policy ceiling, and MASTER's survivorship gap (2026-11-22)

**Self-critique, recorded.**
* The traded account holds the trend core plus the 7B news book, not MASTER.
* B0's own Deflated Sharpe probability (0.937) is below the 0.95 gate it imposes on challengers.
* MASTER's only clean out-of-sample year (2026) has IC 0.003.
* Most negatives were underpowered and should carry minimum detectable effects.

**Frontier** (descriptive, 2020-2025 reused, real-money net-debit financing; the book scaled by k, shrunk weekly to fit
the 1.9 gross cap). Fund excess Sharpe at k = 1/2/3/4:
* margin core: 0.82, 0.88, 0.88, 0.88;
* E2 (2× fund for the excess): 0.83, 0.90, 0.90, 0.90;
* E1 (all in the 2× fund): 0.81, 0.88, 0.90, 0.89.

With segregated short proceeds the plateau is ≈ 0.82. The cap binds every week from k = 3. Theory for uncorrelated
sleeves at book Sharpe 0.77 and core 0.75: at most ≈ 1.05 under the cap. **Sharpe > 1 is unreachable under the
current core/cap policy even if MASTER is real.** It needs a smaller core relative to the book (owner policy; not to
be tuned on 2020-2025), or a second validated uncorrelated book.

**MASTER panel gap.**
* 79 names, 11,589 eligible name-weeks (7.6%) without targets in 2020-2025.
* 15 names have no prices at all, mostly 2024-26 takeovers or delistings (ANSS, DFS, HES, JNPR, K, MRO, IPG, WBA,
  QRVO), plus BK, MMC, EA, AVB, EQR and HOLX. The price vendor drops delisted tickers.
* Alpaca bars cover 46 names and 60% of the gap.
* R3 launched: MASTER retrained, original against repaired panel, the same seeds, a survivorship bound (about 30 MPS
  hours).

## Step 46 — MASTER survivorship bound (R3): the book holds up, slightly weaker (2026-11-23)

Repairing 96% of the missing name-weeks moves MASTER's IC from 0.034 to 0.029 (t 2.61; paired −0.005, t −0.97), the
book's Sharpe from 0.81 to 0.71 (−1.2 %/yr, t −0.86), and the fund from 22.1 to 20.1 %/yr (Sharpe 0.949 → 0.909,
p 0.52). This is within retraining and seed noise, and is not driven by the delisted names themselves.
* **Planning figures from now on:** MASTER book Sharpe ≈ 0.70, survivorship-corrected, before the 2026 shrinkage
  (2026 IC 0.003).
* Combined with step 45, the fund ceiling under the current core/cap policy falls from about 0.90 to about 0.88
  excess Sharpe, and lower with segregated short proceeds.

## Step 47 — Forward job: operational note before the first forward fetch (2026-11-24)

Owner's instruction (2026-11-19, repeated 2026-11-24): install the weekly forward job. This is the dated note the
runbook requires before the first forward fetch.
* **No forward fetch has happened yet.** `.cache/tree/y2026/` holds no `fwd_*` window. The job was not loaded on
  2026-11-21, its first gate window.
* **Consequence for the 2026-11-19 book.** Its weights are first computed after the fact, at the first fetch
  (2026-11-24/25), from bars up to then. The book uses only data up to 2026-11-19, and the code and models were frozen
  before 2026-11-19 (Amendment 9). So the book is unchanged in content, but its weights are written late; the record
  says so through `CHECKS.json`'s run stamp. The first forward *record* (with its 5-session target) is still due on
  2026-12-05.
* `h9_forward.py fwdtest` passed again on 2026-11-24 (synthetic window; 0 overlap close disagreements, no duplicate
  rows).
* Steps: a job worktree `.claude/worktrees/tree-forward-job` (detached at `origin/research/tree-layer3`); one manual
  run `weekly.sh --no-push --no-alert`, whose output is inspected for content; then the launchd agent from the
  template. The job's commits touch only `F_forward/{RECORDS,WEIGHTS}.jsonl` and `CHECKS.json`.

## Step 48 — Forward job installed (2026-11-24/25)

* Manual run (`weekly.sh --no-push --no-alert`) found two job defects, both fixed on this branch before loading:
  * the default Python (`/usr/local/bin/python3`) had no pandas; the job now uses the research venv and checks its
    packages first (the check fails on the system Python);
  * the 2025 scores were never refit on the extended panel, so a panel that gains names (4,780 → 4,784 on 11-24)
    stopped `books` with an input defect. The job now refits them weekly and checks them by name against the
    previous file; the refit reproduced every 2025 score exactly (max diff 0.0), as did the 2026 refit.
* The first forward fetch window is `fwd_2026-11-23` (sessions 11-23..11-23 after the overlap). Panel checks pass:
  frozen fields equal, no previously finite target turned NaN.
* `books --through 2026-11-24` passed its quality gate with 0 forward records, as expected before 2026-12-05.
* The launchd agent `com.andreaskoul.tree-forward` is loaded (hourly; runs Sat 14:00 UTC → Sun 23:59 UTC, once per
  ISO week). First scheduled run: Sat 2026-11-28. First forward record: Sat 2026-12-05.

## Step 49 — F2 drift: cause, Amendment 11, fix (2026-12-26)

* The 2026-12-19 run failed `no_drift` (F2 only). Five names joined the panel with full history and entered the
  covariance of past weeks. Rebuilt four ways on weights and counts: same panel twice identical, new panel moves all
  95 weeks, hiding the five names moves none.
* The 2026-12-10 records are committed as that run saved them.
* F2 now continues from its recorded weights and saves each week's covariance names. The panel that failed on
  2026-12-19 passes; a revised old input, a missing name list and a gap in the records still fail (selftest, 23 of 23).
* `research/tree-layer3` had been deleted on GitHub on 2026-12-21 after PR 223; recreated for the job.

## Step 50 — F2 covariance names limited to those eligible by the Thursday (2026-12-26, Amendment 12)

* Names first eligible between a week's Thursday and the run entered its covariance (8, 4 and 7 of about 3,950 names on
  the three recorded weeks; target moves 0.0009-0.0032 of gross). Older weeks of the panel carry more (5.5% of names in
  2025, about 20% in 2018-2019).
* From 2026-12-17 a new week uses names eligible on some session up to its Thursday. Recorded weeks are unchanged.
* Tests: a name eligible one session late is out and moves nothing; a name eligible on the Thursday is in (26 of 26).
* Dry run with 2026-12-10 treated as new: exactly the 7 late names drop out; F0 and F1 are unchanged.

## Step 51 — Effect of the covariance name rule on the backtests before 2025; as-of rule added to the Q4 library (2026-12-26)

* **Status.** A correction check on samples already read (development 2013-2019; whole fund 2020-2025). It was asked for
  and run before this entry was written, so it is not a pre-registered test. Nothing was selected or changed on it, and
  the figures logged earlier stay as they are.
* **Defect.** The backtests' covariance (Q4 `cov_at`) used every panel name with 150 residuals, including names first
  eligible only after the Thursday. Share of such names, S&P 500 development panel: 31.2% in 2013, 29.8, 28.2, 24.6,
  21.5, 19.3, 16.6% in 2019 (12.6-14.2% are never eligible in that file). Fund panel: 13.3% in 2020, 10.7, 8.8, 6.5,
  4.1, 1.6% in 2025. Users of this covariance: Q4, Q5 (control), Q6, L4 and the forward job (already fixed, Step 50).
* **Reproduction.** With the original names, the 12 Q4 configurations, 3 Q5 controls and 12 Q6 rows match their logged
  net Sharpes to 4 decimals, and the 2020-2025 fund run matches its record.
* **Development 2013-2019, net Sharpe** (t = paired Newey-West t of as-of minus logged):

  | Q4 book | logged | as-of | t |
  |---|---|---|---|
  | band_legvol_trees | 0.3559 | 0.3560 | +0.04 |
  | band_legvol_blend | 0.3110 | 0.3103 | −1.47 |
  | mvnl_trees | −0.4375 | −0.4787 | −1.47 |
  | mvnl_blend | −0.7060 | −0.7463 | −1.68 |
  | mvnl_pa_trees | 0.0920 | 0.0769 | −0.82 |
  | mvnl_pa_blend | −0.3537 | −0.3728 | −0.70 |
  | **mvnl_nt_trees** | **0.6351** | **0.6224** | −0.38 |
  | mvnl_nt_blend | 0.4250 | 0.3562 | −1.17 |
  | mvlw_nt_trees | 0.0012 | −0.0162 | −1.17 |
  | mvnl_ntx_trees | 0.3955 | 0.3807 | −0.33 |
  | mvnl_ntx_ipca | 0.2015 | 0.2022 | −0.02 |
  | mvnl_ntx_master | 0.0055 | −0.0301 | −1.47 |

  10 of 12 are lower, none significantly. `mvnl_nt_trees`: 0.882 → 0.855 %/yr, max drawdown 2.75 → 3.00%, against the
  band control at equal vol t 0.72 → 0.68; 2013-2016 0.31 → 0.27, 2017-2019 1.06 → 1.09. The tuned no-trade k is the
  same under both rules for every book.
* **Q5 control, 2014-2019:** trees 0.7441 → 0.7276, ipca 0.2914 → 0.2421, master −0.1775 → −0.2220.
* **Q6, square-root cost at $10M:** (C2 / T4 / T5 / T6) trees 0.6974 → 0.6860 / 0.1674 → 0.1544 / 0.2156 → 0.1912 /
  0.2167 → 0.1842; ipca 0.2720 → 0.2384 / 0.1834 → 0.1789 / −0.0768 → −0.1021 / −0.1870 → −0.2233; master
  −0.0864 → −0.1289 / 0.0035 → 0.0097 / −0.4460 → −0.4400 / −0.5205 → −0.5260.
* **Whole fund, covariance book on MASTER, 2020-2025:** 17.442 → 17.454 %/yr, Sharpe 0.8469 → 0.8477, book Sharpe
  0.965 → 0.988; as-of minus logged +0.025 %/yr (t 0.53); against the incumbent −0.0902 → −0.0894 (one-sided p
  0.805 → 0.803). 2020-2024 only: 17.522 → 17.539 %/yr, Sharpe 0.8276 → 0.8287, book Sharpe 1.026 → 1.051.
* **Reading.** The look-ahead flattered most development figures slightly; no conclusion changes. Not rerun: the paired
  tests of the rules that use no covariance (RL, hysteresis) against the covariance control; only their logged Sharpes
  were compared with the corrected control. No return backtest of the broad panel before 2025 exists.
* **Library.** `asof_names(D)` in `Q4_portfolio/lib.py` switches the as-of rule on; new backtests should use it. The
  default is unchanged, so logged figures still reproduce. The figures above came from a run-time patch of the same
  rule; the library option was checked on `mvnl_nt_trees` (default 0.6351, as-of 0.6224).
* Tests: `Q4_portfolio/test_asof.py` (fails on the library before this change, passes now); forward job selftest 26 of 26.

## Step 52 — Paired tests against the covariance control, rerun with the as-of name rule (2026-12-26)

* **Status.** The rerun that Step 51 left open. A correction check on development samples already read (Q6 2013-2019, Q5
  2014-2019), asked for and run before this entry was written: not pre-registered, not out of sample. Nothing was
  selected or changed on it. The figures logged in Q5 and Q6 stay as they are.
* **Method.** The logged comparisons, with the covariance control (`mvnl_nt`; `C2` in Q6) built under `asof_names(D)`.
  In Q6, T4-T6 use the covariance too, so both sides were corrected. The Q5 weekly returns had not been saved, so the
  policies were retrained at their selected lengths and seeds.
* **Reproduction with the original names.** Q6: all 24 rows equal the log exactly. Q5: 26 of 27 rows match the logged
  comparisons (worst gap 8e-11). † `e2e_master` does not: net Sharpe −0.636 retrained, −0.526 logged.
* **† `e2e_master`** (end-to-end network, not reinforcement learning). Three retrains, one with the full length grid, gave
  identical results. Against the November tuning log the seeds agree at 25 steps except for the last digit, differ
  at 100 and more at 300. This fits a rounding difference growing over long training; what caused the rounding
  difference was not found. Its row describes the retrained policy, not the logged one (logged, equal vol: −0.52, t −0.74).
* **Q6, rule minus control**, %/yr (Newey-West t), original → as-of names, square-root cost at $10M:

  | rule | raw | equal volatility | flat 5 bp |
  |---|---|---|---|
  | C0_trees | +0.148 (+0.06) → +0.174 (+0.07) | −3.224 (−1.29) → −3.146 (−1.24) | +0.103 (+0.04) → +0.129 (+0.05) |
  | C1_trees | +1.423 (+0.61) → +1.449 (+0.62) | −1.902 (−0.75) → −1.824 (−0.71) | +1.321 (+0.57) → +1.348 (+0.58) |
  | T1_trees | +1.765 (+0.79) → +1.791 (+0.80) | −1.411 (−0.55) → −1.334 (−0.51) | +1.687 (+0.76) → +1.714 (+0.77) |
  | T2_trees | +1.222 (+0.49) → +1.248 (+0.50) | −2.200 (−0.85) → −2.122 (−0.81) | +1.207 (+0.48) → +1.233 (+0.49) |
  | T3_trees | +1.528 (+0.69) → +1.553 (+0.70) | −1.613 (−0.61) → −1.535 (−0.57) | +1.488 (+0.67) → +1.515 (+0.68) |
  | T4_trees | −0.743 (−1.52) → −0.736 (−1.51) | −3.538 (−1.55) → −3.549 (−1.54) | −0.915 (−1.87) → −0.908 (−1.86) |
  | T5_trees | −0.690 (−1.47) → −0.698 (−1.50) | −3.770 (−1.68) → −3.868 (−1.72) | −1.049 (−2.23) → −1.057 (−2.27) |
  | T6_trees | −0.685 (−1.38) → −0.704 (−1.43) | −4.283 (−1.81) → −4.445 (−1.88) | −1.157 (−2.32) → −1.177 (−2.39) |
  | C0_ipca | +1.089 (+0.51) → +1.147 (+0.55) | −0.042 (−0.02) → +0.170 (+0.08) | +1.134 (+0.54) → +1.192 (+0.57) |
  | C1_ipca | +1.965 (+1.00) → +2.023 (+1.04) | +0.894 (+0.43) → +1.105 (+0.54) | +1.910 (+0.97) → +1.969 (+1.01) |
  | T1_ipca | +2.107 (+1.13) → +2.165 (+1.18) | +1.168 (+0.56) → +1.379 (+0.67) | +2.044 (+1.10) → +2.103 (+1.14) |
  | T2_ipca | +2.817 (+1.31) → +2.875 (+1.35) | +1.561 (+0.75) → +1.773 (+0.87) | +2.855 (+1.33) → +2.914 (+1.37) |
  | T3_ipca | +2.652 (+1.39) → +2.710 (+1.43) | +1.735 (+0.85) → +1.946 (+0.97) | +2.615 (+1.37) → +2.674 (+1.41) |
  | T4_ipca | +0.018 (+0.02) → +0.062 (+0.07) | −0.494 (−0.20) → −0.312 (−0.13) | −0.139 (−0.16) → −0.095 (−0.11) |
  | T5_ipca | −0.562 (−1.11) → −0.538 (−1.07) | −2.930 (−1.44) → −2.902 (−1.44) | −0.947 (−1.87) → −0.924 (−1.85) |
  | T6_ipca | −0.710 (−1.21) → −0.697 (−1.20) | −4.287 (−1.79) → −4.350 (−1.81) | −1.216 (−2.08) → −1.205 (−2.07) |
  | C0_master | −1.602 (−0.76) → −1.538 (−0.71) | −0.799 (−0.32) → −0.546 (−0.20) | −1.514 (−0.71) → −1.450 (−0.67) |
  | C1_master | +0.029 (+0.01) → +0.094 (+0.05) | +0.652 (+0.26) → +0.905 (+0.33) | −0.015 (−0.01) → +0.049 (+0.02) |
  | T1_master | −0.204 (−0.10) → −0.140 (−0.07) | +0.370 (+0.14) → +0.623 (+0.23) | −0.272 (−0.14) → −0.208 (−0.10) |
  | T2_master | −0.785 (−0.34) → −0.721 (−0.31) | −0.007 (−0.00) → +0.246 (+0.09) | −0.711 (−0.31) → −0.647 (−0.28) |
  | T3_master | −0.970 (−0.46) → −0.906 (−0.42) | −0.394 (−0.15) → −0.141 (−0.05) | −1.019 (−0.49) → −0.955 (−0.45) |
  | T4_master | +0.139 (+0.12) → +0.223 (+0.20) | +0.704 (+0.27) → +0.994 (+0.37) | +0.006 (+0.00) → +0.089 (+0.08) |
  | T5_master | −0.614 (−1.07) → −0.535 (−0.89) | −2.613 (−1.18) → −2.334 (−1.00) | −0.994 (−1.73) → −0.917 (−1.53) |
  | T6_master | −0.707 (−1.17) → −0.642 (−1.03) | −3.546 (−1.48) → −3.357 (−1.36) | −1.215 (−2.00) → −1.153 (−1.85) |

* **Q5, candidate minus control**, %/yr (Newey-West t), original → as-of names:

  | candidate | raw | scaled to the control's volatility |
  |---|---|---|
  | C_band_trees | +0.962 (+0.39) → +0.995 (+0.40) | −0.615 (−1.09) → −0.586 (−1.03) |
  | C_band_master | −0.592 (−0.26) → −0.523 (−0.22) | +0.064 (+0.10) → +0.132 (+0.18) |
  | C_band_ipca | +1.759 (+0.81) → +1.844 (+0.85) | +0.088 (+0.16) → +0.171 (+0.32) |
  | rrl_bs_trees | −0.904 (−0.49) → −0.871 (−0.47) | −1.009 (−1.74) → −0.976 (−1.68) |
  | rrl_dsr_trees | +1.431 (+0.65) → +1.464 (+0.67) | −0.438 (−0.75) → −0.410 (−0.70) |
  | rrl_bs_ipca | +1.147 (+0.72) → +1.232 (+0.78) | +0.158 (+0.24) → +0.240 (+0.37) |
  | rrl_bs_master | −1.357 (−0.79) → −1.287 (−0.75) | −0.257 (−0.36) → −0.193 (−0.26) |
  | rrl_dsr_ipca | +2.182 (+1.02) → +2.268 (+1.07) | +0.224 (+0.40) → +0.306 (+0.56) |
  | rrl_dsr_master | −1.208 (−0.55) → −1.138 (−0.51) | −0.094 (−0.14) → −0.028 (−0.04) |
  | ppo_trees | +0.345 (+0.20) → +0.378 (+0.22) | −0.631 (−1.14) → −0.602 (−1.08) |
  | ppo_master | −0.836 (−0.46) → −0.766 (−0.41) | −0.077 (−0.11) → −0.011 (−0.01) |
  | ppo_ipca | +0.546 (+0.34) → +0.631 (+0.39) | −0.141 (−0.26) → −0.058 (−0.11) |
  | eiie_pvm_trees | −2.583 (−1.82) → −2.550 (−1.78) | −1.619 (−2.65) → −1.580 (−2.56) |
  | eiie_pvm_master | −0.157 (−0.11) → −0.088 (−0.06) | +0.109 (+0.17) → +0.177 (+0.29) |
  | eiie_pvm_ipca | −1.264 (−0.89) → −1.179 (−0.83) | −0.832 (−1.11) → −0.745 (−1.01) |
  | e2e_trees | −1.358 (−0.85) → −1.324 (−0.82) | −1.151 (−1.93) → −1.116 (−1.83) |
  | e2e_ipca | −0.610 (−0.41) → −0.524 (−0.35) | −0.537 (−0.87) → −0.452 (−0.75) |
  | e2e_master † | −1.912 (−1.42) → −1.842 (−1.37) | −0.685 (−1.00) → −0.624 (−0.90) |
  | rrl_dsr_book_trees | +1.201 (+0.50) → +1.234 (+0.51) | −0.550 (−0.96) → −0.521 (−0.91) |
  | rrl_dsr_exp_trees | +0.892 (+0.51) → +0.925 (+0.53) | −0.457 (−0.77) → −0.429 (−0.73) |
  | band15_trees | +0.947 (+0.40) → +0.981 (+0.42) | −0.592 (−1.03) → −0.563 (−0.98) |
  | rrl_dsr_book_ipca | +2.179 (+0.96) → +2.264 (+1.01) | +0.181 (+0.33) → +0.263 (+0.49) |
  | rrl_dsr_exp_ipca | +1.431 (+0.88) → +1.516 (+0.94) | +0.141 (+0.24) → +0.223 (+0.40) |
  | band15_ipca | +1.675 (+0.83) → +1.760 (+0.88) | +0.096 (+0.17) → +0.179 (+0.34) |
  | rrl_dsr_book_master | −1.232 (−0.53) → −1.163 (−0.49) | −0.082 (−0.12) → −0.016 (−0.02) |
  | rrl_dsr_exp_master | −1.134 (−0.55) → −1.064 (−0.51) | −0.104 (−0.16) → −0.038 (−0.05) |
  | band15_master | −1.093 (−0.50) → −1.023 (−0.45) | −0.072 (−0.11) → −0.005 (−0.01) |

* **Reading.** The corrected control is slightly weaker, so every rule that uses no covariance moves up a little against
  it, by at most 0.25 %/yr at equal volatility. On trees every rule is still behind the control at equal volatility. No rule beats the control
  significantly on any signal, before or after. The significant rows are all worse than the control: `eiie_pvm_trees`
  at equal volatility, and T5 and T6 on trees and T6 on ipca at flat 5 bp. No conclusion changes.
