# Crypto headline geometry: lock-2 DRY RUN on the development window (not evidence)

Window scored: 2021-01-01 – 2021-12-31 23:59:59; training from {'M': '2020-01-01 00:00:00+00:00', 'M9': '2020-09-01 00:00:00+00:00', 'MP': '2020-09-01 00:00:00+00:00'}; θ 0.94; placebo shifts (26, 52, 78) weeks. Code sha256 7a43ce64fc87.

Quality gate: FAILED: noCC 15m|noCC:A1|ridge: a forecast is missing on a scored row; noCC 15m|noCC:A2:umap10|trees: a forecast is missing on a scored row; noCC 15m|noCC:A2:umap10|ridge: a forecast is missing on a scored row; noCC 15m|noCC:A3:loose|trees: a forecast is missing on a scored row; noCC 15m|noCC:A3:loose|ridge: a forecast is missing on a scored row; noCC 1h|noCC:A1|ridge: a forecast is missing on a scored row; noCC 1h|noCC:A2:umap10|trees: a forecast is missing on a scored row; noCC 1h|noCC:A2:umap10|ridge: a forecast is missing on a scored row; noCC 1h|noCC:A3:loose|trees: a forecast is missing on a scored row; noCC 1h|noCC:A3:loose|ridge: a forecast is missing on a scored row; noCC 4h|noCC:A1|ridge: a forecast is missing on a scored row; noCC 4h|noCC:A2:umap10|trees: a forecast is missing on a scored row; noCC 4h|noCC:A2:umap10|ridge: a forecast is missing on a scored row; noCC 4h|noCC:A3:loose|trees: a forecast is missing on a scored row; noCC 4h|noCC:A3:loose|ridge: a forecast is missing on a scored row; noCC 1d|noCC:A1|ridge: a forecast is missing on a scored row; noCC 1d|noCC:A2:umap10|trees: a forecast is missing on a scored row; noCC 1d|noCC:A2:umap10|ridge: a forecast is missing on a scored row; noCC 1d|noCC:A3:loose|trees: a forecast is missing on a scored row; noCC 1d|noCC:A3:loose|ridge: a forecast is missing on a scored row; CV 15m|CV:A1|ridge: a forecast is missing on a scored row; CV 15m|CV:A2:umap10|trees: a forecast is missing on a scored row; CV 15m|CV:A2:umap10|ridge: a forecast is missing on a scored row; CV 15m|CV:A3:loose|trees: a forecast is missing on a scored row; CV 15m|CV:A3:loose|ridge: a forecast is missing on a scored row; CV 1h|CV:A1|ridge: a forecast is missing on a scored row; CV 1h|CV:A2:umap10|trees: a forecast is missing on a scored row; CV 1h|CV:A2:umap10|ridge: a forecast is missing on a scored row; CV 1h|CV:A3:loose|trees: a forecast is missing on a scored row; CV 1h|CV:A3:loose|ridge: a forecast is missing on a scored row; CV 4h|CV:A1|ridge: a forecast is missing on a scored row; CV 4h|CV:A2:umap10|trees: a forecast is missing on a scored row; CV 4h|CV:A2:umap10|ridge: a forecast is missing on a scored row; CV 4h|CV:A3:loose|trees: a forecast is missing on a scored row; CV 4h|CV:A3:loose|ridge: a forecast is missing on a scored row; CV 1d|CV:A1|ridge: a forecast is missing on a scored row; CV 1d|CV:A2:umap10|trees: a forecast is missing on a scored row; CV 1d|CV:A2:umap10|ridge: a forecast is missing on a scored row; CV 1d|CV:A3:loose|trees: a forecast is missing on a scored row; CV 1d|CV:A3:loose|ridge: a forecast is missing on a scored row

7 families, 124 tests; Holm within each family. Bonferroni over all 124 (diagnostic): p ≤ 0.000403. Decision comparison (A8): each cell against its benchmark fitted with the cell's own hyper-parameter. The A6 comparison (the benchmark at its own choice) is a record and decides nothing.

Kept headlines by year (scored window): L30 2021: 34,560; L15 2021: 34,560; L60 2021: 34,559; noCC 2021: 23,315; CV 2021: 15,555; W30 2021: 34,560

Rows per family and horizon (target, benchmark features and every representation defined):

| family | 15m | 1h | 4h | 1d |
|---|---:|---:|---:|---:|
| L15 | 34,692 of 35,039 | 34,674 of 35,039 | 34,590 of 35,039 | 34,030 of 35,039 |
| L60 | 34,692 of 35,039 | 34,674 of 35,039 | 34,590 of 35,039 | 34,030 of 35,039 |
| W30 | 34,692 of 35,039 | 34,674 of 35,039 | 34,590 of 35,039 | 34,030 of 35,039 |
| noCC | 34,692 of 35,039 | 34,674 of 35,039 | 34,590 of 35,039 | 34,030 of 35,039 |
| CV | 34,692 of 35,039 | 34,674 of 35,039 | 34,590 of 35,039 | 34,030 of 35,039 |
| MPvsM | 34,404 of 35,039 | 34,389 of 35,039 | 34,317 of 35,039 | 33,837 of 35,039 |
| MPplus | 34,404 of 35,039 | 34,389 of 35,039 | 34,317 of 35,039 | 33,837 of 35,039 |

