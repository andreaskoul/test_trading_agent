# Crypto headline geometry: DRY RUN on the development window (not evidence)

Window scored: 2021-01-01 – 2021-12-31 23:59:59; training from 2020-01-01; θ 0.94; placebo shifts (26, 52, 78) weeks. Code sha256 39952bbecf40.

Quality gate: FAILED: 15m: 33834 scored rows of 34692 with target and M (news missing); 1h: 33816 scored rows of 34674 with target and M (news missing); 4h: 33732 scored rows of 34590 with target and M (news missing); 1d: 33172 scored rows of 34030 with target and M (news missing); primary 15m: 33834 scored rows (placebo images defined) < 99% of 34636; primary 1h: 33816 scored rows (placebo images defined) < 99% of 34618; primary 4h: 33732 scored rows (placebo images defined) < 99% of 34534; primary 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S1_news_alone 15m: 34109 scored rows (placebo images defined) < 99% of 34911; S1_news_alone 1h: 34088 scored rows (placebo images defined) < 99% of 34890; S1_news_alone 4h: 34004 scored rows (placebo images defined) < 99% of 34806; S1_news_alone 1d: 33444 scored rows (placebo images defined) < 99% of 34246; S2_eth 15m: 33834 scored rows (placebo images defined) < 99% of 34636; S2_eth 1h: 33816 scored rows (placebo images defined) < 99% of 34618; S2_eth 4h: 33732 scored rows (placebo images defined) < 99% of 34534; S2_eth 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S3_eth_residual 15m: 33834 scored rows (placebo images defined) < 99% of 34636; S3_eth_residual 1h: 33816 scored rows (placebo images defined) < 99% of 34618; S3_eth_residual 4h: 33732 scored rows (placebo images defined) < 99% of 34534; S3_eth_residual 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S4_umap5 15m: 33834 scored rows (placebo images defined) < 99% of 34636; S4_umap5 1h: 33816 scored rows (placebo images defined) < 99% of 34618; S4_umap5 4h: 33732 scored rows (placebo images defined) < 99% of 34534; S4_umap5 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S4_umap20 15m: 33834 scored rows (placebo images defined) < 99% of 34636; S4_umap20 1h: 33816 scored rows (placebo images defined) < 99% of 34618; S4_umap20 4h: 33732 scored rows (placebo images defined) < 99% of 34534; S4_umap20 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S4_pca10 15m: 33834 scored rows (placebo images defined) < 99% of 34636; S4_pca10 1h: 33816 scored rows (placebo images defined) < 99% of 34618; S4_pca10 4h: 33732 scored rows (placebo images defined) < 99% of 34534; S4_pca10 1d: 33172 scored rows (placebo images defined) < 99% of 33974; S5_variance 15m: 33837 scored rows (placebo images defined) < 99% of 34639; S5_variance 1h: 33819 scored rows (placebo images defined) < 99% of 34621; S5_variance 4h: 33736 scored rows (placebo images defined) < 99% of 34538; S5_variance 1d: 33176 scored rows (placebo images defined) < 99% of 33978

Rows per family and horizon (A6 §2: target, benchmark features and every representation defined):

| family | 15m | 1h | 4h | 1d |
|---|---:|---:|---:|---:|
| primary | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| registered | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S1_news_alone | 34,911 of 35,039 | 34,890 of 35,039 | 34,806 of 35,039 | 34,246 of 35,039 |
| S2_eth | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S3_eth_residual | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S4_umap5 | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S4_umap20 | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S4_pca10 | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S4c_contrast | 34,636 of 35,039 | 34,618 of 35,039 | 34,534 of 35,039 | 33,974 of 35,039 |
| S5_variance | 34,639 of 35,039 | 34,621 of 35,039 | 34,538 of 35,039 | 33,978 of 35,039 |

