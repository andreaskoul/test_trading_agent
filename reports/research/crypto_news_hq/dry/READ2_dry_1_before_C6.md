# Crypto headline geometry: lock-2 DRY RUN on the development window (not evidence)

Window scored: 2021-01-01 – 2021-12-31 23:59:59; training from {'M': '2020-01-01 00:00:00+00:00', 'M9': '2020-09-01 00:00:00+00:00', 'MP': '2020-09-01 00:00:00+00:00'}; θ 0.94; placebo shifts (26, 52, 78) weeks. Code sha256 5e44f0abefca.

Quality gate: FAILED: L15 15m: 33834 scored rows < 99% of 34636 expected; L15 1h: 33816 scored rows < 99% of 34618 expected; L15 4h: 33732 scored rows < 99% of 34534 expected; L15 1d: 33172 scored rows < 99% of 33974 expected; L60 15m: 33834 scored rows < 99% of 34636 expected; L60 1h: 33816 scored rows < 99% of 34618 expected; L60 4h: 33732 scored rows < 99% of 34534 expected; L60 1d: 33172 scored rows < 99% of 33974 expected; W30 15m: 33834 scored rows < 99% of 34636 expected; W30 1h: 33816 scored rows < 99% of 34618 expected; W30 4h: 33732 scored rows < 99% of 34534 expected; W30 1d: 33172 scored rows < 99% of 33974 expected

7 families, 124 tests; Holm within each family. Bonferroni over all 124 (diagnostic): p ≤ 0.000403. Decision comparison (A8): each cell against its benchmark fitted with the cell's own hyper-parameter. The A6 comparison (the benchmark at its own choice) is a record and decides nothing.

Kept headlines by year (scored window): L30 2021: 10,153; L15 2021: 10,153; L60 2021: 10,153; noCC 2021: 8,165; CV 2021: 6,070; W30 2021: 10,153

Rows per family and horizon: scored rows (target, benchmark features and every representation defined at t and, with placebos, at every placebo image; A9) / rows at t / candles:

| family | 15m | 1h | 4h | 1d |
|---|---:|---:|---:|---:|
| L15 | 33,834 / 34,636 / 35,039 | 33,816 / 34,618 / 35,039 | 33,732 / 34,534 / 35,039 | 33,172 / 33,974 / 35,039 |
| L60 | 33,834 / 34,636 / 35,039 | 33,816 / 34,618 / 35,039 | 33,732 / 34,534 / 35,039 | 33,172 / 33,974 / 35,039 |
| W30 | 33,834 / 34,636 / 35,039 | 33,816 / 34,618 / 35,039 | 33,732 / 34,534 / 35,039 | 33,172 / 33,974 / 35,039 |
| noCC | 23,770 / 34,582 / 35,039 | 23,754 / 34,564 / 35,039 | 23,670 / 34,480 / 35,039 | 23,110 / 33,920 / 35,039 |
| CV | 13,086 / 34,052 / 35,039 | 13,076 / 34,034 / 35,039 | 13,028 / 33,950 / 35,039 | 12,737 / 33,419 / 35,039 |
| MPvsM | 34,404 / 34,404 / 35,039 | 34,389 / 34,389 / 35,039 | 34,317 / 34,317 / 35,039 | 33,837 / 33,837 / 35,039 |
| MPplus | 33,546 / 34,348 / 35,039 | 33,531 / 34,333 / 35,039 | 33,459 / 34,261 / 35,039 | 32,979 / 33,781 / 35,039 |

## L15: L = 15 min (20 cells; M + A_k against M at the cell's hyper-parameter; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | L15:A1 ridge | 10.0 | -0.00062 | -0.47 | 1.0000 | -0.00028 | -0.00106 | -0.00053 | -0.82 bp | -1.58 bp | -0.00056, -0.00126, -0.00093 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00149 | 1.0000 |
| 15m | L15:A2:umap10 trees | (5, 20) | -0.00076 | -0.71 | 1.0000 | -0.00202 | 0.00048 | -0.00035 | -1.64 bp | -3.33 bp | -0.00024, -0.00027, -0.00036 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00076 | 1.0000 |
| 15m | L15:A2:umap10 ridge | 1.0 | -0.00022 | 0.49 | 1.0000 | -0.00015 | -0.00019 | -0.00043 | -0.82 bp | -2.13 bp | -0.00005, -0.00015, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00022 | 1.0000 |
| 15m | L15:A3:loose trees | (5, 20) | -0.00082 | -1.32 | 1.0000 | -0.00195 | 0.00006 | 0.00002 | -1.60 bp | -3.31 bp | -0.00038, -0.00069, -0.00082 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (5, 20) | -0.00082 | 1.0000 |
| 15m | L15:A3:loose ridge | 1.0 | -0.00012 | 0.12 | 1.0000 | -0.00009 | -0.00008 | -0.00028 | -1.31 bp | -2.81 bp | -0.00002, -0.00014, -0.00007 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00012 | 1.0000 |
| 1h | L15:A1 ridge | 100.0 | -0.00032 | -0.54 | 1.0000 | 0.00015 | -0.00099 | -0.00004 | -1.24 bp | -2.02 bp | 0.00030, -0.00053, -0.00039 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00292 | 1.0000 |
| 1h | L15:A2:umap10 trees | (3, 20) | 0.00046 | 2.14 | 0.3048 | -0.00013 | 0.00176 | -0.00072 | 0.82 bp | -0.12 bp | 0.00053, -0.00040, -0.00051 | no (1_holm, 3_periods, 4_sign, 5_placebo) | (3, 20) | 0.00046 | 0.3048 |
| 1h | L15:A2:umap10 ridge | 1.0 | -0.00053 | 1.06 | 1.0000 | -0.00016 | -0.00054 | -0.00134 | -1.30 bp | -4.11 bp | -0.00033, -0.00082, -0.00085 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00053 | 1.0000 |
| 1h | L15:A3:loose trees | (3, 20) | -0.00062 | -0.18 | 1.0000 | -0.00089 | -0.00077 | 0.00030 | -0.43 bp | -1.19 bp | 0.00054, -0.00024, -0.00053 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00062 | 1.0000 |
| 1h | L15:A3:loose ridge | 1.0 | -0.00052 | -0.01 | 1.0000 | -0.00012 | -0.00090 | -0.00066 | -2.59 bp | -5.84 bp | 0.00002, -0.00065, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00052 | 1.0000 |
| 4h | L15:A1 ridge | 100.0 | -0.00058 | 0.13 | 1.0000 | 0.00178 | -0.00344 | -0.00022 | -4.03 bp | -5.53 bp | 0.00013, -0.00127, -0.00167 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00409 | 1.0000 |
| 4h | L15:A2:umap10 trees | (5, 10) | -0.00240 | 0.80 | 1.0000 | -0.00090 | -0.00528 | -0.00013 | -2.57 bp | -3.42 bp | -0.00001, -0.00333, -0.00133 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00241 | 1.0000 |
| 4h | L15:A2:umap10 ridge | 1.0 | -0.00149 | 1.44 | 1.0000 | 0.00003 | -0.00392 | -0.00015 | 2.47 bp | -0.25 bp | -0.00191, -0.00291, -0.00246 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00149 | 1.0000 |
| 4h | L15:A3:loose trees | (3, 10) | -0.00030 | 0.71 | 1.0000 | 0.00290 | -0.00436 | 0.00050 | -0.50 bp | -1.28 bp | 0.00182, 0.00188, -0.00210 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (3, 10) | -0.00030 | 1.0000 |
| 4h | L15:A3:loose ridge | 10.0 | -0.00020 | -0.19 | 1.0000 | 0.00057 | -0.00109 | -0.00013 | 1.30 bp | 0.83 bp | 0.00052, -0.00013, 0.00003 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00256 | 1.0000 |
| 1d | L15:A1 ridge | 100.0 | -0.00056 | 0.36 | 1.0000 | -0.00198 | -0.00182 | 0.00429 | 8.70 bp | 6.81 bp | -0.00269, -0.00412, -0.00483 | no (1_holm, 2_gain, 3_periods) | 10.0 | -0.00107 | 1.0000 |
| 1d | L15:A2:umap10 trees | (5, 10) | 0.00867 | 2.17 | 0.2966 | 0.01356 | -0.00169 | 0.01616 | 10.36 bp | 7.90 bp | -0.01971, -0.00036, -0.00653 | no (1_holm) | (3, 10) | 0.00932 | 0.2976 |
| 1d | L15:A2:umap10 ridge | 10.0 | 0.00642 | 1.68 | 0.8314 | 0.01259 | -0.00411 | 0.01166 | 15.94 bp | 14.62 bp | -0.00315, -0.00195, -0.00479 | no (1_holm) | 10.0 | 0.00642 | 0.8314 |
| 1d | L15:A3:loose trees | (3, 10) | -0.00687 | -0.21 | 1.0000 | 0.00203 | -0.02270 | 0.00177 | -4.24 bp | -5.19 bp | 0.00077, -0.01373, -0.00665 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (3, 10) | -0.00687 | 1.0000 |
| 1d | L15:A3:loose ridge | 100.0 | 0.00018 | 0.65 | 1.0000 | 0.00016 | 0.00008 | 0.00035 | 6.89 bp | 6.44 bp | -0.00009, -0.00029, 0.00031 | no (1_holm, 5_placebo) | 10.0 | -0.00034 | 1.0000 |