## L15: L = 15 min (20 cells; M + A_k against M at the cell's hyper-parameter; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | L15:A1 ridge | 10.0 | -0.00031 | 0.87 | 1.0000 | -0.00033 | 0.00012 | -0.00115 | -0.69 bp | -1.64 bp | -0.00028, -0.00077, -0.00054 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00107 | 1.0000 |
| 15m | L15:A2:umap10 trees | (5, 20) | -0.00077 | -1.04 | 1.0000 | -0.00108 | -0.00047 | -0.00063 | -1.12 bp | -2.40 bp | -0.00056, -0.00055, -0.00037 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00077 | 1.0000 |
| 15m | L15:A2:umap10 ridge | 1.0 | -0.00008 | 0.37 | 1.0000 | -0.00011 | 0.00009 | -0.00037 | -0.97 bp | -2.47 bp | -0.00017, -0.00005, -0.00019 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00008 | 1.0000 |
| 15m | L15:A3:loose trees | (5, 20) | -0.00043 | 0.02 | 1.0000 | -0.00079 | -0.00034 | 0.00022 | -1.49 bp | -3.39 bp | -0.00065, -0.00017, -0.00035 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00043 | 1.0000 |
| 15m | L15:A3:loose ridge | 1.0 | -0.00026 | -1.45 | 1.0000 | -0.00030 | -0.00017 | -0.00033 | -1.53 bp | -3.10 bp | 0.00014, 0.00007, 0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00026 | 1.0000 |
| 1h | L15:A1 ridge | 100.0 | 0.00002 | 0.91 | 1.0000 | 0.00033 | 0.00009 | -0.00082 | -1.39 bp | -2.27 bp | 0.00011, 0.00011, -0.00027 | no (1_holm, 4_sign, 5_placebo) | 1.0 | -0.00217 | 1.0000 |
| 1h | L15:A2:umap10 trees | (3, 20) | -0.00124 | -0.41 | 1.0000 | -0.00277 | 0.00071 | -0.00163 | -0.41 bp | -1.00 bp | -0.00059, -0.00106, -0.00042 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00124 | 1.0000 |
| 1h | L15:A2:umap10 ridge | 1.0 | -0.00011 | 0.90 | 1.0000 | -0.00025 | 0.00068 | -0.00135 | -2.35 bp | -5.62 bp | -0.00126, -0.00112, -0.00078 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00011 | 1.0000 |
| 1h | L15:A3:loose trees | (3, 20) | -0.00024 | 0.56 | 1.0000 | -0.00060 | 0.00023 | -0.00036 | -0.33 bp | -1.99 bp | -0.00013, 0.00046, 0.00040 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00024 | 1.0000 |
| 1h | L15:A3:loose ridge | 1.0 | -0.00098 | -1.93 | 1.0000 | -0.00108 | -0.00068 | -0.00135 | -2.55 bp | -5.87 bp | 0.00047, 0.00022, 0.00013 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00098 | 1.0000 |
| 4h | L15:A1 ridge | 100.0 | 0.00001 | 0.85 | 1.0000 | 0.00078 | 0.00065 | -0.00295 | -1.68 bp | -2.90 bp | 0.00072, -0.00080, -0.00144 | no (1_holm, 4_sign, 5_placebo) | 1.0 | -0.00266 | 1.0000 |
| 4h | L15:A2:umap10 trees | (5, 10) | -0.00079 | 0.99 | 1.0000 | -0.00285 | 0.00162 | -0.00102 | 1.14 bp | 0.14 bp | -0.00007, -0.00238, -0.00191 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00104 | 1.0000 |
| 4h | L15:A2:umap10 ridge | 1.0 | -0.00069 | 0.94 | 1.0000 | -0.00006 | 0.00143 | -0.00625 | 0.89 bp | -2.36 bp | -0.00090, -0.00395, -0.00263 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00069 | 1.0000 |
| 4h | L15:A3:loose trees | (3, 10) | 0.00078 | 1.36 | 1.0000 | 0.00041 | 0.00264 | -0.00210 | 0.95 bp | -0.06 bp | 0.00074, 0.00082, 0.00223 | no (1_holm, 4_sign, 5_placebo) | (3, 10) | 0.00078 | 1.0000 |
| 4h | L15:A3:loose ridge | 10.0 | -0.00080 | -2.15 | 1.0000 | -0.00065 | -0.00074 | -0.00126 | 0.57 bp | 0.36 bp | 0.00071, 0.00007, 0.00020 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00249 | 1.0000 |
| 1d | L15:A1 ridge | 100.0 | 0.00176 | 1.04 | 1.0000 | 0.00232 | 0.00825 | -0.01038 | -3.62 bp | -5.32 bp | 0.00376, -0.00071, -0.00522 | no (1_holm, 4_sign, 5_placebo) | 10.0 | 0.00137 | 1.0000 |
| 1d | L15:A2:umap10 trees | (5, 10) | 0.00268 | 1.64 | 1.0000 | 0.00711 | -0.00087 | -0.00011 | -5.64 bp | -7.25 bp | -0.00520, -0.00529, -0.00660 | no (1_holm, 3_periods, 4_sign) | (3, 10) | 0.00228 | 1.0000 |
| 1d | L15:A2:umap10 ridge | 10.0 | 0.00067 | 0.63 | 1.0000 | 0.00141 | -0.00062 | 0.00137 | -0.03 bp | -0.72 bp | -0.00349, -0.00626, -0.00296 | no (1_holm, 4_sign) | 10.0 | 0.00067 | 1.0000 |
| 1d | L15:A3:loose trees | (3, 10) | 0.00468 | 1.38 | 1.0000 | 0.02025 | -0.00138 | -0.01607 | 7.09 bp | 5.45 bp | 0.00036, 0.00318, 0.01433 | no (1_holm, 3_periods, 5_placebo) | (3, 10) | 0.00468 | 1.0000 |
| 1d | L15:A3:loose ridge | 100.0 | -0.00005 | -0.31 | 1.0000 | 0.00013 | -0.00041 | 0.00017 | 8.42 bp | 8.23 bp | 0.00031, 0.00007, 0.00026 | no (1_holm, 2_gain, 5_placebo) | 10.0 | -0.00045 | 1.0000 |

Direction of the calls, L15 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L15:A1 ridge | 61.4% | 50.37% | 49.95% | +1.63 | 0.6201 | +0.26 | -0.14 pp | -0.43 |
| 15m | L15:A2:umap10 trees | 81.1% | 50.38% | 49.87% | +2.43 | 0.0994 | +0.16 | +0.16 pp | +0.66 |
| 15m | L15:A2:umap10 ridge | 59.3% | 52.24% | 49.96% | +8.75 | 0.0000 | +0.52 | -0.14 pp | -0.73 |
| 15m | L15:A3:loose trees | 64.9% | 50.90% | 49.94% | +3.79 | 0.0011 | +0.40 | +0.68 pp | +2.40 |
| 15m | L15:A3:loose ridge | 61.8% | 52.00% | 49.95% | +8.00 | 0.0000 | +0.04 | -0.38 pp | -2.15 |
| 1h | L15:A1 ridge | 86.2% | 50.03% | 50.51% | -1.83 | 1.0000 | -0.51 | -0.68 pp | -2.39 |
| 1h | L15:A2:umap10 trees | 89.2% | 50.40% | 50.55% | -0.64 | 1.0000 | +0.18 | -0.05 pp | -0.16 |
| 1h | L15:A2:umap10 ridge | 59.8% | 52.18% | 50.14% | +5.83 | 0.0000 | +0.92 | +0.06 pp | +0.25 |
| 1h | L15:A3:loose trees | 69.9% | 50.55% | 50.28% | +0.77 | 1.0000 | +1.32 | +0.11 pp | +0.28 |
| 1h | L15:A3:loose ridge | 63.3% | 51.91% | 50.19% | +5.07 | 0.0000 | +0.77 | -0.21 pp | -0.94 |
| 4h | L15:A1 ridge | 86.3% | 50.32% | 50.50% | -0.41 | 1.0000 | -0.46 | -0.37 pp | -0.76 |
| 4h | L15:A2:umap10 trees | 85.1% | 50.85% | 50.48% | +0.75 | 1.0000 | +2.14 | +1.18 pp | +1.95 |
| 4h | L15:A2:umap10 ridge | 62.7% | 52.21% | 50.18% | +3.46 | 0.0038 | +4.14 | +0.01 pp | +0.02 |
| 4h | L15:A3:loose trees | 86.2% | 50.77% | 50.50% | +0.56 | 1.0000 | +1.95 | +0.67 pp | +1.34 |
| 4h | L15:A3:loose ridge | 99.1% | 50.55% | 50.68% | -1.49 | 1.0000 | +0.78 | -0.12 pp | -1.51 |
| 1d | L15:A1 ridge | 82.7% | 50.42% | 51.11% | -0.60 | 1.0000 | -1.93 | -1.27 pp | -0.96 |
| 1d | L15:A2:umap10 trees | 88.3% | 49.75% | 51.30% | -1.78 | 1.0000 | -3.98 | -0.28 pp | -0.19 |
| 1d | L15:A2:umap10 ridge | 96.6% | 50.54% | 51.58% | -2.64 | 1.0000 | +0.65 | -1.15 pp | -2.45 |
| 1d | L15:A3:loose trees | 88.2% | 50.54% | 51.29% | -0.85 | 1.0000 | +8.73 | -0.39 pp | -0.35 |
| 1d | L15:A3:loose ridge | 100.0% | 51.69% | 51.69% | n/a | n/a | +8.60 | +0.00 pp | n/a |