## Primary family (A4: 28 cells, Holm over 28, conditions 1–5). Gain: out-of-sample R² of M + A_k minus that of M, same model

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00158 | -1.14 | 1.0000 | -0.00123 | -0.00219 | -0.00117 | -0.92 bp | -1.75 bp | -0.00124, -0.00207, -0.00183 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 15m | A2:umap10 trees | -0.00046 | -0.14 | 1.0000 | -0.00060 | -0.00044 | -0.00021 | -1.37 bp | -3.01 bp | -0.00031, -0.00056, -0.00060 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 15m | A3:loose trees | -0.00009 | 0.62 | 1.0000 | -0.00093 | 0.00057 | 0.00050 | -1.41 bp | -3.08 bp | -0.00006, -0.00078, -0.00055 | no (1_holm, 2_gain, 4_sign, 5_placebo, 6_admission) |
| 15m | A3:tight trees | -0.00075 | -1.30 | 1.0000 | -0.00118 | -0.00073 | 0.00019 | -0.74 bp | -1.36 bp | -0.00053, -0.00057, -0.00060 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 15m | A2:umap10 ridge | -0.00012 | 0.98 | 1.0000 | -0.00003 | -0.00014 | -0.00027 | -0.82 bp | -2.14 bp | -0.00006, -0.00019, -0.00020 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 15m | A3:loose ridge | -0.00008 | 0.53 | 1.0000 | 0.00006 | -0.00005 | -0.00046 | -1.29 bp | -2.76 bp | -0.00007, -0.00009, -0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 15m | A3:tight ridge | -0.00015 | -0.36 | 1.0000 | -0.00008 | -0.00027 | -0.00008 | -1.37 bp | -2.99 bp | 0.00003, -0.00011, -0.00010 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 1h | A1 ridge | -0.00288 | -0.37 | 1.0000 | -0.00381 | -0.00258 | -0.00138 | -1.01 bp | -1.87 bp | -0.00233, -0.00307, -0.00297 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 1h | A2:umap10 trees | 0.00045 | 1.89 | 0.7903 | -0.00008 | 0.00153 | -0.00048 | 1.01 bp | 0.28 bp | 0.00060, -0.00061, -0.00062 | no (1_holm, 3_periods, 5_placebo, 6_admission) |
| 1h | A3:loose trees | -0.00022 | 0.57 | 1.0000 | -0.00039 | 0.00010 | -0.00048 | 1.15 bp | 0.47 bp | -0.00002, -0.00074, -0.00139 | no (1_holm, 2_gain, 3_periods, 5_placebo, 6_admission) |
| 1h | A3:tight trees | -0.00041 | 0.33 | 1.0000 | -0.00115 | 0.00016 | 0.00012 | 0.63 bp | -0.42 bp | -0.00035, -0.00118, -0.00200 | no (1_holm, 2_gain, 4_sign, 5_placebo, 6_admission) |
| 1h | A2:umap10 ridge | -0.00042 | 1.25 | 1.0000 | 0.00006 | -0.00052 | -0.00128 | -1.09 bp | -3.91 bp | -0.00043, -0.00090, -0.00080 | no (1_holm, 2_gain, 3_periods, 4_sign, 6_admission) |
| 1h | A3:loose ridge | -0.00037 | 0.43 | 1.0000 | -0.00001 | -0.00025 | -0.00138 | -2.40 bp | -5.58 bp | -0.00014, -0.00048, -0.00017 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 1h | A3:tight ridge | -0.00034 | 0.29 | 1.0000 | -0.00011 | -0.00059 | -0.00036 | -2.21 bp | -5.60 bp | -0.00009, -0.00033, -0.00008 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 4h | A1 ridge | -0.00407 | -0.60 | 1.0000 | -0.00374 | -0.00713 | 0.00106 | -3.19 bp | -4.69 bp | -0.00344, -0.00472, -0.00523 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 4h | A2:umap10 trees | -0.00274 | 0.41 | 1.0000 | 0.00094 | -0.00756 | -0.00148 | -4.74 bp | -5.96 bp | -0.00103, -0.00417, -0.00142 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 4h | A3:loose trees | -0.00039 | 0.53 | 1.0000 | 0.00137 | -0.00160 | -0.00187 | -1.25 bp | -1.72 bp | 0.00331, 0.00182, -0.00154 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 4h | A3:tight trees | 0.00100 | 1.31 | 1.0000 | 0.00286 | -0.00016 | -0.00082 | -0.01 bp | -0.56 bp | 0.00103, 0.00192, -0.00483 | no (1_holm, 3_periods, 4_sign, 5_placebo, 6_admission) |
| 4h | A2:umap10 ridge | -0.00143 | 1.45 | 1.0000 | -0.00008 | -0.00406 | 0.00068 | 3.00 bp | 0.26 bp | -0.00214, -0.00288, -0.00234 | no (1_holm, 2_gain, 3_periods, 6_admission) |
| 4h | A3:loose ridge | -0.00254 | -0.81 | 1.0000 | -0.00391 | -0.00304 | 0.00135 | 1.34 bp | 0.88 bp | -0.00208, -0.00242, -0.00238 | no (1_holm, 2_gain, 3_periods, 5_placebo, 6_admission) |
| 4h | A3:tight ridge | -0.00234 | -0.68 | 1.0000 | -0.00387 | -0.00260 | 0.00144 | 1.28 bp | 0.85 bp | -0.00217, -0.00205, -0.00251 | no (1_holm, 2_gain, 3_periods, 5_placebo, 6_admission) |
| 1d | A1 ridge | -0.00113 | 0.24 | 1.0000 | -0.00346 | -0.00203 | 0.00490 | 9.38 bp | 7.51 bp | -0.00323, -0.00444, -0.00538 | no (1_holm, 2_gain, 3_periods, 6_admission) |
| 1d | A2:umap10 trees | 0.01109 | 2.28 | 0.3192 | 0.01939 | 0.00068 | 0.01201 | 11.53 bp | 9.15 bp | -0.01719, -0.00064, -0.00522 | no (1_holm, 6_admission) |
| 1d | A3:loose trees | -0.00385 | 0.32 | 1.0000 | 0.00113 | -0.01319 | 0.00175 | -12.11 bp | -13.19 bp | -0.00156, -0.00891, -0.00644 | no (1_holm, 2_gain, 4_sign, 5_placebo, 6_admission) |
| 1d | A3:tight trees | -0.00434 | 0.13 | 1.0000 | -0.00071 | -0.01171 | 0.00068 | 3.05 bp | 1.99 bp | -0.00063, -0.00470, -0.00700 | no (1_holm, 2_gain, 3_periods, 5_placebo, 6_admission) |
| 1d | A2:umap10 ridge | 0.00650 | 1.70 | 1.0000 | 0.01259 | -0.00388 | 0.01166 | 15.99 bp | 14.65 bp | -0.00317, -0.00195, -0.00486 | no (1_holm, 6_admission) |
| 1d | A3:loose ridge | -0.00044 | -0.52 | 1.0000 | -0.00129 | -0.00026 | 0.00095 | 6.93 bp | 6.48 bp | -0.00059, -0.00092, -0.00022 | no (1_holm, 2_gain, 3_periods, 5_placebo, 6_admission) |
| 1d | A3:tight ridge | -0.00041 | -0.43 | 1.0000 | -0.00153 | 0.00006 | 0.00099 | 6.93 bp | 6.48 bp | -0.00041, -0.00068, -0.00023 | no (1_holm, 2_gain, 5_placebo, 6_admission) |

## H1 admission (PLAN_H1 §5, C2): power at N* = 147; N = 147, α = 0.000680