Direction of the calls, L15 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L15:A1 ridge | 64.3% | 50.27% | 49.93% | +1.33 | 1.0000 | -0.06 | -0.20 pp | -0.65 |
| 15m | L15:A2:umap10 trees | 74.3% | 50.30% | 49.89% | +1.79 | 0.4789 | +0.05 | +0.07 pp | +0.29 |
| 15m | L15:A2:umap10 ridge | 62.7% | 51.84% | 49.94% | +7.38 | 0.0000 | +0.50 | -0.58 pp | -2.44 |
| 15m | L15:A3:loose trees | 76.0% | 50.54% | 49.88% | +2.89 | 0.0272 | +0.10 | +0.30 pp | +1.32 |
| 15m | L15:A3:loose ridge | 58.8% | 51.73% | 49.96% | +6.75 | 0.0000 | +0.18 | -0.69 pp | -3.28 |
| 1h | L15:A1 ridge | 87.8% | 50.52% | 50.52% | +0.02 | 1.0000 | -0.46 | -0.17 pp | -0.61 |
| 1h | L15:A2:umap10 trees | 73.2% | 50.64% | 50.32% | +0.91 | 1.0000 | +1.76 | +0.23 pp | +0.59 |
| 1h | L15:A2:umap10 ridge | 62.6% | 52.34% | 50.17% | +6.06 | 0.0000 | +1.50 | +0.15 pp | +0.48 |
| 1h | L15:A3:loose trees | 82.9% | 49.89% | 50.45% | -1.87 | 1.0000 | +0.32 | -0.52 pp | -1.94 |
| 1h | L15:A3:loose ridge | 60.0% | 51.50% | 50.14% | +3.84 | 0.0009 | +0.66 | -0.69 pp | -2.52 |
| 4h | L15:A1 ridge | 88.9% | 49.90% | 50.61% | -1.84 | 1.0000 | -2.53 | -0.89 pp | -2.09 |
| 4h | L15:A2:umap10 trees | 90.8% | 49.92% | 50.64% | -1.80 | 1.0000 | -1.72 | +0.13 pp | +0.22 |
| 4h | L15:A2:umap10 ridge | 68.1% | 52.56% | 50.29% | +3.86 | 0.0009 | +5.19 | +0.20 pp | +0.33 |
| 4h | L15:A3:loose trees | 92.3% | 50.14% | 50.67% | -1.39 | 1.0000 | +0.27 | -0.04 pp | -0.10 |
| 4h | L15:A3:loose ridge | 98.2% | 50.80% | 50.76% | +0.32 | 1.0000 | +1.77 | +0.01 pp | +0.09 |
| 1d | L15:A1 ridge | 90.9% | 51.91% | 51.34% | +0.90 | 1.0000 | +10.55 | +0.26 pp | +0.37 |
| 1d | L15:A2:umap10 trees | 81.9% | 52.10% | 51.05% | +0.90 | 1.0000 | +12.64 | +1.88 pp | +1.13 |
| 1d | L15:A2:umap10 ridge | 93.3% | 52.11% | 51.42% | +0.91 | 1.0000 | +17.11 | +0.47 pp | +0.58 |
| 1d | L15:A3:loose trees | 95.9% | 50.62% | 51.51% | -1.63 | 1.0000 | -3.38 | -0.34 pp | -0.49 |
| 1d | L15:A3:loose ridge | 100.0% | 51.64% | 51.64% | n/a | n/a | +7.24 | +0.00 pp | n/a |