L15: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## L60: L = 60 min (20 cells; as L15)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | L60:A1 ridge | 10.0 | -0.00031 | 0.85 | 1.0000 | -0.00006 | -0.00036 | -0.00078 | -0.56 bp | -1.49 bp | -0.00038, -0.00073, -0.00051 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00107 | 1.0000 |
| 15m | L60:A2:umap10 trees | (5, 20) | -0.00072 | -0.46 | 1.0000 | -0.00077 | -0.00095 | -0.00012 | -1.11 bp | -2.56 bp | -0.00060, -0.00038, -0.00050 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00072 | 1.0000 |
| 15m | L60:A2:umap10 ridge | 1.0 | -0.00007 | 0.57 | 1.0000 | -0.00012 | 0.00017 | -0.00043 | -1.08 bp | -2.57 bp | -0.00026, -0.00041, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00007 | 1.0000 |
| 15m | L60:A3:loose trees | (5, 20) | -0.00074 | -0.79 | 1.0000 | -0.00132 | -0.00034 | -0.00024 | -1.72 bp | -3.61 bp | -0.00043, -0.00045, -0.00018 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00074 | 1.0000 |
| 15m | L60:A3:loose ridge | 1.0 | -0.00019 | -0.70 | 1.0000 | -0.00010 | -0.00025 | -0.00032 | -1.61 bp | -3.15 bp | -0.00008, -0.00009, -0.00002 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00019 | 1.0000 |
| 1h | L60:A1 ridge | 100.0 | 0.00001 | 0.93 | 1.0000 | 0.00033 | 0.00005 | -0.00079 | -1.25 bp | -2.22 bp | 0.00008, -0.00007, -0.00033 | no (1_holm, 4_sign, 5_placebo) | 1.0 | -0.00218 | 1.0000 |
| 1h | L60:A2:umap10 trees | (3, 20) | -0.00041 | 0.56 | 1.0000 | -0.00155 | 0.00094 | -0.00050 | 0.14 bp | -0.62 bp | -0.00016, -0.00064, -0.00037 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00041 | 1.0000 |
| 1h | L60:A2:umap10 ridge | 1.0 | -0.00019 | 0.93 | 1.0000 | -0.00023 | 0.00081 | -0.00203 | -2.32 bp | -5.61 bp | -0.00074, -0.00178, -0.00090 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00019 | 1.0000 |
| 1h | L60:A3:loose trees | (3, 20) | -0.00155 | 0.16 | 1.0000 | -0.00425 | 0.00094 | -0.00043 | -0.48 bp | -1.38 bp | 0.00029, 0.00041, 0.00001 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00155 | 1.0000 |
| 1h | L60:A3:loose ridge | 1.0 | -0.00095 | -1.29 | 1.0000 | -0.00074 | -0.00108 | -0.00118 | -2.84 bp | -6.15 bp | -0.00029, -0.00041, -0.00014 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00095 | 1.0000 |
| 4h | L60:A1 ridge | 100.0 | 0.00003 | 0.86 | 1.0000 | 0.00071 | 0.00075 | -0.00285 | -1.05 bp | -2.28 bp | 0.00087, -0.00099, -0.00130 | no (1_holm, 4_sign, 5_placebo) | 1.0 | -0.00263 | 1.0000 |
| 4h | L60:A2:umap10 trees | (5, 10) | -0.00133 | 0.83 | 1.0000 | -0.00094 | -0.00084 | -0.00315 | 0.68 bp | -0.36 bp | -0.00129, -0.00205, -0.00002 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00158 | 1.0000 |
| 4h | L60:A2:umap10 ridge | 1.0 | -0.00082 | 0.87 | 1.0000 | -0.00021 | 0.00093 | -0.00560 | 0.07 bp | -3.26 bp | -0.00010, -0.00406, -0.00258 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00082 | 1.0000 |
| 4h | L60:A3:loose trees | (3, 10) | -0.00403 | 0.38 | 1.0000 | -0.00646 | -0.00191 | -0.00290 | -0.79 bp | -1.63 bp | 0.00146, 0.00271, 0.00147 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.00403 | 1.0000 |
| 4h | L60:A3:loose ridge | 10.0 | -0.00059 | -1.47 | 1.0000 | -0.00039 | -0.00075 | -0.00071 | 0.46 bp | 0.27 bp | 0.00051, 0.00007, 0.00018 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00228 | 1.0000 |
| 1d | L60:A1 ridge | 100.0 | 0.00180 | 1.05 | 1.0000 | 0.00222 | 0.00832 | -0.01010 | -4.08 bp | -5.76 bp | 0.00341, -0.00086, -0.00548 | no (1_holm, 4_sign, 5_placebo) | 10.0 | 0.00141 | 1.0000 |
| 1d | L60:A2:umap10 trees | (5, 10) | 0.00030 | 1.43 | 1.0000 | 0.00601 | -0.00742 | 0.00199 | -1.51 bp | -3.00 bp | -0.01103, -0.00096, -0.00473 | no (1_holm, 4_sign) | (3, 10) | -0.00011 | 1.0000 |
| 1d | L60:A2:umap10 ridge | 10.0 | 0.00086 | 0.70 | 1.0000 | 0.00136 | -0.00005 | 0.00141 | -1.02 bp | -1.78 bp | -0.00398, -0.00647, -0.00307 | no (1_holm, 4_sign) | 10.0 | 0.00086 | 1.0000 |
| 1d | L60:A3:loose trees | (3, 10) | -0.02124 | -0.14 | 1.0000 | -0.03770 | -0.01076 | -0.00621 | -8.79 bp | -10.61 bp | -0.00033, 0.00560, 0.01286 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.02124 | 1.0000 |
| 1d | L60:A3:loose ridge | 100.0 | -0.00006 | -0.36 | 1.0000 | 0.00004 | -0.00015 | -0.00010 | 8.42 bp | 8.23 bp | 0.00013, 0.00012, 0.00047 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 10.0 | -0.00045 | 1.0000 |

Direction of the calls, L60 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L60:A1 ridge | 63.5% | 50.87% | 49.94% | +3.66 | 0.0018 | +0.38 | +0.36 pp | +1.17 |
| 15m | L60:A2:umap10 trees | 78.6% | 50.82% | 49.88% | +4.34 | 0.0001 | +0.34 | +0.61 pp | +2.37 |
| 15m | L60:A2:umap10 ridge | 58.1% | 52.15% | 49.97% | +8.41 | 0.0000 | +0.42 | -0.22 pp | -1.11 |
| 15m | L60:A3:loose trees | 65.2% | 50.84% | 49.94% | +3.58 | 0.0022 | +0.17 | +0.62 pp | +2.17 |
| 15m | L60:A3:loose ridge | 61.6% | 51.83% | 49.95% | +7.33 | 0.0000 | -0.07 | -0.55 pp | -2.87 |
| 1h | L60:A1 ridge | 84.5% | 50.27% | 50.49% | -0.81 | 1.0000 | -0.28 | -0.44 pp | -1.48 |
| 1h | L60:A2:umap10 trees | 84.7% | 50.46% | 50.49% | -0.10 | 1.0000 | +0.90 | +0.02 pp | +0.05 |
| 1h | L60:A2:umap10 ridge | 57.6% | 52.01% | 50.11% | +5.38 | 0.0000 | +0.96 | -0.11 pp | -0.40 |
| 1h | L60:A3:loose trees | 77.7% | 49.93% | 50.39% | -1.40 | 1.0000 | +0.41 | -0.51 pp | -1.49 |
| 1h | L60:A3:loose ridge | 63.3% | 51.66% | 50.19% | +4.35 | 0.0001 | +0.47 | -0.45 pp | -1.89 |
| 4h | L60:A1 ridge | 86.2% | 50.56% | 50.50% | +0.13 | 1.0000 | +0.18 | -0.13 pp | -0.27 |
| 4h | L60:A2:umap10 trees | 84.7% | 50.98% | 50.48% | +1.01 | 1.0000 | +1.72 | +1.31 pp | +2.21 |
| 4h | L60:A2:umap10 ridge | 61.0% | 51.94% | 50.15% | +3.00 | 0.0164 | +3.39 | -0.27 pp | -0.46 |
| 4h | L60:A3:loose trees | 89.8% | 49.99% | 50.55% | -1.31 | 1.0000 | +0.06 | -0.10 pp | -0.21 |
| 4h | L60:A3:loose ridge | 99.2% | 50.54% | 50.68% | -1.76 | 1.0000 | +0.65 | -0.13 pp | -1.69 |
| 1d | L60:A1 ridge | 82.4% | 50.36% | 51.09% | -0.64 | 1.0000 | -2.42 | -1.33 pp | -0.99 |
| 1d | L60:A2:umap10 trees | 90.3% | 50.24% | 51.36% | -1.47 | 1.0000 | +0.02 | +0.22 pp | +0.16 |
| 1d | L60:A2:umap10 ridge | 96.1% | 50.36% | 51.56% | -2.83 | 1.0000 | -0.26 | -1.33 pp | -2.60 |
| 1d | L60:A3:loose trees | 86.9% | 50.75% | 51.25% | -0.54 | 1.0000 | -6.93 | -0.18 pp | -0.15 |
| 1d | L60:A3:loose ridge | 100.0% | 51.69% | 51.69% | n/a | n/a | +8.60 | +0.00 pp | n/a |

