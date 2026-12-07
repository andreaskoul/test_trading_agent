# Lock 1: what the validation read shows (2022–2024)

Written 2026-12-07, after `READ_validation.json` / `.md` (commit 81884cbc, written by `read.py` itself). Every number
below is copied from a named field of `READ_validation.json` (cited as `R[...]`) or of `POSTHOC_shrink.json` (cited as
`P[...]`), rounded for display. This is an in-project reading by the AI session that wrote the code and the plan; no
separate session has reviewed the code, the plan or this note, and it is not an outside review.

## What ran

* **The lock.** `LOCK.json` (commit a0b45dd9): code sha256 c841f29c…, plan sha256 20c64bcb…, store revisions as
  listed there. Scored 2022-01-01 – 2024-12-31 23:59:59, trained from 2020-01-01, θ 0.94, placebo shifts 52, 104,
  156 and 208 weeks (`R["window"]`, `R["train_start"]`, `R["shifts_weeks"]`).
* **One interruption.** The container was stopped on 2026-12-06 at 17:14 UTC while the session was idle (SIGTERM,
  exit 143, no out-of-memory kill). No forecast had been computed. The read was started again at 19:12 with the same
  command. It reused the loose state and 25 of the 32 tight-state chunks, which the first attempt had saved; a
  resumed state run gives the same result as an uninterrupted one
  (`test_state_checkpoints_resume_to_the_same_result`). The first attempt's log is in the data directory
  (`read_validation_attempt1.log`), not in the repository.
* **Same choices as the dry run.** Every cell's hyper-parameters (`hp`, `hp_bench`, and S4c's two) equal those of
  `READ_dry.json`, cell by cell.
* **Quality gate passed** (`R["gate"]`: passed, no failures). Each family keeps at least 99.8% of the 105,215
  candles at every horizon (`R["family_rows"]`). Kept headlines: 51,585 in 2022, 78,708 in 2023, 162,409 in 2024
  (`R["kept_headlines"]`).

## Registered verdicts

**Primary family (A4: 28 cells, conditions 1–5): no cell passes** (`R["summary"]["primary_pass"]` is empty).
* The smallest Holm p is 0.117, for 1 h A1 with ridge (`R["a4"]["1h|A1|ridge"]["holm_p"]`). The exploratory check
  below finds that this cell's gain comes from the ridge penalty, not from the news.
* One cell meets conditions 2–5 but not condition 1: 1 d A2-UMAP-10 with trees. Its R² gain is 0.00175, with a
  Clark–West p of 0.030 and a Holm p of 0.714. Its gain is negative in 2023 (−0.0032). Its sign strategy earns
  +14.9 bp per day at 5 bp per side, while long 94% of the time (`R["a4"]["1d|A2:umap10|trees"]`: `gain`, `p`,
  `holm_p`, `gain_by_period`, `sign_5bp`, `long_share`). For comparison, an always-long forecast earns +6.46 bp per
  day on nearly the same rows (`R["secondary"]["S1_news_alone"]["1d|A3:loose|ridge"]["sign_5bp"]`, 105,018 rows
  against 105,003). It is not evidence: condition 1 is the test, and it fails.

**Registered table (A4.3: 16 cells, conditions 1–4; a record, not the decision): no cell passes**
(`R["summary"]["registered_pass"]` is empty). The one cell that passed on the dry run, 1 d A3-loose with trees, has a
gain of −0.023 here (`R["registered"]["1d|A3:loose|trees"]["gain"]`).

## Secondary families (lock 1)

There are 144 tests. Holm is applied within each family, and Bonferroni 0.05/144 = 0.000347 on the raw p is a
diagnostic only (`R["summary"]`).

| family | tests | Holm p ≤ 0.05 | all conditions met | raw p ≤ 0.05/144 |
|---|---:|---:|---|---:|
| S1 news alone (BTC) | 28 | 0 | none | 0 |
| S2 ETH | 28 | 1 | none | 0 |
| S3 ETH residual | 28 | 5 | none | 5 |
| S4 UMAP-5 | 8 | 2 | none | 0 |
| S4 UMAP-20 | 8 | 1 | none | 0 |
| S4 PCA-10 | 8 | 0 | none | 0 |
| S4c UMAP-10 against PCA-10 | 8 | 0 | none | 0 |
| S5 BTC log variance | 28 | 0 | none | 0 |

