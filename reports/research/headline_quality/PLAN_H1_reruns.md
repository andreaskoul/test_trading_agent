# Amendment H1: every coin's informative headlines, and every prior news test rerun on them

Written 2026-12-09, before any H1 code change and before any rerun output. No development or validation result on the
filtered headlines had been computed when this file was written.

The owner asked for this on 2026-12-09, after ne-2 (verbatim): "this should be idetified in the whole dataset for all
coins ad rerun all prior tests ."

The filter is hq-1 (`PREREG_headline_quality.md`).
* Its held-out contract passed: precision 0.897, recall 0.673, price-report share 0.026.
* Its scores are frozen, with sha256 `79dd51d2…` (full value in `APPLY.json`).
* It already covers the whole dataset: all 430,736 unique titles of the four archives, every date, every coin.

## 1. Identification for all coins

Each headline gets the set of coins its archives tag it with. The tags come from each archive's typed coin field
(CLAUDE.md rule 1):

| archive | field |
|---|---|
| CryptoCompare | `categories` (tickers) |
| CryptoPanic | `currencies` (tickers) |
| KateLabs | `coins` (tickers) |
| CryptoVision | `Coin Type` (17 names) |

* CryptoVision's 17 names are mapped to tickers by a fixed table: Bitcoin BTC, Ethereum ETH, Solana SOL, Ripple XRP,
  XRP XRP, Polygon MATIC, Dogecoin DOGE, Cardano ADA, Terra LUNA, Avalanche AVAX, Litecoin LTC, Uniswap UNI,
  Chainlink LINK, Polkadot DOT, Shiba Inu SHIB, Binance Coin BNB, VeChain VET.
* A title that appears in several archives or rows gets the union of its tags.

`research/headline_quality/coins.py` writes `COINS.json` and `COINS.md` for the kept 2020–2024 headlines:

* for BTC, ETH and each of the 90 altcoins with Binance 1-minute data (`news_buckets/ALTS_CHECK.json`), per year:
  the tagged headlines and the informative ones;
* every other ticker with at least 100 tagged headlines, counted as well.

This identifies; it tests nothing. The prior tests are all BTC and ETH tests. No altcoin test exists to rerun (the
altcoin plan was dropped in ne-1 §8). An altcoin test would be a new study with its own plan.

## 2. The input switch (one mechanism for every study)

* **The clean data root.** `research/headline_quality/make_root.py` builds `/home/user/crypto_data_hq`:
  * symbolic links to the original root's raw archives, embeddings, Binance data, frozen models (`models/`) and
    hq-1 scores;
  * empty cache directories (`feat/`, `news_buckets/`);
  * `HQ.json`, holding the scores path and sha256, the threshold, and the expected informative counts per year.
* **The switch.** `news_load.load_all()` keeps only titles that hq-1 marks informative, and only when
  `$CRYPTO_DATA/HQ.json` exists.
  * The scores' sha256 is checked first.
  * A loaded title that should have a score but has none is an `input_defect`. A title should have one when it has a
    publication time and is at least 15 characters long.
  * Without `HQ.json`, nothing changes. The existing contract tests must still pass unchanged.
* **Everything downstream** is recomputed on the informative titles, by each study's own code:
  * near-duplicates (θ = 0.94) among informative titles;
  * coin tags from titles;
  * states, features and buckets.
* **Records** go to new directories: `reports/research/crypto_news_hq/` and `reports/research/news_buckets_hq/`.
  * The original records are never overwritten.
  * Each new directory starts with verbatim copies of the inputs its code reads (§3, §4). Their sha256 are listed in
    `CARRY_OVER.json`.
  * Each study's plan is copied verbatim, with this amendment appended.

## 3. cn-1h and cn-2h: the crypto-news forecast reads, rerun

**Frozen.** Every development choice of the original locks is frozen:
* θ = 0.94;
* L = 30;
* the UMAP and PCA maps and the g11 axes (`models/`);
* the novelty thresholds (`DEV_STATE.json`);
* the hyper-parameters (`DEV_MODELS.json`, `DEV_MODELS_A4.json`, `DEV_SECONDARY.json`, `DEV_LOCK2.json`).

Only the headlines change. This isolates the effect of the filter and adds no researcher choice.

