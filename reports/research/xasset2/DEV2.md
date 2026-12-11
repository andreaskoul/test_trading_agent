# xa-2 inner evaluation (open window, refits 2022-01-01, 2023-01-01, 2024-01-01)

Written by `research/xasset2/dev2.py` (PREREG_xasset2.md §6.2, amendment A5). Decisions from 2018-08-01; each refit is fitted to its time less 24 h and forecasts its calendar year. Development numbers are leads, not evidence: the power gate halves them before use (§9).

## D-P configuration (A5 item 1: mean of nine inner losses, 3 refits × seeds 0–2)

| d | L | inner loss, 2022 s0–s2 · 2023 s0–s2 · 2024 s0–s2 | mean | epochs |
|---:|---:|---|---:|---|
| 32 | 1 | 0.68333, 0.68272, 0.68653 · 0.91214, 0.89737, 0.90891 · 0.84267, 0.83935, 0.84081 | 0.81043 | [7, 9, 6, 12, 8, 9, 8, 11, 8] |
| 32 | 2 | 0.68430, 0.68306, 0.68703 · 0.90425, 0.89859, 0.90897 · 0.83911, 0.84184, 0.84192 | 0.80990 | [7, 9, 6, 8, 8, 9, 12, 7, 8] |
| 64 | 1 | 0.68601, 0.68844, 0.69218 · 0.91065, 0.90651, 0.89919 · 0.84260, 0.84312, 0.84581 | 0.81272 | [5, 6, 7, 6, 7, 5, 5, 7, 4] |
| 64 | 2 | 0.68709, 0.69024, 0.69104 · 0.90988, 0.90445, 0.89887 · 0.84242, 0.84254, 0.84711 | 0.81263 | [5, 6, 7, 6, 7, 5, 5, 5, 4] |

Chosen: d = 32, L = 2.

## Primary cells on the inner span (pooled 2022–24)

| cell | statistic | NW se | t | one-sided p | conditions (2022, 2023, 2024) | n inner | n test | power | confirmatory |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| P-vol-1 | 0.0134723 | 0.00318 | 4.23 | 1.151e-05 | ratio<=0.99 ✓, every_year ✓ | 26301 | 16775 | 0.076 | no |
| P-vol-4 | 0.0120822 | 0.00289 | 4.18 | 1.474e-05 | ratio<=0.99 ✓, every_year ✓ | 26296 | 16772 | 0.073 | no |
| P-vol-24 | 0.0133295 | 0.00289 | 4.62 | 1.949e-06 | ratio<=0.99 ✓, every_year ✓ | 26280 | 16752 | 0.100 | no |
| B-vol-1 | 0.00147897 | 0.000439 | 3.37 | 0.0003752 | ratio<=0.99 ✗, every_year ✓ | 26301 | 16775 | 0.038 | no |
| B-vol-4 | 0.00186359 | 0.000581 | 3.21 | 0.0006692 | ratio<=0.99 ✗, every_year ✓ | 26296 | 16772 | 0.033 | no |
| B-vol-24 | 0.000867311 | 0.000965 | 0.90 | 0.1843 | ratio<=0.99 ✗, every_year ✗ | 26280 | 16752 | 0.003 | no |
| P-ret-4 | -2.25994e-05 | 0.000134 | -0.17 | 0.5669 | net_hR>=0 ✗, every_year ✗, ic>0 ✓ | 6575 | 4194 | 0.001 | no |
| P-ret-24 | 0.00209283 | 0.000778 | 2.69 | 0.003557 | net_hR>=0 ✓, every_year ✓, ic>0 ✓ | 1096 | 698 | 0.020 | no |
| B-ret-4 | 9.80848e-08 | 3.73e-07 | 0.26 | 0.3964 | timing_beats_long_hR ✗, every_year ✗ | 26296 | 16772 | 0.001 | no |
| B-ret-24 | 1.29736e-06 | 1.44e-05 | 0.09 | 0.464 | timing_beats_long_hR ✓, every_year ✗ | 26280 | 16752 | 0.001 | no |
| N-vol-1 | -0.00586413 | 0.000888 | -6.61 | 1 | ratio<=0.99 ✗, every_year ✗ | 26301 | 10103 | 0.000 | no |
| N-vol-4 | -0.00766936 | 0.00127 | -6.05 | 1 | ratio<=0.99 ✗, every_year ✗ | 26296 | 10102 | 0.000 | no |
| N-vol-24 | -0.0103961 | 0.00303 | -3.44 | 0.9997 | ratio<=0.99 ✗, every_year ✗ | 26280 | 10090 | 0.000 | no |
| N-ret-4 | -6.08061e-05 | 0.000103 | -0.59 | 0.7231 | pn_net_hR>=0 ✗, every_year ✗ | 6575 | 2526 | 0.000 | no |
| N-ret-24 | -0.00109039 | 0.000683 | -1.60 | 0.9448 | pn_net_hR>=0 ✓, every_year ✗ | 1096 | 420 | 0.000 | no |