**No secondary cell meets all its conditions.**

The nine tests with Holm p ≤ 0.05 are all ridge cells, and all of them fail condition 4: after 5 bp per side, their
sign strategy loses money.

| family | cell | R² gain | CW t | Holm p | placebo gains (52 / 104 / 156 / 208) | conditions failed |
|---|---|---:|---:|---:|---|---|
| S2 | 1h A1 ridge | 0.00051 | 3.02 | 0.036 | 0.00039 / 0.00068 / 0.00048 / 0.00051 | 4, 5 |
| S3 | 15m A1 ridge | −0.00010 | 3.53 | 0.005 | all negative | 2, 3, 4 |
| S3 | 1h A1 ridge | 0.00131 | 5.04 | 7e-6 | 0.00103 / 0.00070 / 0.00092 / 0.00098 | 4 |
| S3 | 4h A1 ridge | 0.00114 | 3.42 | 0.007 | 0.00107 / −0.00037 / 0.00049 / 0.00040 | 4 |
| S3 | 4h A3-loose ridge | 0.00121 | 3.55 | 0.005 | 0.00114 / 0.00126 / 0.00138 / 0.00128 | 4, 5 |
| S3 | 4h A3-tight ridge | 0.00130 | 3.66 | 0.003 | 0.00126 / 0.00128 / 0.00137 / 0.00131 | 4, 5 |
| S4 UMAP-5 | 15m ridge | 0.00008 | 2.74 | 0.021 | 0.00007 / −0.00009 / −0.00014 / 0.00002 | 3, 4 |
| S4 UMAP-5 | 1h ridge | 0.00025 | 2.80 | 0.021 | 0.00026 / 0.00012 / −0.00047 / −0.00018 | 3, 4, 5 |
| S4 UMAP-20 | 1h ridge | 0.00059 | 2.99 | 0.011 | 0.00070 / 0.00053 / 0.00061 / 0.00065 | 4, 5 |

Fields: `R["secondary"][family][cell]`: `gain`, `cw_t`, `holm_p`, `placebo_gain`, `conditions`.

* S3 15m A1 ridge has a significant Clark–West statistic with a negative MSE gain. The test adjusts for the noise of
  estimating the larger model, so this can happen. Conditions 2 and 3 fail.
* In S3 at 1 h and 4 h, A1 with ridge meets conditions 1, 2, 3 and 5. The exploratory check below finds that the
  benchmark, fitted on its own at the same penalty, gets about the same gain.

**The other families.**
* **S1, news alone.** No cell has Holm p ≤ 0.05. The nine cells at α = 10⁵ are the prevailing mean in all but name:
  each gain is below 1e-7 in absolute value, and each is long in 100% of candles. A7 item 5 said so before the
  read; their sign figures are buy-and-hold.
* **S4c, UMAP-10 against PCA-10.** The Diebold–Mariano statistic is positive (UMAP-10 better) in all 8 cells
  (`dm_t`). None has Holm p ≤ 0.05; the smallest is 0.099, at 1 h ridge. The eight are not independent, so no count
  is claimed.
* **S5, log variance.**
  * No cell has Holm p ≤ 0.05.
  * M + A1 with ridge has 3% to 25% higher QLIKE than M (`gain` −0.033 to −0.248). This is the handicap A7 item 5
    recorded.
  * The best cell is 1 h A3-tight with trees: QLIKE 0.7% lower (`gain` 0.0071), DM p 0.0068, Holm p 0.19.
  * At 4 h every tree cell is worse than M (`gain` −0.0176 to −0.0192).

## Exploratory, after the read: the significant ridge gains come from the penalty

`POSTHOC_shrink.json`, from `research/crypto_news/posthoc_shrink.py`. **Not registered; no verdict rests on it.**

**Why check.** In a ridge cell, the registered comparison sets M + A_k at the cell's penalty against M at M's own
penalty. The penalty also shrinks M's coefficients. The two forecasts therefore differ in that shrinkage as well as in
the news, and the placebo gains above are positive and close to the aligned ones. The check fits the benchmark on its
own at the cell's penalty, then compares the cell with it.