**Carried over** into `crypto_news_hq/`:
* `DEV_STATE.json`, `DEV_MODELS.json`, `DEV_MODELS_A4.json`, `DEV_SECONDARY.json`, `DEV_LOCK2.json`;
* `STORE.json`;
* `PREREG_crypto_news.md`, with H1 appended.

**Recomputed before the cn-2h lock:**
* `EXPECTED_ROWS_lock2.json`, by `checks/expected_rows_lock2.py` in the clean root. The rows of the subset variants
  depend on which headlines exist.

**One gate change, the expected counts.** cn-1's gate requires kept headlines per year ≥ 80% of the plan's
unique-title counts. With the filter that bar would fail by design. In H1 the expected counts are the informative
kept counts of `APPLY.json`: 2021 10,150; 2022 13,861; 2023 17,914; 2024 33,263. The 80% bar stays.

**Order:**
1. Dry runs on the development window (score 2021, train from 2020), with content inspection.
2. The power table (§5).
3. The locks `LOCK_hq.json` and `LOCK2_hq.json`.
4. One validation read each, 2022–2024.

**Status:**
* cn-2h stays **measurement only**, as cn-2 was. N is unchanged.
* cn-1h's primary cells follow §5. All of its other families are measurement, as in cn-1.

## 4. nb-1h: the news-state bucket read, rerun

**Run as defined.** The bucket study's development step is part of its registered procedure:
* the R1/R2 fit-once models (`dev_buckets.py`);
* the R3 pooled models and their power (`dev_pooled.py`);
* annual expanding refits inside the read.

So nb-1h runs that procedure unchanged in the clean root: development passes → `lock_buckets.py` →
`read_buckets.py` dry run → the locked read.

**Carried over** into `news_buckets_hq/`: `PREREG_news_buckets.md`, with H1 appended.

**One gate change, the integrity rule.**
* nb-1's integrity gate failed for one diagnosed reason. The last development row of each window gained its targets
  in the build through 2024; its period ends after the development window. Every other development row agreed to
  ≤ 5e-15 (`READ_BUCKETS.md`).
* In H1 the targets comparison excludes the last development row of each window. Every other part of the rule is
  unchanged, including the 1e-6 bar.
* This change is mechanical, and it is written before any H1 output.

## 5. Power and N (DESIGN_RULES rules 2, 3 and 6)

**The read cost.** Each rerun is a further read of 2022–24: the fourth after cn-1, cn-2 and nb-1. A cell counts in N,
and can pass, only if its rule-3 power is P ≥ 0.5. Every other cell is a precision estimate or measurement only, and
leaves N unchanged.

* **The z used for power.** Power is computed at N\* = 95 + 28 + 24 = 147, the most cells H1 could spend:
  z = Φ⁻¹(1 − 0.10/147) = 3.20. A cell with P ≥ 0.5 at N\* is spent.
* **The actual N.** Then N = 95 + the number of spent cells. Both locks use that N for α = 0.10/N.
* **cn-1h primary (A4, 28 cells).** Power comes from the hq dry run (development window, 2021 scored):
  * δ = ½ × the dry-run gain;
  * SE_val = |gain / cw_t|<sub>dry</sub> × √(n<sub>dry</sub> / n<sub>val</sub>), with n the scored rows (cn-1
    validation had 105,190 rows at 15 min);
  * P = Φ(δ / SE_val − z).
  * δ ≤ 0 gives P < 0.5.
  * A spent cell passes only on all of cn-1's A4 conditions **and** one-sided p ≤ 0.10/N.
* **nb-1h primary (24 cells).** Power is P from `dev_pooled.py`, run with N\* = 147, exactly as nb-1 computed it. Its
  condition 6 (P ≥ 0.5) already makes a cell with P < 0.5 measurement only. In H1, only the cells with P ≥ 0.5 count
  in N.
* **The power table** for both studies is committed with the locks, before any validation output.

## 6. Gates, records and order (CLAUDE.md rules 9–11)

* **Gates.** Each read keeps its own quality gate, with the two changes in §3 and §4. Records are committed and pushed
  before a non-zero exit.
* **Ledger.** `DATA_USE.md` gets rows hq-coins, cn-1h, cn-2h and nb-1h. Each row is added with its lock, before its
  read.