L60: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## W30: A3-loose with W = 30 days (8 cells; Holm over 8; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | W30:A3:loose trees | (3, 20) | -0.00017 | 0.22 | 1.0000 | -0.00028 | -0.00031 | 0.00038 | -0.58 bp | -1.34 bp | -0.00027, 0.00010, 0.00007 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00053 | 1.0000 |
| 15m | W30:A3:loose ridge | 1.0 | -0.00019 | -0.62 | 1.0000 | -0.00020 | -0.00015 | -0.00024 | -1.28 bp | -2.79 bp | -0.00010, -0.00010, -0.00000 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00019 | 1.0000 |
| 1h | W30:A3:loose trees | (3, 50) | -0.00031 | 1.49 | 0.4118 | -0.00264 | 0.00294 | -0.00146 | -0.96 bp | -2.39 bp | 0.00080, 0.00120, 0.00164 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00056 | 0.5618 |
| 1h | W30:A3:loose ridge | 1.0 | -0.00097 | -1.14 | 1.0000 | -0.00110 | -0.00074 | -0.00114 | -2.82 bp | -6.01 bp | -0.00063, -0.00043, -0.00001 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00097 | 1.0000 |
| 4h | W30:A3:loose trees | (3, 20) | 0.00599 | 3.34 | 0.0034 | 0.00914 | 0.00633 | -0.00152 | 4.71 bp | 3.43 bp | -0.00024, 0.00018, 0.00313 | **yes** | (3, 10) | 0.00506 | 0.0077 |
| 4h | W30:A3:loose ridge | 10.0 | -0.00066 | -1.38 | 1.0000 | -0.00077 | -0.00047 | -0.00079 | 0.71 bp | 0.43 bp | -0.00028, -0.00007, 0.00035 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00235 | 1.0000 |
| 1d | W30:A3:loose trees | (3, 10) | 0.00679 | 1.97 | 0.1727 | 0.01405 | 0.00835 | -0.01033 | 14.38 bp | 13.37 bp | 0.00080, -0.00386, 0.00562 | no (1_holm) | (3, 10) | 0.00679 | 0.1727 |
| 1d | W30:A3:loose ridge | 100000.0 | -0.00000 | -0.51 | 1.0000 | 0.00000 | -0.00000 | -0.00000 | 8.42 bp | 8.23 bp | -0.00000, 0.00000, 0.00000 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 10.0 | -0.00046 | 1.0000 |

Direction of the calls, W30 (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | W30:A3:loose trees | 81.2% | 50.20% | 49.87% | +1.58 | 0.2828 | +0.17 | +0.45 pp | +1.99 |
| 15m | W30:A3:loose ridge | 61.6% | 52.10% | 49.95% | +8.41 | 0.0000 | +0.22 | -0.28 pp | -1.41 |
| 1h | W30:A3:loose trees | 68.9% | 50.05% | 50.27% | -0.59 | 1.0000 | +0.47 | +0.14 pp | +0.34 |
| 1h | W30:A3:loose ridge | 62.9% | 51.77% | 50.18% | +4.62 | 0.0000 | +0.37 | -0.34 pp | -1.34 |
| 4h | W30:A3:loose trees | 85.4% | 51.00% | 50.49% | +1.05 | 0.5898 | +5.99 | +0.88 pp | +1.61 |
| 4h | W30:A3:loose ridge | 98.7% | 50.67% | 50.67% | +0.00 | 1.0000 | +0.98 | +0.00 pp | +0.03 |
| 1d | W30:A3:loose trees | 94.1% | 51.60% | 51.49% | +0.17 | 1.0000 | +15.41 | +0.67 pp | +0.77 |
| 1d | W30:A3:loose ridge | 100.0% | 51.69% | 51.69% | n/a | n/a | +8.60 | +0.00 pp | n/a |

W30: Holm p ≤ 0.05 in 1 of 8; all conditions met: 4h|W30:A3:loose|trees; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 1.

## noCC: The union without CryptoCompare (20 cells; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | noCC:A1 ridge | 10.0 | -0.00011 | 1.19 | 1.0000 | -0.00013 | 0.00006 | -0.00044 | -0.48 bp | -1.41 bp | -0.00046, -0.00127, -0.00048 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00087 | 1.0000 |
| 15m | noCC:A2:umap10 trees | (5, 20) | -0.00073 | -0.68 | 1.0000 | -0.00129 | -0.00037 | -0.00019 | -1.66 bp | -3.36 bp | -0.00064, -0.00043, -0.00084 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00073 | 1.0000 |
| 15m | noCC:A2:umap10 ridge | 1.0 | -0.00024 | 0.33 | 1.0000 | -0.00026 | -0.00016 | -0.00038 | -0.77 bp | -2.17 bp | 0.00000, -0.00022, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00024 | 1.0000 |
| 15m | noCC:A3:loose trees | (5, 20) | -0.00064 | 0.06 | 1.0000 | -0.00103 | -0.00071 | 0.00039 | -1.36 bp | -3.15 bp | -0.00031, -0.00032, -0.00080 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00064 | 1.0000 |
| 15m | noCC:A3:loose ridge | 1.0 | -0.00003 | 0.70 | 1.0000 | -0.00009 | -0.00015 | 0.00035 | -0.97 bp | -2.46 bp | -4303053536.28609, -4739308725.32529, 0.00006 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00003 | 1.0000 |
| 1h | noCC:A1 ridge | 100.0 | 0.00024 | 1.71 | 0.8784 | 0.00034 | 0.00009 | 0.00031 | 0.17 bp | -0.55 bp | 0.00004, -0.00014, -0.00023 | no (1_holm, 4_sign) | 1.0 | -0.00195 | 1.0000 |
| 1h | noCC:A2:umap10 trees | (3, 20) | -0.00199 | -1.80 | 1.0000 | -0.00382 | -0.00098 | 0.00012 | 0.52 bp | -0.03 bp | -0.00020, -0.00113, -0.00114 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00199 | 1.0000 |
| 1h | noCC:A2:umap10 ridge | 1.0 | -0.00085 | 0.72 | 1.0000 | -0.00056 | -0.00101 | -0.00117 | -1.87 bp | -4.84 bp | 0.00039, -0.00064, -0.00098 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00085 | 1.0000 |
| 1h | noCC:A3:loose trees | (3, 20) | -0.00076 | 1.21 | 1.0000 | -0.00267 | 0.00137 | -0.00066 | 0.98 bp | 0.09 bp | -0.00042, -0.00045, -0.00034 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 20) | -0.00076 | 1.0000 |
| 1h | noCC:A3:loose ridge | 1.0 | -0.00024 | 0.51 | 1.0000 | -0.00030 | -0.00089 | 0.00117 | -2.31 bp | -5.51 bp | -151001257.69441, -3409331035.14521, 0.00033 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00024 | 1.0000 |
| 4h | noCC:A1 ridge | 100.0 | 0.00052 | 1.27 | 1.0000 | 0.00069 | 0.00029 | 0.00059 | 0.91 bp | -0.14 bp | 0.00002, -0.00036, -0.00085 | no (1_holm, 4_sign) | 1.0 | -0.00214 | 1.0000 |
| 4h | noCC:A2:umap10 trees | (5, 10) | -0.00244 | 1.46 | 1.0000 | -0.00852 | 0.00174 | 0.00261 | 3.02 bp | 1.58 bp | 0.00155, -0.00544, -0.00162 | no (1_holm, 2_gain, 5_placebo) | (3, 10) | -0.00269 | 1.0000 |
| 4h | noCC:A2:umap10 ridge | 1.0 | -0.00274 | 1.13 | 1.0000 | -0.00216 | -0.00214 | -0.00518 | 0.76 bp | -2.15 bp | 0.00211, -0.00362, -0.00353 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00274 | 1.0000 |
| 4h | noCC:A3:loose trees | (3, 10) | -0.00038 | 1.50 | 1.0000 | -0.00241 | 0.00355 | -0.00371 | 1.90 bp | 0.70 bp | 0.00142, 0.00069, 0.00281 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00038 | 1.0000 |
| 4h | noCC:A3:loose ridge | 10.0 | 0.00033 | 1.11 | 1.0000 | 0.00014 | -0.00028 | 0.00197 | 1.71 bp | 1.34 bp | -1048674283.75870, -774849.28968, 0.00051 | no (1_holm, 5_placebo) | 1.0 | -0.00136 | 1.0000 |
| 1d | noCC:A1 ridge | 100.0 | 0.00291 | 1.22 | 1.0000 | 0.00027 | 0.00664 | 0.00184 | 6.93 bp | 5.41 bp | 0.00278, -0.00432, -0.00390 | no (1_holm) | 10.0 | 0.00252 | 1.0000 |
| 1d | noCC:A2:umap10 trees | (5, 10) | -0.01153 | 0.19 | 1.0000 | -0.00988 | -0.02371 | 0.00585 | -1.09 bp | -3.72 bp | -0.00538, -0.04457, -0.01104 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.01194 | 1.0000 |
| 1d | noCC:A2:umap10 ridge | 10.0 | 0.00254 | 1.23 | 1.0000 | 0.00276 | 0.00119 | 0.00440 | 10.53 bp | 8.51 bp | 0.00302, -0.00400, -0.00504 | no (1_holm, 5_placebo) | 10.0 | 0.00254 | 1.0000 |
| 1d | noCC:A3:loose trees | (3, 10) | -0.01877 | -0.96 | 1.0000 | -0.00964 | -0.04101 | 0.00081 | -14.47 bp | -16.27 bp | 0.00096, 0.00210, 0.00762 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 10) | -0.01877 | 1.0000 |
| 1d | noCC:A3:loose ridge | 100.0 | -0.00029 | -1.18 | 1.0000 | 0.00017 | -0.00104 | 0.00007 | 8.42 bp | 8.23 bp | -82769057729845428224.00000, -3692071.90424, 0.00003 | no (1_holm, 2_gain, 5_placebo) | 10.0 | -0.00068 | 1.0000 |

