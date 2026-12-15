# Paired MASTER shadow · allocation measurement proposal

**15 December 2026 · not armed.** One paired net difference. No new signal, leverage, scheduler, data read, substitution for the existing IC test or admission. Source pins are [SPX forward](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/research/quant_trials/spx_forward.py), [targets](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/research/quant_trials/strategies.py) and [research-data](https://github.com/andreaskoul/test_trading_agent/tree/27f7aef366e852b993ee390bf3c4dcf387046657/fund_state/live/research/spx). This is separate from the 31-name qshadow process.

## The relevant comparison

`fw_master_h5` already uses S1. Keep this instrument set, horizon, scores and hedge rule. Estimate what the **existing** hysteresis contributes versus S0. No grid of new thresholds.

| Sleeve | Entry | Retention | Sizing |
|---|---|---|---|
| S0 plain | Long rank >90%, short ≤10% | Reset at each decision | Equal within each side, +0.5 and −0.5 if both present |
| S1 current | Same | Existing longs >80%, existing shorts ≤20%, always subject to eligibility | Same side budgets, recompute each weight |

Ranks use average ties among eligible names with finite scores. The SPY hedge is minus the weighted sum of betas. Flag the source's missing-beta substitution of 1. Both sleeves exclude the common market core. Carry the preceding official S1 base book as the common starting inventory. Never substitute S1's prior weights for S0 after that. This measures a sleeve difference. Assess the 1.9 cap and SPY netting separately before translating it to any fund decision.

**Why measure both gains and losses?** In the [earlier 10/30 comparison](https://github.com/andreaskoul/test_trading_agent/blob/7d5da5ded62921cccbd58823a156967be7f17c11/research/tree/L4_exploit/REPORT.md), turnover dropped from 39.2× to 24.8× per year and modeled costs from 1.96% to 1.24%. The matched-volatility difference was −0.48 percentage points a year (t −0.76). Whole-fund Sharpe fell from 0.937 to 0.915. That was a different comparison on reused history. Its savings do not estimate the expected profit here.

## Freeze before the first eligible decision

1. Preserve all prior records. Five SPX forecast files are visible through Dec 3 (Oct 29, Nov 5, 12, 19, Dec 3). Nov 26 was a holiday. Dec 10 is absent and the [runner receipt is stale](P11_RECHECK_20261215.md). Any forward horizon depends on valid intervals, not a calendar promise.
2. The existing JSON rounds scores to six decimals **after** forming portfolios and omits the full eligibility mask and per-name betas. S1 weights alone cannot recover S0 or its hedge exactly. Do not rank rounded values or infer a missing hedge from current data. No retrospective re-scoring.
3. After the registration and input contract are locked, capture a separate record in the same prediction process before the next trading close. Pin the model and code, as-of, information cutoff, publication receipt, next session close and successor Thursday from a frozen exchange calendar, stable IDs, eligibility, full-precision scores and betas, missing flags, expected coverage, official S1 and preceding state. Bind the input digests, frozen DTB3, fee and borrow terms. Retain the original forward record unmodified. Keep research records off the fund-data branch.
4. [paired.freeze](../../../research/power_review/paired.py) checks ID coverage, finite values, active score count ≥95% of expected, ≥30 scored names, clocks, chain and S1 reproduction to 1e−10 L1. The caller must enforce the original full-run quality gate, prove publication and expected timestamps externally, and persist the digest append-only. A self-computed digest alone cannot establish first-use time. No production hook is installed.
5. Predeclare exactly 52 scheduled intervals after the first complete forward snapshot (53 decisions). No P&L looks at weeks 13 or 26. Count missing slots explicitly. A missing decision, unresolved outcome, model change or unverified receipt breaks the primary sequence. Preserve the defect, no silent splicing, makeup weeks, or cherry-picked restarts. Record whatever precision remains on intact pairs with the gap stated. Dates and fees must be locked before collection. This proposed clock is independent of every previously registered stopping rule.

## Estimand and costs

For sleeve j and interval t, hold stock and hedge targets wⱼₜ from the next session close after the decision to the corresponding following close. Use total returns including delistings. Freeze a common positive cost per side q and the same ex ante conventions. Let Tⱼₜ be absolute turnover including every changed SPY and stock leg and Fⱼₜ signed carry cost. In decimal NAV units,

```
D_t = (w_1t − w_0t)' R_t + (q / 10000)(T_0t − T_1t) − (F_1t − F_0t)
```

[paired.interval](../../../research/power_review/paired.py) follows the repository's target-to-target end-of-period turnover convention, adds the initial rebalance from the common inventory once and liquidates on the last close instead of buying a subsequent book. Require paired returns on every held leg. Keep both rolling entry effects and final liquidation explicit. Provide a separate drift-adjusted execution attribution. Source F externally from the frozen cash, collateral, financing, borrow, locate and applicable fee schedules. A missing cost is never silently zero. Report live upper-bound and 5 bp cases inclusive of identical timing, with a second 5 bp charge only for the other side of a round trip.

One predeclared net difference at live costs, plus gross, turnover, hedge drift, carry and 5 bp decomposition. Show both average weekly and annualized differences, paired tracking error, downside and coverage. Primary weight is elapsed portfolio time, with actual days for carry and annualized P&L = 365.25 × sum D / elapsed days. Preserve long holiday intervals. Use centered weekly differences adjusted for elapsed time for inference and resample (difference, duration) together.

**Measurement only.** Target a 95% half-width of 1 bp per nominal week (52 bp annualized). Report the envelope of paired circular block bootstrap percentile intervals with block lengths 4 and 13, 99,999 draws each, seed 20261215, plus actual widths. At 52 weeks the long-block sample is thin. If the live upper bound is below zero, retire the improvement hypothesis. If the 5 bp lower bound exceeds zero, propose an independently powered future test. Otherwise retain as measurement. No change to the incumbent follows automatically. Give turnover and cost saved separately even if net precision fails.

## Why months may be too short

At N = 98 a one-sided normal test needs (3.084227 + 0.841621)/√n weekly long-run SDs above break-even for 80% power. Synchronized weekly differences remove common market noise. Stock substitutions, beta changes and clustered turnover remain. For equal-volatility books, variance of the difference = 2σ²(1 − ρ). Correlation has to be measured. A cost statistic can be precise while net P&L remains uncertain.

| Weeks | Normal 50% | Normal 80% | IID Gaussian 80% with estimated SD | Maximum annual tracking error for a 1 bp weekly net edge, estimated SD |
|---:|---:|---:|---:|---:|
| 13 | 0.855 | 1.089 | 1.361 | 5.30 bp |
| 26 | 0.605 | 0.770 | 0.852 | 8.47 bp |
| 46 | 0.455 | 0.579 | 0.611 | 11.80 bp |
| 52 | 0.428 | 0.544 | 0.571 | 12.62 bp |
| 350 | 0.165 | 0.210 | 0.211 | 34.13 bp |

[Normal calculations](power_20261215.json) · [noncentral t calculations](paired_power_20261215.json). These are prospective illustrations at a hypothetical admission bar. The assumed 1 bp/week is a sensitivity, not a forecast. At 26 weeks and 100 bp annual tracking error the corresponding annual edge would need to be about 555 bp under known SD or 614 bp with estimated SD. Serial dependence, execution uncertainty and multiple inference requirements can raise the hurdle further. Establish feasibility before proposing a later admission.

## One dormant nonstock diagnostic

[Volatility read](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/RESULT_VOL_NOTES.md). Short-horizon C1 helped on some equity index ETFs, global indices and crypto. The stock comparison deteriorated in 2026. A variance result does not identify a return edge.

Keep a single five-session diagnostic only inside the same paired collection. On an **existing independent** eligible nonstock exposure with time-aligned S0 and C1 forecasts of the same units, define w* = w × min(1, σ_S0 / σ_C1). The cap is a proposed no-increase convention. Keep the sign and account for turnover. Compare variance forecast loss, tracking, tail risk, cash and cost on identical dates. No gate or composite selection. Exclude individual stocks, stock-hedge SPY and the frozen core. A quoted index alone is not an executable instrument. No qualifying standalone leg was established, so this diagnostic is inactive. Do not create a position to enable it.

## Retire the proposed net comparison

**This section supersedes the proposed 52-interval comparison and collection work above. Keep turnover and modeled trading costs only.** Do not build a net-return capture pipeline, add a sizing arm to it, score new returns, or modify the signed [IC programme](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/reports/research/PREREG_quant_transformers.md). Preserve earlier prototypes as historical records. No new portfolio arm or backfill.

### Two checks using the earlier comparison

[Prior summary](https://github.com/andreaskoul/test_trading_agent/blob/7d5da5ded62921cccbd58823a156967be7f17c11/research/tree/L4_exploit/RESULT.json) · [estimator](https://github.com/andreaskoul/test_trading_agent/blob/7d5da5ded62921cccbd58823a156967be7f17c11/research/tree/L4_exploit/run.py) · [reproduction](ops_20261215.json). The old B0 was plain deciles, B1 used 10/30 hysteresis. Both were whole-fund portfolios with stock gross 0.6 before cap effects. The proposed forward S1 uses 10/20 and stock gross 1.0 at sleeve level. The scale below is an informative sensitivity, with no claim of equal tracking error.

* Directly from the published volatilities and correlation 0.99776289, the matched standard deviation is σ₀√(2(1−ρ)) = **149.66 bp/year**. The unmatched difference has SD 156.40 bp/year.
* The matched mean difference was −48.4887 bp/year, Newey–West t −0.762212 across 302 weeks. The corresponding annualized long-run SD is |−48.4887/−0.762212| × √(302/52) = **153.31 bp**. Conditional on that scale persisting, the normal 95% half-width is ±300.48 bp after one year. Reaching ±52 bp needs about **33.39 years** (34 complete years).
* The **precision** condition ±52 bp permits 26.53 bp annual long-run SD over a year. The separate **power** illustration of 12.62 bp assumes a true 52 bp annual gain, estimated SD and 80% detection power at N=98. Both ceilings are far below the earlier scale. The old comparison cannot furnish a precise effect size for 10/20.
* Gross book turnover fell by 14.3944× per year. Modeled cost fell by 71.97 bp/year at 5 bp per side. These are historical 10/30 savings against B0. A trading cost reduction alone does not establish a positive net return.

### Current 10/20 shadow · cost accounting only

Five pinned forward records give four adjacent scheduled rebalances before the missing Dec 10 decision. Count absolute stock target changes plus absolute SPY hedge changes, consistent with [SPX](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/research/quant_trials/spx_forward.py). The Nov 19 to Dec 3 interval spans the Thanksgiving holiday. No initial build, terminal sale, annualization, realized fills, forecasting or return calculation.

| Quantity | Four rebalances, Oct 29 → Dec 3 |
|---|---:|
| Total absolute turnover | 8.9137× |
| Cost at 5 bp per side | 44.57 bp |
| SPY hedge component | 13.80 bp (31.0%) |
| Saving relative to plain S0 | Unavailable |

Only S1 is observed for this exact book. S0 full-precision targets and betas are absent. Leave savings null unless both same-decision target books exist. No reconstruction from rounded scores. Four rebalances cannot establish a stable population average. Future accounting can use existing holdings records, with no model or job changes.

Run [ops_review.py](../../../research/power_review/ops_review.py) with `--archive "$L4" --research-data "$RESEARCH"` on the [pinned snapshots](../../../research/power_review/ops_inputs.json). No arguments reproduces the older summary arithmetic alone.