* **Dry runs** are inspected for content (rule 11):
  * the first kept informative headlines of 2021, read next to their feature rows;
  * the counts per year against `APPLY.json`.
* **What the reruns do not do.** They touch no 2025 data. No sealed or 2025 read follows any pass without the
  owner's sign-off.

## 7. What this can and cannot show

* **It can show** whether the earlier nulls hid an effect of informative news that was diluted by price reports and
  noise.
* **The filter is one AI reader's taxonomy**, applied by a classifier with about 90% precision and 67% recall. A null
  on it does not prove that news has no effect.
* **Frozen choices** (UMAP maps, thresholds, hyper-parameters) were tuned on all headlines. They may suit the
  informative subset less well. That favours a null, and the results will say so.

## Clarification C1 (2026-12-09, written before any H1 output)

* §3 named only the union's expected counts. cn-2h's two archive subsets (noCC, CV) also have a kept-headline gate,
  which uses `DEV_LOCK2.json`'s full-set title counts.
* In H1 that gate uses the informative unique titles per year of each subset. They are computed as
  `dev_lock2.title_counts` computes them (L = 30, unique by key within the subset), on the hq-1-filtered loader, by
  `make_root.py`, and stored in `HQ.json` as `subset_titles`. The 80% bar stays.

## Clarification C2 (2026-12-09, written before any H1 power figure or development outcome)

§5 states the admission rule but not where it is computed. The only H1 output seen when this was written was the
count of kept tagged headlines in the nb-1h state build (BTC 2020-04 – 2021-12: 9,614). No gain, p-value or power
figure had been computed. The cn-1h dry run started earlier was stopped before it scored anything, so that it can be
run again on the code below.

* **cn-1h, in `read.py`, only when `HQ.json` is present.** For each of the 28 A4 cells:
  * Dry run: P = Φ(δ / SE_val − z), with δ = ½ × gain, SE_val = |gain / cw_t| × √(n_dry / n_val) and
    z = Φ⁻¹(1 − 0.10/147). n_val is cn-1's scored rows per horizon in its validation read (15 min 105,190; 1 h
    105,187; 4 h 105,163; 1 day 105,003). cw_t = 0 gives SE_val = ∞ and P = Φ(−z). The table is written into
    `READ_dry.json`.
  * Validation: P is read from `LOCK_hq.json` (`power`, 28 entries, copied from the dry run), and N from its `N`. A
    lock without them is refused.
  * The verdict gains condition 6: P ≥ 0.5 and one-sided p ≤ 0.10/N. A cell passes only on conditions 1–6.
* **nb-1h, in `lock_buckets.py`, only when `HQ.json` is present.** The development passes are run with N\* = 147,
  and the lock checks that they were. The lock's `N` is the actual N (95 + spent cells). Its power table is the
  development pass's P at N\*, as §5 says. `read_buckets.py` reads both from the lock, unchanged.
* **The actual N.** N = 95 + (cn-1h cells with P ≥ 0.5) + (nb-1h cells with P ≥ 0.5). It is computed by
  `research/headline_quality/power_h1.py` from the two committed development records. That script writes
  `POWER_H1.json` and `.md`, and both locks take N from it.

## Clarification C3 (2026-12-09): nb-1h stops at its development gate

Written after nb-1h's fit-once development pass failed its gate (`news_buckets_hq/DEV_BUCKETS.json`, commit
d87cc725) and before any cn-1h dry-run output. The cn-1h dry run was still computing forecasts.

* **What failed.** The bucket study's gate requires the news state to be defined at ≥ 99% of decision times. On
  informative headlines it is defined at 91.5–93.4% (BTC and ETH; 1 h, 4 h and 1 day). The original pass had
  99.5–99.7%. The row counts equal the expected counts.
* **Why.** The state is undefined when the 24-hour weighted headline count is below 5 (PREREG_news_buckets §3). The
  filter keeps about a quarter to a third of the tagged headlines (BTC 2020-04 – 2021-12: 9,614 of 33,393), so
  quiet periods fall under 5 more often.
* **What follows.** The gate is not changed (CLAUDE.md rule 9; research-integrity rule 7).
  * nb-1h is **not locked and not read**. It reads no 2022–24 data and spends no cells.
  * In `power_h1.py`, its cells are recorded as not run, and N counts none of them.
  * The pooled development pass is allowed to finish, so its record exists. It fails the same gate.
