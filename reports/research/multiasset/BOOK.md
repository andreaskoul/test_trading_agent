# Book backtester (actions 10, 11 and 12)

2026-12-14. The harness for read M-1: an engine, its contract tests and an implementation check. No trend or carry
signal has been written or run on market data. The only market data used re-run a study already read (the exposure
study, 2026-11-04). N is unchanged (97). In-project work by an AI session; it is not an outside review.

## The engine, `research/multiasset/book.py`

`book.run(returns, rf, target, kinds, cost, band, lag, rebalance, borrow_spread, borrow_fee, rebate, max_gross)`
turns target weights into a daily book return. It holds no strategy.

* **Timing.** Targets are indexed by signal date: the row for t may use data up to the close of t. `lag` is the
  number of sessions to the fill close: 0 fills at the signal close (as the exposure study did), 1 at the next
  session's close. A position earns the return of each day after its fill.
* **Rebalancing.** Daily, weekly or monthly (the last session of each period; the final, partial period does not
  trade), or any list of dates. A per-asset no-trade band: at a fill an asset trades to its target only if it is
  more than the band away. Weights drift with returns between fills.
* **Costs.** Per asset, one-way cost × |weight traded|, deducted at the fill close.
* **Financing.** Cash = 1 − funded longs. Positive cash earns bills; negative cash pays bills + `borrow_spread`
  (1% a year by default, as in the exposure study). Funded short proceeds earn `rebate` × bills (0 by default).
  Shorts pay a per-asset `borrow_fee`. Futures-style "excess" instruments use no cash.
* **Gross cap.** Optional: targets above `max_gross` are scaled down in proportion.
* **Inputs are checked** before use: dates, columns, kinds, a bill rate on every date, finite values, a value per
  asset for cost, band and fee (no single number for all), no partly missing target, no missing return on a held
  asset. A failure raises `InputDefect`.
* **Helpers.** `ewma_vol` (volatility from past squared returns only, centre of mass 60 days by default);
  `held_contract_returns` (futures returns from the contract held over each day, so a roll never splices two
  contracts; holding a contract past its last price is a defect); `summary`.

**Choices left to the pre-registration (action 13) and to D1–D7:** the lag, the rebalance rule, the band, the
cost per asset, the borrow fees, the rebate, the gross cap, the volatility estimator and its window, and the
signals themselves. The defaults above are conventions of the code, not decisions.

**Known simplifications.** Weights after a fill are fractions of NAV before that fill's cost (second order). An
excess instrument's weight drifts with its excess return, not its price. Margin requirements are not modelled;
the gross cap stands in for them.

## Contract tests, `research/multiasset/test_book.py`

13 tests on synthetic data with hand-computed answers: fill timing, look-ahead invariance (changing later data
must not change earlier book returns, at lags 0, 1 and 2), exact costs, sign, financing, drift, band, monthly
dates, gross cap, past-only volatility, roll without splicing, a missed roll, input contracts.

16 planted faults, each a one-line change to `book.py`. Result of `python3 -I -W ignore
research/multiasset/test_book.py`: all 13 tests pass on the clean engine and all 16 faults are caught. The four
faults the action plan names are each caught by their own test:

| fault | caught by |
|---|---|
| one-day look-ahead in the fill | `t_lookahead_invariance` (and 8 others) |
| missed roll: returns spliced across contracts | `t_roll_no_splice` |
| doubled cost | `t_cost_exact` |
| flipped sign | `t_sign`, `t_timing_hand` |

The other 12: look-ahead in the volatility estimate, missed roll not flagged, no drift, borrowing at bills only,
short proceeds earning bills, no borrow fee, band ignored, futures using cash, a partial last period trading, the
gross cap ignored, a missing return on a held asset ignored, cost not deducted.

## Implementation check, `research/multiasset/check_exposure.py`

The exposure study's P0 (buy-and-hold) and P3 (the 200-day core), rebuilt as target weights and run through the
engine on Ken French's daily US market, 1927-06-01 to 2026-09-30 (26,064 sessions). Numbers copied from
`research/multiasset/check_exposure.json`:

| policy | Sharpe recorded | exposure.py formula, today's file | engine | engine − recorded |
|---|---|---|---|---|
| P0 | 0.4507 | 0.4507 | 0.4507 | +0.0001 |
| P3 | 0.5785 | 0.5787 | 0.5780 | −0.0005 |

Pass: within 0.005 of the recorded values and within 0.002 of the formula. **Passed.**

* The input file is a later vintage (its first line: "created by using the 202610 CRSP database"; sha256
  `f163a4c7…96dab1`). Its 26,338 sessions to 2026-09-30 match the study's count. The formula column shows the
  revision's effect: +0.0001 (P0) and +0.0002 (P3). The file is not committed (Ken French's terms bar
  redistribution).
* Without costs the engine and the formula agree to five decimals (P3 0.58247 both). With 2 bp costs the engine is
  0.0007 lower for P3 because it trades daily drift back to 1.3× and charges for it: turnover 3.8 a year against
  the 3.26 that exposure.py charged. The engine's figure is the more complete one; the recorded study stands as
  read.

## Not done

* No futures data exist yet, so the roll helper is tested on synthetic contracts only.
* The engine has not been run on any multi-asset data, by design: that is the read, after the lock.
* Borrow fees, rebates and per-ETF costs are inputs; their values come from D2, the overlap study and the
  pre-registration.

## Amendment (2026-12-14, with the M-1 draft)

* `book.run`, `ewma_vol` and `summary` take `periods_per_year` (252, 52 or 12). The M-1 draft is monthly, so annual
  borrow spreads and fees are divided by 12 and volatility is annualised with √12. The default is unchanged (252).
* A new test, `t_monthly_rates`, and two planted faults ("annual rates divided by 252 whatever the row frequency",
  "volatility annualised with 252 for monthly rows"). The test file now runs 14 tests and 18 faults; all pass and
  all are caught. The exposure check still passes (P0 0.4507, P3 0.5780).