| cell | gain | CW t | one-sided p | power P | P ≥ 0.5 | p ≤ α |
|---|---:|---:|---:|---:|---|---|
| 15m|A1|ridge | -0.00158 | -1.14 | 0.8733 | 0.000 | no | no |
| 15m|A2:umap10|trees | -0.00046 | -0.14 | 0.5568 | 0.000 | no | no |
| 15m|A3:loose|trees | -0.00009 | 0.62 | 0.2678 | 0.000 | no | no |
| 15m|A3:tight|trees | -0.00075 | -1.30 | 0.9039 | 0.000 | no | no |
| 15m|A2:umap10|ridge | -0.00012 | 0.98 | 0.1638 | 0.000 | no | no |
| 15m|A3:loose|ridge | -0.00008 | 0.53 | 0.2980 | 0.000 | no | no |
| 15m|A3:tight|ridge | -0.00015 | -0.36 | 0.6409 | 0.000 | no | no |
| 1h|A1|ridge | -0.00288 | -0.37 | 0.6451 | 0.000 | no | no |
| 1h|A2:umap10|trees | 0.00045 | 1.89 | 0.0293 | 0.062 | no | no |
| 1h|A3:loose|trees | -0.00022 | 0.57 | 0.2832 | 0.000 | no | no |
| 1h|A3:tight|trees | -0.00041 | 0.33 | 0.3711 | 0.000 | no | no |
| 1h|A2:umap10|ridge | -0.00042 | 1.25 | 0.1060 | 0.000 | no | no |
| 1h|A3:loose|ridge | -0.00037 | 0.43 | 0.3348 | 0.000 | no | no |
| 1h|A3:tight|ridge | -0.00034 | 0.29 | 0.3876 | 0.000 | no | no |
| 4h|A1|ridge | -0.00407 | -0.60 | 0.7254 | 0.000 | no | no |
| 4h|A2:umap10|trees | -0.00274 | 0.41 | 0.3403 | 0.000 | no | no |
| 4h|A3:loose|trees | -0.00039 | 0.53 | 0.2965 | 0.000 | no | no |
| 4h|A3:tight|trees | 0.00100 | 1.31 | 0.0943 | 0.021 | no | no |
| 4h|A2:umap10|ridge | -0.00143 | 1.45 | 0.0734 | 0.000 | no | no |
| 4h|A3:loose|ridge | -0.00254 | -0.81 | 0.7916 | 0.000 | no | no |
| 4h|A3:tight|ridge | -0.00234 | -0.68 | 0.7525 | 0.000 | no | no |
| 1d|A1|ridge | -0.00113 | 0.24 | 0.4069 | 0.000 | no | no |
| 1d|A2:umap10|trees | 0.01109 | 2.28 | 0.0114 | 0.119 | no | no |
| 1d|A3:loose|trees | -0.00385 | 0.32 | 0.3763 | 0.000 | no | no |
| 1d|A3:tight|trees | -0.00434 | 0.13 | 0.4497 | 0.000 | no | no |
| 1d|A2:umap10|ridge | 0.00650 | 1.70 | 0.0442 | 0.046 | no | no |
| 1d|A3:loose|ridge | -0.00044 | -0.52 | 0.6978 | 0.000 | no | no |
| 1d|A3:tight|ridge | -0.00041 | -0.43 | 0.6659 | 0.000 | no | no |

Cells with P ≥ 0.5 (spent): none.

## As registered on 2026-12-05 (16 cells, Holm over 16, conditions 1–4; a record, not the decision)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00146 | -0.92 | 1.0000 | -0.00131 | -0.00190 | -0.00090 | -0.92 bp | -1.72 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A2:umap10 trees | -0.00025 | 0.93 | 1.0000 | -0.00061 | 0.00021 | -0.00034 | -1.57 bp | -3.23 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:loose trees | -0.00013 | 0.87 | 1.0000 | -0.00030 | -0.00001 | 0.00000 | -2.06 bp | -4.22 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:tight trees | -0.00075 | -0.50 | 1.0000 | -0.00079 | -0.00097 | -0.00020 | -2.52 bp | -4.85 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A1 ridge | -0.00238 | 0.03 | 1.0000 | -0.00376 | -0.00166 | -0.00072 | -0.81 bp | -1.63 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A2:umap10 trees | 0.00084 | 2.52 | 0.0703 | 0.00026 | 0.00261 | -0.00130 | 0.80 bp | -0.74 bp |  | no (1_holm, 4_sign) |
| 1h | A3:loose trees | 0.00062 | 2.02 | 0.2194 | -0.00035 | 0.00234 | -0.00060 | 0.71 bp | -0.75 bp |  | no (1_holm, 3_periods, 4_sign) |
| 1h | A3:tight trees | -0.00005 | 1.70 | 0.3545 | -0.00119 | 0.00148 | -0.00052 | -0.61 bp | -2.34 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A1 ridge | -0.00319 | -0.16 | 1.0000 | -0.00396 | -0.00490 | 0.00182 | -3.43 bp | -4.85 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A2:umap10 trees | -0.00568 | 1.83 | 0.3054 | 0.00499 | -0.01958 | -0.00143 | -1.53 bp | -3.39 bp |  | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A3:loose trees | 0.00117 | 2.33 | 0.1088 | 0.00466 | -0.00155 | -0.00101 | -0.75 bp | -2.48 bp |  | no (1_holm, 3_periods, 4_sign) |
| 4h | A3:tight trees | 0.00426 | 3.15 | 0.0122 | 0.01251 | -0.00279 | 0.00025 | 1.76 bp | -0.27 bp |  | no (4_sign) |
| 1d | A1 ridge | -0.00116 | 0.23 | 1.0000 | -0.00356 | -0.00140 | 0.00402 | 9.36 bp | 7.69 bp |  | no (1_holm, 2_gain, 3_periods) |
| 1d | A2:umap10 trees | 0.04023 | 4.26 | 0.0002 | 0.05858 | 0.02051 | 0.03721 | 16.82 bp | 14.19 bp |  | **yes** |
| 1d | A3:loose trees | 0.01513 | 2.86 | 0.0296 | 0.02170 | 0.00400 | 0.02097 | -5.77 bp | -9.16 bp |  | no (4_sign) |
| 1d | A3:tight trees | 0.01264 | 2.80 | 0.0334 | 0.01923 | 0.00661 | 0.00975 | -4.63 bp | -7.83 bp |  | no (4_sign) |

# Secondary families (A6; measurement only: no secondary result changes a primary verdict)

8 families, 144 tests; Holm within each family. Bonferroni over all 144 (diagnostic): p ≤ 0.000347.

