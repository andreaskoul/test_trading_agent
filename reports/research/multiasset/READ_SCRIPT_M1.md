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
| S1–S13. S14 does not apply (D7) | 11 | `secondary`, `levered`, `s9`, `deflated_sharpe` |
| S12 carry: scores from the rates, the trend book's weights over the markets with a score, the sleeves alone, the correlation with the trend book, the 50/50 book | 11 | `carry_scores`, `carry_weights`, `s12`, `load_rates` |

**Modes.**
* `--dry` is action 16. It cuts the panel at 1978-12 before anything runs. It writes `DRY_M1.json` with scores,
  volatilities, targets, holdings, turnover and costs, never a return. Costs use the draft L table.
* `--read` first checks `LOCK_M1.json`: the sha256 of the six locked files, the mode, h_L, h_R, the L cost per ETF,
  the long-flat list and the owner's sign-off. Any mismatch or missing key stops it. S12's rates are refused if
  their coverage differs from `data_m1.json`.
* The read then writes `RESULTS_M1.json`, commits and pushes it, and only then exits 1 on an input defect.

The choices the draft left open are listed in the PREREG change log (2026-12-15, "keep the rule as written").

## Tests

`python3 -I -W ignore research/multiasset/test_read.py <scratch folder>`. Full run before S12 (2026-12-15): "21 tests on
synthetic panels, 22 planted faults: all tests pass and every fault is caught". Full run with S12 (2026-12-15): "25 tests on
synthetic panels, 29 planted faults: all tests pass and every fault is caught" (exit 0). After the lock-row check (2026-12-15:
`check_lock` refuses h_L or h_R that differ from `power_m1.json`'s `lock_row`; `t_lock` gained that case and a 30th
planted fault, caught when run alone): full run (2026-12-15): "25 tests on synthetic panels,
30 planted faults: all tests pass and every fault is caught" (exit 0).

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

## Amendment of 2026-12-26 (owner): placebo and verdict

* **A3** uses `own_time_scores`: each market's own scores shifted cyclically by ⌊k·n/14⌋ of its n scored months,
  k = 1 … 13; a shift under 12 months back or 13 forward is an input defect. The cross-wired placebo
  (`placebo_scores`) is reported in S13.
* **Precision verdict** (`decide`): stop if the upper bound of the L interval < 0; else propose if the lower bound of
  the R interval (A2's series, same bootstrap draws) > 0; else measurement only. h_L and h_R are recorded only.
* **Tests:** `t_placebo_own` (hand-written shift, own scores kept, refusals at n = 150 and 168, n = 182 passes),
  `t_precision_path` (I_L and I_R come from the L and R series), `t_decision` rewritten, S13 and A3 checks in
  `t_analyse_runs`; 11 new planted faults (the old lower-bound fault replaced). Clean run: 27 of 27 pass.
  Full run (2026-12-26): "27 tests on synthetic panels, 45 planted faults: 1 problem(s)" (exit 1). 27 of 27 clean tests
  pass and 44 faults are caught. The one miss, "own-time back limit not checked", is an equivalent mutation: with
  K = 14 the 13-month forward limit implies the 12-month back limit (checked for every n < 5000). It was removed from
  the list with that proof (fa2135b7); `read_m1.py` keeps both checks. Final full run (2026-12-26, tests at
  fa2135b7): "27 tests on synthetic panels, 44 planted faults: all tests pass and every fault is caught" (exit 0).

## Before the lock (still open)

* **Done 2026-12-26:** the Alpaca status of the 14 ETFs (`ALPACA_M1.json`, read once on the owner's machine). Long-flat:
  DE, UK, FR, JPY, GBP, CAD, AUD (ETFs EWG, EWU, EWQ, FXY, FXB, FXC, FXA). By the amendment of 2026-12-26 the lock's
  `long_flat` is that list, `ALPACA_M1.json` is a locked file, and h_L, h_R stay at the 2026-12-15 `lock_row`.
* (2026-12-15 text) Alpaca status of the 14 ETFs, which sets the long-flat list (`alpaca_m1.py`, written, not run). The currency
  trusts' spreads are read (`SPREADS_M1.md`), and the power table is recomputed with them. **The mode is set: the
  owner switched M-1 to the precision estimate on 2026-12-15**, so the lock file's `mode` is `precision`. h_L and
  h_R are fixed at the lock.
* The lock and the owner's sign-off (action 17). The dry run (action 16) and S12's construction are done.

## S12 carry (added 2026-12-15)

The construction is in PREREG section 11. It was committed (fc4246a0) before any carry code was written or any carry
signal computed. In short:
* bond: sign(10-year − 3-month) on the month's last session;
* currencies: sign(foreign 3-month − US 3-month) for month t−1, falling back to t−2 or t−3 if the foreign value is
  missing;
* the trend book's weights, budget, costs and window, over the markets with a carry score.

The US rate is DTB3, converted to a bond-equivalent yield. It is added to the frozen folder in `DATA_M1.md`.

**Tests** (synthetic rates; the starts and ends match the real series, with holes planted in AUD and CAD):

| test | checks |
|---|---|
| `t_carry_hand` | every score equals a version written out in the test from the PREREG text; GBP scored to 2026-04 and not after; JPY from 2002-05; no CAD score in 1995-05 (four months missing); equities and gold never scored |
| `t_carry_lookahead` | a score at t does not move when month t's foreign or US-mean rate, or month t+1's bond rates, change; it flips when month t−1's gap flips |
| `t_s12` | the 1990-06 targets from the formula (bond + three currencies); the carry book's mean; the 50/50 book as the mean of the two targets; the reported correlation; JPY's scored months |
| `t_rates_record` | rates whose coverage differs from `data_m1.json` are refused |

Planted faults, each caught by its named test:
* the gap of month t (a look-ahead);
* the rate carried to t−4;
* the US month-end used in place of the month mean;
* the bond spread flipped;
* markets with no carry score counted in the budget;
* the 50/50 book adding the two targets instead of averaging them;
* the rates check against the record switched off.

**Inspection of the scores on the real rates** (signals only: no weight, no return; 1976-01 – 2026-11):

| market | months scored | first | last | long | short | switches |
|---|---|---|---|---|---|---|
| UST10 | 611 | 1976-01 | 2026-11 | 521 | 90 | 28 |
| JPY | 295 | 2002-05 | 2026-11 | 86 | 209 | 2 |
| GBP | 604 | 1976-01 | 2026-04 | 482 | 122 | 32 |
| CHF | 328 | 1999-08 | 2026-11 | 37 | 291 | 14 |
| CAD | 611 | 1976-01 | 2026-11 | 443 | 168 | 23 |
| AUD | 611 | 1976-01 | 2026-11 | 496 | 115 | 28 |

* **The bond is short exactly when the curve is inverted:** 1978-10 – 1981-08 (three spells), 1989, 2000-07 – 12,
  2006–07, 2019, 2020-01 – 02, 2022-10 – 2024-11 and three short spells in 2025. These match the known US inversions.
* **JPY and CHF are mostly short,** because their rates were below the US rate. JPY is long only in the years of
  near-zero US rates.
* **Hand checks against raw file lines, 4 of 4 agree:**
  * GBP 1990-06: 15.194 (1990-05) against a US mean of 8.007, so long;
  * JPY 2008-10: 0.87 against 1.154, so short;
  * GBP 2026-04: 3.71 (2026-01, the t−3 fallback) against 3.648, so long;
  * UST10 2023-06: 3.81 against 5.311, so short.