Confirmatory cells (power ≥ 0.5): none.

N cells' n test: the covered share of the test window from §2.4's dates, 421 of 699 days (0.6023).

Volatility statistic: the mean over decision times of the cross-coin mean QLIKE(base) − QLIKE(model) (> 0: the model is better). P-ret: the mean net per period of the E1 book at 7 bp per side. B-ret: Clark–West. N-ret: D-PN's E1 net minus D-P's, per covered period.

### Volatility cells: QLIKE ratio

* P-vol-1: ratio 0.9515; by year {'2022': 0.007657481764692875, '2023': 0.017256004362272665, '2024': 0.01549915222384298}
* P-vol-4: ratio 0.9502; by year {'2022': 0.006912854506722561, '2023': 0.017285654779575853, '2024': 0.01205124961934695}
* P-vol-24: ratio 0.9318; by year {'2022': 0.0063925515303338365, '2023': 0.016551726008054175, '2024': 0.017044169647084304}
* B-vol-1: ratio 0.9947; by year {'2022': 0.0021676222347900937, '2023': 0.0009753083395339923, '2024': 0.0012943060148416733}
* B-vol-4: ratio 0.9923; by year {'2022': 0.002549197667924201, '2023': 0.0011341847493462865, '2024': 0.0019068599436011312}
* B-vol-24: ratio 0.9956; by year {'2022': 0.0026940071136592413, '2023': -0.0009551250246488722, '2024': 0.0008628423742626354}
* N-vol-1: ratio 1.0222; by year {'2022': -0.0036921169515203613, '2023': -0.005269446544392473, '2024': -0.008623062586056014}
* N-vol-4: ratio 1.0332; by year {'2022': -0.005187395414506612, '2023': -0.009575567601122674, '2024': -0.008244838065090954}
* N-vol-24: ratio 1.0571; by year {'2022': -0.00827623712606661, '2023': -0.013335978502111144, '2024': -0.009576551365191165}

### Return cells

* P-ret-4: rank IC 0.0665 (t 27.23); book at 7 bp: net -0.23 bp per period (gross 8.07, turnover 1.18); at 10 bp: net -3.78 bp
* P-ret-24: rank IC 0.0733 (t 12.34); book at 7 bp: net 20.93 bp per period (gross 28.22, turnover 1.04); at 10 bp: net 17.80 bp
* B-ret-4: R² gain -0.00066, CW t 0.26; timing net at 10 bp -1.91 bp vs long -0.19 bp
* B-ret-24: R² gain -0.00757, CW t 0.09; timing net at 10 bp 7.36 bp vs long -1.38 bp
* N-ret-4: difference -0.61 bp per period (t -0.59, 6575 covered periods); D-PN's own net at 10 bp -3.15 bp
* N-ret-24: difference -10.90 bp per period (t -1.60, 1096 covered periods); D-PN's own net at 10 bp 8.25 bp

## Secondary (measurement)