L15: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## L60: L = 60 min (20 cells; as L15)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | L60:A1 ridge | 10.0 | -0.00061 | -0.27 | 1.0000 | 0.00004 | -0.00140 | -0.00047 | -0.76 bp | -1.58 bp | -0.00036, -0.00088, -0.00081 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00147 | 1.0000 |
| 15m | L60:A2:umap10 trees | (5, 20) | -0.00043 | -0.06 | 1.0000 | -0.00101 | 0.00001 | 0.00004 | -1.48 bp | -2.96 bp | -0.00023, -0.00055, -0.00025 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (5, 20) | -0.00043 | 1.0000 |
| 15m | L60:A2:umap10 ridge | 1.0 | -0.00011 | 1.01 | 1.0000 | 0.00001 | -0.00013 | -0.00035 | -0.68 bp | -2.04 bp | -0.00019, -0.00025, -0.00015 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00011 | 1.0000 |
| 15m | L60:A3:loose trees | (5, 20) | 0.00023 | 1.86 | 0.5960 | -0.00081 | 0.00128 | 0.00048 | -1.09 bp | -3.03 bp | -0.00027, -0.00052, -0.00054 | no (1_holm, 4_sign) | (5, 20) | 0.00023 | 0.5960 |
| 15m | L60:A3:loose ridge | 1.0 | -0.00007 | 0.42 | 1.0000 | -0.00004 | -0.00012 | -0.00002 | -1.19 bp | -2.69 bp | -0.00011, -0.00005, 0.00003 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00007 | 1.0000 |
| 1h | L60:A1 ridge | 100.0 | -0.00015 | 0.19 | 1.0000 | 0.00059 | -0.00106 | -0.00003 | -1.26 bp | -2.21 bp | 0.00010, -0.00028, -0.00031 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00274 | 1.0000 |
| 1h | L60:A2:umap10 trees | (3, 20) | -0.00038 | 0.70 | 1.0000 | -0.00153 | 0.00116 | -0.00078 | -0.28 bp | -0.91 bp | 0.00022, -0.00049, -0.00038 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00038 | 1.0000 |
| 1h | L60:A2:umap10 ridge | 1.0 | -0.00040 | 1.36 | 1.0000 | 0.00042 | -0.00072 | -0.00159 | -0.77 bp | -3.63 bp | -0.00049, -0.00091, -0.00076 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00040 | 1.0000 |
| 1h | L60:A3:loose trees | (3, 20) | 0.00010 | 1.46 | 1.0000 | -0.00011 | 0.00034 | 0.00013 | 0.58 bp | -0.29 bp | -0.00012, -0.00015, -0.00048 | no (1_holm, 4_sign) | (3, 20) | 0.00010 | 1.0000 |
| 1h | L60:A3:loose ridge | 1.0 | -0.00027 | 0.56 | 1.0000 | 0.00003 | -0.00057 | -0.00036 | -2.44 bp | -5.67 bp | -0.00030, -0.00005, 0.00004 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00027 | 1.0000 |
| 4h | L60:A1 ridge | 100.0 | -0.00047 | 0.26 | 1.0000 | 0.00194 | -0.00329 | -0.00027 | -2.13 bp | -3.62 bp | -0.00014, -0.00115, -0.00191 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00399 | 1.0000 |
| 4h | L60:A2:umap10 trees | (5, 10) | -0.00334 | 0.54 | 1.0000 | -0.00062 | -0.00828 | 0.00024 | -4.36 bp | -5.47 bp | -0.00009, -0.00249, -0.00100 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00333 | 1.0000 |
| 4h | L60:A2:umap10 ridge | 1.0 | -0.00158 | 1.37 | 1.0000 | -0.00076 | -0.00450 | 0.00223 | 2.82 bp | 0.05 bp | -0.00271, -0.00279, -0.00231 | no (1_holm, 2_gain, 3_periods) | 1.0 | -0.00158 | 1.0000 |
| 4h | L60:A3:loose trees | (3, 10) | 0.00172 | 1.76 | 0.7074 | 0.00268 | 0.00191 | -0.00068 | -0.25 bp | -1.16 bp | 0.00072, 0.00327, -0.00007 | no (1_holm, 4_sign, 5_placebo) | (3, 10) | 0.00172 | 0.7074 |
| 4h | L60:A3:loose ridge | 10.0 | -0.00007 | 0.15 | 1.0000 | 0.00034 | -0.00073 | 0.00029 | 1.54 bp | 1.07 bp | 0.00009, 0.00029, 0.00018 | no (1_holm, 2_gain, 5_placebo) | 1.0 | -0.00244 | 1.0000 |
| 1d | L60:A1 ridge | 100.0 | -0.00075 | 0.30 | 1.0000 | -0.00254 | -0.00165 | 0.00419 | 9.71 bp | 7.89 bp | -0.00276, -0.00351, -0.00488 | no (1_holm, 2_gain, 3_periods) | 10.0 | -0.00127 | 1.0000 |
| 1d | L60:A2:umap10 trees | (5, 10) | 0.00758 | 2.08 | 0.3762 | 0.01330 | -0.00471 | 0.01663 | 12.41 bp | 10.09 bp | -0.01554, -0.00304, -0.00698 | no (1_holm) | (3, 10) | 0.00827 | 0.4053 |
| 1d | L60:A2:umap10 ridge | 10.0 | 0.00656 | 1.73 | 0.7112 | 0.01249 | -0.00356 | 0.01165 | 15.77 bp | 14.41 bp | -0.00320, -0.00197, -0.00497 | no (1_holm) | 10.0 | 0.00656 | 0.7112 |
| 1d | L60:A3:loose trees | (3, 10) | -0.00793 | -0.12 | 1.0000 | -0.00120 | -0.02339 | 0.00436 | -8.23 bp | -9.90 bp | -0.00128, -0.01507, -0.00247 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00793 | 1.0000 |
| 1d | L60:A3:loose ridge | 100.0 | 0.00015 | 0.56 | 1.0000 | 0.00007 | 0.00007 | 0.00045 | 7.04 bp | 6.60 bp | -0.00001, -0.00038, 0.00042 | no (1_holm, 5_placebo) | 10.0 | -0.00036 | 1.0000 |

Direction of the calls, L60 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L60:A1 ridge | 64.2% | 50.72% | 49.93% | +3.07 | 0.0138 | +0.06 | +0.25 pp | +0.78 |
| 15m | L60:A2:umap10 trees | 76.6% | 50.27% | 49.86% | +1.80 | 0.4331 | -0.01 | +0.08 pp | +0.32 |
| 15m | L60:A2:umap10 ridge | 61.3% | 52.25% | 49.94% | +8.88 | 0.0000 | +0.68 | -0.15 pp | -0.64 |
| 15m | L60:A3:loose trees | 69.5% | 51.08% | 49.90% | +4.78 | 0.0000 | +0.85 | +0.88 pp | +3.48 |
| 15m | L60:A3:loose ridge | 59.3% | 51.99% | 49.95% | +7.77 | 0.0000 | +0.32 | -0.41 pp | -2.01 |
| 1h | L60:A1 ridge | 85.7% | 50.45% | 50.52% | -0.26 | 1.0000 | -0.32 | -0.28 pp | -0.96 |
| 1h | L60:A2:umap10 trees | 84.5% | 50.01% | 50.50% | -1.73 | 1.0000 | +0.35 | -0.44 pp | -1.70 |
| 1h | L60:A2:umap10 ridge | 61.7% | 52.60% | 50.17% | +6.78 | 0.0000 | +2.08 | +0.40 pp | +1.22 |
| 1h | L60:A3:loose trees | 78.1% | 50.24% | 50.41% | -0.50 | 1.0000 | +1.44 | -0.21 pp | -0.61 |
| 1h | L60:A3:loose ridge | 60.1% | 51.47% | 50.15% | +3.71 | 0.0015 | +0.80 | -0.72 pp | -2.66 |
| 4h | L60:A1 ridge | 89.1% | 50.39% | 50.64% | -0.66 | 1.0000 | -0.66 | -0.44 pp | -1.04 |
| 4h | L60:A2:umap10 trees | 86.3% | 49.87% | 50.60% | -1.52 | 1.0000 | -3.26 | +0.05 pp | +0.08 |
| 4h | L60:A2:umap10 ridge | 68.6% | 52.53% | 50.31% | +3.82 | 0.0010 | +5.59 | +0.14 pp | +0.24 |
| 4h | L60:A3:loose trees | 90.5% | 49.89% | 50.67% | -1.95 | 1.0000 | +0.65 | -0.33 pp | -0.75 |
| 4h | L60:A3:loose ridge | 98.2% | 50.88% | 50.79% | +0.65 | 1.0000 | +2.00 | +0.05 pp | +0.37 |
| 1d | L60:A1 ridge | 91.2% | 51.91% | 51.36% | +0.91 | 1.0000 | +11.49 | +0.27 pp | +0.39 |
| 1d | L60:A2:umap10 trees | 80.5% | 52.16% | 51.01% | +0.90 | 1.0000 | +14.58 | +1.93 pp | +1.10 |
| 1d | L60:A2:umap10 ridge | 93.0% | 52.06% | 51.42% | +0.84 | 1.0000 | +16.99 | +0.41 pp | +0.50 |
| 1d | L60:A3:loose trees | 91.5% | 49.62% | 51.36% | -2.45 | 1.0000 | -6.68 | -1.33 pp | -1.47 |
| 1d | L60:A3:loose ridge | 100.0% | 51.65% | 51.65% | n/a | n/a | +7.39 | +0.00 pp | n/a |