## S1 news alone, BTC (28 cells; benchmark the prevailing mean; Holm over 28; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00001 | -0.75 | 1.0000 | 0.00000 | -0.00003 | -0.00000 | 0.09 bp | 0.08 bp | 0.00003, -0.00001, -0.00001 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A2:umap10 trees | 0.00005 | 1.32 | 1.0000 | 0.00017 | 0.00003 | -0.00022 | 0.02 bp | -0.11 bp | -0.00006, -0.00003, -0.00015 | no (1_holm, 4_sign) |
| 15m | A3:loose trees | -0.00002 | 0.45 | 1.0000 | -0.00002 | 0.00010 | -0.00029 | -0.09 bp | -0.20 bp | -0.00002, -0.00011, -0.00017 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight trees | -0.00012 | -0.38 | 1.0000 | -0.00002 | -0.00014 | -0.00030 | 0.03 bp | -0.05 bp | -0.00002, 0.00001, 0.00000 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap10 ridge | -0.00000 | -1.55 | 1.0000 | -0.00000 | -0.00000 | -0.00000 | 0.09 bp | 0.08 bp | 0.00000, -0.00000, 0.00000 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:loose ridge | -0.00000 | -1.57 | 1.0000 | -0.00000 | -0.00000 | -0.00000 | 0.09 bp | 0.08 bp | 0.00000, -0.00000, 0.00000 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:tight ridge | -0.00000 | -0.99 | 1.0000 | -0.00000 | -0.00001 | -0.00000 | 0.09 bp | 0.08 bp | 0.00001, 0.00000, 0.00000 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A1 ridge | -0.00033 | -0.55 | 1.0000 | 0.00020 | -0.00113 | 0.00004 | -1.26 bp | -2.03 bp | 0.00026, -0.00048, -0.00041 | no (1_holm, 2_gain, 4_sign, 5_placebo) |
| 1h | A2:umap10 trees | 0.00040 | 1.92 | 0.7329 | 0.00067 | 0.00028 | 0.00004 | -0.23 bp | -0.58 bp | 0.00019, -0.00037, -0.00026 | no (1_holm, 4_sign) |
| 1h | A3:loose trees | 0.00021 | 1.44 | 1.0000 | 0.00039 | 0.00029 | -0.00036 | -0.02 bp | -0.26 bp | 0.00002, -0.00040, -0.00068 | no (1_holm, 4_sign) |
| 1h | A3:tight trees | 0.00037 | 2.22 | 0.3685 | 0.00024 | 0.00057 | 0.00028 | 0.20 bp | -0.30 bp | -0.00015, -0.00036, -0.00027 | no (1_holm, 4_sign) |
| 1h | A2:umap10 ridge | -0.00000 | -1.95 | 1.0000 | -0.00000 | -0.00001 | -0.00000 | 0.33 bp | 0.28 bp | 0.00001, -0.00001, 0.00002 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A3:loose ridge | -0.00000 | -1.98 | 1.0000 | -0.00000 | -0.00001 | -0.00000 | 0.33 bp | 0.28 bp | 0.00001, -0.00001, 0.00002 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A3:tight ridge | -0.00000 | -1.98 | 1.0000 | -0.00000 | -0.00001 | -0.00000 | 0.33 bp | 0.28 bp | 0.00001, -0.00001, 0.00002 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A1 ridge | -0.00003 | -0.09 | 1.0000 | 0.00032 | -0.00046 | 0.00003 | 1.88 bp | 1.73 bp | 0.00012, -0.00010, -0.00010 | no (1_holm, 2_gain, 5_placebo) |
| 4h | A2:umap10 trees | -0.00144 | 0.65 | 1.0000 | -0.00053 | -0.00426 | 0.00194 | 1.09 bp | -0.06 bp | -0.00012, -0.00153, -0.00074 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:loose trees | -0.00207 | -1.68 | 1.0000 | -0.00248 | -0.00105 | -0.00312 | -2.00 bp | -2.59 bp | 0.00002, -0.00167, -0.00406 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:tight trees | 0.00002 | 0.75 | 1.0000 | 0.00023 | 0.00010 | -0.00058 | 3.44 bp | 2.83 bp | -0.00201, -0.00244, -0.00201 | no (1_holm) |
| 4h | A2:umap10 ridge | -0.00001 | -0.09 | 1.0000 | 0.00009 | -0.00011 | -0.00002 | 1.88 bp | 1.73 bp | 0.00002, -0.00009, 0.00006 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:loose ridge | -0.00003 | -1.64 | 1.0000 | 0.00001 | -0.00006 | -0.00004 | 1.88 bp | 1.73 bp | 0.00001, -0.00008, 0.00007 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight ridge | -0.00003 | -1.64 | 1.0000 | 0.00001 | -0.00006 | -0.00004 | 1.88 bp | 1.73 bp | 0.00001, -0.00008, 0.00007 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A1 ridge | -0.00068 | 0.33 | 1.0000 | -0.00311 | -0.00101 | 0.00466 | 10.39 bp | 8.75 bp | -0.00212, -0.00402, -0.00446 | no (1_holm, 2_gain, 3_periods) |
| 1d | A2:umap10 trees | 0.00783 | 1.90 | 0.7448 | 0.01011 | -0.00019 | 0.01647 | 30.20 bp | 28.52 bp | -0.01348, -0.00582, -0.00576 | no (1_holm) |
| 1d | A3:loose trees | -0.00745 | -1.06 | 1.0000 | -0.00328 | -0.01458 | -0.00400 | -0.98 bp | -2.25 bp | -0.00171, -0.01069, -0.01035 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1d | A3:tight trees | -0.00517 | -0.51 | 1.0000 | 0.00015 | -0.00867 | -0.00995 | 4.27 bp | 3.14 bp | -0.00460, -0.00937, -0.01230 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A2:umap10 ridge | 0.00583 | 1.58 | 1.0000 | 0.01353 | -0.00673 | 0.01119 | 13.29 bp | 12.17 bp | -0.00308, -0.00182, -0.00508 | no (1_holm) |
| 1d | A3:loose ridge | 0.00017 | 1.23 | 1.0000 | -0.00008 | 0.00040 | 0.00028 | 9.14 bp | 8.70 bp | 0.00018, -0.00008, 0.00035 | no (1_holm, 5_placebo) |
| 1d | A3:tight ridge | 0.00017 | 1.23 | 1.0000 | -0.00008 | 0.00040 | 0.00028 | 9.14 bp | 8.70 bp | 0.00018, -0.00008, 0.00035 | no (1_holm, 5_placebo) |

S1_news_alone: Holm p ≤ 0.05 in 0 of 28; all conditions met: none; raw p ≤ Bonferroni: none.