Direction of the calls, noCC (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | noCC:A1 ridge | 63.1% | 51.18% | 49.95% | +4.84 | 0.0000 | +0.44 | +0.67 pp | +2.14 |
| 15m | noCC:A2:umap10 trees | 68.7% | 50.48% | 49.92% | +2.26 | 0.1314 | +0.05 | +0.26 pp | +0.96 |
| 15m | noCC:A2:umap10 ridge | 58.9% | 52.13% | 49.96% | +8.35 | 0.0000 | +0.63 | -0.25 pp | -1.07 |
| 15m | noCC:A3:loose trees | 62.4% | 51.02% | 49.95% | +4.21 | 0.0002 | +0.44 | +0.81 pp | +2.69 |
| 15m | noCC:A3:loose ridge | 60.8% | 52.28% | 49.96% | +9.03 | 0.0000 | +0.52 | -0.10 pp | -0.51 |
| 1h | noCC:A1 ridge | 88.8% | 51.01% | 50.55% | +1.92 | 0.2761 | +0.89 | +0.30 pp | +1.17 |
| 1h | noCC:A2:umap10 trees | 80.6% | 50.32% | 50.43% | -0.36 | 1.0000 | +1.08 | -0.12 pp | -0.35 |
| 1h | noCC:A2:umap10 ridge | 59.2% | 52.21% | 50.13% | +5.85 | 0.0000 | +1.11 | +0.10 pp | +0.30 |
| 1h | noCC:A3:loose trees | 70.6% | 50.52% | 50.29% | +0.64 | 1.0000 | +1.87 | +0.08 pp | +0.19 |
| 1h | noCC:A3:loose ridge | 62.0% | 52.12% | 50.17% | +5.59 | 0.0000 | +0.89 | +0.00 pp | +0.01 |
| 4h | noCC:A1 ridge | 90.0% | 50.59% | 50.55% | +0.09 | 1.0000 | +1.97 | -0.10 pp | -0.25 |
| 4h | noCC:A2:umap10 trees | 75.6% | 50.92% | 50.35% | +0.96 | 1.0000 | +4.47 | +1.25 pp | +1.66 |
| 4h | noCC:A2:umap10 ridge | 60.9% | 52.14% | 50.15% | +3.24 | 0.0078 | +3.68 | -0.06 pp | -0.10 |
| 4h | noCC:A3:loose trees | 81.0% | 51.28% | 50.43% | +1.54 | 0.5608 | +3.10 | +1.19 pp | +1.84 |
| 4h | noCC:A3:loose ridge | 98.1% | 51.02% | 50.66% | +2.78 | 0.0324 | +2.08 | +0.36 pp | +2.83 |
| 1d | noCC:A1 ridge | 88.2% | 51.34% | 51.29% | +0.05 | 1.0000 | +8.44 | -0.35 pp | -0.35 |
| 1d | noCC:A2:umap10 trees | 76.5% | 50.58% | 50.90% | -0.23 | 1.0000 | +1.56 | +0.56 pp | +0.31 |
| 1d | noCC:A2:umap10 ridge | 80.5% | 51.17% | 51.03% | +0.12 | 1.0000 | +12.56 | -0.52 pp | -0.38 |
| 1d | noCC:A3:loose trees | 84.0% | 48.69% | 51.15% | -2.32 | 1.0000 | -12.68 | -2.25 pp | -1.64 |
| 1d | noCC:A3:loose ridge | 100.0% | 51.69% | 51.69% | n/a | n/a | +8.60 | +0.00 pp | n/a |

noCC: Holm p ≤ 0.05 in 0 of 20; all conditions met: none; raw p ≤ Bonferroni: none; A6 record Holm p ≤ 0.05: 0.

## CV: CryptoVision alone (20 cells; Holm over 20; conditions 1–5)

| horizon | cell | hp | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions | A6 record: hp of benchmark | gain | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | CV:A1 ridge | 10.0 | -0.00030 | 0.38 | 1.0000 | -0.00022 | -0.00009 | -0.00090 | -0.49 bp | -1.32 bp | -0.00060, -0.00101, -0.00046 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00106 | 1.0000 |
| 15m | CV:A2:umap10 trees | (5, 20) | -0.00033 | 0.40 | 1.0000 | -0.00063 | -0.00026 | 0.00022 | -1.35 bp | -3.04 bp | -0.00050, -0.00024, -0.00065 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00033 | 1.0000 |
| 15m | CV:A2:umap10 ridge | 1.0 | -0.00000 | 1.61 | 0.8174 | 0.00006 | 0.00005 | -0.00025 | -0.93 bp | -2.31 bp | 0.00002, -0.00038, -0.00016 | no (1_holm, 2_gain, 4_sign, 5_placebo) | 1.0 | -0.00000 | 0.9100 |
| 15m | CV:A3:loose trees | (5, 20) | -0.00067 | 0.20 | 1.0000 | -0.00127 | -0.00029 | -0.00004 | -1.42 bp | -3.19 bp | -0.00069, -0.00104, -0.00031 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 20) | -0.00067 | 1.0000 |
| 15m | CV:A3:loose ridge | 1.0 | -4222074.18865 | -1.00 | 1.0000 | -9753031.18289 | -0.00058 | -0.00007 | -1.29 bp | -3.05 bp | -5823.10738, -0.00054, 0.00013 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -4222074.18865 | 1.0000 |
| 1h | CV:A1 ridge | 100.0 | 0.00003 | 0.75 | 1.0000 | 0.00008 | -0.00005 | 0.00011 | -0.44 bp | -0.97 bp | 0.00005, -0.00028, -0.00029 | no (1_holm, 4_sign, 5_placebo) | 1.0 | -0.00215 | 1.0000 |
| 1h | CV:A2:umap10 trees | (3, 20) | -0.00147 | -0.25 | 1.0000 | -0.00341 | 0.00048 | -0.00097 | -0.39 bp | -1.25 bp | -0.00025, 0.00011, -0.00171 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (3, 20) | -0.00147 | 1.0000 |
| 1h | CV:A2:umap10 ridge | 1.0 | -0.00032 | 1.26 | 1.0000 | 0.00006 | -0.00039 | -0.00103 | -2.84 bp | -5.83 bp | 0.00042, -0.00119, -0.00135 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00032 | 1.0000 |
| 1h | CV:A3:loose trees | (3, 20) | -0.00016 | 1.44 | 0.9798 | -0.00243 | 0.00245 | -0.00019 | 0.34 bp | -0.76 bp | -0.00056, -0.00365, -0.00058 | no (1_holm, 2_gain, 3_periods, 4_sign) | (3, 20) | -0.00016 | 1.0000 |
| 1h | CV:A3:loose ridge | 1.0 | -18286.07414 | 1.00 | 1.0000 | -42561.59120 | -0.00105 | -0.00019 | -2.34 bp | -5.21 bp | -638775.90623, -0.00279, 0.00027 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -18286.07414 | 1.0000 |
| 4h | CV:A1 ridge | 100.0 | 0.00017 | 0.89 | 1.0000 | 0.00036 | -0.00013 | 0.00036 | 1.31 bp | 0.51 bp | -0.00084, -0.00026, -0.00092 | no (1_holm) | 1.0 | -0.00249 | 1.0000 |
| 4h | CV:A2:umap10 trees | (5, 10) | 0.00127 | 1.98 | 0.4269 | -0.00402 | 0.00868 | -0.00180 | 3.07 bp | 1.82 bp | 0.00155, -0.00171, -0.00060 | no (1_holm, 3_periods, 5_placebo) | (3, 10) | 0.00102 | 0.7191 |
| 4h | CV:A2:umap10 ridge | 1.0 | -0.00078 | 1.54 | 0.8594 | -0.00231 | -0.00339 | 0.00770 | 1.87 bp | -0.94 bp | 0.00141, -0.00488, -0.00476 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00078 | 0.9822 |
| 4h | CV:A3:loose trees | (3, 10) | 0.00233 | 2.10 | 0.3379 | 0.00579 | 0.00091 | -0.00244 | 5.27 bp | 4.43 bp | 0.00133, -0.00167, 0.00058 | no (1_holm) | (3, 10) | 0.00233 | 0.3379 |
| 4h | CV:A3:loose ridge | 10.0 | -3253265.48727 | -1.00 | 1.0000 | -7681411.50121 | -0.00181 | 0.00017 | 1.29 bp | 1.18 bp | -1884035.60314, -0.00208, -0.00003 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -3253265.48896 | 1.0000 |
| 1d | CV:A1 ridge | 100.0 | 0.00257 | 1.63 | 0.8174 | -0.00139 | 0.00611 | 0.00447 | 8.09 bp | 6.86 bp | -0.00053, -0.00255, -0.00328 | no (1_holm) | 10.0 | 0.00218 | 1.0000 |
| 1d | CV:A2:umap10 trees | (5, 10) | 0.00205 | 1.75 | 0.6756 | 0.00903 | -0.01006 | 0.00869 | 12.57 bp | 10.94 bp | -0.00558, -0.01018, -0.01474 | no (1_holm) | (3, 10) | 0.00164 | 0.9822 |
| 1d | CV:A2:umap10 ridge | 10.0 | 0.00562 | 2.37 | 0.1779 | 0.00343 | 0.00473 | 0.01149 | 13.28 bp | 11.99 bp | -0.00115, -0.00212, -0.00416 | no (1_holm) | 10.0 | 0.00562 | 0.1779 |
| 1d | CV:A3:loose trees | (3, 10) | 0.00031 | 1.02 | 1.0000 | 0.00422 | 0.00112 | -0.00890 | 17.66 bp | 17.08 bp | -0.00378, -0.02007, 0.00532 | no (1_holm, 5_placebo) | (3, 10) | 0.00031 | 1.0000 |
| 1d | CV:A3:loose ridge | 100.0 | -71033.54183 | 1.00 | 1.0000 | -167125.81120 | -0.00912 | -0.00481 | 8.42 bp | 8.24 bp | -18069.16828, -0.00570, -0.00189 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 10.0 | -71033.54223 | 1.0000 |

