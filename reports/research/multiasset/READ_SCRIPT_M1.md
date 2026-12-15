# M-1 read script and its tests (PREREG section 13, item 6)

Written 2026-12-15 by Claude, after the owner's "keep the rule as written, start the read script". This is a record
of code, not of results. **No window return has been computed with any signal.** The tests use synthetic panels
only. `read_m1.py --read` has not been run, and it refuses to run without the lock.

## What the script does

`research/multiasset/read_m1.py`, in the order of the pre-registration:

| part | PREREG | function |
|---|---|---|
| panel from the frozen data; refused if a splice month, first month or coverage differs from `data_m1.json` | 3 | `load`, `check_panel` |
| score = mean of sign(x over 1, 3, 12 months); a market joins after 12 returns | 4 | `scores` |
| σ̂ = √(12 × EWMA of x²), centre of mass 12 | 5 | `vols` (`book.ewma_vol`) |
| equal risk per class and per market, P1 correlations, budget 1.5%; long-flat ETFs from the lock | 5 | `weights` |
| `book.run`: month-end, lag 0, band 0, funded, borrow fee 0.5%, rebate 0, borrowing at bills + 1% | 5 | `run_book` |
| net excess over 1976-01 – 2026-11; the 1975-12 entry cost folded into 1976-01 | 5 | `net_excess` |
| placebo: the mean of 13 cross-wired books | 6 | `placebo_scores` |
| Newey–West (lag 5) and stationary bootstrap (block 12, 20,000 draws, seed 20261214); p is the larger | 7 | `newey_west`, `boot_index`, `bootstrap_p` |
| A1–A4 and the A5 flag; or, in precision mode, the Sharpe interval against h_L and h_R | 2, 10 | `decide`, `a5_flag`, `sharpe_ci` |
| A4: alpha on the core (P3, from French's daily file), 1976-01 – 2026-10 | 2 | `core_monthly_excess`, `alpha_on_core` |
| S1–S11 and S13. S12 (carry) is not written yet. S14 does not apply (D7) | 11 | `secondary`, `levered`, `s9`, `deflated_sharpe` |

**Modes.**
* `--dry` is action 16. It cuts the panel at 1978-12 before anything runs. It writes `DRY_M1.json` with scores,
  volatilities, targets, holdings, turnover and costs, never a return. Costs use the draft L table.
* `--read` first checks `LOCK_M1.json`: the sha256 of the six locked files, the mode, h_L, h_R, the L cost per ETF,
  the long-flat list and the owner's sign-off. Any mismatch or missing key stops it.
* The read then writes `RESULTS_M1.json`, commits and pushes it, and only then exits 1 on an input defect.

The choices the draft left open are listed in the PREREG change log (2026-12-15, "keep the rule as written").

## Tests

`python3 -I -W ignore research/multiasset/test_read.py <scratch folder>`. Last full run: in progress when this was first committed; the result is added in the next commit.

The tests use synthetic panels shaped like M-1's: 14 markets, 1975-01 – 2026-11, Canada from 1977-01, gold from
2005-02. There are two kinds:
* an iid panel;
* a trend panel, where each market's sign persists for 18–40 months, so a correct book earns and a cross-wired one
  does not.

What the 21 tests check:
* scores and excess returns are computed by hand from the raw synthetic numbers, bills in the same month;
* returns after 1990-06 are changed, and no score, volatility, target or book return through 1990-06 may move;
* targets are recomputed with a hand-written EWMA;
* entry months: 1975-12; Canada 1977-12; gold 2006-01; also for a single lookback;
* a month's return before costs is recomputed from the previous month's targets (lag 0);
* placebo wiring is checked, and on the trend panel the book must beat its placebo;
* the panel check is tested on the real `data_m1.json` record with planted changes to a splice month, a first
  month, coverage and status;
* Newey–West is recomputed by hand;
* bootstrap direction, determinism and the mean block length are checked;
* the decision rules, including the bar 0.10/98 and the precision verdicts;
* the window and the cost folded into its first month;
* R = max(5 bp, 2L); long-flat; S6;
* the core's monthly compounding, against `check_exposure.engine`;
* OLS alpha on known data; the A5 flag;
* the lock gate: missing, changed or incomplete locks are refused, and a matching lock passes;
* the whole analysis on the trend panel.

The 22 planted faults include the three the pre-registration names:
* a look-ahead in the signal, caught by `t_lookahead` and `t_signal_hand`;
* a splice in the wrong month:
  * a panel whose splice month differs from the record (`t_panel_record`);
  * bills a month off in the excess return (`t_signal_hand`);
  * the data-level splice faults themselves are in `test_data.py`;
* a placebo that uses the market's own score (`t_placebo_cross`).

The other faults:
* a look-ahead in the volatility;
* a fill a month late;
* entry after 11 months;
* either correlation dropped from the budgets;
* NW lag 4;
* the bootstrap tail reversed, or blocks twice as long;
* the bar at 0.05/98;
* A3's sign flipped, or admitting on any condition;
* the precision verdict on the wrong bound;
* the pre-window cost dropped;
* R = L;
* long-flat ignored;
* S6's sign flipped;
* the core's bills dropped;
* the lock hashes not checked.

Each is caught by its named test.

One earlier run reported four faults as uncaught. The cause was a test cache keyed by the module's `id()`: Python
reuses ids once a module is freed, so mutated modules were tested on stale panels. The cache is now cleared for each
run. The fault "entry after 11 months" changes nothing in the main book, because the 12-month lookback already waits
12 months, so `t_entry` now also checks a single lookback. Both were fixed in the tests, not the script.

## Before the lock (still open)

* Alpaca status of the 14 ETFs, which sets the long-flat list, and the currency trusts' spreads. Then recompute L,
  h_L, h_R and the power table, which fixes the mode.
* S12's carry construction, written into the PREREG.
* The dry run (action 16), with 20 positions checked by hand against source prices; then the lock and the owner's
  sign-off (action 17).