* **What would change this.** Lowering the count threshold or the 99% bar would be a new design, chosen after the
  development pass has been seen. It is the owner's decision. It needs its own amendment and its own development
  pass.

## Clarification C4 (2026-12-09): cn-1h scores placebo families on rows where the placebo images are defined

Written after the first cn-1h dry run failed its quality gate. That run was on the development window, 2021 scored,
and wrote `crypto_news_hq/READ_dry.*` (code 145c4afd). No validation data has been read.

**What failed.** Every cell of a family with placebos (A4, S1, S2, S3, S4 ×3, S5) reported "a forecast is missing on
a scored row". The registered table and S4c have no placebos, and they passed.

The cause, checked on the forecast cache:
* On informative headlines, the news features are sometimes undefined.
* A placebo forecast takes its features from 26, 52 or 78 weeks earlier (in validation, 52–208 weeks). Those can be
  undefined at a candle where the real features are defined.
* At 1 h, the A1 ridge forecast is non-finite on 421 of 35,039 candles. Its placebos are non-finite on 544–736.
* Lock 1's row rule (A6 §2) checks the features at t only. On all headlines, the features were always defined, so
  the case never arose.

**What was seen of that run before this was written:**
* the gate's failure list;
* the row counts (1 h: 34,618 scored of 34,674 with target and M);
* the kept headlines (2021: 10,153; expected 10,150);
* the line "Cells passing the primary family: none";
* S5's summary line (0 of 28).

No gain, p-value or power figure was read. The power table is taken only from the corrected dry run.

**The fix.** It is lock 2's rule A9 for the same failure class (PREREG_crypto_news.md A9, written 2026-12-07 for the
archive subsets). It is applied in `read.py` only when `HQ.json` is present:
* **Rows.** A family with placebos is scored on the candles where its target, its benchmark features and every
  representation are defined at t **and** at each placebo image (`EV.placebo_index`, the map the placebo forecasts
  use). The real cell, its benchmark and its placebos are scored on the same rows.
* **Gate.** As A9: each family's scored rows must be ≥ 99% of its rows at t. The rows at t keep cn-1's gate (≥ 94%
  of the candles). The finite-forecast check stays.
* Nothing else changes.

The dry run is repeated on the corrected code, and its power table is the one used (§5, C2).

## Clarification C5 (2026-12-09): C4's bar corrected to A9's bar for sparse inputs

Written after the second cn-1h dry run (code 0754dd68) failed its gate. Kept as `dry/READ_dry_2_before_C5.*`. Of that
run, only the gate's failure lines were read. No gain, p-value or power figure was seen.

**What failed:**
* Scored rows with every placebo image defined are 97.5–97.7% of the rows at t (primary, 1 h: 33,816 of 34,618),
  below C4's 99% bar.
* cn-1's check "scored rows ≥ 99% of the candles with target and M" also failed. My C4 code had moved that check
  from the rows at t onto the placebo rows, against C4's own text ("the rows at t keep cn-1's gate").

**What was wrong with C4.** It took A9's bar for the full headline sets (≥ 99% of the rows at t). A9 treats sparse
inputs, its archive subsets, differently:
* their scored rows are gated at ≥ 99% of a count computed from coverage before the read (`EXPECTED_ROWS_lock2.json`,
  by `checks/expected_rows_lock2.py`, in dry and validation mode);
* the validation count is computed under lock 1's committed lock (end 2024-12-31), reading only whether features,
  targets and benchmarks are defined.

Informative headlines are a sparse input of the same kind. The rows lost (about 2.4%) depend only on when headlines
exist at t and at t − w. They do not depend on any return.

**The correction** (in `read.py`, only when `HQ.json` is present):
1. cn-1's checks use the rows at t, as in cn-1: scored rows ≥ 99% of target-and-M candles, and family rows ≥ 94% of
   candles.
2. Each family's scored rows (placebo images defined) must be ≥ 99% of the count in `EXPECTED_ROWS_hq.json`.
   * That file is written before the read by `checks/expected_rows_h1.py {dry|validation}`, with the read's own
     builders and `family_rows`.
   * Validation mode runs under cn-1's `LOCK.json`.
   * The file's sha256 is in `LOCK_hq.json`'s `choices`. In H1, `read.py` checks every `choices` sha256 at
     validation.