Direction of the calls, CV (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | CV:A1 ridge | 65.0% | 50.92% | 49.94% | +3.93 | 0.0007 | +0.34 | +0.41 pp | +1.36 |
| 15m | CV:A2:umap10 trees | 70.2% | 50.57% | 49.92% | +2.71 | 0.0434 | +0.35 | +0.36 pp | +1.25 |
| 15m | CV:A2:umap10 ridge | 59.3% | 52.12% | 49.96% | +8.32 | 0.0000 | +0.45 | -0.26 pp | -1.13 |
| 15m | CV:A3:loose trees | 71.1% | 50.55% | 49.91% | +2.66 | 0.0462 | +0.34 | +0.34 pp | +1.15 |
| 15m | CV:A3:loose ridge | 63.6% | 52.27% | 49.94% | +9.13 | 0.0000 | +0.47 | -0.11 pp | -0.48 |
| 1h | CV:A1 ridge | 92.2% | 50.56% | 50.59% | -0.18 | 1.0000 | +0.08 | -0.15 pp | -0.70 |
| 1h | CV:A2:umap10 trees | 80.0% | 49.70% | 50.42% | -2.32 | 1.0000 | +0.48 | -0.75 pp | -2.08 |
| 1h | CV:A2:umap10 ridge | 60.5% | 51.42% | 50.15% | +3.61 | 0.0023 | +0.14 | -0.70 pp | -2.31 |
| 1h | CV:A3:loose trees | 72.2% | 50.62% | 50.31% | +0.89 | 1.0000 | +1.44 | +0.18 pp | +0.43 |
| 1h | CV:A3:loose ridge | 67.8% | 51.75% | 50.25% | +4.48 | 0.0001 | +0.53 | -0.37 pp | -1.20 |
| 4h | CV:A1 ridge | 93.5% | 50.73% | 50.60% | +0.41 | 1.0000 | +2.10 | +0.04 pp | +0.13 |
| 4h | CV:A2:umap10 trees | 84.9% | 50.75% | 50.48% | +0.56 | 1.0000 | +4.33 | +1.09 pp | +1.70 |
| 4h | CV:A2:umap10 ridge | 67.0% | 51.96% | 50.23% | +2.98 | 0.0205 | +4.67 | -0.24 pp | -0.43 |
| 4h | CV:A3:loose trees | 85.3% | 51.31% | 50.49% | +1.64 | 0.5096 | +6.11 | +1.21 pp | +2.06 |
| 4h | CV:A3:loose ridge | 99.7% | 50.63% | 50.68% | -1.08 | 1.0000 | +1.39 | -0.04 pp | -0.59 |
| 1d | CV:A1 ridge | 93.1% | 52.21% | 51.46% | +1.23 | 0.9913 | +9.33 | +0.52 pp | +0.76 |
| 1d | CV:A2:umap10 trees | 86.1% | 53.63% | 51.22% | +2.33 | 0.1083 | +14.20 | +3.60 pp | +2.29 |
| 1d | CV:A2:umap10 ridge | 91.6% | 52.19% | 51.40% | +1.05 | 1.0000 | +14.57 | +0.50 pp | +0.62 |
| 1d | CV:A3:loose trees | 94.4% | 52.00% | 51.50% | +0.68 | 1.0000 | +18.22 | +1.06 pp | +1.16 |
| 1d | CV:A3:loose ridge | 100.0% | 51.69% | 51.69% | +28.43 | 0.0000 | +8.61 | +0.00 pp | +1.00 |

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
| 15m | L30:A1 ridge | 100.0 | 0.00005 | 1.46 | 1.0000 | 0.00000 | 0.00014 | -0.00003 | -0.35 bp | -0.88 bp | 0.00002, -0.00007, -0.00019 | no (1_holm, 4_sign) | 1.0 | -0.00122 | 1.0000 |
| 15m | L30:A2:umap10 trees | (3, 10) | 0.00008 | 1.34 | 1.0000 | 0.00012 | 0.00017 | -0.00020 | 0.02 bp | -0.43 bp | 0.00012, -0.00022, -0.00011 | no (1_holm, 4_sign, 5_placebo) | (5, 10) | 0.00003 | 1.0000 |
| 15m | L30:A3:loose trees | (5, 10) | 0.00004 | 1.64 | 1.0000 | 0.00009 | -0.00001 | 0.00004 | -0.48 bp | -1.45 bp | -0.00001, -0.00013, 0.00011 | no (1_holm, 4_sign, 5_placebo) | (5, 10) | 0.00004 | 1.0000 |
| 15m | L30:A3:tight trees | (5, 10) | 0.00006 | 1.89 | 0.7387 | -0.00000 | 0.00027 | -0.00021 | -0.83 bp | -2.05 bp | -0.00010, -0.00002, 0.00011 | no (1_holm, 3_periods, 4_sign, 5_placebo) | (5, 10) | 0.00006 | 0.7387 |
| 15m | L30:A2:umap10 ridge | 1.0 | -0.00025 | 0.99 | 1.0000 | -0.00062 | 0.00038 | -0.00067 | -0.60 bp | -2.15 bp | -0.00118, -0.00178, -0.00320 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00025 | 1.0000 |
| 15m | L30:A3:loose ridge | 1.0 | -0.00050 | -1.15 | 1.0000 | -0.00072 | -0.00053 | 0.00008 | -0.78 bp | -2.37 bp | -0.00040, -0.00024, -0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00050 | 1.0000 |
| 15m | L30:A3:tight ridge | 1.0 | -0.00019 | 0.51 | 1.0000 | -0.00049 | 0.00008 | -0.00005 | -0.93 bp | -2.80 bp | -0.00034, -0.00010, -0.00009 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00019 | 1.0000 |
| 1h | L30:A1 ridge | 100.0 | 0.00003 | 1.37 | 1.0000 | 0.00011 | 0.00020 | -0.00048 | -0.97 bp | -2.13 bp | 0.00002, -0.00049, -0.00076 | no (1_holm, 4_sign) | 1.0 | -0.00312 | 1.0000 |
| 1h | L30:A2:umap10 trees | (3, 10) | -0.00028 | 0.92 | 1.0000 | -0.00022 | -0.00034 | -0.00033 | 0.35 bp | -0.24 bp | -0.00012, -0.00005, 0.00009 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | (5, 10) | -0.00041 | 1.0000 |
| 1h | L30:A3:loose trees | (3, 10) | -0.00006 | 1.18 | 1.0000 | 0.00011 | -0.00043 | 0.00029 | -0.05 bp | -0.64 bp | 0.00008, 0.00015, 0.00060 | no (1_holm, 2_gain, 4_sign, 5_placebo) | (5, 10) | -0.00018 | 1.0000 |
| 1h | L30:A3:tight trees | (3, 20) | 0.00198 | 4.79 | 0.0000 | 0.00317 | 0.00122 | 0.00080 | 1.30 bp | 0.06 bp | 0.00056, 0.00022, 0.00089 | **yes** | (5, 10) | 0.00093 | 0.0112 |
| 1h | L30:A2:umap10 ridge | 1.0 | -0.00155 | 1.03 | 1.0000 | -0.00307 | 0.00083 | -0.00275 | 0.89 bp | -1.48 bp | -0.00518, -0.00561, -0.01068 | no (1_holm, 2_gain, 3_periods, 4_sign) | 1.0 | -0.00155 | 1.0000 |
| 1h | L30:A3:loose ridge | 10.0 | -0.00018 | -0.80 | 1.0000 | -0.00018 | -0.00040 | 0.00027 | -0.83 bp | -1.86 bp | -0.00011, -0.00015, 0.00002 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00190 | 1.0000 |
| 1h | L30:A3:tight ridge | 1.0 | -0.00118 | -0.34 | 1.0000 | -0.00236 | -0.00041 | -0.00004 | -0.15 bp | -2.86 bp | -0.00119, -0.00027, -0.00020 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00118 | 1.0000 |
| 4h | L30:A1 ridge | 1000.0 | 0.00021 | 0.97 | 1.0000 | 0.00022 | 0.00030 | -0.00001 | 1.41 bp | 1.34 bp | 0.00025, 0.00026, -0.00027 | no (1_holm, 5_placebo) | 1.0 | -0.00460 | 1.0000 |
| 4h | L30:A2:umap10 trees | (3, 10) | -0.00146 | 1.13 | 1.0000 | -0.00187 | -0.00043 | -0.00254 | 6.06 bp | 4.89 bp | -0.00008, -0.00226, -0.00385 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00146 | 1.0000 |
| 4h | L30:A3:loose trees | (5, 10) | 0.00072 | 2.86 | 0.0567 | -0.00549 | 0.00617 | 0.00377 | 4.07 bp | 2.58 bp | 0.00003, 0.00231, 0.00229 | no (1_holm, 5_placebo) | (3, 10) | -0.00071 | 0.5491 |
| 4h | L30:A3:tight trees | (3, 10) | -0.00005 | 2.02 | 0.5625 | -0.00224 | 0.00419 | -0.00353 | 1.70 bp | 0.57 bp | 0.00214, 0.00252, 0.00144 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00005 | 0.5625 |
| 4h | L30:A2:umap10 ridge | 10.0 | -0.00055 | 0.32 | 1.0000 | -0.00131 | 0.00070 | -0.00135 | 2.46 bp | 1.20 bp | 0.00043, -0.00075, -0.00164 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 1.0 | -0.00259 | 1.0000 |
| 4h | L30:A3:loose ridge | 10.0 | -0.00126 | -1.90 | 1.0000 | -0.00136 | -0.00184 | 0.00010 | -1.65 bp | -2.25 bp | 0.00002, -0.00061, 0.00001 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00329 | 1.0000 |
| 4h | L30:A3:tight ridge | 10.0 | -0.00073 | -1.22 | 1.0000 | -0.00108 | -0.00114 | 0.00083 | -0.48 bp | -1.06 bp | 0.00018, -0.00028, 0.00018 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) | 1.0 | -0.00276 | 1.0000 |
| 1d | L30:A1 ridge | 1000.0 | 0.00126 | 1.10 | 1.0000 | -0.00023 | 0.00311 | 0.00112 | 7.90 bp | 7.68 bp | 0.00147, 0.00219, -0.00018 | no (1_holm, 5_placebo) | 10.0 | -0.00596 | 1.0000 |
| 1d | L30:A2:umap10 trees | (3, 10) | -0.00608 | 0.54 | 1.0000 | -0.00029 | -0.00777 | -0.01477 | -6.16 bp | -7.92 bp | -0.01089, -0.00638, -0.00677 | no (1_holm, 2_gain, 3_periods, 4_sign) | (3, 10) | -0.00608 | 1.0000 |
| 1d | L30:A3:loose trees | (3, 10) | -0.01392 | -0.28 | 1.0000 | -0.00621 | -0.01427 | -0.02871 | 7.26 bp | 5.80 bp | 0.00125, 0.00536, 0.01099 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.01392 | 1.0000 |
| 1d | L30:A3:tight trees | (3, 10) | -0.00942 | 0.11 | 1.0000 | -0.00301 | -0.00775 | -0.02499 | 2.30 bp | 1.29 bp | -0.00164, 0.00644, 0.02163 | no (1_holm, 2_gain, 3_periods, 5_placebo) | (3, 10) | -0.00942 | 1.0000 |
| 1d | L30:A2:umap10 ridge | 10.0 | -0.00075 | 0.64 | 1.0000 | -0.00160 | -0.00080 | 0.00103 | 18.36 bp | 17.20 bp | -0.00159, 0.00041, -0.01109 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 10.0 | -0.00075 | 1.0000 |
| 1d | L30:A3:loose ridge | 10.0 | -0.00397 | -0.93 | 1.0000 | 0.00144 | -0.01349 | 0.00135 | 4.78 bp | 4.24 bp | -0.00123, -0.00078, 0.00497 | no (1_holm, 2_gain, 5_placebo) | 10.0 | -0.00397 | 1.0000 |
| 1d | L30:A3:tight ridge | 10.0 | -0.00420 | -1.38 | 1.0000 | -0.00229 | -0.00977 | 0.00143 | 6.80 bp | 6.27 bp | -0.00006, 0.00053, 0.00452 | no (1_holm, 2_gain, 3_periods, 5_placebo) | 10.0 | -0.00420 | 1.0000 |