## S2 ETH (28 cells; M_ETH + A_k against M_ETH; Holm over 28; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00146 | -1.17 | 1.0000 | -0.00101 | -0.00177 | -0.00172 | -0.65 bp | -1.39 bp | -0.00154, -0.00194, -0.00219 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A2:umap10 trees | -0.00033 | 0.06 | 1.0000 | -0.00004 | -0.00077 | 0.00007 | -0.53 bp | -1.59 bp | 0.00057, 0.00000, -0.00006 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:loose trees | -0.00010 | 0.33 | 1.0000 | -0.00011 | -0.00025 | 0.00031 | -1.07 bp | -2.68 bp | -0.00033, 0.00044, -0.00020 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight trees | -0.00021 | 0.07 | 1.0000 | -0.00012 | -0.00052 | 0.00035 | 0.02 bp | -0.76 bp | 0.00055, 0.00031, 0.00003 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap10 ridge | -0.00001 | 1.37 | 1.0000 | 0.00058 | -0.00024 | -0.00083 | -0.73 bp | -2.10 bp | -0.00018, -0.00023, -0.00023 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:loose ridge | -0.00010 | -0.14 | 1.0000 | -0.00002 | -0.00011 | -0.00023 | -1.63 bp | -3.31 bp | -0.00005, -0.00012, -0.00009 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight ridge | -0.00002 | 0.67 | 1.0000 | 0.00011 | -0.00018 | 0.00009 | -1.28 bp | -3.06 bp | -0.00002, -0.00004, -0.00012 | no (1_holm, 2_gain, 4_sign) |
| 1h | A1 ridge | -0.00289 | -0.62 | 1.0000 | -0.00316 | -0.00270 | -0.00276 | 0.81 bp | 0.32 bp | -0.00266, -0.00337, -0.00351 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A2:umap10 trees | -0.00048 | 0.38 | 1.0000 | -0.00057 | 0.00004 | -0.00157 | 1.71 bp | 1.08 bp | 0.00006, -0.00081, -0.00020 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A3:loose trees | 0.00035 | 1.42 | 1.0000 | 0.00074 | 0.00040 | -0.00068 | 0.61 bp | -0.26 bp | -0.00044, -0.00074, -0.00129 | no (1_holm, 4_sign) |
| 1h | A3:tight trees | -0.00005 | 0.78 | 1.0000 | -0.00108 | 0.00115 | -0.00075 | 0.95 bp | -0.14 bp | -0.00079, -0.00072, -0.00099 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A2:umap10 ridge | -0.00002 | 1.63 | 1.0000 | 0.00252 | -0.00108 | -0.00306 | -0.89 bp | -3.53 bp | -0.00065, -0.00115, -0.00083 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A3:loose ridge | -0.00048 | -0.55 | 1.0000 | -0.00022 | -0.00066 | -0.00059 | -2.46 bp | -5.65 bp | -0.00013, -0.00056, -0.00029 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:tight ridge | -0.00003 | 0.96 | 1.0000 | 0.00028 | -0.00041 | 0.00019 | -1.49 bp | -4.73 bp | -0.00034, -0.00015, -0.00029 | no (1_holm, 2_gain, 4_sign) |
| 4h | A1 ridge | -0.00418 | -0.60 | 1.0000 | -0.00112 | -0.00860 | 0.00014 | 4.09 bp | 3.32 bp | -0.00482, -0.00673, -0.00658 | no (1_holm, 2_gain, 3_periods) |
| 4h | A2:umap10 trees | 0.00285 | 2.86 | 0.0588 | 0.00103 | 0.00414 | 0.00362 | 2.55 bp | 1.56 bp | 0.00204, 0.00187, 0.00476 | no (1_holm, 5_placebo) |
| 4h | A3:loose trees | 0.00190 | 1.61 | 1.0000 | 0.00142 | 0.00261 | 0.00117 | 1.82 bp | 1.30 bp | 0.00384, 0.00321, 0.00167 | no (1_holm, 5_placebo) |
| 4h | A3:tight trees | 0.00315 | 1.92 | 0.7118 | 0.00013 | 0.00579 | 0.00317 | 4.88 bp | 4.20 bp | 0.00319, 0.00470, 0.00434 | no (1_holm, 5_placebo) |
| 4h | A2:umap10 ridge | 0.00123 | 2.40 | 0.2219 | 0.01138 | -0.00458 | -0.00643 | 8.95 bp | 6.24 bp | -0.00255, -0.00342, -0.00213 | no (1_holm, 3_periods) |
| 4h | A3:loose ridge | -0.00345 | -1.36 | 1.0000 | -0.00315 | -0.00548 | 0.00091 | 6.85 bp | 6.63 bp | -0.00310, -0.00349, -0.00335 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight ridge | -0.00312 | -1.14 | 1.0000 | -0.00308 | -0.00476 | 0.00085 | 6.82 bp | 6.61 bp | -0.00314, -0.00291, -0.00360 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A1 ridge | -0.00079 | 0.25 | 1.0000 | 0.00794 | -0.00861 | -0.00034 | 37.59 bp | 36.97 bp | -0.00619, -0.00423, -0.00447 | no (1_holm, 2_gain, 3_periods) |
| 1d | A2:umap10 trees | -0.00115 | 0.68 | 1.0000 | 0.01331 | -0.00942 | -0.01123 | 27.27 bp | 26.15 bp | 0.00023, -0.01138, -0.01048 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:loose trees | 0.00086 | 0.97 | 1.0000 | 0.00298 | 0.00164 | -0.00523 | 20.86 bp | 19.59 bp | -0.00828, 0.00262, -0.01318 | no (1_holm, 5_placebo) |
| 1d | A3:tight trees | -0.00287 | 0.25 | 1.0000 | 0.00681 | -0.01199 | -0.00131 | 24.17 bp | 22.80 bp | -0.00339, 0.00200, -0.00972 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A2:umap10 ridge | 0.00396 | 1.21 | 1.0000 | 0.02831 | -0.01081 | -0.01108 | 35.82 bp | 35.38 bp | -0.00200, -0.00201, -0.00320 | no (1_holm, 3_periods) |
| 1d | A3:loose ridge | 0.00022 | 0.42 | 1.0000 | 0.00107 | -0.00090 | 0.00105 | 35.82 bp | 35.38 bp | 0.00024, 0.00030, 0.00040 | no (1_holm, 5_placebo) |
| 1d | A3:tight ridge | 0.00042 | 0.66 | 1.0000 | 0.00107 | -0.00039 | 0.00096 | 35.82 bp | 35.38 bp | 0.00043, 0.00041, 0.00044 | no (1_holm, 5_placebo) |

S2_eth: Holm p ≤ 0.05 in 0 of 28; all conditions met: none; raw p ≤ Bonferroni: none.