L60: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## W30: A3-loose with W = 30 days (8 cells; Holm over 8; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | W30:A3:loose trees | (3, 20) | -0.00031 | -0.31 | 1.0000 | -0.00049 | -0.00049 | 0.00049 | -0.30 bp | -0.92 bp | 0.00009, 0.00007, -0.00011 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00070 | 1.0000 |
| 15m | W30:A3:loose ridge | 1.0 | -0.00028 | -1.71 | 1.0000 | -0.00025 | -0.00033 | -0.00022 | -1.24 bp | -2.77 bp | -0.00005, -0.00017, -0.00008 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00028 | 1.0000 |
| 1h | W30:A3:loose trees | (3, 50) | 0.00081 | 1.96 | 0.1980 | 0.00200 | 0.00019 | -0.00065 | -1.38 bp | -2.95 bp | 0.00057, 0.00205, -0.00058 | no (1_holm, 4_sign, 5_placebo) | (3, 20) | 0.00057 | 0.2486 |
| 1h | W30:A3:loose ridge | 1.0 | -0.00093 | -1.56 | 1.0000 | -0.00071 | -0.00129 | -0.00073 | -2.43 bp | -5.68 bp | -0.00025, -0.00076, -0.00037 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00093 | 1.0000 |
| 4h | W30:A3:loose trees | (3, 20) | 0.00062 | 1.50 | 0.4690 | 0.00284 | -0.00166 | 0.00018 | -3.25 bp | -4.26 bp | 0.00050, 0.00320, 0.00021 | no (1_holm, 4_sign, 5_placebo) | (3, 10) | -0.00014 | 0.9454 |
| 4h | W30:A3:loose ridge | 10.0 | -0.00042 | -0.82 | 1.0000 | 0.00030 | -0.00110 | -0.00067 | 1.22 bp | 0.78 bp | -0.00015, -0.00039, -0.00025 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00279 | 1.0000 |
| 1d | W30:A3:loose trees | (3, 10) | -0.00464 | 0.23 | 1.0000 | -0.00046 | -0.01445 | 0.00332 | 6.52 bp | 5.55 bp | -0.00320, 0.00237, -0.00579 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00464 | 1.0000 |
| 1d | W30:A3:loose ridge | 100000.0 | 0.00018 | 1.30 | 0.5826 | -0.00005 | 0.00040 | 0.00028 | 6.93 bp | 6.48 bp | 0.00018, -0.00008, 0.00037 | no (1_holm, 5_placebo) | 10.0 | -0.00041 | 1.0000 |

Direction of the calls, W30 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | W30:A3:loose trees | 88.6% | 50.20% | 49.81% | +2.29 | 0.0550 | +0.33 | +0.51 pp | +2.98 |
| 15m | W30:A3:loose ridge | 61.1% | 52.05% | 49.95% | +8.10 | 0.0000 | +0.29 | -0.36 pp | -1.90 |
| 1h | W30:A3:loose trees | 72.1% | 50.21% | 50.31% | -0.26 | 1.0000 | +0.19 | +0.30 pp | +0.81 |
| 1h | W30:A3:loose ridge | 62.1% | 51.86% | 50.17% | +4.85 | 0.0000 | +0.82 | -0.31 pp | -1.26 |
| 4h | W30:A3:loose trees | 84.5% | 49.38% | 50.55% | -2.25 | 1.0000 | -2.25 | -0.93 pp | -1.50 |
| 4h | W30:A3:loose ridge | 98.5% | 50.81% | 50.78% | +0.31 | 1.0000 | +1.65 | +0.01 pp | +0.08 |
| 1d | W30:A3:loose trees | 96.4% | 51.53% | 51.52% | +0.01 | 1.0000 | +7.32 | +0.57 pp | +0.92 |
| 1d | W30:A3:loose ridge | 100.0% | 51.64% | 51.64% | n/a | n/a | +7.28 | +0.00 pp | n/a |

W30: Holm p ≤ 0.05 in 0 of 8; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## noCC: The union without CryptoCompare (20 cells; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | noCC:A1 ridge | 10.0 | -0.00048 | -0.21 | 1.0000 | -0.00066 | -0.00086 | 0.00045 | -0.66 bp | -1.47 bp | -0.00005, -0.00095, -0.00117 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00122 | 1.0000 |
| 15m | noCC:A2:umap10 trees | (5, 20) | -0.00138 | -1.65 | 1.0000 | -0.00165 | -0.00123 | -0.00099 | -1.62 bp | -3.22 bp | -0.00087, -0.00080, -0.00064 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00138 | 1.0000 |
| 15m | noCC:A2:umap10 ridge | 1.0 | -0.00041 | 0.21 | 1.0000 | -0.00038 | -0.00033 | -0.00058 | -0.70 bp | -2.02 bp | -0.00017, -0.00002, -0.00008 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00041 | 1.0000 |
| 15m | noCC:A3:loose trees | (5, 20) | -0.00104 | -0.34 | 1.0000 | -0.00153 | -0.00081 | -0.00030 | -1.16 bp | -2.61 bp | -0.00099, -0.00051, -0.00085 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00104 | 1.0000 |
| 15m | noCC:A3:loose ridge | 1.0 | -0.00023 | -0.71 | 1.0000 | -0.00043 | 0.00003 | -0.00018 | -1.12 bp | -2.65 bp | -47677493.44645, -110314386.89451, -0.00014 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00023 | 1.0000 |
| 1h | noCC:A1 ridge | 100.0 | -0.00045 | -1.19 | 1.0000 | -0.00078 | -0.00081 | 0.00073 | 0.12 bp | -0.18 bp | 0.00044, -0.00021, -0.00039 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00337 | 1.0000 |
| 1h | noCC:A2:umap10 trees | (3, 20) | -0.00154 | -0.67 | 1.0000 | -0.00335 | 0.00034 | -0.00047 | -0.86 bp | -1.81 bp | -0.00042, -0.00186, -0.00195 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00154 | 1.0000 |
| 1h | noCC:A2:umap10 ridge | 1.0 | -0.00139 | 0.50 | 1.0000 | -0.00139 | -0.00084 | -0.00217 | -1.35 bp | -4.14 bp | -0.00059, -0.00008, 0.00010 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00139 | 1.0000 |
| 1h | noCC:A3:loose trees | (3, 20) | -0.00070 | 1.07 | 1.0000 | -0.00360 | 0.00176 | 0.00178 | 0.83 bp | -0.36 bp | -0.00083, -0.00028, -0.00030 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (3, 20) | -0.00070 | 1.0000 |
| 1h | noCC:A3:loose ridge | 1.0 | -0.00083 | -0.71 | 1.0000 | -0.00165 | 0.00005 | -0.00038 | -2.24 bp | -5.59 bp | -15990204.55341, -267169650.42494, -0.00071 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00083 | 1.0000 |
| 4h | noCC:A1 ridge | 100.0 | -0.00172 | -1.02 | 1.0000 | -0.00256 | -0.00260 | 0.00103 | 0.84 bp | 0.04 bp | 0.00082, 0.00039, -0.00196 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00500 | 1.0000 |
| 4h | noCC:A2:umap10 trees | (5, 10) | -0.00210 | 0.69 | 1.0000 | -0.00488 | -0.00133 | 0.00207 | -0.56 bp | -2.24 bp | -0.00051, -0.00851, -0.00120 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00096 | 1.0000 |
| 4h | noCC:A2:umap10 ridge | 1.0 | -0.00541 | 0.61 | 1.0000 | -0.00808 | -0.00440 | -0.00174 | 0.66 bp | -2.29 bp | -0.00046, -0.00267, -0.00092 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00541 | 1.0000 |
| 4h | noCC:A3:loose trees | (3, 10) | 0.00404 | 2.09 | 0.3701 | 0.00134 | 0.00251 | 0.01114 | 2.48 bp | 0.56 bp | -0.00032, -0.00065, -0.00070 | no (1_holm) | (3, 10) | 0.00404 | 0.3701 |
| 4h | noCC:A3:loose ridge | 10.0 | -0.00033 | -0.69 | 1.0000 | -0.00065 | -0.00021 | 0.00012 | 0.22 bp | -0.49 bp | -17063195.60068, -5196490.93505, -0.00078 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00245 | 1.0000 |
| 1d | noCC:A1 ridge | 100.0 | -0.01116 | -1.73 | 1.0000 | -0.02916 | -0.00269 | 0.00747 | -8.45 bp | -11.10 bp | 0.00000, 0.00309, -0.00504 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 10.0 | -0.01172 | 1.0000 |
| 1d | noCC:A2:umap10 trees | (5, 10) | -0.00100 | 1.41 | 1.0000 | -0.02680 | 0.01098 | 0.02588 | 17.08 bp | 13.37 bp | -0.01505, -0.03710, -0.01882 | no (1_holm, 2_gain) | (3, 10) | 0.00752 | 0.4585 |
| 1d | noCC:A2:umap10 ridge | 10.0 | -0.00030 | 0.74 | 1.0000 | -0.01291 | 0.00589 | 0.01243 | 0.32 bp | -2.81 bp | -0.00065, -0.00350, -0.00352 | no (1_holm, 2_gain, 4_sign) | 10.0 | -0.00030 | 1.0000 |
| 1d | noCC:A3:loose trees | (3, 10) | 0.00762 | 1.98 | 0.4585 | 0.00618 | 0.00474 | 0.01347 | 29.33 bp | 25.14 bp | -0.00424, 0.01519, -0.02402 | no (1_holm, 5_placebo) | (3, 10) | 0.00762 | 0.4585 |
| 1d | noCC:A3:loose ridge | 100.0 | 0.00109 | 1.41 | 1.0000 | 0.00105 | 0.00134 | 0.00086 | -10.79 bp | -12.61 bp | -1974176524366291968.00000, -437531.65312, -0.00296 | no (1_holm, 4_sign) | 10.0 | 0.00054 | 1.0000 |