Direction of the calls, MPplus (A9 record; decides nothing): hit = share of candles where the sign of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), Holm within the family; the last two columns compare with the decision benchmark's calls.

| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15m | L30:A1 ridge | 77.9% | 50.02% | 49.90% | +0.57 | 1.0000 | +0.18 | +0.21 pp | +0.83 |
| 15m | L30:A2:umap10 trees | 65.2% | 50.95% | 49.94% | +4.02 | 0.0006 | +0.47 | +0.17 pp | +0.93 |
| 15m | L30:A3:loose trees | 65.6% | 50.73% | 49.94% | +3.16 | 0.0148 | +0.50 | -0.21 pp | -0.96 |
| 15m | L30:A3:tight trees | 67.3% | 50.87% | 49.94% | +3.78 | 0.0016 | +0.38 | -0.08 pp | -0.32 |
| 15m | L30:A2:umap10 ridge | 54.6% | 52.66% | 49.98% | +10.15 | 0.0000 | +0.95 | +0.44 pp | +2.12 |
| 15m | L30:A3:loose ridge | 51.0% | 52.46% | 50.00% | +9.27 | 0.0000 | +0.82 | +0.24 pp | +1.30 |
| 15m | L30:A3:tight ridge | 51.1% | 52.47% | 50.00% | +9.33 | 0.0000 | +0.95 | +0.25 pp | +1.31 |
| 1h | L30:A1 ridge | 79.8% | 50.61% | 50.43% | +0.59 | 1.0000 | +0.19 | -0.11 pp | -0.32 |
| 1h | L30:A2:umap10 trees | 72.3% | 50.36% | 50.32% | +0.12 | 1.0000 | +0.94 | -0.30 pp | -0.90 |
| 1h | L30:A3:loose trees | 78.1% | 50.28% | 50.41% | -0.39 | 1.0000 | +0.53 | -0.39 pp | -1.10 |
| 1h | L30:A3:tight trees | 57.8% | 51.16% | 50.11% | +2.69 | 0.0643 | +2.53 | +0.66 pp | +1.89 |
| 1h | L30:A2:umap10 ridge | 58.0% | 52.31% | 50.12% | +5.94 | 0.0000 | +3.26 | +0.63 pp | +2.24 |
| 1h | L30:A3:loose ridge | 89.6% | 50.88% | 50.57% | +1.40 | 1.0000 | +0.19 | -0.23 pp | -1.43 |
| 1h | L30:A3:tight ridge | 53.9% | 52.02% | 50.06% | +5.38 | 0.0000 | +2.56 | +0.34 pp | +1.46 |
| 4h | L30:A1 ridge | 100.0% | 50.73% | 50.73% | n/a | n/a | +1.48 | +0.00 pp | n/a |
| 4h | L30:A2:umap10 trees | 68.6% | 50.85% | 50.27% | +0.88 | 1.0000 | +7.22 | +0.53 pp | +0.75 |
| 4h | L30:A3:loose trees | 65.8% | 51.25% | 50.23% | +1.52 | 1.0000 | +5.57 | +0.67 pp | +0.93 |
| 4h | L30:A3:tight trees | 74.3% | 49.93% | 50.36% | -0.69 | 1.0000 | +2.83 | -0.40 pp | -0.62 |
| 4h | L30:A2:umap10 ridge | 83.8% | 51.52% | 50.49% | +2.09 | 0.3139 | +3.71 | +0.60 pp | +1.23 |
| 4h | L30:A3:loose ridge | 94.3% | 50.26% | 50.65% | -1.34 | 1.0000 | -1.05 | -0.66 pp | -2.70 |
| 4h | L30:A3:tight ridge | 94.7% | 50.41% | 50.66% | -0.86 | 1.0000 | +0.10 | -0.51 pp | -2.16 |
| 1d | L30:A1 ridge | 100.0% | 51.63% | 51.63% | n/a | n/a | +8.12 | +0.00 pp | n/a |
| 1d | L30:A2:umap10 trees | 80.1% | 50.00% | 50.98% | -0.79 | 1.0000 | -4.42 | -1.50 pp | -0.98 |
| 1d | L30:A3:loose trees | 83.5% | 51.85% | 51.09% | +0.64 | 1.0000 | +8.74 | +0.34 pp | +0.26 |
| 1d | L30:A3:tight trees | 88.0% | 51.01% | 51.24% | -0.21 | 1.0000 | +3.34 | -0.50 pp | -0.35 |
| 1d | L30:A2:umap10 ridge | 83.1% | 52.48% | 51.08% | +1.17 | 1.0000 | +19.53 | +0.72 pp | +0.53 |
| 1d | L30:A3:loose ridge | 97.1% | 51.40% | 51.53% | -0.30 | 1.0000 | +5.32 | -0.37 pp | -0.82 |
| 1d | L30:A3:tight ridge | 97.5% | 51.55% | 51.55% | -0.01 | 1.0000 | +7.32 | -0.22 pp | -0.61 |

MPplus: Holm p ≤ 0.05 in 1 of 28; all conditions met: 1h|L30:A3:tight|trees; raw p ≤ Bonferroni: 1h|L30:A3:tight|trees; A6 record Holm p ≤ 0.05: 1.

