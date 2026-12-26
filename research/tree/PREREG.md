# Tree search over stock-selection models: protocol and pre-registration

*Written 2026-11-10, before any agent has run. Owner's brief (2026-11-10): explore the limits of mathematics, model
design and network design with several agents, as a tree search that explores and then exploits. Research only;
nothing in the traded fund changes.*

## 1. The problem a search creates, and the guard against it

A search over many models picks the luckiest one. On 353 development weeks, the standard error of a mean weekly rank
IC is about 0.01, so differences below 0.01 between models are noise. The guard is a holdout no agent can reach:

* **Development sample:** S&P 500 members, daily, 2009-01 .. 2019-12-31 (`.cache/tree/dev.npz`, built from the
  `research/quant_trials` panel). The file contains nothing after 2019.
* **Holdout:** 2020-01 .. 2025-12. Read once, by the coordinating session only, for at most three finalists.
* **Disclosure.** 2020–2025 is known in aggregate (momentum and volatility tilts did well; the MASTER 5-day model's
  results there are known). A new model's predictions there have not been seen. Forward weeks remain the only clean
  confirmation.

## 2. The task and the metric

Predict the cross-section of 5-session hedged returns entered at the next close (`y5`). Interface and rules: the
docstring of `harness.py`. Development metric: mean weekly Spearman IC on the Thursdays of 2013–2019, walk-forward
(each validation year predicted by a model fitted only on rows whose target ended before that year), ranks averaged
over 3 seeds; also IC by year and a decile spread net of 5 bp a side.

References on the development sample: ridge on the five characteristics, IC −0.002 (t −0.2); the MASTER 5-day model as
scored in October, IC 0.0125 (t 1.43).

## 3. The search

* **Round 1, explore (five branches, one agent each):** A loss mathematics; B network architecture; C features and
  econometrics; D trees, ensembles and stacking; E regime-adaptive models.
* **Round 2, exploit:** the two or three branches with the best development evidence are refined and combined.
* Every configuration scored is appended to the branch's `RESULTS.jsonl`. The total count is reported with the result.
* Budget per agent: about 15 configurations, each fit within about 6 minutes on 2 CPU threads.

## 4. Finalists and the one read

* **Finalists (at most three),** chosen by the coordinating session after round 2: the highest development IC t among
  configurations with a positive IC in at least 5 of the 7 years, at most one per branch.
* **Holdout run:** the finalist's `fit_predict`, annual refits 2020..2025 on the full panel, 3 seeds.
* **Tests (`READ.lock`):** for each finalist, (i) mean weekly IC > 0 (t with Newey–West, 4 lags), one-sided; Holm
  across the finalists at α = 0.05; (ii) reported, not tested: IC against the MASTER 5-day model's on the same weeks,
  the decile spread net of 5 bp, IC by year.
* **Consequences.** A finalist that passes (i): propose one forward paper book (research only). None passes: the
  search is closed on this panel and its count of configurations is recorded as the price of the null.

## 5. Not claimed

Nothing found on the development sample is evidence. A holdout pass is evidence for a forward test, not for trading.

## Amendment 1 (2026-11-12, before any holdout data is read): finalists

**Search size.** Round 1: 60 configurations (A 12, B 11, C 15, D 7, E 15). Round 2: X1 11, X2 11, X3 32 (14
online/yearly pairs and 4 staleness diagnostics). Total 114 logged configurations.

**Finalists by the §4 rule** (highest development IC t with a positive IC in at least 5 of 7 years, one per branch):

| Finalist | Branch | Development IC | t |
|---|---|---:|---:|
| X1_8p: D trees + C ridge + MLP, 4 horizons each, panic overlay | X1 | 0.0282 | 2.91 |
| A_mse_rank: MLP on ranked targets | A | 0.0188 | 2.45 |
| D_hgb_mh: boosted trees, 4 horizons | D | 0.0236 | 2.41 |

**One departure, disclosed.** The second-highest t (2.47) belongs to an X3 row that its agent labelled a post-hoc
diagnostic, "not proposed as a model": the same linear model run with a deliberate one-year extra lag. It is excluded
as not a candidate. The X2 row with t 2.41 is the same model as D_hgb_mh, reproduced; D's is used.

**Code check before the read.** Each finalist's `model.py` (`research/tree/finalists/`) must reproduce its logged
development IC to four decimals (`verify.py`, results in each `VERIFY.json`). A finalist that does not reproduce is
dropped, not repaired.

**Reported beside the registered tests** (not tested): each finalist's decile spread with the X2 score smoothing
(exponential, half-life 1 week, over the current and 12 preceding Thursdays), since branch X2 showed smoothing cuts
costs without lowering IC on the development sample.

## Result of the holdout read (2026-11-12, `HOLDOUT_RESULT.json`, `HOLDOUT_SMOOTHED.json`; 303 weeks, 2020-01 .. 2025-12)

| Finalist | IC | Newey–West t | one-sided p | Holm (α 0.05) | IC by year 2020 → 2025 | IC minus MASTER (t) |
|---|---:|---:|---:|---|---|---:|
| X1_8p combined | 0.0224 | 2.11 | 0.0173 | **fails** (needs 0.0167) | .035 .005 .023 .014 .026 .031 | −0.010 (−0.86) |
| D_hgb_mh trees | 0.0185 | 1.89 | 0.0293 | fails | .027 .001 .035 .002 .015 .031 | −0.014 (−1.21) |
| A_mse_rank MLP | 0.0078 | 0.79 | 0.2162 | fails | .017 −.015 .012 −.004 .031 .006 | −0.025 (−1.87) |
| MASTER 5-day (reference, already seen) | 0.0326 | 3.14 | | | | |

Reported, not tested: decile spread net of 5 bp a side, raw and with the X2 smoothing (half-life 1 week).

| | raw % a year (Sharpe) | smoothed % a year (Sharpe) |
|---|---:|---:|
| X1_8p | +2.6 (0.27) | +4.7 (0.53) |
| D_hgb_mh | +2.0 (0.22) | +2.8 (0.33) |
| A_mse_rank | −3.7 (−0.41) | −0.1 (−0.02) |

**Consequence as registered: no finalist passes; the search is closed on this panel.** It cost 114 logged
configurations. The best search model missed the Holm bar narrowly (p 0.0173 against 0.0167) and was positive in all
six holdout years, but it is below the MASTER 5-day model on the same weeks, which therefore remains the project's best
stock-selection model. Development leads of about +0.01 IC over MASTER did not survive the holdout: they reversed to
−0.010 to −0.025, the size of selection bias the protocol warned of (§1).

## Phase 2 (2026-11-12, before any phase-2 agent runs)

Plan: `PHASE2_PLAN.md`. Harness additions: `load_extra` (input files ending 2019) and `increment` (paired weekly IC
over the frozen MASTER 5-day scores). Track N branches are judged by `increment`; track M branches by `score` on the
S&P 500 development sample, and confirmed once on the S&P 400 (2019–2025) by the coordinating session. Development
gate for both tracks: t ≥ 1.5 with the predicted sign; one read per finalist, Holm across all phase-2 finalists.

## Phase 2, Amendment 2 (2026-11-12, after all phase-2 development results, before any phase-2 holdout data is built or read): finalists and the reads

**Search size, phase 2:** M1 18, M2 20, M3 8, M4 12, M5 13, M6 12, N1 23 (9 configurations + 14 single characteristics),
N2 11, N3 20 logged rows. N4 (news) not run. With phase 1's 114, 251 logged configurations in all.

