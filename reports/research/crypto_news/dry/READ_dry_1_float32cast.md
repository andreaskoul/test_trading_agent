# DRY RUN 1 (superseded): read.py cast A1 and A2 to float32, unlike the development pass; kept as the record of that defect

Window scored: 2021-01-01 – 2021-12-31 23:59:59; training from 2020-01-01; θ 0.94; placebo shifts (26, 52, 78) weeks. Gains are out-of-sample R² minus that of M with the same model.

Rows per horizon: {'15m': {'candles': 35039, 'target_and_M': 34692, 'scored': 34692, 'target_missing_minute': 72}, '1h': {'candles': 35039, 'target_and_M': 34674, 'scored': 34674, 'target_missing_minute': 93}, '4h': {'candles': 35039, 'target_and_M': 34590, 'scored': 34590, 'target_missing_minute': 177}, '1d': {'candles': 35039, 'target_and_M': 34030, 'scored': 34030, 'target_missing_minute': 737}}

Quality gate: passed

## Primary family (A4: 28 cells, Holm over 28, conditions 1–5)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00104 | -0.28 | 1.0000 | -0.00114 | -0.00089 | -0.00113 | -0.78 bp | -1.68 bp | -0.00093, -0.00156, -0.00129 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A2:umap10 trees | -0.00057 | -0.27 | 1.0000 | -0.00088 | -0.00056 | 0.00015 | -1.07 bp | -2.38 bp | -0.00015, -0.00049, -0.00047 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:loose trees | -0.00068 | -0.84 | 1.0000 | -0.00084 | -0.00075 | -0.00019 | -1.73 bp | -3.64 bp | -0.00039, -0.00058, -0.00063 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight trees | -0.00003 | 0.97 | 1.0000 | -0.00052 | 0.00037 | 0.00027 | -1.17 bp | -2.92 bp | -0.00061, -0.00056, -0.00017 | no (1_holm, 2_gain, 4_sign) |
| 15m | A2:umap10 ridge | -0.00002 | 0.86 | 1.0000 | -0.00000 | 0.00014 | -0.00037 | -1.01 bp | -2.51 bp | -0.00057, -0.00040, -0.00022 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:loose ridge | -0.00027 | -1.58 | 1.0000 | -0.00026 | -0.00027 | -0.00029 | -1.23 bp | -2.78 bp | -0.00002, -0.00007, 0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 15m | A3:tight ridge | -0.00003 | 0.67 | 1.0000 | -0.00015 | 0.00022 | -0.00027 | -1.32 bp | -3.08 bp | 0.00004, -0.00000, 0.00009 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A1 ridge | -0.00215 | 0.19 | 1.0000 | -0.00361 | -0.00081 | -0.00149 | -1.24 bp | -2.15 bp | -0.00211, -0.00218, -0.00250 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A2:umap10 trees | -0.00104 | -0.12 | 1.0000 | -0.00192 | 0.00022 | -0.00156 | -0.18 bp | -0.82 bp | -0.00034, -0.00051, -0.00059 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:loose trees | -0.00042 | 0.15 | 1.0000 | -0.00025 | -0.00041 | -0.00083 | -0.83 bp | -1.78 bp | 0.00049, 0.00011, 0.00005 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:tight trees | -0.00049 | 0.88 | 1.0000 | -0.00260 | 0.00139 | 0.00054 | 0.62 bp | -0.67 bp | -0.00126, -0.00064, -0.00096 | no (1_holm, 2_gain, 4_sign) |
| 1h | A2:umap10 ridge | -0.00011 | 0.99 | 1.0000 | -0.00022 | 0.00069 | -0.00140 | -2.33 bp | -5.59 bp | -0.00118, -0.00154, -0.00088 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A3:loose ridge | -0.00111 | -1.92 | 1.0000 | -0.00108 | -0.00107 | -0.00128 | -3.08 bp | -6.42 bp | -0.00016, -0.00021, 0.00017 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1h | A3:tight ridge | -0.00054 | -0.67 | 1.0000 | -0.00083 | 0.00006 | -0.00105 | -2.96 bp | -6.34 bp | 0.00012, 0.00009, 0.00017 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A1 ridge | -0.00263 | 0.03 | 1.0000 | -0.00462 | -0.00120 | -0.00108 | -1.42 bp | -2.63 bp | -0.00188, -0.00358, -0.00406 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A2:umap10 trees | 0.00028 | 1.33 | 1.0000 | -0.00017 | 0.00197 | -0.00208 | 1.31 bp | 0.33 bp | -0.00151, -0.00365, -0.00203 | no (1_holm, 3_periods) |
| 4h | A3:loose trees | 0.00033 | 1.07 | 1.0000 | 0.00107 | 0.00078 | -0.00214 | 2.09 bp | 1.42 bp | 0.00296, 0.00160, 0.00296 | no (1_holm, 5_placebo) |
| 4h | A3:tight trees | -0.00048 | 1.01 | 1.0000 | -0.00681 | 0.00695 | -0.00129 | 1.40 bp | 0.49 bp | 0.00160, 0.00180, 0.00093 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A2:umap10 ridge | -0.00072 | 0.93 | 1.0000 | -0.00009 | 0.00135 | -0.00615 | 0.85 bp | -2.44 bp | -0.00060, -0.00407, -0.00263 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 4h | A3:loose ridge | -0.00242 | -0.78 | 1.0000 | -0.00463 | -0.00172 | 0.00099 | 0.94 bp | 0.74 bp | -0.00097, -0.00149, -0.00162 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 4h | A3:tight ridge | -0.00229 | -0.69 | 1.0000 | -0.00476 | -0.00128 | 0.00113 | 0.72 bp | 0.55 bp | -0.00107, -0.00146, -0.00147 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A1 ridge | 0.00138 | 0.93 | 1.0000 | 0.00107 | 0.00816 | -0.00949 | -3.38 bp | -5.07 bp | 0.00327, -0.00118, -0.00572 | no (1_holm, 4_sign, 5_placebo) |
| 1d | A2:umap10 trees | -0.00194 | 0.86 | 1.0000 | 0.00412 | -0.00782 | -0.00406 | -1.56 bp | -2.96 bp | -0.00772, -0.00747, -0.00637 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1d | A3:loose trees | 0.00846 | 2.05 | 0.5671 | 0.02948 | -0.00423 | -0.01192 | 13.40 bp | 12.07 bp | 0.00253, 0.00179, 0.01326 | no (1_holm, 3_periods, 5_placebo) |
| 1d | A3:tight trees | -0.00566 | 0.53 | 1.0000 | -0.00029 | -0.00346 | -0.02009 | -1.54 bp | -3.16 bp | 0.00060, 0.00826, 0.01496 | no (1_holm, 2_gain, 3_periods, 4_sign, 5_placebo) |
| 1d | A2:umap10 ridge | 0.00073 | 0.65 | 1.0000 | 0.00140 | -0.00043 | 0.00137 | -0.30 bp | -1.01 bp | -0.00363, -0.00634, -0.00299 | no (1_holm, 4_sign) |
| 1d | A3:loose ridge | -0.00040 | -0.59 | 1.0000 | -0.00098 | -0.00042 | 0.00078 | 8.42 bp | 8.23 bp | -0.00002, -0.00032, -0.00014 | no (1_holm, 2_gain, 3_periods, 5_placebo) |
| 1d | A3:tight ridge | -0.00046 | -0.55 | 1.0000 | -0.00139 | -0.00014 | 0.00085 | 8.42 bp | 8.23 bp | -0.00046, -0.00046, -0.00046 | no (1_holm, 2_gain, 3_periods, 5_placebo) |

