# Lock 2: what the validation read shows (2022–2024)

Written 2026-12-08, after `READ2_validation.json` / `.md` (commit 412db343, written and pushed by `read2.py` itself).
Every number below is copied from a named field of `READ2_validation.json` (cited as `R[...]`) or of
`POSTHOC_mplus_lock2.json` (cited as `P[...]`), rounded for display. The tables were made by
`checks/results_lock2_tables.py`, which only formats those fields. A difference between two such numbers is marked as
a calculation here. This is an in-project reading by the AI session that wrote the code, the plan and the amendments.
No separate session has reviewed the code, the plan or this note, and it is not an outside review.

## In short

* **No news family has a cell that meets all its conditions.** The five lock-2 news families (delays of 15 and 60
  minutes, a 30-day state window, the archive without CryptoCompare, CryptoVision alone) and M+ + A_k have 116 cells.
  None has Holm p ≤ 0.05.
* **The futures-positioning base M+ beats the market base M in all 8 of its cells** (Holm p ≤ 0.05). Four of them,
  at 4 h and 1 day, meet every registered condition.
* **The M+ result is narrower than it looks:**
  * It is measurement only (A6 §2), so no M+ cell goes to the sealed read.
  * It holds on the 70.8% of candles where Binance's ratios exist, which are mostly 2023–24.
  * Three of the four passing cells lost in the little of 2022 they saw.
  * Their trading condition rests mostly on the market's drift: on the same rows, an always-long position earns
    +2.81 bp per 4 h and +17.63 bp per day at 5 bp (`P`).

## What ran

* **The lock.** `LOCK2_A10.json` (commit b4fb6957), with:
  * code commit 4f319393 (code sha256 eaee79b9…);
  * plan sha256 37dc728d… (with A10);
  * lock 1's store revisions and the six choice files.

  Scored 2022-01-01 – 2024-12-31 23:59:59. Training starts on 2020-01-01 for M and on 2020-09-01 for M9 and M+. θ is
  0.94, and the placebo shifts are 52, 104, 156 and 208 weeks (`R["window"]`, `R["train_start"]`, `R["shifts_weeks"]`).
  The record names the lock and its code hash (`R["lock"]`, `R["code_sha256"]`).
* **Before this lock.** A read under `LOCK2.json` was stopped before any score, which led to A10.
* **Three attempts under `LOCK2_A10.json`, all with the same command.** The read scores only after every forecast
  exists, so no score was computed before the third attempt.
  1. Started 2026-12-07 22:07 UTC. It stopped when the container restarted, at about 01:14 UTC on 12-08, while it
     was building the W = 30 state. Its log is `read2_validation_a10_attempt1_interrupted.log` in the data directory.
  2. Started 01:15. It reused the cached forecasts and states.
     * At 02:28 the kernel's out-of-memory killer killed one of the four W = 30 state workers, at 6.8 GB resident.
       Its log is `read2_validation_a10_attempt2_oom.log`.
     * Per window, `state.leiden_knn` holds an n × n similarity matrix, its negation and an n × n int64 index array.
       A 30-day window in 2024 holds roughly 13–20 thousand headlines.
     * The first stop came during the same build. Its cause was not established.
  3. Started 08:48. It reused every cached forecast except W = 30's 40 jobs. It finished, committed and pushed at
     09:13.
* **How the W = 30 state was finished.** `checks/finish_w30_state.py` ran from 02:29 to 08:47. It made the read's own
  call with the read's chunk cuts (32 chunks), but ran one process at a time. No locked file was changed. It computed
  the 6 missing chunks.
  * *Check bound to the read.* It also recomputed chunk 0–243, which the read had computed with four workers. The two
    are equal, frame by frame.
  * *Failure controls.* Another chunk compares unequal. So does a copy of the read's chunk with one value multiplied
    by 1 + 10⁻⁹ (one in the states, and separately one in the flows).
  * *What the controls do not show.* A chunk's result does not depend on where chunks are cut
    (`test_state_checkpoints_resume_to_the_same_result`). That it does not depend on how many chunks run at once is
    shown here for chunk 0–243 only.