**Finalists** (each branch's best by its registered metric among those meeting the t >= 1.5 gate):

| Finalist | Track | Development | Read |
|---|---|---|---|
| N1 fm_fixed70: 0.7 MASTER + 0.3 Fama-MacBeth fundamentals | N | increment +0.0047, t 2.29 | S&P 500, 2020-2025: mean weekly increment over MASTER > 0 |
| M2 M05_U: IPCA, 24 characteristics, unrestricted | M | IC 0.0224, t 2.27 | S&P 400, 2019-2025: mean weekly IC > 0 |
| M4 S04: unshrunk SDF on 324 characteristic products | M | IC 0.0141, t 3.67 | S&P 400, 2019-2025: mean weekly IC > 0 |

One-sided Newey-West t (4 lags), Holm across the three at alpha 0.05. Lock: `READ2.lock`.

**How each read is built (fixed now):**
* **N1:** the full S&P 500 panel 2009-2025 (`holdout.full_panel`), MASTER's 2020-2025 scores as already computed, and the
  point-in-time fundamentals rebuilt by `build_fundamentals.py` with the filing cut-off moved from 2019-12-31 to
  2025-12-31 and the same rules. Annual refits 2020..2025 as in phase 1. The model's own loaders are pointed at these
  full-period inputs. Reported, not tested: the registered no-fit fallback comp_blend70.
* **M2, M4:** one panel holding the S&P 500 names (2009-2025, as in phase 1) and the 390 current S&P 400 members
  (Alpaca adjusted closes, 2016-2025; current constituents only: survivorship, disclosed), every characteristic built
  by the same code on the combined cross-section. Each year y in 2019..2025 is predicted by a model fitted on all rows
  whose target ended before y (S&P 500 and S&P 400 names together); weekly IC is scored on the S&P 400 names only.
  Reported, not tested: the phase-1 best X1_8p on the same S&P 400 weeks, and each finalist's decile book with and
  without M1's no-trade band.
* A finalist whose code cannot run on the read's inputs is reported as not read, not repaired after seeing data.

**Consequences.** A pass earns a forward paper book (research only). Fail: closed on that panel.

## Result of the phase-2 reads (2026-11-12, `HOLDOUT2_RESULT.json`; locks `READ2_N1.lock`, `READ2_M2.lock`, `READ2_M4.lock`)

| Finalist | Panel | Statistic | Newey–West t | one-sided p | Holm (α 0.05) |
|---|---|---:|---:|---:|---|
| **M2 IPCA (M05_U)** | S&P 400, 2019–2025, 353 weeks, ~332 names | IC **0.0183** | **2.17** | **0.0149** | **passes** (needs 0.0167) |
| M4 unshrunk SDF (S04) | same | IC 0.0033 | 0.86 | 0.196 | fails |
| N1 fundamentals over MASTER | S&P 500, 2020–2025, 303 weeks | increment −0.0001 | −0.02 | 0.507 | fails |

* M2 IC by year 2019 → 2025: .014 .015 .010 .030 −.002 .042 .019 (positive in 6 of 7).
* N1: MASTER's IC on these weeks is 0.0326; the fundamentals blend scores 0.0326 as well. The registered no-fit
  fallback: increment +0.0003 (t 0.11). The development gain (t 2.29) did not survive.
* Reported, not tested: decile book net of 5 bp (harness definition) on the S&P 400: M2 +19.0%/yr (Sharpe 0.45), M4
  +12.9%/yr (0.31). Return levels on a current-members panel are not reliable (below). The band comparison failed to run
  (a bug in the reporting helper, which is not part of the test).

**Survivorship check (descriptive, disclosed; not a test).** The S&P 400 panel holds today's members only, which
conditions on 2019–2025 outcomes (names that left the index by rising, falling or being acquired are missing). The same
M2 model was therefore also run on the point-in-time S&P 500, 2020–2025 (a panel already read in phase 1 for other
models; these predictions had not been seen): IC 0.0121 (t 1.02), decile net −3.3%/yr, correlation with MASTER 0.26,
against MASTER 0.0326 on the same weeks. The S&P 400 pass is real under its registered test, but part of it may
come from the survivorship conditioning or from mid-caps being less efficient; the S&P 500 check cannot tell which.

**Consequences as registered.** M2 IPCA earns a forward paper book (research only), to run on S&P 400 and S&P 500
members with point-in-time membership, which removes the survivorship question going forward. M4 and N1 are closed on
their panels.

## Correction (2026-11-12, after the phase-2 reads): how the phase-2 finalists were actually chosen

Amendment 2 says finalists were "each branch's best by its registered metric among those meeting the t >= 1.5 gate".
That is not what was done. Under that wording, M3 (ca2_c32_k3, t 2.00), M5 (best peer configuration R4, t 2.21) and
M6 (con16_embZ, t 2.08) also qualified and were not named. They were left out because each failed against its own
control in development (factor structure vs direct prediction; graph vs no-graph; embedding vs no-embedding), as
their agents reported. That control rule was not written down, and it was not applied to M2 and M4, which had no
declared control (M2 was +0.0015 over C's ridge on the same characteristics, not significant). The phase-2 reads
themselves are unaffected: each finalist's read was registered before any holdout data was built. But the finalist
set was chosen by an unwritten, unevenly applied rule; the M2 pass should be read with that in mind. Fix for layer 3:
every candidate declares its control in advance, and both rules are written before selection.

Reported only, after fixing a field-name bug in the reporting helper: on the S&P 400 read, M1's no-trade band changed
M2's decile book from +19.2%/yr (Sharpe 0.45) to +15.9%/yr (0.48), and M4's from +13.0% (0.31) to +11.5% (0.33).

## Layer 3, Amendment 1 (2026-11-12, before the universe is built or any of its returns are read)

**Universe (rule fixed now; typed fields only).**
* Symbols: Alpaca assets with `class` = `us_equity`, active and inactive (inactive keeps delisted names), listed on
  `NYSE`, `NASDAQ` or `AMEX` (not ARCA, BATS or OTC); minus every symbol flagged `ETF` = Y or `Test Issue` = Y in Nasdaq
  Trader's `nasdaqlisted.txt` / `otherlisted.txt`; minus the 850 S&P 500 panel names and the 346 S&P 400 names already
  read. Residual risk disclosed: delisted ETFs listed on Nasdaq that no current file flags.
* Prices: Alpaca SIP daily bars, `adjustment=all`, 2016-01-04 .. 2025-12-31.
* Eligibility each session: close above $5, at least 252 sessions of history, and among the 1,500 eligible names with
  the highest 63-session mean dollar volume (close × volume). Point in time by construction.
* Panel: the S&P 500 panel (as in phase 1) plus these names, every field built by `panel400.build`'s code on the
  combined cross-section. Each year y is predicted by a model fitted on all rows whose target ended before y; weekly
  IC is scored on the broad names only.

**Candidates and declared controls.**

| | Candidate | Control (reported as a paired difference, not tested) |
|---|---|---|
| L3a | M2 IPCA M05_U (`M2_ipca/model.py`) | C's Fama-MacBeth ridge on the same 24 characteristics (`C_features/model.py`) |
| L3b | D trees on 4 horizons (`finalists/D_hgb_mh/model.py`) | the same trees on the 5-session target only (`D_ensembles/model.py`) |

**Test (once; `READ3.lock`).** Read window 2017-01 .. 2025-12. For each candidate, mean weekly IC > 0, one-sided
Newey–West t (4 lags); Holm across the two at α 0.05. Power (Step 1): about 65% at a true IC of 0.02.

**Reported, not tested.** Paired difference against the control; IC by year; decile book net of 5 bp with and without
M1's no-trade band; names per week; the share of the universe that is delisted by 2025.

**Consequences.** A pass: replication evidence, added to the case for a forward paper book. A fail: recorded with the
power above; the candidate is not discarded on this read alone if its forward record later says otherwise.

## Layer 3, Amendment 2 (2026-11-12, after the X5 diagnostics, before the L3.1 universe panel is built or read)

**Interpretation of the L3.1 read, fixed now (the test itself is unchanged).** Power at the shrunk IC (X5): D trees
(shrunk IC .0214) about 70%; IPCA (shrunk IC .0151) about 42%. Because IPCA's power is below 50%, a failed IPCA read
is registered now as not evidence against it: forward weeks decide. A failed trees read, at about 70% power, counts
against them.

**Selection rule for every later read** (from X5; adopted as written there, section 6): within a branch choose by
development mean IC (mean increment for track N), never by t, among configurations positive in at least 5 of 7
years; forecast by the shrunk IC over all the branch's logged configurations; rank across branches by shrunk IC; at
most two finalists, each with a declared control; record power at the shrunk IC, PBO (S = 16), the deflated Sharpe
ratio at branch and cumulative counts, and flag a weekly IC sd below 0.6 x the branch median. Every configuration's
predictions are saved from now on. Basis: six finalists, pattern found after looking: adopted as a prudent rule, not
as a validated one.

## Layer 3, Amendment 3 (2026-11-13, before any of these branches is scored): fourth wave, development data only

Owner's request: continue exploring and exploiting with several agents; machine-learning and deep-learning models
accepted. Development file only (2013-2019 validation years, `harness.load()`); no agent opens the broad panel, the
S&P 400 panel or any 2020+ data. Each branch keeps `STATE.json` and saves every configuration's predictions to
`.cache/tree/preds/<branch>/<config>.npy` (Amendment 2). Selection by Amendment 2's rule: development mean IC, positive
in at least 5 of 7 years, shrunk IC across the branch's logged configurations; the branch nominates at most one
candidate, reported with its declared control. No candidate gets a sealed read from this amendment; reads need a later
amendment naming fresh data.

| Branch | Question | Declared control |
|---|---|---|
| Q1_seqnet | Do sequence networks (GRU/LSTM, temporal convolution, a small time-axis transformer) on each name's last 60 sessions of returns, residual returns and volume features add to direct characteristics? | B_arch's best MLP on the same rows (`B_arch/model.py`) |
| Q2_xsattn | Does attention across names within a week (a set transformer, as in MASTER's inter-stock module), or a market-state-gated mixture of experts, beat the same network without it? | the same network with the cross-name attention (or gate) removed |
| Q3_rankgbm | Do learning-to-rank objectives (pairwise/listwise losses in boosted trees or a ranking MLP), monotone constraints or deeper ensembles beat squared-error trees? | D trees on the 5-session target (`D_ensembles/model.py`) |
| Q4_portfolio | Given fixed signals (MASTER, D trees, IPCA, from their saved development predictions), does construction raise net Sharpe or cut drawdown: nonlinear covariance shrinkage (Ledoit-Wolf 2020) with mean-variance long/short weights, turnover penalty, leg vol-matching, volatility-managed scaling (Moreira-Muir 2017), drawdown-conditioned exposure? Metrics: net Sharpe and maximum drawdown at 5 bp. | the decile book with M1's no-trade band on the same signal |

Every configuration is added to `plan` in `STATE.json` before it is scored.

## Layer 3, Amendment 4 (2026-11-13, after the L1 literature review, before the broad panel is built or any of its returns read)

Source: `L1_lit/REPORT.md` (an in-project literature reading by a separate AI session; not an outside review).

**Change to the L3.1 test universe (look-ahead fix).** Eligibility (close above $5; 63-session mean dollar volume)
uses **unadjusted** Alpaca SIP closes and volumes (`adjustment=raw`, `fetch_broad.py raw`); returns and every model
field keep `adjustment=all`. Reason: adjusted past closes embed later splits and dividends, so a name that later
reverse-split passes the $5 filter in the past at a price it never traded (`panel_broad.py`, previous line 38). The
candidates, controls, window, test and Holm step are unchanged.

**Reported, not tested (added to `read3.py`).** (a) Each candidate's and control's IC with delisting returns kept: a
broad name whose last close falls inside the 5-session window keeps a target, the return to its last close then 0
(Alpaca gives no delisting reason, so no Shumway -30%; this bounds the bias from one side only). (b) IC by
dollar-volume tercile of the eligible broad names each week (Avramov-Cheng-Metzker; Gu-Kelly-Xiu: profits concentrate
in small names).

**Disclosure (development panel).** 241 of the 738 S&P 500 names ever eligible in the development file have no price;
on average 136 of 501 eligible names a session are unpriced (146 in 2013, 80 in 2019); 23.5% of eligible Thursday
name-weeks 2013-2019 have no target (checked by the coordinating session from `dev.npz`). The panel's prices omit
names that left the index, which is survivorship bias in every development result and in the 2020-2025 S&P 500
holdout built the same way. Its sign and size are unknown. The broad universe (L3.1) is built from active and inactive
Alpaca assets and does not share it, except for the symbols the bars endpoint rejects (listed in
`.cache/tree/broad/chunks/_dropped.json`, counted in the read).

## Layer 3, Amendment 5 (2026-11-13, after the broad panel's coverage and content check, before any prediction on it)

**Panel as built** (`READ3_PANEL.json`): 3,684 broad names eligible at some point in 2017-2025; 1,500 eligible every
Thursday by construction (1,499 with a target on average); 17.3% inactive at Alpaca, 16.2% with a last bar before
December 2025. 379 symbols the bars endpoint rejects were dropped, 59 of them `*_DELISTED` renames (the one real
survivorship loss); the rest are CUSIP-like ids of non-trading lines.

**Content check** (CLAUDE.md rule 11). Daily moves above 100% in 0.012% of eligible name-days (318 names). The
largest are bad prints: e.g. AQB on 2017-01-09 at $0.144 on 8 shares between closes of $528 and $530, giving 5-day
targets near +179 (17,900%). 95 of 681,939 eligible broad Thursday targets in 2017-2025 exceed ±1 (±100%).

**Change (reported books only).** The decile and band books in `read3.py` earn the target clipped to [-1, 1]. The
registered test (weekly rank IC, Newey-West t, Holm) uses the unclipped target: a rank statistic, which one print
moves by at most one rank position. No print is removed from the panel; the models see the data as a live fund would.

## Layer 3, Amendment 6 (2026-11-13): policy round after the L3.1 read and the combination check

**State.** The L3.1 read passed for the trees and IPCA (step 13). `combo_check.py` (descriptive; both series already
read) found that the broad trees book correlates 0.07 with the fund's 2020-2025 weekly returns. Adding it at equal risk
to the fund's existing stock book (a rule fixed before running) gives Sharpe 1.09 at 5 bp, 1.03 at 10 bp and 0.92 at
20 bp, against 0.94 for the fund alone. The cost of trading the broad names decides the bar.

**Exploitation (coordinating session).**
* **E1, cost study.** Measure the quoted half-spread of the broad names from Alpaca SIP quotes, sampled at a fixed
  time on fixed days chosen by seed. It reads no returns and no predictions, and sets the cost assumption for E2.
* **E2, combined fund, forward only.** Core + MASTER S&P 500 book + broad trees book (L3b candidate, refit yearly) at
  the equal-risk weight, with costs from E1. No past sample remains unread for it, so it is judged on forward paper
  weeks only. It needs the owner's go-ahead (the traded fund is frozen; this would be a research shadow record).

**Exploration (agents, development data only).**
* **Q5_rl.** Reinforcement learning for portfolio construction given fixed signals and other inputs (market state,
  volatility, current holdings, costs). Methods: Moody-Saffell recurrent reinforcement learning (direct differential
  Sharpe), policy gradient or PPO on a small parametric policy (trade rate, exposure, no-trade width as functions of
  state), a per-asset shared-network policy (EIIE-style), and an end-to-end net-Sharpe objective. Signals: MASTER, D
  trees, IPCA (saved development predictions). Declared controls: M1's band book on the same signal, and Q4's
  `mvnl_nt` book. Metrics: net Sharpe at 5 bp, maximum drawdown, turnover; hyperparameters chosen on 2013-2016 only,
  2017-2019 reported separately. Selection by net Sharpe with drawdown no worse than the control. At most one
  candidate is nominated; it gets a read only under a later amendment naming fresh data.
* **N4_news.** The headline download starts now. The branch is launched when the download completes (FEED.md notes).

## Layer 3, Amendment 7 (2026-11-13, before any 2026 price is fetched): the 2026 sealed test of the combined fund (H7)

**Why.** Every past sample is spent for the combination (fund 2020-2025; broad 2017-2025). January to November 2026
has been used by no backtest of it: the research panels end 2025-12-31. (The live forward research books have run
since late October 2026, a few weeks the owner may have seen; disclosed.) Train on data up to 2025, test once on 2026.

**Data (coordinating session; frozen at first fetch, CLAUDE.md rule 4).** Alpaca SIP daily bars from 2025-01-02 to
the fetch date for the broad symbols, the 850 S&P 500 panel names and SPY, both `adjustment=all` and `raw`, into new
folders (`.cache/tree/y2026/`). S&P names and SPY: 2026 daily returns chain-linked onto the panel's 2025-12-31 closes.
The 2025 overlap is used only to check the seam (no scored statistic). Membership: point in time from the repository's
membership files. Broad eligibility: the Amendment 1/4 rule on unadjusted prices.

**Models (fitted on targets ending before 2026-01-01; no 2026 target used).**
* MASTER 5-day: one refit with the October read's configuration and seeds (`sp500_transformers.py`, part `master_h5`),
  training through 2025. The live model (trained to October 2026) is excluded.
* Broad trees: the L3b candidate (`finalists/D_hgb_mh/model.py`), seeds 0-2, on the broad panel through 2025.
* Weeks: Thursdays from 2026-01-08 whose 5-session target is complete by the fetch date.

**Arms.** Fund = 200-session S&P core 1.3×/0.7× + MASTER decile book (gross 0.6, 5 bp), as in `OOS_RETURNS.json`.
* **H7a:** fund + k_a × broad trees decile book (M1 decile, 14 bp a unit traded, target clipped at ±1).
* **H7b:** the same, but the broad book is restricted each week to broad names in the top two-thirds by 63-session
  dollar volume.
* k = the equal-risk weight (sd of the fund's stock book / sd of the broad book), estimated on 2020-2025 weekly series
  (already spent) before the 2026 read. k_a = 0.59 (COMBO_CHECK); k_b computed the same way and written into
  `H7_WEIGHTS.json`, committed before the read.

**Test (once; `H7.lock`).** Per arm: the weekly increment of the combined fund over the fund alone (= k × the broad
book's weekly net return). One-sided Newey-West t (4 lags) of its mean > 0; Holm across H7a and H7b at α 0.05.

**Power, registered.** About 43 weeks. At the 2020-2025 increment (broad book net Sharpe 0.3-0.55 at 10-20 bp), power
is about 10-20%. A fail is therefore not evidence against the combination. "Broken" is declared only if both the broad
trees' 2026 IC ≤ 0 and the increment's mean < 0; then the combination is stopped and reviewed.

**Reported, not tested.** % per year, net Sharpe and worst fall of the fund alone and of each combined arm; IC of
MASTER and of the broad trees; turnover; IC by dollar-volume tercile.

**After the read.** The same pipeline, unchanged, runs on forward weeks as an extension of H7. The cumulative test is
reported every 13 weeks; a verdict at cumulative t ≥ 2 or 104 weeks. A forward runner needs the owner's go-ahead (it
touches the machine that runs the fund).

## Layer 3, Amendment 8 (2026-11-13, before any of these is scored): fifth wave, from the L2 survey and the L3 review

**Basis.** `L2_practice/REPORT.md` and `L3_lit/REPORT.md`: in-project readings, not outside reviews. Model engineering
on the 25-27 price inputs is saturated (Q1, Q2, Q3, Q5 closed). The remaining levers are cost and construction, and
new information. All three branches run on development data only (S&P 500 2013-2019); every configuration is
declared in its `STATE.json` plan before scoring, and every prediction or weekly net is saved.

**Q6_trade: trading less, under a square-root cost model.**
* **Cost model, built first.** Per name and week: half-spread (2.3 bp for S&P 500 names, `COST_STUDY.json`) plus
  k σ_i √(|Δw_i| × AUM / ADV_i). k is from Frazzini-Israel-Moskowitz / JKMP, documented. AUM is $10M per book, with a
  $100M sensitivity. ADV_i is consolidated volume proxied from FINRA total volume (`extra_finra.npz`), with the scale
  documented.
* **Configurations** (signals: trees primary; IPCA and MASTER secondary):
  * controls C0 deciles, C1 M1 band 0.1, C2 Q4 `mvnl_nt`;
  * T1 rank hysteresis (enter at the top or bottom 10%, exit outside 30%);
  * T2 signal decay, score = rank(s_t + 0.5 s_{t−1});
  * T3 = T1 + T2 (the 2×2);
  * T4-T6 Gârleanu-Pedersen partial trading toward the Ledoit-Wolf mean-variance aim, θ in {0.25, 0.5, 0.75}, scaled
    per name by relative ADV;
  * T7 optional: a direct cost-aware weight optimisation in the JKMP spirit, if it fits in the time.
* **No other tuning.** Judged by net Sharpe under the square-root model, with drawdown no worse than C1; flat 5 bp
  also reported.

**Q7_features: industry-relative and announcement-aware reversal.**
* **Added as one set to the D trees:** industry-relative 1/5/21-day reversal; 5- and 21-day industry momentum; 5-day
  reversal with earnings windows masked.
* **A second configuration:** the target horizon per name by turnover tercile (low → 20 sessions, mid → 10,
  high → 5), mapping fixed from Dai-Medhat-Novy-Marx-Rizova and Medhat-Schmeling.
* **Typed inputs** (CLAUDE.md rule 1): sector/industry from `.cache/p8/gics.json` (current classification applied to
  the past: disclosed look-ahead); earnings dates from `.cache/p8/decay_earnings_events.parquet` (source checked and
  documented).
* **Control:** D trees, same hyperparameters. Judged by IC, years positive and decile net.

**Q8_neutral: neutralisation of the weekly score.**
* **Configurations:** partial neutralisation at p 0.5 (Numerai form) against {beta, log ADV proxy, 60-day vol, sector
  dummies}; full sector demeaning, kept only if Ehsani-Harvey-Li's ex-ante rule, computed on 2013-2016, says so;
  applied to trees, IPCA and MASTER.
* **Control:** p 0. Judged by decile net Sharpe at 5 bp and the sd of weekly IC, not mean IC alone.

**Folded into H7 (no new test).**
* **Planning haircut** (McLean-Pontiff; Chen-Velikov): an expected forward Sharpe for the broad trees book of about
  0.7× its out-of-sample figure.
* **Decay check:** rolling 26-week IC, reported every 13 weeks.
* **Execution audit on forward weeks:** official close vs the T−60 s mid for broad names, Nasdaq microcaps split.

**For the owner (rule 17, policy).** A fund-level volatility target across core, MASTER book and broad book, tested
once on long history: proposed, not run.

## Layer 3, Amendment 7a (2026-11-14, after the build, before the H7 read): implementation details fixed

Source: `H7_build/BUILD.md` (the build agent computed no statistic touching 2026 outcomes). The test is unchanged.

* **Books enter 2026 already held.** The fund and the broad book are simulated from January 2025, on 2025 scores from
  the same models (the October MASTER scores; the trees' 2025 refit, equal to the L3.1 read's to 3e-8). Only 2026 weeks
  are scored. Reason: starting flat on 2 January would charge a one-off full entry cost that a running fund does not
  pay.
* **Fetch end:** 2026-11-12, because the data plan refuses the most recent session. Scored weeks are the 2026
  Thursdays with a complete 5-session target.
* **25 S&P panel names without a yfinance close** stay unpriced in 2026, as in every earlier read. 10 are current
  members.
* **Index membership** after 2026-08-18 is carried forward from the last row of the membership file.
* **T-bill rate:** the frozen cache; if it ends before 2026-11, the last value is used. It enters only the fund's
  margin cost (reported figures, not the test).
* **Seam between vendors:** 2026 returns are Alpaca's, chain-linked onto 2025-12-31. 4 current members have a 2025
  Alpaca-yfinance return correlation below 0.99 (FTV, TDG, WDC, LEN); kept.
* **H7b's eligible set** each week: eligible broad names with dollar-volume percentile rank ≥ 1/3 (as `read3.extras`
  ranks; cross-checked against the build's tercile file).
* **Weights:** k_a 0.59, k_b 0.5307 (`H7_WEIGHTS.json`, committed in f3f5376).

## Layer 3, Amendment 9 (2026-11-14, after H7 and its decomposition): forward phase, constructions and stopping rule

**State of evidence** (`H7_RESULT.json`, `H7_DECOMP.json`; all out of sample).
* **Broad trees signal:** IC .0264 over 498 weeks, 2017-2026 (Newey-West t 4.93); .042 in 2026.
* **Its decile book** turns over about 42% a week. Net Sharpe 2017-2026: 0.79 ± 0.32 at 5 bp, 0.37 ± 0.32 at the
  measured 14 bp (Lo 2002 standard errors). By period at 14 bp: negative every year 2017-2021, positive every year
  2022-2026.
* **Consequence:** cost, not signal, is the binding constraint.

**Forward test (extends H7; nothing below is chosen on 2026 or any later outcome).** Weekly, from the first Thursday
after 2026-11-12. Models are refit each January on targets ending before that year.
* **Costs:** per name, the measured half-spread by dollar-volume tercile (9.4 / 6.2 / 4.2 bp, `COST_STUDY.json`) plus
  the square-root impact of Q6 (K 0.5, AUM $10M, the name's own volatility and 20-session median dollar volume).
* **Three constructions of the broad trees book, run side by side:**
  * F0, deciles: the H7a book, the reference.
  * F1, rank hysteresis: enter at the 10% tails, exit outside 30% (Q6 T1; Novy-Marx-Velikov's buy/hold spread).
  * F2, the covariance book: Ledoit-Wolf mean-variance target with an L1 no-trade region, k 2 (Q4 `mvnl_nt`), at
    gross 1.
* **Primary hypothesis H9:** F1's weekly net return exceeds F0's (paired; one-sided Newey-West t, 4 lags).
* **Secondary:** F2 minus F0 at matched volatility. Holm across the two.
* **Stopping rule:** fixed horizon of 104 forward weeks, read once, with no interim test on these differences.
  Turnover and realised cost are reported every 13 weeks; these are mechanical quantities, not the test.
* **Why paired differences:** F1 and F0 hold the same signal, so their difference has far lower variance than either
  book. On development data the T1−C1 difference had sd about 1.9 %/yr against 6.4 %/yr for a book, so a 0.5 %/yr
  cost saving is detectable in about 2 years. The level of a Sharpe is not: at a true Sharpe of 1, H7's cumulative t
  reaches 2 after about 61 more weeks; at 0.5, after about 10 years.

**The combined fund (H7 extension)** continues unchanged: F0, k 0.59, 14 bp flat; cumulative t reported every 13
weeks; verdict at t ≥ 2 or 104 weeks.

**MASTER.** Its 2026 IC (.003) is 1.18 standard errors below its 2020-2025 mean (.033), which is within its history:
its yearly ICs were .048, .006, .025, .050, .003, .066. There is no evidence of a break, and no change is proposed to
the traded fund. A decay monitor (rolling 52-week IC against its 2020-2025 distribution) is added to the forward
record.

## Layer 3, Amendment 10 (2026-11-14 ~16:30 UTC, after the A1 audit, before any quantity below is computed)

**Correction to Amendment 1 (dated; the earlier text is not edited).** The broad universe was called
"survivorship-free". It is not. Excluding the 850 S&P 500 panel names and the 346 *current* S&P 400 members in every
year 2017-2025 is exclusion with hindsight. The excluded names are 28.9% of a point-in-time top 1,500, and being
excluded predicts y5 (IC +0.0281, t 9.36; `A1_audit/REPORT.md`). The L3.1 read, the H7 broad history 2017-2025 and
the pooled broad-book figures in `H7_DECOMP.json` stand as computed, relabelled "on a universe with hindsight exclusion
of later index members". In 2026 and forward, excluding current S&P 400 members is (nearly) point in time; the
forward books of Amendment 9 keep their universe unchanged.
The M2 IPCA S&P 400 pass is annotated: Holm margin ≈ 0.0004 IC; survivor restriction adds +0.0012 on the S&P 500
analogue; **not robust to survivorship**; only its point-in-time forward book can decide.

**R2, the point-in-time broad universe (descriptive; every period here is already read, so nothing is a test).**
* Universe: Amendment 1's rule, except the exclusion is only of names that are S&P 500 members at t (point-in-time
  membership as in the S&P 500 panel). Former and current S&P 400 names, and S&P 500 names outside their membership
  spells, are included. Same eligibility, same panel code, same y5 clip.
* Model: `finalists/D_hgb_mh`, the same annual walk-forward refits (target ending before year y), seeds 0-2,
  2017-2026.
* Reported, both universes side by side, paired by week: IC (NW t); IC on the common names; IC on the re-admitted
  names only; the F0 decile book net at 5 bp and 14 bp flat and under Amendment 9's cost model; Sharpe ± Lo SE; by
  year.
* **Mechanical consequence, declared now:** from R2 on, the pooled out-of-sample figure quoted for the broad trees book
  is the point-in-time one, whichever direction it moves.
* **Data completeness (finding 2):** delistings per year among eligible names against a Form 25 count (EDGAR full-text
  index, form type `25-NSE` and `25`, typed field), and the 59 `*_DELISTED` symbols mapped by year. Reported, not
  fixed, unless the gap is a bug in our code.

**Survivorship contract for every new input (from now).** Before an input enters any model, compute the weekly IC of
its availability indicator with y5 on development data (eligible names with a target; NW t, 4 lags). If |t| ≥ 2 the
input is rejected unless gated by a point-in-time rule that drives the indicator's |t| below 2. A "missing / NA /
Unknown" category may not be a function of current-list membership. Sectors, where needed, come from point-in-time
SEC `sic` (`.cache/p8/edgar/submissions`), not from `gics.json`.

**Q9_horizon (exploit; development data ≤ 2019, `harness.load()`).** For a rank book, turnover ≈ k·√(2(1 − ρ)), with
ρ the week-on-week rank autocorrelation of the score (Grinold-Kahn).
* Configurations (fixed now): D trees on the 21- and 63-session hedged targets; the rank mix {5, 21, 63}; the
  reference D_hgb_mh {3, 5, 10, 20}. Each with deciles and with hysteresis 10/30.
* Measures: IC on y5; ρ; weekly turnover; net Sharpe under the square-root cost model at S&P costs and at a flat
  14 bp.
* Selection rule: the configuration with the highest net Sharpe at 14 bp with hysteresis, provided its IC on y5 is
  within 0.005 of the reference's. It becomes a candidate for the forward record only through a later amendment.
* The registered output is the frontier, IC lost against turnover saved.

**Q10_timing (explore; development data ≤ 2019).** Nagel (2012): reversal-type books earn more when liquidity is
scarce.
* Book: D_hgb_mh deciles net of 5 bp on the S&P 500 development panel. Conditioning variables, lagged one week:
  cross-sectional dispersion of 5-day returns, and SPY 21-day realised volatility.
* Step 1 (reported): expanding-window regressions of the weekly book return, and of its square, on each variable.
* Step 2 (rule fixed now): exposure_t = clip((SR̂_t / σ̂_t) / its expanding mean, 0.5, 2), with SR̂_t and σ̂_t
  from the step-1 fits using data before t.
* Controls: constant exposure; Moreira-Muir inverse variance, c / σ̂²_t normalised the same way.
* Test on development data only: the paired difference in net Sharpe at matched average gross, with the Lo standard
  error. A pass makes it a candidate for the forward record via a later amendment.

**Order:** R2 first. Q9 and Q10 start after Protocol 11 is merged (usage budget).

## Layer 4 (2026-11-19, owner's brief; registered before any quantity below is computed): exploit the fund, explore diversifiers

**Owner's brief.** Exploit the best out-of-sample model, the fund (the S&P 500 200-day trend core at 1.3×/0.7× plus
the MASTER transformer long/short book; 2020-2025 21.7 %/yr, net Sharpe 0.94), and always train and test on
2020-2025.

**Evaluation protocol.**
* **Walk-forward on 2020-2025.** Each test year y is predicted by a model trained only on data before y, including
  the earlier test years, with annual refits. This is how the saved scores were made (MASTER at 5, 10 and 20 days;
  `holdout_pred_finalists/D_hgb_mh.npy`). Weekly, at whole-fund level, with the fund's own simulator
  (`research/sharpe/construct.py`, S0 path, gross cap 1.9, margin cost, 5 bp).
* **The window is reused, not sealed.** 2020-2025 has been looked at before. So:
  1. Each candidate is a paired difference against the incumbent fund B0, on the same weeks: weekly return
     differences at matched volatility, HAC (Ledoit-Wolf 2008) test of the Sharpe difference, Holm across the
     round's candidates at α 0.05.
  2. The Deflated Sharpe Ratio (Bailey and López de Prado 2014) is reported with N = every configuration ever scored
     on 2020-2025 S&P 500 data (counted from the logs; floor 20). Its probability must exceed 0.95.
  3. **A pass earns only a forward shadow** from the first full week of December 2026, read at 52 weeks as a paired
     difference against B0. 2026 (already read) is reported, not tested.
* At most 10 configurations in this round, all listed here; nothing is added after the first result.

**Exploit: the fund's stock book (saved scores; no retraining).**
* **B0, the incumbent:** reproduce 2020-2025 21.7 %/yr and Sharpe 0.94 first; any difference stops the round.
* **B1, rank hysteresis on the MASTER book:** enter at the 10% tails, exit outside 30% (the cost lead from the broad
  universe).
* **B2, covariance book with a no-trade region:** Ledoit-Wolf 2020 shrinkage, L1 no-trade k 2, as in the forward
  test, on MASTER's scores.
* **B3, MASTER horizon ensemble:** equal-weight rank average of MASTER at 5, 10 and 20 days, with fixed weights.
  Longer horizons raise score persistence; this tests whether MASTER, unlike the trees, keeps its IC.
* **B4, MASTER plus boosted trees:** equal-weight rank average of MASTER 5-day and D_hgb_mh. Their 2020-2025 ICs are
  .033 and .019; the gain depends on their correlation, reported first.
* **B5, book scale:** the overlay at 2/3 and at the full 0.6 of gross, against the incumbent 1/3. Mathematical
  basis: with core Sharpe S_c, book Sharpe S_b and correlation ρ, the best combined Sharpe is
  √(S_c² + (S_b − ρS_c)²/(1 − ρ²)), and the optimal book weight rises with S_b/S_c. The scale for each arm is fixed
  from pre-2020 information only (MASTER's development Sharpe, haircut 50%, the rule of the 2026-11-21 sizing study),
  and its 2020-2025 result is reported. Exposure is owner policy (CLAUDE.md rule 17): a pass is a proposal.

**Explore: diversifiers with a mathematical case.**
* **X1, cross-asset trend sleeve** (time-series momentum; Moskowitz-Ooi-Pedersen 2012, Hurst-Ooi-Pedersen 2017).
  * Instruments: long and short ETFs on Treasuries (IEF, TLT), gold (GLD), broad commodities (DBC) and the dollar
    (UUP).
  * Signal: the sign of the 12-month return; equal risk at a 10% target, with volatility from 63 sessions.
  * Development data: from each ETF's first listing to 2019. Test: 2020-2025 at whole-fund level, sleeve weight
    fixed by the same Sharpe-combination formula from development numbers only.
  * Why it can help: a sleeve with Sharpe 0.4-0.5 and low correlation to equities raises a 0.94 fund towards
    √(0.94² + 0.45²) ≈ 1.04.
  * Instruments are owner policy: tested once, a pass is a proposal.
* **X2, overnight-intraday decomposition on S&P 500 names** (Lou, Polk and Skouras 2019).
  * Signal: the 21-session overnight return minus the intraday return, as an extra book.
  * Survivorship contract first. Development data ≤ 2019 for the gate (t ≥ 2 on IC, paired against MASTER), then the
    2020-2025 whole-fund increment.

**Not repeated (closed with evidence):**
* volatility targeting, adaptive exposure rules and liquidity timing;
* news headlines;
* sequence nets, attention, ranking losses and reinforcement learning;
* sector neutralisation;
* longer tree horizons.

### Layer 4 addition (2026-11-19, owner: "an architecture enhancement could need a retrain"; before any Layer 4 result)

**A, MASTER architecture enhancements, with retraining.** Two stages; the candidates count within the round's cap of 10.
* **Stage 1, development screen (data ≤ 2019 only).** Train ≤ 2017, validate 2018-2019. Three seeds. Base: MASTER as
  run (lookback 8, grid d_model {64, 256} × β {2, 5}, the paper's selection). Variants, one change each:
  * A1, longer lookback: 8 → 20 sessions (weekly targets need more temporal context than the paper's daily CSI set);
  * A2, richer market-guided gate: MASTER's gate input extended with SPY returns at 5/21/63 sessions, SPY 21-session
    volatility and cross-sectional dispersion;
  * A3, rank-correlation loss: the negative cross-sectional Pearson correlation of predictions with ranked targets,
    in place of MSE (ranking losses target IC directly);
  * A4, multi-horizon heads: a shared encoder with 5-, 10- and 20-day heads trained jointly; the score is the 5-day
    head.
  * Gate: the paired weekly IC increment over the base on 2018-2019 has NW t ≥ 1.0 and is positive in both years.
    At most the two best by mean increment go on; if none passes, stage 2 does not run.
* **Stage 2, walk-forward 2020-2025.** Annual refits on all data before each test year, 3 seeds. Scored at
  whole-fund level exactly as B1-B5: paired against B0, Holm, Deflated Sharpe Ratio, forward shadow on a pass.
* **Compute.** About 1 MPS hour per seed per year. Training runs only outside 15:30-21:15 UTC on weekdays (the
  fund's trading job) and stops if free disk falls below 6 GB.

## Layer 5 (2026-11-19, owner: continue exploring and exploiting with more agents; registered before any result)

**State.** The fund (the 200-day trend core plus the MASTER book) is the best out-of-sample model. No construction,
horizon ensemble, tree blend or diversifier improved it on 2020-2025. What remains:
* signal quality inside MASTER (architecture, running);
* information MASTER does not see, i.e. new, free, point-in-time data with documented effects in the literature.

**Common protocol for every branch below.**
1. Inputs must be typed, frozen with sha256 and dated by when the information became public (an EDGAR acceptance
   time, a filing date).
2. Survivorship contract: availability indicator |t| < 2 on development data.
3. Development gate (≤ 2019): the paired weekly IC increment over MASTER 5-day (or, for event books, the paired
   whole-fund increment) has NW t ≥ 2.0 and is positive in ≥ 2/3 of years.
4. Only gate passers are read once on the 2020-2025 walk-forward at whole-fund level, paired against the incumbent:
   Ledoit-Wolf HAC test, Holm across Layer 5's read candidates, Deflated Sharpe Ratio with N = 162 + Layer 4/5
   configurations.
5. A pass earns a forward shadow.

**Exploration branches.**
* **I, opportunistic insider trading** (Cohen, Malloy and Pomorski 2012).
  * Data: SEC Form 3/4/5 structured data sets (DERA), open-market purchases and sales (codes P and S).
  * Signal: "routine" insiders are those who traded in the same calendar month in each of the 3 prior years; their
    trades are dropped. The score is the 1- and 3-month net opportunistic purchase count (and value), dated by filing
    acceptance.
  * Combination: an extra input ranked with MASTER, equal-weight rank average, plus a sign-only overlay. Two
    configurations.
* **B, ownership breadth** (Chen, Hong and Stein 2002).
  * Data: SEC 13F structured data sets (2013Q2 on). Breadth change = Δ(number of 13F filers holding the stock) /
    the number of filers, dated by the filing date (45-day lag).
  * Weekly score is the latest quarter's breadth change; development 2014-2019.
  * Same two combinations as I.
* **P, post-earnings-announcement drift** (Bernard and Thomas 1989).
  * Data: the P8 events (point-in-time S&P 500; SUE from first-filed XBRL, reaction session t0).
  * Book: event-time long top-quintile SUE, short bottom-quintile, held 20 sessions from t0+1, beta-hedged, at the
    stock book's gross, net 5 bp; added at whole-fund level beside the MASTER book.
  * One configuration. The earlier failure (the earnings-announcement premium) was a different effect; disclosed.

**Exploitation branch.**
* **E, MASTER ensembling, run after the architecture branch's stage 1 on the same GPU.** The current pipeline picks
  one grid configuration per year (d_model {64, 256} × β {2, 5}) and averages 5 seeds. Selection on a short
  validation window is noisy; averaging every grid configuration's 5-seed ensemble (20 models) reduces that noise.
  * Development gate on 2018-2019 as in the architecture branch, then the 2020-2025 walk-forward.
  * Combined with the best architecture variant if one passes.

**Compute and disk.**
* Research runs independently of the live fund (owner).
* GPU training runs at low priority (`nice -n 10`) with no time-of-day pause.
* Every branch stops if free disk falls below 4 GB and deletes raw downloads once parsed.

**Layer 4 addition, compute amendment (2026-11-19 18:58 UTC; owner, in this session: "train and test independently of
what happens in the live").** The trading-window pause is removed from the architecture runner and fit loop. Training
runs continuously at nice 15 with 3 workers; the disk stop is 4 GB. Nothing statistical changes.

## Layer 6 (2026-11-20, owner: "dive deeper in the academia… depth, mathematical rigour and innovation"; registered before any result)

**What has actually been falsified, and what has not.**
* Falsified, in the specific forms tested:
  * linear timing of the trees book on lagged dispersion/volatility (Nagel; Q10);
  * inverse-variance scaling (Moreira-Muir; C5, Q10);
  * a reinforcement-learning exposure policy on the trees book (Q5);
  * weekly whole-fund variance regimes from 302 squared weekly returns (RISK-02).
* Not yet tested:
  * high-complexity nonlinear timing of the **MASTER** book (the fund's actual alpha);
  * latent-regime models with a state-dependent *mean*;
  * any model using MASTER's own realised-IC history as a state variable;
  * a literature map that checks each closed node against the best published version.

**Common data and protocol.**
* Target: the weekly net return of the MASTER decile book (gross 0.6, 5 bp, beta-hedged, the fund's S0 book), built
  with `research/tree/L4_exploit/run.py`'s simulator.
  * Development uses `dev.npz` `master_h5_ref` (as-run MASTER, rows ≤ 2019).
  * The read uses the 2020-2025 walk-forward scores.
* State variables at week t, all known at t, standardised by expanding mean and sd:
  * SPY returns over 1, 4, 13 and 52 weeks; SPY realised volatility over 21 and 63 sessions;
  * cross-sectional dispersion of 5-day returns;
  * the book's own trailing 4, 13 and 52-week returns (factor momentum: Gupta-Kelly 2019, Ehsani-Linnainmaa 2022);
  * MASTER's trailing 4, 13 and 52-week realised IC;
  * the 3-month T-bill;
  * term and credit spreads (FRED DGS10 − DTB3, BAA − AAA), frozen with sha256 at first fetch, using values
    published by t;
  * VIX, where available from a free source.
  * Each input passes the survivorship contract.
* Timed book: x_t = π_t · b_{t+1}, with π_t the model's exposure, normalised to unit expanding mean and clipped to
  [0, 2]. Cost: 5 bp per unit of |Δπ| × book gross.
* **Development gate** (2015-2019 after a 104-week burn-in): the paired weekly difference x_t − b_t at matched average
  exposure has a Ledoit-Wolf HAC Sharpe-difference t ≥ 2.0 and is positive in ≥ 3 of 5 years.
* **One read** on 2020-2025, at whole-fund level paired against B0: the HAC test, plus the Deflated Sharpe Ratio with
  N = 162 + every Layer 6 configuration evaluated on development data. A pass earns a forward shadow.
* No compute ceiling.

**T1, complexity timing** (Kelly, Malamud and Zhou 2024, "The Virtue of Complexity in Return Prediction").
* Model: ridge regression of b_{t+1} on P random Fourier features of the K state variables,
  S_i = [sin(γ ω_i′ z_t), cos(γ ω_i′ z_t)] with ω_i ~ N(0, I), γ = 2, over a rolling window of T = 104 weeks.
* Grid: complexity c = P/T ∈ {0.1, 0.5, 1, 2, 5, 10, 50, 100}; ridge shrinkage z ∈ {10⁻³, 10⁻², 10⁻¹, 1, 10, 10²,
  10³}. Ten feature seeds are averaged.
* π_t = forecast (KMZ's "timing strategy"), with the normalisation above.
* Report the full virtue-of-complexity surface: Sharpe, R² and position volatility against c and z.
* The candidate is the (c, z) with the best development Sharpe, chosen *inside* development by nested chronological
  validation: an inner 52-week block before each annual refit. The whole grid counts in N.

**T2, latent regimes with state-dependent means** (Hamilton 1989; Ang and Timmermann 2012; Guidolin and Timmermann
2007).
* Model: Gaussian hidden Markov models with K ∈ {2, 3} states on the vector (b_t, SPY return, log RV21, dispersion,
  MASTER trailing-13-week IC).
* Fit: expanding-window EM refits every 13 weeks, with 20 random starts (best log-likelihood) and states labelled by
  their mean of b.
* Hamilton-filter state probabilities p_t (no smoothing) give E[b_{t+1}] and Var[b_{t+1}] from the mixture, and the
  exposure is π_t ∝ E/Var.
* Also report Markov-switching regression of b_{t+1} on the 13-week IC (two regimes) as the second configuration.
* BIC per refit is recorded; the model is not selected by test results.

**T3, literature map (research agent; no data).** For every closed node in LAYER3_LOG, record:
* the best published version of the idea, and whether we tested that version;
* the reason for any gap;
* at most 5 untested ideas with the strongest priors, each with its mathematical form and data requirements.

Sources must be read directly where cited, with access labels; blocked sources must be listed.

### Layer 6 amendment (2026-11-20 18:00 UTC; from the T3 literature map; before any T1 result is computed)

Guo, Huang, Li and Yu (arXiv 2608.23761, read directly by T3) find that Kelly-Malamud-Zhou random-feature timing has a
Sharpe equal to timing by the historical mean. Its gain vanishes once the predictors are centred, and it does not beat a
block-bootstrap null. Nagel (NBER w34104) reads the method as volatility-timed momentum. So for T1:
* the features include an intercept, and the inputs are centred by their expanding means (as registered) before the
  random-feature map;
* **T1 must beat, not only constant exposure, two benchmark exposure rules** on the same weeks:
  * B_m: π ∝ the book's trailing 52-week mean return (factor momentum);
  * B_mv: π ∝ trailing 52-week mean / trailing 52-week variance;
  * both normalised and clipped as T1;
* the development gate is applied to T1 − max(B_m, B_mv), by paired HAC t ≥ 2.0 and positive in ≥ 3 of 5 years;
* a block-bootstrap null (stationary bootstrap of b, mean block 4 weeks, 1,000 draws, rerunning the full T1
  pipeline at the selected (c, z)) is reported.

T2 had already finished its development gate (no pass) before this amendment and is not affected.

## Layer 3, Amendment 11 (2026-12-26, forward week 3 of 104; an operational fix to F2's weekly recomputation, written before its code)

**What failed.** The 2026-12-19 run reported drift for F2 on 2026-11-19 and 2026-12-03 (`no_drift`; 14 fields). F0, F1
and F0_flat14 matched.

**Cause.** Q4's covariance (`cov_at`) shrinks over every panel name with at least 150 finite residuals in the last 252
sessions, eligible or not. A name that becomes eligible joins the panel with its whole price history, so it enters the
covariance of past weeks. ANDG, BPRE, MDLN, NWGL and VSNT joined on 2026-12-19. Rebuilding the 95 weeks
2025-01-02..2026-12-03, on weights and counts only:
* the 2026-12-12 panel twice: no week differs, and both recorded weeks are reproduced exactly;
* the 2026-12-19 panel: all 95 weeks differ. On the two recorded weeks the sum of |dw| is 0.0045 and 0.0044 at gross
  1, the largest single |dw| is 7.4e-5, and two names change sign;
* the 2026-12-19 panel with the five names hidden from the covariance: no week differs beyond 1e-15.

**Fix (F2 only; F0, F1, F0_flat14, the cost model, the hypotheses and the week-104 read are unchanged).**
1. A recorded F2 week keeps its recorded weights. A new week starts its no-trade step from the last recorded F2
   weights (`WEIGHTS.jsonl`), not from a rebuild since January 2025.
2. The names behind each week's covariance are saved at first computation in `F_forward/F2_COV_NAMES.jsonl`,
   append-only.
3. Drift check: each recorded F2 week is recomputed from the previous recorded weights with its saved names. The
   weights and all recorded numeric fields must agree to 1e-9. A missing name list, a recorded name absent from the
   panel, or an unrecorded forward week before the last recorded one fails the quality gate.

**Weeks recorded before this amendment** (nothing recorded is changed):
* 2026-11-19 followed a backfill book whose weights were never recorded, and 2026-12-10 followed the *recomputed*
  2026-12-03 book, not the recorded one. Neither can be chained, so their weights, turnover and costs are not
  rechecked weekly. `gross`, `n_long` and `n_short` still are.
* 2026-12-10's turnover and cost therefore stand slightly off, as recorded.
* Name lists for these three weeks are reconstructed from the panel each was computed on and are labelled so.

**What stays as it was.** A new week's covariance uses the names in the panel when the week is first computed. That is
at least 6 sessions after its Thursday, so a name first eligible in between can still enter. This amendment does not
change that rule.

**Disclosure.** On 2026-12-26, while checking the saved files, the assistant displayed the recorded weekly gross and
net values of 2026-12-10 and part of 2026-12-03. No difference between constructions was computed, and neither the
diagnosis nor this fix uses a return.

## Layer 3, Amendment 12 (2026-12-26, forward week 3 of 104; which names enter F2's covariance, written before its code)

**What is wrong.** The panel holds every name that is ever eligible, with its whole history, and Q4's covariance uses
every panel name with enough residuals. A forward week is computed at least 6 sessions after its Thursday, so names
first eligible in between enter that week's covariance: the choice of names looks ahead, and it depends on when the
job runs. No residual after the Thursday is used, and no such name could be held that week. Amendment 11 left this
as it was.

**Size** (weights and counts only; no return was computed or read). Names not yet eligible on the Thursday, and the sum
of |dw| at gross 1 when they are removed:

| week | names used | not yet eligible | target | book |
|---|---|---|---|---|
| 2026-11-19 | 3,945 | 8 | 0.0018 | not measurable (previous book not recorded) |
| 2026-12-03 | 3,947 | 4 | 0.0009 | 0.0002 |
| 2026-12-10 | 3,954 | 7 | 0.0032 | 0.0007 |

**Rule (F2 only), for every week not yet recorded, from 2026-12-17 on.** The covariance uses the names that were
eligible under the panel's own rule (S&P 500 member that day, or the broad price and dollar-volume rule) on at least
one session up to and including the Thursday, and that have at least 150 finite residuals in the last 252 sessions. A
name that has since lost eligibility stays in. Everything else in F2 is unchanged, as are F0, F1, F0_flat14, the cost
model, the hypotheses and the week-104 read.

**Recorded weeks** 2026-11-19, 2026-12-03 and 2026-12-10 keep their weights and their saved name lists; the drift check
recomputes them with those lists. They stay in the test, computed under the earlier rule.

**Backtests, not changed.** On the panel of 2026-12-24, names not yet eligible were 5.5% of the covariance names in
2025, 8.7% in 2024 and about 20-22% in 2018-2019. In 8 sampled Thursdays from 2025-01-02 to 2026-09-17, removing them moves
the target by 0.015-0.025 at gross 1 (correlation at least 0.9997). The effect on weights before 2025 and on returns
was not measured. A result that used this covariance on this panel carries this look-ahead in the choice of names.