Direction of the calls, noCC (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | noCC:A1 ridge | 68.2% | 50.78% | 49.98% | +2.69 | 0.0503 | +0.16 | +0.01 pp | +0.02 |
| 15m | noCC:A2:umap10 trees | 75.4% | 50.49% | 49.98% | +1.89 | 0.2654 | -0.01 | -0.16 pp | -0.51 |
| 15m | noCC:A2:umap10 ridge | 59.7% | 52.02% | 49.99% | +6.52 | 0.0000 | +0.62 | -0.37 pp | -1.26 |
| 15m | noCC:A3:loose trees | 68.5% | 51.21% | 49.98% | +4.13 | 0.0003 | +0.30 | +0.56 pp | +1.48 |
| 15m | noCC:A3:loose ridge | 62.1% | 52.29% | 49.99% | +7.46 | 0.0000 | +0.42 | -0.10 pp | -0.44 |
| 1h | noCC:A1 ridge | 97.7% | 51.19% | 51.04% | +1.11 | 0.9397 | +0.43 | +0.10 pp | +0.73 |
| 1h | noCC:A2:umap10 trees | 82.4% | 50.08% | 50.70% | -1.78 | 1.0000 | +0.10 | -0.79 pp | -1.98 |
| 1h | noCC:A2:umap10 ridge | 60.4% | 52.52% | 50.23% | +5.32 | 0.0000 | +1.45 | +0.27 pp | +0.69 |
| 1h | noCC:A3:loose trees | 70.8% | 51.17% | 50.45% | +1.67 | 0.3759 | +2.02 | +0.30 pp | +0.57 |
| 1h | noCC:A3:loose ridge | 63.1% | 52.36% | 50.28% | +5.04 | 0.0000 | +1.12 | +0.11 pp | +0.38 |
| 4h | noCC:A1 ridge | 97.5% | 50.76% | 50.53% | +1.04 | 0.9397 | +1.64 | +0.20 pp | +0.91 |
| 4h | noCC:A2:umap10 trees | 82.3% | 49.84% | 50.36% | -0.86 | 1.0000 | +1.11 | -0.27 pp | -0.36 |
| 4h | noCC:A2:umap10 ridge | 65.6% | 51.80% | 50.18% | +2.28 | 0.1242 | +3.61 | -0.65 pp | -0.89 |
| 4h | noCC:A3:loose trees | 75.0% | 51.99% | 50.28% | +2.41 | 0.1029 | +4.40 | +2.07 pp | +2.53 |
| 4h | noCC:A3:loose ridge | 99.0% | 50.60% | 50.55% | +0.41 | 1.0000 | +0.92 | +0.00 pp | +0.00 |
| 1d | noCC:A1 ridge | 94.2% | 50.44% | 50.38% | +0.10 | 1.0000 | -5.48 | +0.01 pp | +0.02 |
| 1d | noCC:A2:umap10 trees | 75.9% | 53.55% | 50.22% | +2.19 | 0.1420 | +21.06 | +2.36 pp | +1.20 |
| 1d | noCC:A2:umap10 ridge | 83.5% | 51.60% | 50.29% | +0.97 | 0.9397 | +3.37 | +1.17 pp | +0.75 |
| 1d | noCC:A3:loose trees | 62.8% | 54.28% | 50.11% | +2.40 | 0.1029 | +32.96 | +3.76 pp | +1.59 |
| 1d | noCC:A3:loose ridge | 100.0% | 50.43% | 50.43% | n/a | n/a | -8.83 | +0.00 pp | n/a |

noCC: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## CV: CryptoVision alone (20 cells; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | CV:A1 ridge | 10.0 | -0.00048 | 0.13 | 1.0000 | -0.00115 | -0.00075 | 0.00014 | -0.61 bp | -1.46 bp | -0.00042, -0.00187, -0.00188 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00046 | 1.0000 |
| 15m | CV:A2:umap10 trees | (5, 20) | -0.00168 | -1.89 | 1.0000 | -0.00195 | -0.00232 | -0.00092 | -2.12 bp | -3.71 bp | 0.00014, 0.00011, -0.00039 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00168 | 1.0000 |
| 15m | CV:A2:umap10 ridge | 1.0 | -0.00013 | 0.41 | 1.0000 | -0.00135 | -0.00015 | 0.00052 | -1.20 bp | -2.75 bp | -0.00034, -0.00038, -0.00022 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00013 | 1.0000 |
| 15m | CV:A3:loose trees | (5, 20) | -0.00054 | 0.41 | 1.0000 | -0.00058 | -0.00054 | -0.00052 | -0.97 bp | -2.40 bp | -0.00049, 0.00031, -0.00029 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00054 | 1.0000 |
| 15m | CV:A3:loose ridge | 1.0 | -0.00110 | -1.83 | 1.0000 | -0.00144 | -0.00162 | -0.00042 | -2.07 bp | -3.97 bp | -0.00019, -0.00002, -0.00090 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00110 | 1.0000 |
| 1h | CV:A1 ridge | 100.0 | -0.00065 | -1.60 | 1.0000 | -0.00183 | -0.00076 | 0.00004 | -0.81 bp | -1.24 bp | 0.00026, -0.00098, -0.00131 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00088 | 1.0000 |
| 1h | CV:A2:umap10 trees | (3, 20) | -0.00098 | -0.33 | 1.0000 | -0.00360 | -0.00173 | 0.00110 | -0.69 bp | -1.21 bp | 0.00084, -0.00140, -0.00058 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00098 | 1.0000 |
| 1h | CV:A2:umap10 ridge | 1.0 | 0.00000 | 1.06 | 1.0000 | -0.00466 | 0.00050 | 0.00184 | -2.11 bp | -5.41 bp | -0.00148, -0.00131, -0.00035 | no (1_holm, 4_sign) | 1.0 | 0.00000 | 1.0000 |
| 1h | CV:A3:loose trees | (3, 20) | -0.00104 | 0.55 | 1.0000 | 0.00135 | -0.00472 | 0.00148 | -0.48 bp | -1.20 bp | 0.00088, -0.00133, -0.00041 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (3, 20) | -0.00104 | 1.0000 |
| 1h | CV:A3:loose ridge | 1.0 | -0.00176 | -1.13 | 1.0000 | -0.00238 | -0.00202 | -0.00118 | -4.51 bp | -7.65 bp | -0.00064, -0.00149, -0.00189 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00176 | 1.0000 |
| 4h | CV:A1 ridge | 100.0 | -0.00350 | -2.18 | 1.0000 | -0.01082 | -0.00434 | 0.00099 | -4.99 bp | -5.92 bp | 0.00009, -0.00378, -0.00501 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00112 | 1.0000 |
| 4h | CV:A2:umap10 trees | (5, 10) | -0.00157 | -0.15 | 1.0000 | -0.00500 | -0.00182 | 0.00039 | -1.08 bp | -2.30 bp | -0.00137, -0.00605, -0.00526 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00156 | 1.0000 |
| 4h | CV:A2:umap10 ridge | 1.0 | -0.00112 | 0.78 | 1.0000 | -0.02449 | -0.00130 | 0.01079 | 0.87 bp | -2.67 bp | -0.00577, -0.00764, -0.00200 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00112 | 1.0000 |
| 4h | CV:A3:loose trees | (3, 10) | -0.00192 | 0.31 | 1.0000 | -0.00483 | -0.00117 | -0.00118 | 3.55 bp | 2.67 bp | 0.00198, -0.00299, -0.00153 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00192 | 1.0000 |
| 4h | CV:A3:loose ridge | 10.0 | -0.00279 | -2.12 | 1.0000 | -0.00626 | -0.00365 | -0.00022 | -3.61 bp | -4.12 bp | -0.00027, -0.00043, -0.00196 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00032 | 1.0000 |
| 1d | CV:A1 ridge | 100.0 | -0.00549 | -0.55 | 1.0000 | -0.04126 | -0.00255 | 0.00832 | -28.78 bp | -31.49 bp | 0.00545, 0.00563, -0.00388 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 10.0 | -0.00625 | 1.0000 |
| 1d | CV:A2:umap10 trees | (5, 10) | 0.01710 | 2.52 | 0.1159 | 0.00220 | 0.02344 | 0.01796 | 3.04 bp | -0.82 bp | 0.00089, -0.01567, -0.01548 | no (1_holm, 4_sign) | (3, 10) | 0.01404 | 0.2736 |
| 1d | CV:A2:umap10 ridge | 10.0 | 0.01019 | 2.10 | 0.3430 | -0.01974 | 0.02074 | 0.01399 | -2.76 bp | -6.22 bp | -0.00519, -0.00703, -0.00470 | no (1_holm, 4_sign) | 10.0 | 0.01019 | 0.3430 |
| 1d | CV:A3:loose trees | (3, 10) | 0.00148 | 1.04 | 1.0000 | -0.03086 | 0.02230 | -0.00342 | -8.02 bp | -10.68 bp | 0.02043, -0.00353, -0.00639 | no (1_holm, 3_periods, 4_sign, 5_placebo) | (3, 10) | 0.00148 | 1.0000 |
| 1d | CV:A3:loose ridge | 100.0 | -0.01027 | -2.39 | 1.0000 | -0.02794 | -0.01054 | -0.00181 | -20.93 bp | -22.87 bp | -0.00222, 0.00458, -0.00539 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 10.0 | -0.01103 | 1.0000 |

Direction of the calls, CV (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | CV:A1 ridge | 63.4% | 50.90% | 49.93% | +2.34 | 0.1349 | +0.24 | +0.67 pp | +1.34 |
| 15m | CV:A2:umap10 trees | 77.0% | 50.51% | 49.86% | +1.78 | 0.4907 | -0.52 | +0.21 pp | +0.53 |
| 15m | CV:A2:umap10 ridge | 56.7% | 51.90% | 49.97% | +4.53 | 0.0001 | +0.35 | +0.14 pp | +0.40 |
| 15m | CV:A3:loose trees | 78.1% | 51.03% | 49.86% | +3.30 | 0.0082 | +0.45 | +0.73 pp | +1.82 |
| 15m | CV:A3:loose ridge | 61.8% | 51.31% | 49.94% | +3.26 | 0.0091 | -0.18 | -0.45 pp | -1.34 |
| 1h | CV:A1 ridge | 96.3% | 50.18% | 49.84% | +1.46 | 0.8579 | -0.38 | +0.34 pp | +1.48 |
| 1h | CV:A2:umap10 trees | 90.9% | 49.53% | 49.86% | -0.91 | 1.0000 | -0.18 | -0.02 pp | -0.03 |
| 1h | CV:A2:umap10 ridge | 57.0% | 52.43% | 49.98% | +4.31 | 0.0001 | +1.18 | +0.37 pp | +0.81 |
| 1h | CV:A3:loose trees | 78.9% | 49.73% | 49.90% | -0.32 | 1.0000 | +0.25 | +0.18 pp | +0.32 |
| 1h | CV:A3:loose ridge | 65.5% | 50.44% | 49.95% | +0.91 | 1.0000 | -1.36 | -1.61 pp | -3.80 |
| 4h | CV:A1 ridge | 96.9% | 49.31% | 49.24% | +0.22 | 1.0000 | -4.06 | +0.12 pp | +0.38 |
| 4h | CV:A2:umap10 trees | 91.2% | 49.67% | 49.34% | +0.55 | 1.0000 | +0.14 | +0.47 pp | +0.70 |
| 4h | CV:A2:umap10 ridge | 63.3% | 52.83% | 49.79% | +3.25 | 0.0091 | +4.40 | +1.92 pp | +2.22 |
| 4h | CV:A3:loose trees | 80.8% | 50.54% | 49.50% | +1.13 | 1.0000 | +4.43 | +1.59 pp | +1.53 |
| 4h | CV:A3:loose ridge | 99.8% | 49.21% | 49.20% | +0.34 | 1.0000 | -3.09 | +0.01 pp | +0.13 |
| 1d | CV:A1 ridge | 94.6% | 46.95% | 48.68% | -2.43 | 1.0000 | -25.75 | -1.57 pp | -1.92 |
| 1d | CV:A2:umap10 trees | 82.1% | 49.89% | 49.05% | +0.46 | 1.0000 | +7.73 | +1.54 pp | +0.70 |
| 1d | CV:A2:umap10 ridge | 87.9% | 50.21% | 48.88% | +0.97 | 1.0000 | +0.56 | +1.69 pp | +1.10 |
| 1d | CV:A3:loose trees | 76.9% | 50.44% | 49.20% | +0.54 | 1.0000 | -4.81 | +2.47 pp | +0.91 |
| 1d | CV:A3:loose ridge | 100.0% | 48.52% | 48.52% | n/a | n/a | -19.02 | +0.00 pp | n/a |

CV: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## MPvsM: M+ against M (8 cells; both from 2020-09-01; M at the M+ cell's hyper-parameter; Holm over 8; conditions 1–4, no placebo)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | MPX trees | (5, 10) | 0.00035 | 2.93 | 0.0085 | -0.00013 | 0.00083 | 0.00051 | -0.63 bp | -1.76 bp |  | no (4_sign) | (5, 20) | 0.00049 | 0.0150 |
| 15m | MPX ridge | 1.0 | 0.00031 | 3.11 | 0.0057 | 0.00033 | 0.00022 | 0.00048 | -1.11 bp | -2.81 bp |  | no (4_sign) | 1.0 | 0.00031 | 0.0057 |
| 1h | MPX trees | (5, 10) | 0.00014 | 2.66 | 0.0158 | -0.00236 | 0.00257 | 0.00109 | -0.15 bp | -1.48 bp |  | no (4_sign) | (3, 20) | -0.00009 | 0.0244 |
| 1h | MPX ridge | 1.0 | 0.00079 | 3.39 | 0.0028 | 0.00007 | 0.00105 | 0.00191 | -0.54 bp | -3.26 bp |  | no (4_sign) | 1.0 | 0.00079 | 0.0028 |
| 4h | MPX trees | (3, 10) | 0.00154 | 2.49 | 0.0158 | -0.00110 | 0.00531 | -0.00003 | 2.37 bp | 1.52 bp |  | no (3_periods) | (3, 10) | 0.00154 | 0.0198 |
| 4h | MPX ridge | 1.0 | 0.00276 | 3.30 | 0.0034 | -0.00042 | 0.00454 | 0.00632 | 2.97 bp | 0.35 bp |  | **yes** | 1.0 | 0.00276 | 0.0034 |
| 1d | MPX trees | (3, 10) | 0.01401 | 2.58 | 0.0158 | 0.00404 | 0.02339 | 0.01806 | 10.09 bp | 8.49 bp |  | **yes** | (3, 10) | 0.01401 | 0.0198 |
| 1d | MPX ridge | 10.0 | 0.00449 | 1.56 | 0.0597 | 0.00530 | 0.00088 | 0.00896 | 8.36 bp | 8.12 bp |  | no (1_holm) | 10.0 | 0.00449 | 0.0597 |

Direction of the calls, MPvsM (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | MPX trees | 65.6% | 50.95% | 49.94% | +4.01 | 0.0002 | +0.51 | +0.85 pp | +2.84 |
| 15m | MPX ridge | 51.9% | 52.22% | 49.99% | +8.40 | 0.0000 | +0.60 | +0.01 pp | +0.05 |
| 1h | MPX trees | 63.9% | 49.98% | 50.20% | -0.60 | 1.0000 | +1.18 | -0.35 pp | -0.80 |
| 1h | MPX ridge | 54.8% | 51.68% | 50.07% | +4.40 | 0.0000 | +2.19 | -0.41 pp | -1.07 |
| 4h | MPX trees | 72.7% | 50.32% | 50.33% | -0.02 | 1.0000 | +3.22 | +0.06 pp | +0.08 |
| 4h | MPX ridge | 61.5% | 51.14% | 50.17% | +1.54 | 0.2449 | +5.58 | -0.43 pp | -0.59 |
| 1d | MPX trees | 77.0% | 51.51% | 50.88% | +0.46 | 0.9669 | +11.64 | +0.87 pp | +0.56 |
| 1d | MPX ridge | 99.9% | 51.77% | 51.63% | +28.32 | 0.0000 | +8.61 | +0.14 pp | +1.29 |

MPvsM: Holm p ≤ 0.05 in 7 of 8; all conditions met: 4h|MPX|ridge, 1d|MPX|trees; raw p ≤ Bonferroni: 1h|MPX|ridge; A6 record Holm p ≤ 0.05: 7.

## MPplus: M+ + A_k against M+ (28 cells; from 2020-09-01; Holm over 28; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | L30:A1 ridge | 100.0 | -0.00008 | 0.14 | 1.0000 | -0.00007 | -0.00015 | 0.00007 | -0.20 bp | -0.55 bp | 0.00007, -0.00024, -0.00021 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00144 | 1.0000 |
| 15m | L30:A2:umap10 trees | (3, 10) | 0.00021 | 2.18 | 0.3326 | 0.00048 | 0.00004 | -0.00006 | -0.11 bp | -0.53 bp | -0.00010, -0.00037, -0.00013 | no (1_holm, 4_sign) | (5, 10) | 0.00017 | 0.4618 |
| 15m | L30:A3:loose trees | (5, 10) | -0.00008 | 1.00 | 1.0000 | -0.00020 | 0.00007 | -0.00010 | -0.42 bp | -1.35 bp | -0.00002, -0.00032, 0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 10) | -0.00008 | 1.0000 |
| 15m | L30:A3:tight trees | (5, 10) | -0.00016 | 0.48 | 1.0000 | -0.00029 | 0.00008 | -0.00031 | -0.83 bp | -1.73 bp | -0.00025, -0.00019, -0.00026 | no (1_holm, 2_gain, 3_periods, 4_sign) | (5, 10) | -0.00016 | 1.0000 |
| 15m | L30:A2:umap10 ridge | 1.0 | -0.00059 | -0.40 | 1.0000 | -0.00034 | -0.00058 | -0.00121 | -0.78 bp | -2.20 bp | -0.00075, -0.00033, -0.00080 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00059 | 1.0000 |
| 15m | L30:A3:loose ridge | 1.0 | -0.00038 | -0.49 | 1.0000 | -0.00051 | -0.00031 | -0.00023 | -0.89 bp | -2.47 bp | -0.00024, -0.00024, -0.00016 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00038 | 1.0000 |
| 15m | L30:A3:tight ridge | 1.0 | -0.00048 | -1.21 | 1.0000 | -0.00087 | -0.00046 | 0.00038 | -0.93 bp | -2.54 bp | -0.00017, -0.00039, -0.00006 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00048 | 1.0000 |
| 1h | L30:A1 ridge | 100.0 | -0.00030 | 0.21 | 1.0000 | -0.00008 | -0.00094 | 0.00042 | -0.62 bp | -1.56 bp | 0.00022, -0.00117, -0.00082 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00361 | 1.0000 |
| 1h | L30:A2:umap10 trees | (3, 10) | 0.00137 | 3.95 | 0.0011 | 0.00281 | 0.00065 | -0.00048 | 1.19 bp | 0.67 bp | -0.00002, -0.00052, 0.00001 | **yes** | (5, 10) | 0.00123 | 0.0028 |
| 1h | L30:A3:loose trees | (3, 10) | 0.00079 | 3.02 | 0.0340 | 0.00102 | 0.00114 | -0.00038 | 0.86 bp | 0.02 bp | 0.00018, 0.00045, -0.00003 | **yes** | (5, 10) | 0.00065 | 0.0660 |
| 1h | L30:A3:tight trees | (3, 20) | 0.00074 | 2.80 | 0.0634 | 0.00126 | 0.00084 | -0.00058 | 0.22 bp | -1.10 bp | 0.00055, 0.00046, 0.00108 | no (1_holm, 4_sign, 5_placebo) | (5, 10) | -0.00036 | 1.0000 |
| 1h | L30:A2:umap10 ridge | 1.0 | -0.00235 | -0.30 | 1.0000 | -0.00069 | -0.00281 | -0.00514 | 0.07 bp | -2.27 bp | -0.00318, -0.00134, -0.00298 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00235 | 1.0000 |
| 1h | L30:A3:loose ridge | 10.0 | -0.00009 | -0.17 | 1.0000 | 0.00008 | -0.00037 | 0.00003 | -0.99 bp | -2.11 bp | 0.00003, 0.00001, -0.00004 | no (1_holm, 2_gain, 4_sign, 5_placebo) | 1.0 | -0.00196 | 1.0000 |
| 1h | L30:A3:tight ridge | 1.0 | -0.00155 | -1.37 | 1.0000 | -0.00288 | -0.00138 | 0.00111 | -0.20 bp | -2.90 bp | -0.00096, -0.00127, 0.00019 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00155 | 1.0000 |
| 4h | L30:A1 ridge | 1000.0 | -0.00000 | 0.15 | 1.0000 | 0.00025 | -0.00050 | 0.00038 | 1.26 bp | 1.06 bp | -0.00002, -0.00046, -0.00023 | no (1_holm, 2_gain) | 1.0 | -0.00463 | 1.0000 |
| 4h | L30:A2:umap10 trees | (3, 10) | -0.00171 | 1.31 | 1.0000 | 0.00094 | -0.00435 | -0.00250 | 1.04 bp | 0.29 bp | -0.00385, -0.00112, 0.00038 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00171 | 1.0000 |
| 4h | L30:A3:loose trees | (5, 10) | -0.00226 | 1.15 | 1.0000 | -0.00139 | -0.00168 | -0.00525 | 2.18 bp | 0.74 bp | -0.00305, 0.00144, 0.00032 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00373 | 1.0000 |
| 4h | L30:A3:tight trees | (3, 10) | -0.00053 | 1.53 | 1.0000 | 0.00173 | -0.00136 | -0.00390 | 3.80 bp | 2.46 bp | -0.00132, 0.00007, 0.00263 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00053 | 1.0000 |
| 4h | L30:A2:umap10 ridge | 10.0 | 0.00178 | 2.30 | 0.2595 | 0.00314 | -0.00001 | 0.00217 | 3.68 bp | 2.46 bp | -0.00188, -0.00021, -0.00131 | no (1_holm) | 1.0 | -0.00014 | 0.3344 |
| 4h | L30:A3:loose ridge | 10.0 | -0.00041 | -0.26 | 1.0000 | 0.00047 | -0.00172 | 0.00014 | 0.03 bp | -0.71 bp | 0.00024, -0.00003, -0.00019 | no (1_holm, 2_gain, 4_sign, 5_placebo) | 1.0 | -0.00233 | 1.0000 |
| 4h | L30:A3:tight ridge | 10.0 | -0.00031 | -0.14 | 1.0000 | 0.00003 | -0.00148 | 0.00116 | 0.75 bp | 0.05 bp | -0.00014, 0.00026, -0.00028 | no (1_holm, 2_gain, 5_placebo) | 1.0 | -0.00223 | 1.0000 |
| 1d | L30:A1 ridge | 1000.0 | 0.00160 | 1.46 | 1.0000 | 0.00081 | 0.00181 | 0.00280 | 6.39 bp | 5.92 bp | -0.00001, -0.00046, -0.00032 | no (1_holm) | 10.0 | -0.00531 | 1.0000 |
| 1d | L30:A2:umap10 trees | (3, 10) | -0.00860 | 0.04 | 1.0000 | -0.00372 | -0.01275 | -0.01132 | 0.48 bp | -0.87 bp | -0.01155, -0.00317, -0.00429 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00860 | 1.0000 |
| 1d | L30:A3:loose trees | (3, 10) | -0.02484 | -0.77 | 1.0000 | -0.01187 | -0.04098 | -0.02375 | -3.97 bp | -5.89 bp | -0.01680, -0.01762, -0.00210 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.02484 | 1.0000 |
| 1d | L30:A3:tight trees | (3, 10) | -0.00444 | 1.30 | 1.0000 | 0.00451 | -0.00052 | -0.02824 | 12.10 bp | 9.95 bp | -0.00514, -0.02007, 0.00029 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00444 | 1.0000 |
| 1d | L30:A2:umap10 ridge | 10.0 | 0.01336 | 3.00 | 0.0356 | 0.01491 | 0.01070 | 0.01468 | 19.07 bp | 17.41 bp | -0.01084, 0.00408, -0.00247 | **yes** | 10.0 | 0.01336 | 0.0369 |
| 1d | L30:A3:loose ridge | 10.0 | -0.00244 | -0.46 | 1.0000 | 0.00169 | -0.00931 | 0.00071 | -9.18 bp | -9.99 bp | -0.00351, -0.00258, 0.00037 | no (1_holm, 2_gain, 4_sign, 5_placebo) | 10.0 | -0.00244 | 1.0000 |
| 1d | L30:A3:tight ridge | 10.0 | -0.00188 | -0.20 | 1.0000 | 0.00353 | -0.01108 | 0.00260 | -2.68 bp | -3.48 bp | -0.00339, -0.00188, -0.00088 | no (1_holm, 2_gain, 4_sign, 5_placebo) | 10.0 | -0.00188 | 1.0000 |

Direction of the calls, MPplus (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L30:A1 ridge | 78.9% | 50.28% | 49.87% | +1.89 | 0.4719 | +0.16 | +0.51 pp | +2.07 |
| 15m | L30:A2:umap10 trees | 76.7% | 50.39% | 49.88% | +2.27 | 0.2308 | +0.32 | -0.37 pp | -1.42 |
| 15m | L30:A3:loose trees | 55.6% | 50.90% | 49.97% | +3.47 | 0.0054 | +0.52 | -0.02 pp | -0.08 |
| 15m | L30:A3:tight trees | 65.3% | 50.37% | 49.93% | +1.71 | 0.6078 | +0.07 | -0.55 pp | -2.39 |
| 15m | L30:A2:umap10 ridge | 51.4% | 51.93% | 49.99% | +7.24 | 0.0000 | +0.64 | -0.23 pp | -1.10 |
| 15m | L30:A3:loose ridge | 49.1% | 52.08% | 50.00% | +7.74 | 0.0000 | +0.70 | -0.08 pp | -0.43 |
| 15m | L30:A3:tight ridge | 47.9% | 52.18% | 50.01% | +8.10 | 0.0000 | +0.67 | +0.01 pp | +0.08 |
| 1h | L30:A1 ridge | 78.8% | 51.11% | 50.41% | +2.17 | 0.2686 | +0.32 | +0.40 pp | +1.10 |
| 1h | L30:A2:umap10 trees | 75.1% | 50.90% | 50.36% | +1.56 | 0.7160 | +1.71 | +0.31 pp | +0.93 |
| 1h | L30:A3:loose trees | 63.4% | 50.87% | 50.19% | +1.75 | 0.6020 | +1.70 | +0.28 pp | +0.75 |
| 1h | L30:A3:tight trees | 55.4% | 50.70% | 50.08% | +1.60 | 0.7160 | +1.55 | +0.22 pp | +0.66 |
| 1h | L30:A2:umap10 ridge | 52.9% | 51.88% | 50.04% | +4.85 | 0.0000 | +2.42 | +0.18 pp | +0.64 |
| 1h | L30:A3:loose ridge | 87.8% | 51.03% | 50.53% | +2.02 | 0.3696 | +0.12 | -0.02 pp | -0.13 |
| 1h | L30:A3:tight ridge | 50.2% | 51.67% | 50.00% | +4.47 | 0.0001 | +2.50 | -0.04 pp | -0.15 |
| 4h | L30:A1 ridge | 100.0% | 50.85% | 50.85% | n/a | n/a | +1.46 | +0.00 pp | n/a |
| 4h | L30:A2:umap10 trees | 83.6% | 50.56% | 50.57% | -0.02 | 1.0000 | +1.79 | +0.20 pp | +0.34 |
| 4h | L30:A3:loose trees | 73.3% | 50.68% | 50.39% | +0.45 | 1.0000 | +3.61 | +0.12 pp | +0.20 |
| 4h | L30:A3:tight trees | 72.3% | 50.72% | 50.38% | +0.55 | 1.0000 | +5.14 | +0.36 pp | +0.61 |
| 4h | L30:A2:umap10 ridge | 81.3% | 51.73% | 50.53% | +2.21 | 0.2564 | +4.91 | +0.73 pp | +1.32 |
| 4h | L30:A3:loose ridge | 93.0% | 50.70% | 50.73% | -0.09 | 1.0000 | +0.77 | -0.29 pp | -1.04 |
| 4h | L30:A3:tight ridge | 93.7% | 50.93% | 50.74% | +0.59 | 1.0000 | +1.45 | -0.07 pp | -0.24 |
| 1d | L30:A1 ridge | 100.0% | 51.58% | 51.58% | n/a | n/a | +6.77 | +0.00 pp | n/a |
| 1d | L30:A2:umap10 trees | 83.9% | 50.70% | 51.07% | -0.31 | 1.0000 | +1.66 | -0.90 pp | -0.83 |
| 1d | L30:A3:loose trees | 80.1% | 50.27% | 50.95% | -0.53 | 1.0000 | -2.13 | -1.33 pp | -1.06 |
| 1d | L30:A3:tight trees | 73.4% | 51.55% | 50.74% | +0.59 | 1.0000 | +14.27 | -0.05 pp | -0.04 |
| 1d | L30:A2:umap10 ridge | 80.0% | 52.56% | 50.95% | +1.25 | 1.0000 | +20.65 | +0.86 pp | +0.58 |
| 1d | L30:A3:loose ridge | 96.4% | 50.70% | 51.46% | -1.38 | 1.0000 | -8.48 | -0.99 pp | -1.68 |
| 1d | L30:A3:tight ridge | 96.5% | 51.01% | 51.47% | -0.89 | 1.0000 | -2.03 | -0.69 pp | -1.29 |

MPplus: Holm p ≤ 0.05 in 3 of 28; all conditions met: 1h|L30:A2:umap10|trees, 1h|L30:A3:loose|trees, 1d|L30:A2:umap10|ridge; raw p ≤ Bonferroni: 1h|L30:A2:umap10|trees; A6 record Holm p ≤ 0.05: 2.