## S3 ETH residual to β·BTC (28 cells; M_RES + A_k against M_RES; hedged sign strategy, both legs charged; Holm over 28; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00098 | 0.05 | 1.0000 | -0.00111 | -0.00075 | -0.00112 | -1.36 bp | -2.89 bp | -0.00164, -0.00117, -0.00194 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A2:umap10 trees | -0.00047 | -0.74 | 1.0000 | -0.00079 | 0.00009 | -0.00075 | -4.93 bp | -10.62 bp | -0.00051, -0.00057, -0.00024 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:loose trees | -0.00033 | -1.01 | 1.0000 | -0.00037 | -0.00009 | -0.00075 | -5.56 bp | -11.66 bp | -0.00052, -0.00007, -0.00014 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight trees | -0.00058 | -1.45 | 1.0000 | -0.00090 | -0.00017 | -0.00050 | -4.11 bp | -8.77 bp | -0.00052, -0.00059, -0.00065 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap10 ridge | -0.00040 | -0.80 | 1.0000 | -0.00022 | -0.00046 | -0.00085 | -3.17 bp | -6.69 bp | -0.00056, -0.00035, -0.00058 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:loose ridge | -0.00028 | -2.31 | 1.0000 | -0.00033 | -0.00025 | -0.00017 | -3.67 bp | -7.58 bp | -0.00029, 0.00002, -0.00018 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight ridge | -0.00010 | -0.09 | 1.0000 | -0.00006 | -0.00014 | -0.00013 | -3.49 bp | -7.52 bp | -0.00027, -0.00009, -0.00020 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A1 ridge | -0.00205 | -0.20 | 1.0000 | -0.00243 | -0.00134 | -0.00244 | -1.41 bp | -2.55 bp | -0.00232, -0.00157, -0.00209 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap10 trees | -0.00199 | -1.48 | 1.0000 | -0.00267 | -0.00153 | -0.00081 | -1.48 bp | -3.67 bp | -0.00125, -0.00154, -0.00053 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:loose trees | -0.00162 | -2.43 | 1.0000 | -0.00185 | -0.00158 | -0.00094 | -2.13 bp | -4.89 bp | -0.00112, -0.00035, -0.00105 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:tight trees | -0.00042 | 0.34 | 1.0000 | -0.00046 | 0.00081 | -0.00316 | -0.97 bp | -3.87 bp | -0.00121, -0.00004, -0.00084 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap10 ridge | -0.00170 | -1.40 | 1.0000 | -0.00101 | -0.00194 | -0.00342 | -4.79 bp | -10.13 bp | -0.00227, -0.00162, -0.00202 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:loose ridge | -0.00117 | -2.65 | 1.0000 | -0.00144 | -0.00081 | -0.00107 | -5.73 bp | -11.92 bp | -0.00113, 0.00002, -0.00057 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:tight ridge | -0.00048 | -0.39 | 1.0000 | -0.00067 | -0.00004 | -0.00085 | -5.30 bp | -11.63 bp | -0.00091, -0.00020, -0.00064 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A1 ridge | -0.00380 | -0.33 | 1.0000 | -0.00316 | -0.00464 | -0.00390 | -1.58 bp | -3.19 bp | -0.00368, -0.00088, -0.00243 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A2:umap10 trees | -0.00649 | -1.52 | 1.0000 | -0.00681 | -0.00785 | -0.00249 | -3.40 bp | -6.01 bp | -0.00393, -0.00633, -0.00260 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:loose trees | -0.00181 | -0.42 | 1.0000 | -0.00051 | -0.00315 | -0.00285 | -1.27 bp | -3.78 bp | -0.00017, 0.00318, -0.00248 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:tight trees | -0.00099 | 0.33 | 1.0000 | 0.00084 | -0.00334 | -0.00144 | 2.64 bp | 0.33 bp | -0.00236, 0.00269, -0.00058 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A2:umap10 ridge | -0.00535 | -1.00 | 1.0000 | -0.00325 | -0.00425 | -0.01419 | -5.24 bp | -11.37 bp | -0.00713, -0.00516, -0.00628 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:loose ridge | -0.00073 | 0.61 | 1.0000 | 0.00030 | -0.00128 | -0.00266 | 2.11 bp | 0.48 bp | -0.00083, 0.00017, 0.00004 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight ridge | -0.00039 | 0.84 | 1.0000 | 0.00061 | -0.00093 | -0.00227 | 2.13 bp | 0.57 bp | -0.00042, -0.00004, -0.00043 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A1 ridge | -0.00382 | -0.72 | 1.0000 | -0.00317 | -0.00806 | 0.00484 | 4.45 bp | 2.77 bp | -0.01085, -0.00240, -0.00593 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A2:umap10 trees | -0.02544 | -1.09 | 1.0000 | -0.03015 | -0.02098 | -0.02063 | -2.86 bp | -5.83 bp | -0.00705, -0.02699, -0.00774 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1d | A3:loose trees | -0.01392 | -0.56 | 1.0000 | -0.00025 | -0.03751 | -0.00042 | 18.10 bp | 14.86 bp | 0.00385, 0.01757, -0.00686 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:tight trees | -0.01690 | -0.15 | 1.0000 | 0.00761 | -0.04943 | -0.01799 | 15.74 bp | 12.15 bp | -0.00743, 0.01654, 0.00513 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A2:umap10 ridge | -0.00722 | -1.10 | 1.0000 | -0.00454 | -0.00429 | -0.02407 | 19.25 bp | 18.03 bp | -0.00608, -0.00426, -0.00596 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:loose ridge | 0.00115 | 1.55 | 1.0000 | 0.00315 | -0.00089 | -0.00055 | 29.20 bp | 28.25 bp | 0.00170, 0.00170, 0.00199 | no (1_holm, 3_periods, 5_placebo) |
| 1d | A3:tight ridge | 0.00181 | 1.95 | 0.7137 | 0.00427 | -0.00068 | -0.00029 | 29.20 bp | 28.25 bp | 0.00184, 0.00182, 0.00194 | no (1_holm, 3_periods, 5_placebo) |

S3_eth_residual: Holm p ≤ 0.05 in 0 of 28; all conditions met: none; raw p ≤ Bonferroni: none.

