# cn-1h: results of the validation read on informative headlines

cn-1's design (lock 1) was rerun on the hq-1 informative headlines of the same sets, under amendment H1
(`headline_quality/PLAN_H1_reruns.md`, Clarifications C1–C5). The scored window is 2022-01-01 to 2024-12-31, with
training from 2020.

* Lock: `LOCK_hq.json`. Read: `READ_validation.json` and `.md` (code 5e44f0abefca). Quality gate passed.
* Content inspection: `INSPECT_validation.md`.

## Result

**No primary cell passes.**
* Primary family (A4, 28 cells): the smallest Holm p is 0.169 (1h A1 ridge).
* Registered table (16 cells): no cell passes.
* The result could not have been a pass. Before the read, no cell had power P ≥ 0.5 at N* = 147. The largest was 0.119
  (`headline_quality/POWER_H1.md`). So every cell was measurement only (C2 condition 6), and N stays 95.

**Out-of-sample R² gain is negative in 21 of 28 cells.** cn-1, on all headlines, had 20 of 28 negative. Every positive
gain is at most 0.0005.

| cell | cn-1 gain | cn-1 Holm p | cn-1h gain | cn-1h CW t | cn-1h Holm p | cn-1h power P |
|---|---:|---:|---:|---:|---:|---:|
| 15m A1 ridge | -0.00031 | 0.796 | -0.00053 | 1.10 | 1.000 | 0.000 |
| 15m A2:umap10 trees | +0.00010 | 1.000 | -0.00037 | -0.48 | 1.000 | 0.000 |
| 15m A3:loose trees | -0.00017 | 1.000 | -0.00023 | -0.09 | 1.000 | 0.000 |
| 15m A3:tight trees | -0.00010 | 1.000 | -0.00003 | 0.75 | 1.000 | 0.000 |
| 15m A2:umap10 ridge | -0.00001 | 1.000 | -0.00027 | -0.74 | 1.000 | 0.000 |
| 15m A3:loose ridge | -0.00010 | 1.000 | -0.00014 | -0.30 | 1.000 | 0.000 |
| 15m A3:tight ridge | -0.00018 | 1.000 | -0.00016 | -1.17 | 1.000 | 0.000 |
| 1h A1 ridge | +0.00012 | 0.117 | +0.00006 | 2.51 | 0.169 | 0.000 |
| 1h A2:umap10 trees | +0.00029 | 0.697 | -0.00075 | -1.07 | 1.000 | 0.062 |
| 1h A3:loose trees | -0.00011 | 1.000 | +0.00043 | 1.96 | 0.677 | 0.000 |
| 1h A3:tight trees | -0.00046 | 1.000 | -0.00071 | -0.32 | 1.000 | 0.000 |
| 1h A2:umap10 ridge | -0.00016 | 1.000 | -0.00111 | -1.11 | 1.000 | 0.000 |
| 1h A3:loose ridge | -0.00034 | 1.000 | -0.00049 | -0.10 | 1.000 | 0.000 |
| 1h A3:tight ridge | -0.00047 | 1.000 | -0.00058 | -1.02 | 1.000 | 0.000 |
| 4h A1 ridge | -0.00077 | 1.000 | -0.00059 | 1.60 | 1.000 | 0.000 |
| 4h A2:umap10 trees | -0.00018 | 1.000 | -0.00266 | -0.87 | 1.000 | 0.000 |
| 4h A3:loose trees | -0.00122 | 1.000 | -0.00160 | -1.95 | 1.000 | 0.000 |
| 4h A3:tight trees | -0.00069 | 1.000 | -0.00174 | -1.81 | 1.000 | 0.021 |
| 4h A2:umap10 ridge | -0.00109 | 1.000 | -0.00439 | -1.40 | 1.000 | 0.000 |
| 4h A3:loose ridge | +0.00047 | 0.531 | +0.00035 | 1.96 | 0.677 | 0.000 |
| 4h A3:tight ridge | +0.00046 | 0.542 | +0.00032 | 1.90 | 0.724 | 0.000 |
| 1d A1 ridge | -0.00396 | 1.000 | -0.00265 | -0.24 | 1.000 | 0.000 |
| 1d A2:umap10 trees | +0.00175 | 0.714 | -0.00471 | 0.25 | 1.000 | 0.119 |
| 1d A3:loose trees | -0.00614 | 1.000 | -0.00734 | -1.40 | 1.000 | 0.000 |
| 1d A3:tight trees | -0.00395 | 1.000 | -0.00279 | 0.15 | 1.000 | 0.000 |
| 1d A2:umap10 ridge | +0.00020 | 1.000 | +0.00007 | 0.95 | 1.000 | 0.046 |
| 1d A3:loose ridge | -0.00001 | 1.000 | +0.00017 | 0.50 | 1.000 | 0.000 |
| 1d A3:tight ridge | +0.00008 | 1.000 | +0.00019 | 0.51 | 1.000 | 0.000 |

