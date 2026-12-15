# M-1 dry run, 1976–1978 (action 16; PREREG section 13, item 7)

Run 2026-12-15 by Claude, on the owner's "start the dry run on 1976–78". **Positions and costs only: no return of
any market or of the book was printed, saved or looked at.** The pre-registration is still a draft, not locked.

## What ran

`python3 -I -W ignore research/multiasset/read_m1.py --dry`:
* builds the frozen panel (`data_m1.load_panel`) and checks it against `data_m1.json`;
* cuts it at 1978-12 before the signal or the engine runs;
* writes `DRY_M1.json`: per month-end from 1975-12 to 1978-12 (37 month-ends), each market's score, volatility,
  target and holding after the trade, and the book's turnover, cost, gross, net (the sum of signed positions) and
  cash.
* Costs use the draft L table (`power_m1.l_cost`: 2 bp per side for equity ETFs except EWA at 3 bp; 2 bp for IEF;
  5 bp for the currency trusts). The lock fixes the final table.

## Hand check: 20 targets against the source files

`python3 -I -W ignore research/multiasset/dry_check_m1.py` recomputes 20 targets. It does not import `data_m1.py`
or `read_m1.py` and does not use pandas. It works from the raw French zip lines and FRED CSV rows:
* month-end levels and returns, each ETF's fee ÷ 12 subtracted, and carry for GBP, CAD and AUD;
* French's bills;
* the three trend signs, a hand-written EWMA volatility, and the class budget with P1's correlations.

Result: **20 of 20 agree** (targets within 1e-6, the rounding in `DRY_M1.json`; scores within 5e-5, its 4-decimal
rounding). `dry_check_m1.json` holds every row.

| market | month-end | score | target |
|---|---|---|---|
| US | 1976-03 | +1 | +0.009279 |
| Japan | 1976-06 | +1 | +0.011713 |
| Germany | 1976-12 | +1 | +0.011469 |
| UK | 1977-03 | +1 | +0.004696 |
| France | 1977-06 | +1/3 | +0.002793 |
| Australia | 1977-09 | −1 | −0.008232 |
| Canada | 1977-12 (its first month in the book) | +1/3 | +0.003724 |
| Canada | 1978-06 | −1/3 | −0.003905 |
| US 10-year | 1976-01 | +1/3 | +0.036380 |
| US 10-year | 1978-12 | −1 | −0.159287 |
| JPY | 1976-09 | +1/3 | +0.026139 |
| JPY | 1978-10 | +1 | +0.025135 |
| GBP | 1977-01 | +1/3 | +0.008720 |
| GBP | 1978-03 | −1/3 | −0.009784 |
| CHF | 1977-11 | +1 | +0.039009 |
| CHF | 1978-09 | +1 | +0.020206 |
| CAD | 1976-04 | +1 | +0.081026 |
| CAD | 1978-02 | −1 | −0.055026 |
| AUD | 1977-05 | +1/3 | +0.006164 |
| AUD | 1978-12 | +1/3 | +0.011115 |

Targets are fractions of NAV, copied from `dry_check_m1.json`, `target_hand`, at 6 decimals.

* **The checker can fail.** A copy of `DRY_M1.json` was planted with two faults: one target off by 1e-5, and one
  score of 1 where the source gives 1/3. The checker flagged both rows and exited 1.
* **First run.** The checker reported 9 failures. Its score tolerance (1e-9) was tighter than the file's
  4-decimal rounding, so every ±1/3 score failed while every target agreed. The tolerance was set to the rounding
  before the result above was recorded.

## Inspection (CLAUDE.md rule 11)

From `DRY_M1.json`, 1975-12 – 1978-12:
* Holdings after each trade equal the targets in every month (band 0, no gross cap).
* Cash never falls below 0.66, so the book never borrows. Gross ranges 0.15–0.43.
* Canada is 0 until 1977-12 and in the book from then. Gold is 0 throughout, as the gold rule requires.
* Scores take only the four registered values: −1, −1/3, +1/3, +1. On average 7.9 markets are long and 4.4 short.
* Mean gross by class: equities 0.042, the US 10-year 0.102, currencies 0.140. That follows from equal risk per
  class: seven correlated, volatile equity markets share one third of the risk.
* The UK's volatility in 1977 (about 39% a year) carries January 1975's +54.9%. That month was confirmed in the
  data step, and the EWMA lets it decay.
* Costs are 0.075% a year after the entry month, about 0.05 Sharpe units at the 1.5% budget. Turnover is 0.18 of
  NAV a month. The power table's iid estimate of the drag is 0.066 for this book (the "without gold" row), and that
  table says its estimate runs high.

Nothing found needs a change to the script or the pre-registration.

## Still before the lock

* The full run of `test_read.py` (in progress at this commit; `READ_SCRIPT_M1.md`).
* Alpaca status of the 14 ETFs, and the currency trusts' spreads; then L, h_L, h_R and the power table are
  recomputed, which fixes the mode.
* S12's carry construction.
* The lock and the owner's sign-off (actions 15 and 17).