3. Rows, the finite-forecast check and everything else stay as C4 and cn-1 define them.

This is a gate change made after a gate failure. It is recorded here with its reason. It takes the form already
pre-registered for the same case (A9). The dry run is repeated, and the power table comes from that run.

## Clarification C6 (2026-12-10): C5's form applied to cn-2h's union-stream families

Written after the first cn-2h dry run (`read2.py dry`, code 5e44f0abefca) failed its gate. The run is kept as
`crypto_news_hq/dry/READ2_dry_1_before_C6.*`. No validation data has been read for cn-2h.

**What failed.** Twelve gate lines, all from the union-stream families L15, L60 and W30, at every horizon. In each,
scored rows with every placebo image defined are 97.6–97.7% of the rows at t (1h: 33,816 of 34,618), below
`read2.py`'s 99% bar. No other check failed.

**The cause** is C4/C5's failure class:
* `read2.py` gates a family's scored rows against `EXPECTED_ROWS_lock2.json` only for the subsets and the M+ families.
  Every other family is gated against 99% of its own rows at t.
* On all headlines that bar held. On informative headlines, about 2.3% of placebo images fall where the union stream
  has no features.
* The counts equal cn-1h's dry counts under C5 (1h: 33,816). Both come from the same stream and the same shifts.

**What was seen of that run before this was written.** The last 30 lines of its log were printed in this session:
* the gate's failure list;
* the MPplus family's directional table on the development window (2021): share of calls, hit rates, t, Holm p,
  bp and pp columns for 22 cells;
* MPplus's summary line: 3 of 28 at Holm p ≤ 0.05; all conditions met in 1h umap10 trees, 1h A3 loose trees and 1d
  umap10 ridge.

These are development-window figures. cn-2h is measurement only (§3), so they set no N, power or admission. No
validation figure exists.

**The correction**, applied only when `HQ.json` is present:
1. `checks/expected_rows_lock2.py` also computes the scored rows and the rows at t of L15, L60 and W30, with
   `read2.builder` and `read2.family_rows`, in dry and validation mode, as for the subsets.
   * Validation mode runs under cn-1h's committed `LOCK_hq.json`, which allows 2022–24.
   * It reads only whether features, targets and benchmarks are defined.
2. `read2.gate` then gates those families' scored rows at ≥ 99% of that count (A9's sparse-input form, as C5).
   * Their rows at t keep the 94%-of-candles bar.
   * In H1, a family with no expected count fails the gate.
3. `EXPECTED_ROWS_lock2.json` is already among `LOCK2_hq.json`'s `choices`. `read2.check_choices` checks its sha256 at
   validation.
4. Nothing else changes.

This is a gate change made after a gate failure. It takes the form already used for the same case (A9, C5). The dry
run is repeated on the corrected code.

## Clarification C7 (2026-12-10): the H1 lock check names each read's own expected-rows file

Written after the first cn-2h validation start was refused at its lock check, before any data was read.

**What happened.**
* `LOCK2_hq.json` (lock commit 2da0ac33, code 3bd7eaba) was committed and pushed.
* `read2.py validation` stopped in `read.check_lock` with "an H1 lock needs EXPECTED_ROWS_hq.json in its choices".
* That requirement was written for cn-1h (C5). `read2.py` calls the same function. cn-2h's expected rows are
  `EXPECTED_ROWS_lock2.json`, which its lock names and which `read2.check_choices` requires.
* The refusal came before any market, headline or forecast was loaded. No 2022–24 figure exists for cn-2h.

**The correction.**
1. `read.check_lock` takes the expected-rows file its read requires:
   * `read.py` passes `EXPECTED_ROWS_hq.json`, as before;
   * `read2.py` passes `EXPECTED_ROWS_lock2.json`.
2. In H1, every locked `choices` sha256 is still checked, as C5 defines.
3. Nothing else changes.

**The lock.**
* The code changes, so `LOCK2_hq.json` no longer matches it.
* The refused lock is kept as `crypto_news_hq/LOCK2_hq_1_refused.json`, with its commit in git history. It read
  nothing.
* A new `LOCK2_hq.json` is written by `lock_h1.py cn2` on the corrected, pushed code. The validation read runs under
  it once.
* The ledger row cn-2h names both.