All numbers come from the `a4` field of each read: `gain`, `holm_p`, `cw_t` and `power_P`, rounded for display.

## Secondaries (8 families, 144 tests; measurement only)

No secondary cell meets all of its conditions.

**S3, ETH residual to β·BTC, 1h A1 ridge.** This cell repeats cn-1's one strong statistical result:

| | gain | CW t | Holm p | 2022 | 2023 | 2024 | sign strategy at 5 bp |
|---|---:|---:|---:|---:|---:|---:|---:|
| cn-1 | 0.00131 | 5.04 | 0.0000 | 0.00176 | 0.00246 | 0.00038 | −3.3 bp |
| cn-1h | 0.00111 | 4.87 | 0.0000 | 0.00164 | 0.00190 | 0.00026 | −2.2 bp |

* The cell fails condition 4: the hedged sign strategy loses money after costs.
* It is the same effect on the cleaner input, slightly smaller. It does not become a tradeable result.

**Other secondary cells with Holm p ≤ 0.05**, all failing condition 4 (sign) and also condition 5 (placebo):
* S3: 4h A1 ridge, 4h A3:loose ridge, 4h A3:tight ridge;
* S4 UMAP-20: 1h ridge.

**Families with no cell at Holm p ≤ 0.05:** S1 (news alone), S2 (ETH), S4 UMAP-5, S4 PCA-10, the S4c contrast and S5
(variance). cn-1 had one S2 cell and two S4 UMAP-5 cells at Holm p ≤ 0.05; none repeats here.

## What this does and does not show

* Removing price-report headlines ("BTC drops 5%") did not reveal a signal that cn-1's noisier input had hidden.
  Gains are as small as before, and the 2021 dry run already showed that no cell was powered.
* The input has about a quarter of cn-1's headlines (65,118 kept in 2022–24, against 292,702). A small effect would
  be harder to detect, not easier. This is the reason no cell reached P ≥ 0.5.
* Not shown: that informative headlines carry no information about BTC/ETH returns. The test is of this design
  (cluster-state geometry, these horizons, these models), as in cn-1.

## Gate changes made during this rerun, disclosed

Two of these changes were made after a dry run failed. Neither was made after any validation figure was seen.

* **C4.** In placebo families, a candle is scored only where the placebo images are defined.
  * Why: dry run 1 failed because the informative stream is sparse, so some placebo images are undefined.
  * When: before any gain, p or power figure was seen.
* **C5.** C4's 99%-of-rows-at-t bar was corrected to A9's sparse-input form: scored rows must reach 99% of the
  expected count, which is computed from coverage before the read.
  * Why: dry run 2 failed C4's bar at 97.5–97.7%.
  * When: before any gain, p or power figure was seen.
  * Both failed dry runs are kept in `dry/`.
* **nb-1h** stopped at its development gate: state defined at 91.5–93.4%, below the 99% bar (C3). The gate was not
  changed. Lowering it is the owner's decision.