* **Same choices as the dry run.** In all 124 cells, the hyper-parameters (`hp`, and the A6 benchmark's `hp_bench`)
  equal those of `READ2_dry.json`, cell by cell.
* **Quality gate passed** (`R["gate"]`).
  * For the four families that have a count from coverage, the rows equal `EXPECTED_ROWS_lock2.json` exactly: CV and
    noCC (whose subset archives cover parts of 2019–20 only sparsely) and the two M+ families (A10). This holds for
    the scored rows and the rows at t, at every horizon.
  * Kept headlines of the L = 30 stream equal lock 1's (`R["kept_headlines"]`).
  * Every forecast on a scored row is finite (`finite`).

### Rows and gate

Gate: `R["gate"]["passed"]` = True; failures: none.

| family | 15m | 1h | 4h | 1d |
|---|---:|---:|---:|---:|
| L15 | 105,190 / 105,190 / 105,215 | 105,187 / 105,187 / 105,215 | 105,163 / 105,163 / 105,215 | 105,003 / 105,003 / 105,215 |
| L60 | 105,190 / 105,190 / 105,215 | 105,187 / 105,187 / 105,215 | 105,163 / 105,163 / 105,215 | 105,003 / 105,003 / 105,215 |
| W30 | 105,190 / 105,190 / 105,215 | 105,187 / 105,187 / 105,215 | 105,163 / 105,163 / 105,215 | 105,003 / 105,003 / 105,215 |
| noCC | 104,467 / 105,190 / 105,215 | 104,464 / 105,187 / 105,215 | 104,440 / 105,163 / 105,215 | 104,280 / 105,003 / 105,215 |
| CV | 82,579 / 105,190 / 105,215 | 82,576 / 105,187 / 105,215 | 82,552 / 105,163 / 105,215 | 82,392 / 105,003 / 105,215 |
| MPvsM | 74,534 / 74,534 / 105,215 | 74,531 / 74,531 / 105,215 | 74,507 / 74,507 / 105,215 | 74,347 / 74,347 / 105,215 |
| MPplus | 74,534 / 74,534 / 105,215 | 74,531 / 74,531 / 105,215 | 74,507 / 74,507 / 105,215 | 74,347 / 74,347 / 105,215 |

Fields: `R["family_rows"][family][horizon]`: `rows` / `rows_at_t` / `candles`.

Kept headlines (`R["kept_headlines"]`): L30 2022: 51,585, 2023: 78,708, 2024: 162,409; L15 2022: 51,585, 2023: 78,710, 2024: 162,409; L60 2022: 51,584, 2023: 78,708, 2024: 162,407; noCC 2022: 30,699, 2023: 39,525, 2024: 56,698; CV 2022: 17,180, 2023: 17,063, 2024: 20,391; W30 2022: 51,585, 2023: 78,708, 2024: 162,409.

## Registered verdicts

### Verdicts by family

7 families, 124 tests; Bonferroni threshold (diagnostic) 0.000403 (`R["summary"]`).

| family | tests | Holm p ≤ 0.05 | all conditions met | raw p ≤ Bonferroni | A6 record: Holm p ≤ 0.05 |
|---|---:|---:|---|---|---:|
| L15 (L = 15 min) | 20 | 0 | none | none | 0 |
| L60 (L = 60 min) | 20 | 0 | none | none | 0 |
| W30 (W = 30 days (A3-loose)) | 8 | 0 | none | none | 0 |
| noCC (archive without CC) | 20 | 0 | none | none | 1 |
| CV (archive CV subset) | 20 | 0 | none | none | 0 |
| MPvsM (M+ against M) | 8 | 8 | 4h MPX trees, 4h MPX ridge, 1d MPX trees, 1d MPX ridge | 1h MPX trees, 1h MPX ridge, 4h MPX ridge | 8 |
| MPplus (M+ + A_k against M+) | 28 | 0 | none | none | 1 |

Fields: `R["summary"]["families"][family]`.

**The news families: no cell meets all conditions, and none has Holm p ≤ 0.05.**
* The share of cells with a positive R² gain (a calculation on `gain`): L15 5 of 20; L60 4 of 20; W30 3 of 8;
  noCC 0 of 20; CV 5 of 20; M+ + A_k 8 of 28.
* The table below gives each family's smallest Holm p. The smallest in any news family is 0.34, for M+ + A_k 15 min
  A2-UMAP-10 with ridge.
* **The three development-window passes do not replicate.** The dry run (2021, where the hyper-parameters were
  chosen; not evidence) had three news cells with Holm p ≤ 0.05:
  * W30 4 h A3-loose with trees: on 2022–24 its gain is −0.00143 (Holm p 0.65), negative in every year.
  * M+ + A_k 1 h A3-tight with trees: −0.00017 (Holm p 1.0).
  * CV 1 h A3-loose with trees: −0.00056 (Holm p 1.0).

  Fields: `R["families"][family][cell]`: `gain`, `holm_p`, `gain_by_period`.
* **The A6 record, which decides nothing, has two more significant news cells.** Both are ridge cells whose penalty
  is larger than their benchmark's own:
  * noCC 1 h A1: penalty 100 against 1. The A6 gain is +0.00033 (Holm p 0.031).
  * M+ + A_k 1 h A3-loose: penalty 10 against 1. The A6 gain is +0.00019 (Holm p 0.036).

  At equal penalty (A8's decision comparison) their gains are −0.00007 and −0.000002, both with Holm p 1.0
  (`a6_record`, `gain`, `holm_p`). That is the shrinkage effect found after lock 1, which A8 was written to remove.

### Every cell with Holm p ≤ 0.05, and the smallest Holm p of each family

| family | cell | hp / benchmark hp | rows | R² gain | CW t | Holm p | 2022 | 2023 | 2024 | sign 5 bp | 10 bp | long | placebo gains (52, 104, 156, 208 wk) | conditions failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| L15 | 1h L15:A3:loose trees | [3, 20] / [3, 20] | 105,187 | +0.00013 | +1.78 | 0.7492 | +0.00043 | -0.00070 | +0.00022 | -0.29 | -1.18 | 74.8% | -0.00008, +0.00025, +0.00037, -0.00005 | 1, 4, 5 |
| L60 | 1h L60:A2:umap10 trees | [3, 20] / [3, 20] | 105,187 | +0.00018 | +1.72 | 0.8545 | +0.00046 | -0.00065 | +0.00031 | -0.16 | -0.69 | 82.3% | +0.00022, -0.00062, -0.00015, -0.00016 | 1, 4, 5 |
| W30 | 15m W30:A3:loose trees | [3, 20] / [3, 20] | 105,190 | +0.00015 | +1.51 | 0.5004 | +0.00024 | -0.00004 | +0.00016 | -0.27 | -0.66 | 80.4% | -0.00012, +0.00018, +0.00010, -0.00006 | 1, 4, 5 |
| noCC | 15m noCC:A1 ridge | 10.0 / 10.0 | 104,467 | -0.00045 | -0.10 | 1.0000 | -0.00047 | -0.00103 | -0.00003 | -0.97 | -1.88 | 59.1% | -0.00051, -0.00110, -0.00086, -0.00049 | 1, 2, 3, 4 |
| CV | 15m CV:A1 ridge | 10.0 / 10.0 | 82,579 | -0.00039 | +0.72 | 1.0000 | -0.00039 | -0.00093 | -0.00005 | -0.63 | -1.31 | 61.4% | -0.00074, -0.00057, -0.00060, -0.00064 | 1, 2, 3, 4 |
| MPvsM | 15m MPX trees | [5, 10] / [5, 10] | 74,534 | +0.00021 | +1.68 | 0.0470 | -0.00013 | +0.00027 | +0.00026 | -0.28 | -0.86 | 79.5% | n/a | 4 |
| MPvsM | 15m MPX ridge | 1.0 / 1.0 | 74,534 | +0.00010 | +3.24 | 0.0029 | -0.00113 | +0.00019 | +0.00035 | -1.11 | -2.40 | 62.4% | n/a | 4 |
| MPvsM | 1h MPX trees | [5, 10] / [5, 10] | 74,531 | +0.00134 | +3.77 | 0.0005 | +0.00313 | +0.00273 | -0.00001 | +0.51 | -0.08 | 83.0% | n/a | 4 |
| MPvsM | 1h MPX ridge | 1.0 / 1.0 | 74,531 | +0.00080 | +4.62 | 1.6e-05 | -0.00220 | +0.00116 | +0.00135 | -1.51 | -4.08 | 64.5% | n/a | 4 |
| MPvsM | 4h MPX trees | [3, 10] / [3, 10] | 74,507 | +0.00211 | +2.66 | 0.0117 | -0.00412 | +0.00404 | +0.00257 | +4.40 | +4.17 | 94.9% | n/a | none (passes) |
| MPvsM | 4h MPX ridge | 1.0 / 1.0 | 74,507 | +0.00326 | +4.52 | 2.2e-05 | -0.00665 | +0.00529 | +0.00468 | +3.19 | +1.01 | 68.7% | n/a | none (passes) |
| MPvsM | 1d MPX trees | [3, 10] / [3, 10] | 74,347 | +0.00717 | +2.95 | 0.0064 | +0.00041 | +0.01069 | +0.00656 | +22.70 | +22.33 | 97.3% | n/a | none (passes) |
| MPvsM | 1d MPX ridge | 10.0 / 10.0 | 74,347 | +0.00638 | +2.65 | 0.0117 | -0.02113 | +0.01710 | +0.00658 | +18.15 | +18.08 | 99.9% | n/a | none (passes) |
| MPplus | 15m L30:A2:umap10 ridge | 1.0 / 1.0 | 74,534 | +0.00008 | +2.26 | 0.3359 | +0.00100 | -0.00008 | -0.00004 | -0.95 | -2.18 | 60.4% | -0.00025, -0.00097, -0.00154, -0.00062 | 1, 3, 4 |

Fields: `R["families"][family][cell]`: `hp`, `hp_bench`, `n`, `gain`, `cw_t`, `holm_p`, `gain_by_period`, `sign_5bp`, `sign_10bp` (shown in bp), `long_share`, `placebo_gain`, `conditions`.

## The four M+ cells that meet all conditions

| cell | R² of M+ / of M | gain | CW t | Holm p | 2022 / 2023 / 2024 | net at 5 bp | long | always long, same rows | M's own calls |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| 4 h trees | 0.00300 / 0.00089 | +0.00211 | 2.66 | 0.012 | −0.0041 / +0.0040 / +0.0026 | +4.40 bp | 94.9% | +2.81 bp | +2.92 bp |
| 4 h ridge | 0.00337 / 0.00011 | +0.00326 | 4.52 | 0.00002 | −0.0066 / +0.0053 / +0.0047 | +3.19 bp | 68.7% | +2.81 bp | −3.89 bp |
| 1 d trees | 0.00574 / −0.00143 | +0.00717 | 2.95 | 0.0064 | +0.0004 / +0.0107 / +0.0066 | +22.70 bp | 97.3% | +17.63 bp | +9.23 bp |
| 1 d ridge | 0.00726 / 0.00088 | +0.00638 | 2.65 | 0.012 | −0.0211 / +0.0171 / +0.0066 | +18.15 bp | 99.9% | +17.63 bp | +11.07 bp |

Fields: `R["families"]["MPvsM"][cell]`: `r2`, `r2_bench`, `gain`, `cw_t`, `holm_p`, `gain_by_period`, `sign_5bp`
(per holding period), `long_share`. The last two columns are `P["cells"][cell]`: `always_long_net_5bp` and
`bench_net_5bp`. They are exploratory, not registered, and no verdict rests on them.

* **What M+ is.** M+ is the market base M plus, as of t, Binance futures positioning (A6 §4):
  * changes in open interest over 1 h, 4 h and 1 day, and open-interest value against its 30-day mean;
  * the top-trader long/short ratios (accounts and positions) and the account ratio;
  * the taker volume ratio;
  * the last funding rate and the mean of the last three.

  "M+ against M" contains no headline. It asks whether these columns improve the BTC return forecast.
* **Measurement only.** A6 §2: "No secondary cell goes to the sealed read, and no secondary result changes a primary
  choice or verdict." These cells have no out-of-sample test beyond 2024 in this programme.
* **On which candles.** The rows are 70.8% of the candles: 74,531 of 105,215 at 1 h (`R["family_rows"]`). By year
  they are 4,475 in 2022 and about 35,000 in each of 2023 and 2024, at every horizon
  (`P["cells"][cell]["rows_by_year"]`).
  * Binance's metrics files leave the top-trader and taker ratios blank for most of 2022 (A10).
  * 2022 was the falling year. Three of the four cells lost there, and they meet condition 3 on 2023 and 2024 alone.
    §5 asks for 2 of 3 years. A11 corrects A10's description of that rule; the code always used §5's rule.
* **Condition 4 is mostly the drift.** On the same rows, an always-long position nets +2.81 bp per 4 h and +17.63 bp
  per day at 5 bp per side (`P`).
  * The 1-day ridge cell is long on 99.9% of days. Its hit rate, 52.91%, is what calls unrelated to the outcome
    would get (52.86%; `R[...]["direction"]`: `hit`, `hit_expected`). Its result is buy-and-hold's.
  * Above always-long, the four cells net +1.59, +0.38, +5.07 and +0.52 bp per period (a calculation, cell minus
    always-long). None of that margin is tested.
  * At 10 bp the 4 h ridge cell nets +1.01 bp, below always-long's +2.79 bp (`sign_10bp`; `P[...]`
    `always_long_net_10bp`).
* **Where the evidence is.** The forecast-accuracy gains:
  * Clark–West t from 2.65 to 4.52, at 4 h and 1 day.
  * M+ also gains at 15 minutes and 1 hour (Holm p 0.047, 0.0029, 0.0005 and 0.00002). Those four cells fail
    condition 4 only: their sign strategies lose money at 5 bp or at 10 bp.
  * Three M+ cells (1 h trees, 1 h ridge, 4 h ridge) also have raw p below the Bonferroni threshold over all 124
    tests, 0.000403 (`R["summary"]`; a diagnostic).
  * In the dry run, 2021 (not evidence), the 4 h ridge and 1-day trees cells already met all conditions.
* **Check bound to the read.** `checks/recompute_mplus_lock2.py` recomputes all 8 cells from the read's cached
  forecasts, with the read's own row rule and scoring functions. It covers rows, R², benchmark R², gain, gain by year,
  sign results at 5 and 10 bp and long share. All of them equal the record to 10⁻¹². Failure control: with each
  cell's benchmark replaced by the benchmark of the next horizon, the check exits 1 ("differ from the read's in 8 of
  8 cells") and writes nothing. Observed: it exits.

## Direction of the calls (A9 record; decides nothing)

### Direction of the calls (A9 record; decides nothing)

| family | cells | slope Holm p ≤ 0.05 | of which hit > expected | largest hit − expected (cell) | its hit − benchmark | hit − benchmark > 0 with t ≥ 1.96 |
|---|---:|---:|---:|---|---:|---:|
| L15 | 20 | 7 | 7 | +1.89 pp (1h L15:A3:loose ridge: hit 51.97% vs 50.08%) | -0.13 pp (t -0.91) | 1 |
| L60 | 20 | 7 | 7 | +1.84 pp (1h L60:A3:loose ridge: hit 51.91% vs 50.08%) | -0.19 pp (t -1.24) | 1 |
| W30 | 8 | 2 | 2 | +1.79 pp (1h W30:A3:loose ridge: hit 51.87% vs 50.08%) | -0.23 pp (t -1.41) | 0 |
| noCC | 20 | 8 | 8 | +1.74 pp (1h noCC:A2:umap10 ridge: hit 51.70% vs 49.95%) | -0.40 pp (t -2.42) | 0 |
| CV | 20 | 6 | 6 | +1.68 pp (1h CV:A2:umap10 ridge: hit 51.74% vs 50.05%) | -0.38 pp (t -1.93) | 0 |
| MPvsM | 8 | 4 | 4 | +1.46 pp (1h MPX ridge: hit 51.69% vs 50.23%) | -0.14 pp (t -0.56) | 0 |
| MPplus | 28 | 8 | 8 | +1.48 pp (15m L30:A3:tight ridge: hit 51.54% vs 50.06%) | +0.16 pp (t +1.28) | 1 |

Fields: `R["families"][family][cell]["direction"]`: `holm_p`, `hit`, `hit_expected`, `excess`, `hit_minus_bench`, `vs_bench_t`.

* In every family, the cells whose calls beat chance most are ridge cells at 1 h or 15 min. Their hit rate is about
  51.5–52% against about 50% expected.
* Those cells do not beat their own benchmark's calls: hit − benchmark runs from −0.40 to +0.16 pp. The edge is the
  market base's, as in the dry run.
* Across all 124 cells, three beat their benchmark's calls with t ≥ 1.96. About three would be expected by chance at
  that threshold (a calculation: 124 × 0.025).
  * L15 1 d A2-UMAP-10 with trees: +1.73 pp, t 2.52.
  * L60 1 d A2-UMAP-10 with trees: +1.44 pp, t 2.08.
  * M+ + A_k 1 h A3-loose with ridge: +0.26 pp, t 2.15.

  Fields: `direction`: `hit_minus_bench`, `vs_bench_t`.

## What this shows and does not show

* **Shown, within the registered design on 2022–2024.**
  * The news representations A1, A2 and A3 do not improve BTC return forecasts by the registered conditions. This
    holds with delays of 15 and 60 minutes, with a 30-day state window, without CryptoCompare, on CryptoVision alone,
    and on top of the futures-positioning base M+.
  * With lock 1, no news cell in either lock meets all its conditions.
* **Shown, on the 70.8% of candles where it is defined (mostly 2023–24).** Binance futures positioning (M+) lowers
  the squared error of BTC return forecasts against the market base at 15 minutes to 1 day: 8 of 8 cells have Holm
  p ≤ 0.05, and 4 meet every registered condition.
* **Not shown.**
  * That M+ makes money as a strategy. Condition 4 is met largely by the 2023–24 drift. The margin over always-long
    (0.4–5 bp per period) is not tested.
  * Anything about M+ in a falling market. 2022 has 4,475 rows, and three of the four passing cells lost there.
  * Anything after 2024. No secondary cell goes to the sealed read, and M+ was never in the primary family.
  * The size of an effect these tests would miss. No power was computed.
  * Anything about other delays, windows, archives, representations or models.

## Records

* `READ2_validation.json` / `.md`: the read (412db343).
* `POSTHOC_mplus_lock2.json` and `checks/recompute_mplus_lock2.py`: the check of the 8 M+ cells and the always-long
  baseline. Exploratory.
* `checks/finish_w30_state.py`: how the W = 30 state was finished. Its log, and the read's three logs, are in the
  data directory, not in the repository.
* `checks/results_lock2_tables.py`: the tables above.
* PREREG A11: the correction to A10 item 5.