| cell | penalty: cell / M | gain (registered) | M alone at the cell's penalty | cell against that: gain, CW p |
|---|---|---:|---:|---|
| primary 1h A1 | 100 / 1 | 0.00012 | 0.00040 | −0.00029, 0.80 |
| S2 1h A1 | 100 / 1 | 0.00051 | 0.00066 | −0.00016, 0.35 |
| S3 1h A1 | 100 / 1 | 0.00131 | 0.00119 | +0.00012, 0.019 |
| S3 4h A1 | 100 / 1 | 0.00114 | 0.00124 | −0.00010, 0.078 |
| S3 4h A3-loose | 10 / 1 | 0.00121 | 0.00151 | −0.00030, 0.70 |
| S3 4h A3-tight | 10 / 1 | 0.00130 | 0.00151 | −0.00021, 0.52 |
| S4 UMAP-20 1h | 10 / 1 | 0.00059 | 0.00057 | +0.00002, 0.19 |
| S4 UMAP-5 1h | 1 / 1 | 0.00025 | 0 (same model) | +0.00025, 0.0026 |

Fields: `P["cells"][cell]`: `hp`, `hp_bench`, `gain_json`, `gain_shrink`, `gain_same_penalty`, `p_same_penalty`.

* Seven of these cells use a larger penalty than their benchmark. In five of the seven, the benchmark alone at the
  cell's penalty gains as much as the cell or more; the news adds nothing at equal penalty. In two it adds a little:
  * S4 UMAP-20 at 1 h: +0.00002 at equal penalty, one-sided p 0.19. That is about 3% of its registered gain
    (`gain_same_penalty` / `gain_json`); the rest is the penalty's.
  * S3 1 h A1: +0.00012 at equal penalty, one-sided p 0.019. That is one test chosen after the read, and it would
    not survive a correction across its family.

  *Status: numerical, exploratory.*
* UMAP-5 at 1 h has the same penalty as its benchmark (α = 1). Its gain is positive only in 2022 (2023 −0.00018,
  2024 −0.00025), and it is below its 52-week placebo. It fails conditions 3 and 5.
* *Reasoning:* this also explains why the placebo gains in these cells are positive and close to the aligned ones.
  The registered design did not control for it in ridge cells. A7 item 5 noted the mechanism for S5 only.
* *Check bound to the read.* For all eight cells, the gain recomputed from the read's cached forecasts equals the
  `gain` field to 1e-12, on the same number of rows; otherwise the script exits. Failure control: the same script
  with the benchmark forecast replaced by the benchmark at the cell's penalty exits with "rows or gain differ from
  the read's". Observed: it exits.

## What this shows and does not show

* **Shown, within the registered design on 2022–2024.** At 15 minutes to 1 day, A1, A2 and A3 do not improve on the
  market base, by the registered conditions, in forecasting any of:
  * the BTC return;
  * the ETH return;
  * the ETH residual against BTC;
  * BTC log variance.

  No sign strategy clears every condition at 5 bp per side. The tests that come out significant are ridge cells
  whose gain the benchmark alone reproduces at the same penalty.
* **Not shown.**
  * That headlines carry no information about these targets. No power analysis was run, so the size of an effect
    these tests would miss is not stated.
  * Anything about other delays, windows, archive subsets or the futures-augmented base. Those are lock 2 (A6 §4),
    not yet coded.
  * Anything about models outside the registered grid.
  * Anything outside 2022–2024.

## Corrections

* 2026-12-07, the same day: the exploratory section first said that in six of the seven cells with a larger penalty
  the benchmark alone gains as much as the cell or more. `POSTHOC_shrink.json` shows five: in S4 UMAP-20 at 1 h,
  `gain_shrink` (0.000569) is below `gain_json` (0.000588), and `gain_same_penalty` is +0.000018 (p 0.19). Found
  while building the results page from the same fields. No registered verdict is affected.

## Results page

A page that shows these results in detail (charts of every cell against its placebos, Holm p of every test, the
penalty check, the S4c contrast, rows and headlines) is a private artifact of the owner's claude.ai account:
https://claude.ai/artifact/YPwwUzN8ZsS3VKNNdaS3qr. Its data files were made from `READ_validation.json` and
`POSTHOC_shrink.json` by `research/crypto_news/page_lock1_data.py` (kept verbatim; its text is also in each file's
metadata). No number is recomputed there; three counts on the page (sections 3–5) are page calculations whose code
is shown with them.