* S1 vol-1 D-P vs ridge: statistic 0.0172655, t 7.23, ratio 0.9387
* S1 vol-1 D-P vs gbm: statistic -0.000159995, t -0.13, ratio 1.0006
* S2 vol-1 D-P vs D-PnoX: statistic 0.00610293, t 6.96, ratio 0.9775
* S3 vol-1 D-PN vs D-PN-pca: statistic 6.87458e-05, t 0.08, ratio 0.9997
* S8 vol-1 D-P vs D-P-2020: statistic 0.00453841, t 7.64, ratio 0.9831
* S4 vol-1 D-PN-noCC vs D-P: statistic -0.00849951, t -7.57, ratio 1.0321
* S6 vol-1 D-P vs V0 BTC/ETH: statistic 0.00729356, t 2.28, ratio 0.9802
* S6 vol-1 D-P vs V0 alts: statistic 0.013914, t 4.22, ratio 0.9487
* S6 vol-1 D-P vs V0 bucket 0: statistic -0.000375368, t -0.14, ratio 1.0014
* S6 vol-1 D-P vs V0 bucket 1: statistic 0.00866739, t 2.88, ratio 0.9653
* S6 vol-1 D-P vs V0 bucket 2: statistic 0.00347114, t 1.68, ratio 0.9835
* S6 vol-1 D-P vs V0 bucket 3: statistic 0.0220917, t 2.39, ratio 0.9364
* S6 vol-1 D-P vs V0 bucket 4: statistic 0.0797181, t 2.45, ratio 0.8007
* S6 vol-1 D-P vs V0 bucket 5: statistic 0.0156207, t 1.74, ratio 0.9486
* S1 vol-4 D-P vs ridge: statistic 0.0164765, t 7.70, ratio 0.9334
* S1 vol-4 D-P vs gbm: statistic 0.00177931, t 0.92, ratio 0.9924
* S2 vol-4 D-P vs D-PnoX: statistic 0.0038922, t 4.05, ratio 0.9835
* S3 vol-4 D-PN vs D-PN-pca: statistic 5.85186e-05, t 0.06, ratio 0.9998
* S8 vol-4 D-P vs D-P-2020: statistic 0.00581651, t 7.97, ratio 0.9754
* S4 vol-4 D-PN-noCC vs D-P: statistic -0.0108539, t -7.32, ratio 1.0470
* S6 vol-4 D-P vs V0 BTC/ETH: statistic 0.00758691, t 2.43, ratio 0.9755
* S6 vol-4 D-P vs V0 alts: statistic 0.012403, t 4.13, ratio 0.9479
* S6 vol-4 D-P vs V0 bucket 0: statistic -0.00101164, t -0.44, ratio 1.0047
* S6 vol-4 D-P vs V0 bucket 1: statistic 0.0114914, t 1.74, ratio 0.9494
* S6 vol-4 D-P vs V0 bucket 2: statistic 0.00829438, t 3.24, ratio 0.9501
* S6 vol-4 D-P vs V0 bucket 3: statistic 0.0161848, t 2.50, ratio 0.9500
* S6 vol-4 D-P vs V0 bucket 4: statistic 0.0511172, t 3.44, ratio 0.8417
* S6 vol-4 D-P vs V0 bucket 5: statistic 0.0156591, t 2.43, ratio 0.9423
* S1 vol-24 D-P vs ridge: statistic 0.0131145, t 4.94, ratio 0.9328
* S1 vol-24 D-P vs gbm: statistic 0.0118129, t 4.24, ratio 0.9391
* S2 vol-24 D-P vs D-PnoX: statistic 0.00666274, t 3.02, ratio 0.9648
* S3 vol-24 D-PN vs D-PN-pca: statistic -0.00347575, t -2.39, ratio 1.0184
* S8 vol-24 D-P vs D-P-2020: statistic 0.00643387, t 4.15, ratio 0.9658
* S4 vol-24 D-PN-noCC vs D-P: statistic -0.0106289, t -3.81, ratio 1.0584
* S6 vol-24 D-P vs V0 BTC/ETH: statistic 0.00866723, t 1.67, ratio 0.9616
* S6 vol-24 D-P vs V0 alts: statistic 0.0136604, t 4.69, ratio 0.9293
* S6 vol-24 D-P vs V0 bucket 0: statistic 0.0081293, t 2.12, ratio 0.9579
* S6 vol-24 D-P vs V0 bucket 1: statistic 0.0109171, t 2.17, ratio 0.9424
* S6 vol-24 D-P vs V0 bucket 2: statistic 0.0143311, t 6.31, ratio 0.8901
* S6 vol-24 D-P vs V0 bucket 3: statistic 0.022114, t 2.95, ratio 0.9122
* S6 vol-24 D-P vs V0 bucket 4: statistic 0.00622324, t 0.29, ratio 0.9778
* S6 vol-24 D-P vs V0 bucket 5: statistic 0.0174799, t 2.17, ratio 0.9004
* S1/S7 D-P-ret-1: IC 0.0632 (t 40.61); net at 7 bp -3.68 bp, at 10 bp -6.64 bp
* S1/S7 D-PN-ret-1: IC 0.0585 (t 39.03); net at 7 bp -3.82 bp, at 10 bp -6.30 bp
* S1/S7 ridge-ret-1: IC 0.0626 (t 42.58); net at 7 bp -5.61 bp, at 10 bp -8.69 bp
* S1/S7 gbm-ret-1: IC 0.0483 (t 34.26); net at 7 bp -7.40 bp, at 10 bp -11.44 bp
* S1/S7 D-PnoX-ret-1: IC 0.0510 (t 32.93); net at 7 bp -2.31 bp, at 10 bp -4.59 bp
* S1/S7 D-PN-pca-ret-1: IC 0.0521 (t 35.64); net at 7 bp -4.21 bp, at 10 bp -6.67 bp
* S1/S7 D-PN-noCC-ret-1: IC 0.0539 (t 36.15); net at 7 bp -4.02 bp, at 10 bp -6.35 bp
* S1/S7 D-P-2020-ret-1: IC 0.0558 (t 36.57); net at 7 bp -3.68 bp, at 10 bp -6.37 bp
* S1/S7 D-PN-ret-4: IC 0.0575 (t 22.93); net at 7 bp -0.83 bp, at 10 bp -3.15 bp
* S1/S7 ridge-ret-4: IC 0.0578 (t 20.82); net at 7 bp -1.52 bp, at 10 bp -3.82 bp
* S1/S7 gbm-ret-4: IC 0.0510 (t 21.33); net at 7 bp -0.22 bp, at 10 bp -3.56 bp
* S1/S7 D-PnoX-ret-4: IC 0.0514 (t 20.21); net at 7 bp 2.14 bp, at 10 bp -0.51 bp
* S1/S7 D-PN-pca-ret-4: IC 0.0535 (t 21.48); net at 7 bp -0.40 bp, at 10 bp -2.75 bp
* S1/S7 D-PN-noCC-ret-4: IC 0.0537 (t 21.22); net at 7 bp -0.57 bp, at 10 bp -2.60 bp
* S1/S7 D-P-2020-ret-4: IC 0.0497 (t 19.03); net at 7 bp 1.61 bp, at 10 bp -0.70 bp
* S2 book-4 D-P minus D-PnoX (hL): -2.37 bp per period, t -2.87
* S3 book-4 D-PN minus D-PN-pca (hL): -0.43 bp per period, t -0.52
* S8 book-4 D-P minus D-P-2020 (hL): -1.84 bp per period, t -1.78
* S1/S7 D-PN-ret-24: IC 0.0675 (t 10.56); net at 7 bp 10.02 bp, at 10 bp 8.25 bp
* S1/S7 ridge-ret-24: IC 0.0654 (t 9.07); net at 7 bp 10.97 bp, at 10 bp 9.58 bp
* S1/S7 gbm-ret-24: IC 0.0567 (t 9.91); net at 7 bp 21.14 bp, at 10 bp 17.55 bp
* S1/S7 D-PnoX-ret-24: IC 0.0575 (t 9.81); net at 7 bp 21.01 bp, at 10 bp 17.66 bp
* S1/S7 D-PN-pca-ret-24: IC 0.0672 (t 10.11); net at 7 bp 11.66 bp, at 10 bp 9.56 bp
* S1/S7 D-PN-noCC-ret-24: IC 0.0659 (t 10.22); net at 7 bp 11.79 bp, at 10 bp 9.94 bp
* S1/S7 D-P-2020-ret-24: IC 0.0538 (t 8.46); net at 7 bp 11.31 bp, at 10 bp 8.94 bp
* S2 book-24 D-P minus D-PnoX (hL): -0.08 bp per period, t -0.02
* S3 book-24 D-PN minus D-PN-pca (hL): -1.64 bp per period, t -0.32
* S8 book-24 D-P minus D-P-2020 (hL): 9.62 bp per period, t 1.88
* S B-ret-1: R² gain -0.00033, CW t -0.83
* S5 vol-target D-P: scaled Sharpe -0.32, unscaled -0.06
* S5 vol-target V0: scaled Sharpe -0.34, unscaled -0.06

## Refits

| refit | train rows | fit | stop | seconds |
|---|---:|---:|---:|---:|
| 2022-01-01 | 800550 | 679770 | 120090 | 1042 |
| 2023-01-01 | 1062896 | 902778 | 159451 | 1210 |
| 2024-01-01 | 1325666 | 1126106 | 198870 | 1613 |

Run time 7470 s.