## S4 UMAP-5 (8 cells; Holm over 8; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A2:umap5 trees | -0.00065 | -0.68 | 0.8055 | -0.00122 | -0.00023 | -0.00018 | -0.20 bp | -0.60 bp | -0.00033, -0.00072, -0.00065 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap5 ridge | -0.00026 | 0.63 | 0.8055 | 0.00008 | -0.00057 | -0.00045 | -0.74 bp | -2.02 bp | -0.00005, -0.00004, -0.00013 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap5 trees | -0.00010 | 0.71 | 0.8055 | -0.00042 | 0.00048 | -0.00049 | -0.10 bp | -1.03 bp | -0.00023, -0.00059, -0.00033 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A2:umap5 ridge | -0.00095 | 0.84 | 0.8055 | 0.00041 | -0.00213 | -0.00170 | -1.75 bp | -4.48 bp | -0.00013, -0.00030, -0.00036 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A2:umap5 trees | 0.00106 | 1.34 | 0.5441 | 0.00599 | -0.00403 | 0.00014 | 1.54 bp | 1.23 bp | -0.00002, -0.00066, 0.00190 | no (1_holm, 5_placebo) |
| 4h | A2:umap5 ridge | -0.00205 | 1.29 | 0.5441 | 0.00323 | -0.00879 | -0.00057 | 1.55 bp | -0.87 bp | -0.00024, -0.00075, -0.00141 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1d | A2:umap5 trees | 0.00860 | 2.06 | 0.1566 | 0.02292 | -0.00308 | -0.00010 | 4.09 bp | 3.32 bp | -0.00772, -0.00036, -0.00838 | no (1_holm, 3_periods) |
| 1d | A2:umap5 ridge | 0.00688 | 2.02 | 0.1566 | 0.01268 | -0.00315 | 0.01204 | 6.62 bp | 5.65 bp | -0.00046, 0.00023, -0.00353 | no (1_holm) |

S4_umap5: Holm p ≤ 0.05 in 0 of 8; all conditions met: none; raw p ≤ Bonferroni: none.

## S4 UMAP-20 (8 cells; Holm over 8; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A2:umap20 trees | -0.00107 | -1.46 | 1.0000 | -0.00061 | -0.00207 | -0.00012 | -1.38 bp | -2.95 bp | -0.00017, -0.00019, -0.00037 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap20 ridge | -0.00035 | 0.34 | 1.0000 | -0.00027 | -0.00048 | -0.00027 | -0.82 bp | -2.05 bp | -0.00023, -0.00025, -0.00029 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap20 trees | -0.00185 | 0.37 | 1.0000 | 0.00117 | -0.00559 | -0.00141 | -1.47 bp | -3.13 bp | 0.00052, -0.00107, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap20 ridge | -0.00172 | 0.09 | 1.0000 | -0.00246 | -0.00151 | -0.00050 | -0.59 bp | -1.86 bp | -0.00169, -0.00178, -0.00175 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A2:umap20 trees | -0.00014 | 1.62 | 0.4190 | 0.00401 | -0.00546 | 0.00106 | -3.88 bp | -5.13 bp | 0.00087, -0.00632, -0.00480 | no (1_holm, 2_gain, 4_sign, 5_placebo) |
| 4h | A2:umap20 ridge | -0.00225 | 0.55 | 1.0000 | -0.00129 | -0.00639 | 0.00357 | 0.31 bp | -1.03 bp | -0.00297, -0.00284, -0.00314 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1d | A2:umap20 trees | -0.00772 | 0.77 | 1.0000 | 0.02507 | -0.05561 | 0.00697 | -5.59 bp | -8.21 bp | -0.01303, -0.00927, -0.01787 | no (1_holm, 2_gain, 4_sign) |
| 1d | A2:umap20 ridge | 0.00474 | 1.54 | 0.4334 | 0.01202 | -0.01338 | 0.02026 | 22.86 bp | 20.77 bp | -0.00786, -0.00227, -0.00720 | no (1_holm) |

S4_umap20: Holm p ≤ 0.05 in 0 of 8; all conditions met: none; raw p ≤ Bonferroni: none.

## S4 PCA-10 (8 cells; Holm over 8; conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A2:pca10 trees | -0.00040 | 0.21 | 1.0000 | -0.00085 | -0.00017 | 0.00020 | -1.40 bp | -3.05 bp | -0.00035, -0.00057, -0.00048 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:pca10 ridge | -0.00028 | -0.31 | 1.0000 | -0.00019 | -0.00041 | -0.00022 | -1.06 bp | -2.48 bp | 0.00015, -0.00047, -0.00025 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:pca10 trees | -0.00043 | 0.48 | 1.0000 | -0.00074 | -0.00025 | -0.00008 | -1.20 bp | -2.31 bp | -0.00027, -0.00027, -0.00072 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:pca10 ridge | -0.00099 | -0.14 | 1.0000 | -0.00049 | -0.00159 | -0.00095 | -1.68 bp | -4.73 bp | 0.00044, -0.00223, -0.00105 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A2:pca10 trees | 0.00328 | 2.05 | 0.1617 | 0.00574 | 0.00204 | 0.00035 | -0.15 bp | -1.02 bp | -0.00241, -0.00202, -0.00128 | no (1_holm, 4_sign) |
| 4h | A2:pca10 ridge | -0.00179 | 0.65 | 1.0000 | 0.00218 | -0.00496 | -0.00428 | -0.04 bp | -3.19 bp | -0.00079, -0.00755, -0.00380 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1d | A2:pca10 trees | 0.00643 | 1.95 | 0.1798 | 0.01122 | 0.00434 | 0.00054 | -5.02 bp | -6.03 bp | -0.01046, -0.00231, -0.00237 | no (1_holm, 4_sign) |
| 1d | A2:pca10 ridge | 0.00175 | 1.55 | 0.3638 | 0.00012 | 0.00337 | 0.00225 | 6.03 bp | 5.41 bp | -0.00187, -0.00340, -0.00241 | no (1_holm) |

S4_pca10: Holm p ≤ 0.05 in 0 of 8; all conditions met: none; raw p ≤ Bonferroni: none.

## S4c UMAP-10 against PCA-10 (8 tests; Diebold–Mariano on squared errors, two-sided; Holm over 8)

| horizon | model | R² UMAP-10 | R² PCA-10 | DM t (positive: UMAP better) | p two-sided | Holm p |
|---|---|---:|---:|---:|---:|---:|
| 15m | trees | 0.00083 | 0.00090 | -0.17 | 0.8617 | 1.0000 |
| 15m | ridge | 0.00102 | 0.00084 | 1.02 | 0.3098 | 1.0000 |
| 1h | trees | 0.00293 | 0.00214 | 1.00 | 0.3183 | 1.0000 |
| 1h | ridge | 0.00197 | 0.00125 | 1.13 | 0.2601 | 1.0000 |
| 4h | trees | -0.00277 | 0.00320 | -2.86 | 0.0043 | 0.0340 |
| 4h | ridge | 0.00096 | 0.00024 | 0.30 | 0.7650 | 1.0000 |
| 1d | trees | 0.00368 | -0.00099 | 0.51 | 0.6116 | 1.0000 |
| 1d | ridge | 0.00312 | -0.00157 | 0.84 | 0.4016 | 1.0000 |

