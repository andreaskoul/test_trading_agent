# Pre-registration: when should the account's risk halt end? (one read, 1926–2026)

Registered 2026-11-29, before any code or result exists. This is research. The halt is the owner's risk policy
(CLAUDE.md rule 17: tested once, pre-registered, on long history, never tuned on recent results). No result changes
the fund. A supported rule goes to the owner as a protocol proposal.

## Why

The fund's halt (10% drawdown from peak, or −5% over 5 sessions, on broker NAV) has no exit. It fired on 2026-11-20
on the 1.3× S&P core's fall, while the stock book gained, and the account has been flat since 2026-11-24. The
question is which re-entry rule, if any, keeps the drawdown protection without giving up the core's long-run growth.

## Data and policy

* **Data.** Ken French's daily market factors (`F-F_Research_Data_Factors_daily.csv`, CRSP vintage 202609): market
  total return = Mkt-RF + RF, cash = RF, from 1926-07-01 to the last day in the file.
* **Core.** The fund's core, exactly as tested on 2026-11-04 (`research/exposure/exposure.py`):
  * `weights(r)["P3"]`: 1.3× when the total-return index closed above its 200-session average at the previous
    close, else 0.7×;
  * `policy_returns`: leverage above 1× pays RF + 1%/yr, and trades cost 2 bp per side on |Δw|;
  * the evaluation starts on `run()`'s start, the first month after the average exists.
* **Halt, on the strategy's own realised NAV at each close t:**
  * it triggers when the drawdown from the peak since the last (re-)entry is ≥ 10%, **or** NAV_t / NAV_{t−5} − 1
    ≤ −5%;
  * from session t+1 the weight is 0 and the strategy earns RF;
  * leaving and re-entering each pay 2 bp × |Δw|;
  * at re-entry, the peak resets to the NAV at that close.

## Re-entry rules compared

| rule | behaviour |
|---|---|
| `none` | no halt (the core as is) |
| `never` | the current fund: flat from the first trigger to the end (reported, not tested) |
| `after20` | invested again from the 21st flat session |
| `trend` | at the first close where the index is above its 200-session average after ≥ 5 flat sessions, invested from the next session |
| `recover5` | at the first close where the unhalted core's NAV is within 5% of its running peak, after ≥ 5 flat sessions, invested from the next session |

## Statistics, fixed now

* **Primary metric.** The annualised Sharpe ratio of daily excess returns (r − RF), and its difference from `none`
  for `after20`, `trend` and `recover5`.
* **Bootstrap.** A stationary bootstrap of days (mean block 20 sessions, 2,000 draws, seed 20261129), resampling the
  same days for the rule and `none`.
* **One-sided p values.**
  * "better": the share of draws with difference ≤ 0;
  * "worse": the share with difference ≥ 0.
  * Holm across the three rules, at α = 0.05, separately for each direction.
* **Also reported:** CAGR (%/yr), volatility, maximum drawdown, worst 12 months, share of sessions flat, number of
  halts; sub-periods 1926–1962, 1963–1999 and 2000–2026; costs at 10 bp per side as a sensitivity.

## Verdicts, per rule vs `none`

| verdict | condition |
|---|---|
| **supported** | Sharpe difference ≥ 0 *and* maximum drawdown better (less negative) by ≥ 5 percentage points |
| **rejected** | Sharpe difference < −0.05 *and* Holm-significant in the "worse" direction |
| **inconclusive** | anything else |

* If several rules are supported, the proposal is the one with the smallest maximum drawdown. Ties go to the higher
  Sharpe.
* **One read.** `research/halt/results.json` is written once and the script refuses to overwrite it.

## Limits, stated beforehand

* **NAV basis.** The fund's halt reads the whole account, including a third of the stock book. This study can only
  test the core, so it answers "how should a halt on the core end", not the book-level question.
* **Fixed thresholds.** 10% and 5% are kept as they are: they are policy, not tested.