## As registered on 2026-12-05 (16 cells, Holm over 16, conditions 1–4; a record, not the decision)

| horizon | cell | R² gain | CW t | Holm p | gain 2021-01..04 | gain 2021-05..08 | gain 2021-09..12 | sign 5 bp | 10 bp | placebo gains | pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15m | A1 ridge | -0.00104 | -0.28 | 1.0000 | -0.00114 | -0.00089 | -0.00113 | -0.78 bp | -1.68 bp | -0.00093, -0.00156, -0.00129 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A2:umap10 trees | -0.00067 | 0.06 | 1.0000 | -0.00014 | -0.00118 | -0.00086 | -1.34 bp | -2.66 bp | -0.00063, -0.00046, -0.00104 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:loose trees | -0.00114 | -1.28 | 1.0000 | -0.00153 | -0.00101 | -0.00047 | -2.34 bp | -4.36 bp | -0.00024, -0.00031, -0.00064 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 15m | A3:tight trees | -0.00011 | 1.12 | 1.0000 | -0.00058 | 0.00017 | 0.00040 | -2.49 bp | -5.06 bp | -0.00032, -0.00023, 0.00009 | no (1_holm, 2_gain, 4_sign) |
| 1h | A1 ridge | -0.00215 | 0.19 | 1.0000 | -0.00361 | -0.00081 | -0.00149 | -1.24 bp | -2.15 bp | -0.00211, -0.00218, -0.00250 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A2:umap10 trees | -0.00081 | 1.28 | 1.0000 | -0.00110 | 0.00059 | -0.00287 | -0.62 bp | -1.95 bp | -0.00037, -0.00192, -0.00104 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1h | A3:loose trees | -0.00041 | 1.22 | 1.0000 | 0.00026 | 0.00003 | -0.00274 | 0.32 bp | -1.32 bp | 0.00130, -0.00004, 0.00053 | no (1_holm, 2_gain, 4_sign) |
| 1h | A3:tight trees | -0.00090 | 0.95 | 1.0000 | -0.00190 | 0.00026 | -0.00091 | -0.93 bp | -2.91 bp | 0.00116, 0.00160, 0.00044 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A1 ridge | -0.00263 | 0.03 | 1.0000 | -0.00462 | -0.00120 | -0.00108 | -1.42 bp | -2.63 bp | -0.00188, -0.00358, -0.00406 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A2:umap10 trees | -0.00352 | 1.29 | 1.0000 | -0.00254 | -0.00441 | -0.00390 | 0.19 bp | -1.21 bp | 0.00070, -0.00477, -0.00346 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A3:loose trees | -0.00452 | 1.47 | 0.9979 | 0.00519 | -0.01210 | -0.01079 | -2.66 bp | -4.72 bp | 0.00601, 0.00146, 0.00472 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 4h | A3:tight trees | -0.00970 | 0.65 | 1.0000 | -0.02527 | 0.00617 | -0.00698 | -5.57 bp | -7.76 bp | 0.00571, 0.00184, 0.00283 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1d | A1 ridge | 0.00138 | 0.93 | 1.0000 | 0.00107 | 0.00816 | -0.00949 | -3.38 bp | -5.07 bp | 0.00327, -0.00118, -0.00572 | no (1_holm, 4_sign) |
| 1d | A2:umap10 trees | -0.01216 | 1.61 | 0.8132 | 0.00032 | -0.02183 | -0.02064 | -1.60 bp | -3.76 bp | 0.00470, -0.01377, 0.00819 | no (1_holm, 2_gain, 3_periods, 4_sign) |
| 1d | A3:loose trees | 0.01417 | 3.03 | 0.0193 | 0.05057 | 0.00794 | -0.04786 | 5.11 bp | 2.22 bp | 0.02492, 0.00875, 0.03767 | **yes** |
| 1d | A3:tight trees | -0.03003 | 1.04 | 1.0000 | -0.03671 | -0.00354 | -0.06171 | -20.67 bp | -23.63 bp | 0.01457, 0.02283, 0.03875 | no (1_holm, 2_gain, 3_periods, 4_sign) |

Cells passing the primary family: none.