S4c_contrast: Holm p ≤ 0.05 in 1 of 8; all conditions met: 4h|trees; raw p ≤ Bonferroni: none.

## S5 log realised variance (28 cells; gain 1 − QLIKE(M + A_k)/QLIKE(M); one-sided Diebold–Mariano; Holm over 28; conditions 1, 2, 3, 5)

| horizon | cell | gain | DM t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | placebo gains | all conditions |
|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.15694 | -14.97 | 1.0000 | -0.44864 | -0.06060 | -0.04636 | -0.23517, -0.29905, -0.19594 | no (1_holm, 2_gain, 3_periods) |
| 15m | A2:umap10 trees | -0.00759 | -2.78 | 1.0000 | -0.01053 | -0.00740 | -0.00588 | -0.00485, -0.00445, -0.00362 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:loose trees | -0.00304 | -1.25 | 1.0000 | -0.00368 | -0.00147 | -0.00383 | -0.00555, -0.00266, -0.00689 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:tight trees | -0.00222 | -0.87 | 1.0000 | -0.00991 | -0.00072 | 0.00150 | -0.00391, -0.00442, -0.00533 | no (1_holm, 2_gain, 3_periods) |
| 15m | A2:umap10 ridge | -0.00722 | -2.10 | 1.0000 | -0.02383 | 0.00508 | -0.00617 | -0.00577, -0.01053, -0.01196 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:loose ridge | -0.00935 | -4.30 | 1.0000 | -0.01111 | -0.01256 | -0.00576 | 0.00060, -0.00437, -0.00076 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 15m | A3:tight ridge | -0.00680 | -3.66 | 1.0000 | -0.00877 | -0.01187 | -0.00164 | -0.00041, -0.00495, -0.00044 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A1 ridge | -0.36375 | -13.14 | 1.0000 | -0.88564 | -0.26369 | -0.10830 | -0.57308, -0.71618, -0.44135 | no (1_holm, 2_gain, 3_periods) |
| 1h | A2:umap10 trees | -0.01072 | -1.77 | 1.0000 | -0.00845 | -0.00952 | -0.01287 | -0.01399, -0.01019, -0.01845 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A3:loose trees | -0.00668 | -1.37 | 1.0000 | -0.00629 | 0.00293 | -0.01300 | -0.01160, -0.01119, -0.01912 | no (1_holm, 2_gain, 3_periods) |
| 1h | A3:tight trees | -0.00524 | -1.22 | 1.0000 | -0.01873 | 0.00647 | -0.00434 | -0.00892, -0.00869, -0.01064 | no (1_holm, 2_gain, 3_periods) |
| 1h | A2:umap10 ridge | -0.00836 | -1.46 | 1.0000 | -0.01035 | -0.01371 | -0.00390 | -0.01110, -0.01293, -0.01004 | no (1_holm, 2_gain, 3_periods) |
| 1h | A3:loose ridge | -0.01059 | -2.47 | 1.0000 | -0.00072 | -0.01680 | -0.01279 | -0.00198, -0.00369, -0.00037 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1h | A3:tight ridge | -0.00867 | -2.05 | 1.0000 | -0.00020 | -0.01515 | -0.00985 | -0.00388, -0.00432, 0.00039 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A1 ridge | -0.90465 | -7.90 | 1.0000 | -2.02511 | -0.99760 | -0.17087 | -1.33619, -1.36677, -1.02465 | no (1_holm, 2_gain, 3_periods) |
| 4h | A2:umap10 trees | -0.02517 | -2.58 | 1.0000 | -0.02714 | -0.02936 | -0.02167 | -0.01958, -0.01328, -0.02273 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:loose trees | -0.01530 | -1.51 | 1.0000 | -0.00290 | 0.00138 | -0.03225 | -0.02201, -0.00641, -0.01966 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight trees | -0.01764 | -1.47 | 1.0000 | 0.00636 | -0.00590 | -0.03964 | -0.02858, -0.00822, -0.00921 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A2:umap10 ridge | -0.00635 | -0.83 | 1.0000 | 0.00280 | -0.01391 | -0.00809 | -0.03119, -0.01224, -0.00212 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:loose ridge | -0.01891 | -2.55 | 1.0000 | -0.01663 | -0.00548 | -0.02718 | -0.00749, -0.01565, -0.01041 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight ridge | -0.01617 | -1.96 | 1.0000 | -0.01291 | -0.00096 | -0.02593 | -0.01334, -0.02038, -0.00776 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A1 ridge | -1.59245 | -3.34 | 1.0000 | -4.06190 | -1.03225 | -0.16070 | -2.00919, -1.71917, -1.61244 | no (1_holm, 2_gain, 3_periods) |
| 1d | A2:umap10 trees | -0.07363 | -2.11 | 1.0000 | -0.12021 | -0.12955 | 0.00455 | -0.09527, -0.06998, -0.09690 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:loose trees | -0.04484 | -1.30 | 1.0000 | -0.11591 | 0.06493 | -0.04462 | -0.15906, -0.11635, -0.10466 | no (1_holm, 2_gain, 3_periods) |
| 1d | A3:tight trees | -0.00614 | -0.22 | 1.0000 | -0.05964 | 0.08954 | -0.01393 | -0.17242, -0.08427, -0.10854 | no (1_holm, 2_gain, 3_periods) |
| 1d | A2:umap10 ridge | -0.01692 | -0.76 | 1.0000 | -0.02822 | 0.03629 | -0.03992 | -0.08668, -0.06185, -0.03085 | no (1_holm, 2_gain, 3_periods) |
| 1d | A3:loose ridge | -0.02367 | -1.30 | 1.0000 | -0.03660 | 0.03857 | -0.05077 | -0.02733, -0.08035, -0.01847 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:tight ridge | -0.02120 | -1.20 | 1.0000 | -0.01285 | 0.03439 | -0.05959 | -0.03757, -0.07430, -0.02241 | no (1_holm, 2_gain, 3_periods) |

S5_variance: Holm p ≤ 0.05 in 0 of 28; all conditions met: none; raw p ≤ Bonferroni: none.

Cells passing the primary family: none.
