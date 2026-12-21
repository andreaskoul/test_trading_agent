# xa-2 locked test read (2025-01-01 – 2026-11-30)

Written by `research/xasset2/read2.py`. Code a196a52885f9. D-P and D-PN: d = 32, L = 2; 8 quarterly refits; 501,535 forecast rows.

Quality gate: passed

## Coverage (years of this read)

| year, horizon | eligible | expected | scored | share |
|---|---:|---:|---:|---:|
| 2025 H1 | 262,800 | 261,873 | 261,873 | 0.9965 |
| 2026 H1 | 240,480 | 239,656 | 239,656 | 0.9966 |
| 2025 H4 | 262,800 | 261,864 | 261,864 | 0.9964 |
| 2026 H4 | 240,390 | 239,560 | 239,560 | 0.9966 |
| 2025 H24 | 262,800 | 261,810 | 261,810 | 0.9962 |
| 2026 H24 | 239,790 | 238,924 | 238,924 | 0.9964 |

Eligible symbols by month: {'2025-01': 30, '2025-02': 30, '2025-03': 30, '2025-04': 30, '2025-05': 30, '2025-06': 30, '2025-07': 30, '2025-08': 30, '2025-09': 30, '2025-10': 30, '2025-11': 30, '2025-12': 30, '2026-01': 30, '2026-02': 30, '2026-03': 30, '2026-04': 30, '2026-05': 30, '2026-06': 30, '2026-07': 30, '2026-08': 30, '2026-09': 30, '2026-10': 30, '2026-11': 30}.

News-on forecast rows by set: {'umap10': 302196, 'pca10': 302196, 'nocc': 242436}.

## Primary cells

| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |
|---|---:|---:|---:|---:|---|---|---|---|---|
| P-vol-1 | 0.0553223 | 1.30 | 0.0975 | 1 | ratio<=0.99 ✓, every_year ✓ | no | no | [-0.02835, 0.139] | measurement only |
| P-vol-4 | 0.0168704 | 2.09 | 0.01847 | 0.2771 | ratio<=0.99 ✓, every_year ✓ | no | no | [0.001022, 0.03272] | propose a powered read on new data |
| P-vol-24 | -0.0353558 | -1.68 | 0.9534 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.07663, 0.005914] | measurement only |
| B-vol-1 | 0.00510839 | 1.24 | 0.108 | 1 | ratio<=0.99 ✓, every_year ✓ | no | no | [-0.002986, 0.0132] | measurement only |
| B-vol-4 | 0.000438649 | 0.27 | 0.3947 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.00278, 0.003657] | measurement only |
| B-vol-24 | -0.0102919 | -0.92 | 0.8216 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.03218, 0.0116] | measurement only |
| P-ret-4 | -0.000314465 | -2.17 | 0.9849 | 1 | net_hR>=0 ✗, every_year ✗, ic>0 ✓ | no | no | [-0.0005989, -3.007e-05] | stop |
| P-ret-24 | 0.000707386 | 0.83 | 0.203 | 1 | net_hR>=0 ✓, every_year ✓, ic>0 ✓ | no | no | [-0.000961, 0.002376] | measurement only |
| B-ret-4 | 2.26768e-07 | 1.09 | 0.1383 | 1 | timing_beats_long_hR ✓, every_year ✓ | no | no | [-1.818e-07, 6.353e-07] | measurement only |
| B-ret-24 | 6.18486e-06 | 1.13 | 0.1294 | 1 | timing_beats_long_hR ✓, every_year ✗ | no | no | [-4.55e-06, 1.692e-05] | measurement only |
| N-vol-1 | -0.016217 | -1.77 | 0.9616 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.03418, 0.001749] | measurement only |
| N-vol-4 | -0.0081507 | -2.63 | 0.9958 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.01422, -0.002082] | stop |
| N-vol-24 | -0.0146384 | -1.56 | 0.9402 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.03307, 0.003793] | measurement only |
| N-ret-4 | 0.000285356 | 1.70 | 0.04441 | 0.6218 | pn_net_hR>=0 ✗, every_year ✓ | no | no | [-4.333e-05, 0.000614] | propose a powered read on new data |
| N-ret-24 | -0.000457772 | -0.45 | 0.675 | 1 | pn_net_hR>=0 ✓, every_year ✗ | no | no | [-0.002435, 0.001519] | measurement only |

Volatility cells: QLIKE ratio and the statistic by year:

* P-vol-1: ratio 0.8090; by year {'2025': 0.09181, '2026': 0.01544}
* P-vol-4: ratio 0.9541; by year {'2025': 0.02935, '2026': 0.00323}
* P-vol-24: ratio 1.0746; by year {'2025': -0.02654, '2026': -0.04502}
* B-vol-1: ratio 0.9824; by year {'2025': 0.00913, '2026': 0.00072}
* B-vol-4: ratio 0.9988; by year {'2025': -0.00028, '2026': 0.00122}
* B-vol-24: ratio 1.0218; by year {'2025': -0.02052, '2026': 0.00092}
* N-vol-1: ratio 1.0707; by year {'2025': -0.01753, '2026': -0.01089}
* N-vol-4: ratio 1.0190; by year {'2025': -0.0079, '2026': -0.00916}
* N-vol-24: ratio 1.0211; by year {'2025': -0.02046, '2026': 0.00906}

Return cells:

* P-ret-4: rank IC 0.0409 (t 12.88); net -3.14 bp per period at 7 bp (gross 4.10, turnover 1.04), -6.25 bp at 10 bp; by year at 7 bp {'2025': -4.15, '2026': -2.04} bp
* P-ret-24: rank IC 0.0457 (t 6.25); net 7.07 bp per period at 7 bp (gross 14.83, turnover 1.11), 3.75 bp at 10 bp; by year at 7 bp {'2025': 13.2, '2026': 0.38} bp
* B-ret-4: R² gain 0.00030 (CW t 1.09); timing net at 10 bp 0.88 bp vs long -1.97 bp
* B-ret-24: R² gain -0.00014 (CW t 1.13); timing net at 10 bp 11.95 bp vs long -11.44 bp
* N-ret-4: difference 2.85 bp per covered period at 7 bp (t 1.70, 2526 periods), 4.26 bp at 10 bp; D-PN's own net at 10 bp -4.30 bp
* N-ret-24: difference -4.58 bp per covered period at 7 bp (t -0.45, 421 periods), -2.95 bp at 10 bp; D-PN's own net at 10 bp 0.85 bp

## Secondary (measurement only)

* S1 vol-1 D-P vs ridge: statistic 0.0538084 (t 1.57), ratio 0.8134
* S1 vol-1 D-P vs gbm: statistic 0.000784321 (t 0.44), ratio 0.9966
* S2 vol-1 D-P vs D-PnoX: statistic 0.00507855 (t 1.78), ratio 0.9788
* S3 vol-1 D-PN vs D-PN-pca: statistic 0.00434072 (t 1.88), ratio 0.9828
* S8 vol-1 D-P vs D-P-2020: statistic -0.00133245 (t -0.48), ratio 1.0057
* S4 vol-1 D-PN-noCC vs D-P: statistic -0.00585209 (t -5.33), ratio 1.0342
* S6 vol-1 D-P vs V0 BTC/ETH: statistic 0.0198945 (t 4.24), ratio 0.9337
* S6 vol-1 D-P vs V0 alts: statistic 0.0578502 (t 1.27), ratio 0.7998
* S6 vol-1 D-P vs V0 bucket 0: statistic 0.00723298 (t 2.09), ratio 0.9694
* S6 vol-1 D-P vs V0 bucket 1: statistic 0.0104681 (t 4.16), ratio 0.9540
* S6 vol-1 D-P vs V0 bucket 2: statistic 0.0190824 (t 1.73), ratio 0.9164
* S6 vol-1 D-P vs V0 bucket 3: statistic 0.0150032 (t 6.49), ratio 0.9189
* S6 vol-1 D-P vs V0 bucket 4: statistic 0.00586406 (t 1.92), ratio 0.9730
* S6 vol-1 D-P vs V0 bucket 5: statistic 1.13372 (t 1.08), ratio 0.4291
* S1 vol-4 D-P vs ridge: statistic 0.0318502 (t 2.71), ratio 0.9169
* S1 vol-4 D-P vs gbm: statistic 0.0230294 (t 1.11), ratio 0.9385
* S2 vol-4 D-P vs D-PnoX: statistic -0.00027392 (t -0.10), ratio 1.0007
* S3 vol-4 D-PN vs D-PN-pca: statistic 0.000953645 (t 0.94), ratio 0.9974
* S8 vol-4 D-P vs D-P-2020: statistic 0.0071633 (t 1.98), ratio 0.9800
* S4 vol-4 D-PN-noCC vs D-P: statistic -0.00879921 (t -5.85), ratio 1.0593
* S6 vol-4 D-P vs V0 BTC/ETH: statistic 0.0288692 (t 7.19), ratio 0.8918
* S6 vol-4 D-P vs V0 alts: statistic 0.0160098 (t 1.87), ratio 0.9573
* S6 vol-4 D-P vs V0 bucket 0: statistic 0.00989318 (t 1.59), ratio 0.9552
* S6 vol-4 D-P vs V0 bucket 1: statistic -0.00752045 (t -2.36), ratio 1.0399
* S6 vol-4 D-P vs V0 bucket 2: statistic 0.00418072 (t 0.22), ratio 0.9799
* S6 vol-4 D-P vs V0 bucket 3: statistic 0.0160111 (t 4.74), ratio 0.9067
* S6 vol-4 D-P vs V0 bucket 4: statistic 0.00342099 (t 0.31), ratio 0.9954
* S6 vol-4 D-P vs V0 bucket 5: statistic 0.296089 (t 1.27), ratio 0.6317
* S1 vol-24 D-P vs ridge: statistic -0.019082 (t -1.78), ratio 1.0389
* S1 vol-24 D-P vs gbm: statistic 0.0319373 (t 1.40), ratio 0.9409
* S2 vol-24 D-P vs D-PnoX: statistic 0.0209562 (t 1.67), ratio 0.9604
* S3 vol-24 D-PN vs D-PN-pca: statistic -0.0577856 (t -1.25), ratio 1.1229
* S8 vol-24 D-P vs D-P-2020: statistic -0.0216389 (t -0.88), ratio 1.0446
* S4 vol-24 D-PN-noCC vs D-P: statistic -0.00819751 (t -2.02), ratio 1.0629
* S6 vol-24 D-P vs V0 BTC/ETH: statistic -0.00311034 (t -0.42), ratio 1.0147
* S6 vol-24 D-P vs V0 alts: statistic -0.0376617 (t -1.69), ratio 1.0765
* S6 vol-24 D-P vs V0 bucket 0: statistic -0.00698331 (t -1.02), ratio 1.0422
* S6 vol-24 D-P vs V0 bucket 1: statistic -0.0526982 (t -8.40), ratio 1.3407
* S6 vol-24 D-P vs V0 bucket 2: statistic -0.0352045 (t -1.69), ratio 1.1942
* S6 vol-24 D-P vs V0 bucket 3: statistic -0.0543634 (t -0.91), ratio 1.0846
* S6 vol-24 D-P vs V0 bucket 4: statistic -0.0542487 (t -1.07), ratio 1.0553
* S6 vol-24 D-P vs V0 bucket 5: statistic 0.0841065 (t 1.15), ratio 0.8157
* S1/S7 D-P-ret-1: IC 0.0375 (t 18.70); net at 7 bp -4.48 bp, at 10 bp -7.06 bp
* S1/S7 D-PN-ret-1: IC 0.0423 (t 20.41); net at 7 bp -4.20 bp, at 10 bp -6.38 bp
* S1/S7 ridge-ret-1: IC 0.0443 (t 22.27); net at 7 bp -5.30 bp, at 10 bp -7.71 bp
* S1/S7 gbm-ret-1: IC 0.0341 (t 18.06); net at 7 bp -7.41 bp, at 10 bp -11.17 bp
* S1/S7 D-PnoX-ret-1: IC 0.0279 (t 13.96); net at 7 bp -3.71 bp, at 10 bp -5.73 bp
* S1/S7 D-PN-pca-ret-1: IC 0.0396 (t 19.89); net at 7 bp -4.31 bp, at 10 bp -6.54 bp
* S1/S7 D-PN-noCC-ret-1: IC 0.0421 (t 21.22); net at 7 bp -4.41 bp, at 10 bp -6.77 bp
* S1/S7 D-P-2020-ret-1: IC 0.0305 (t 15.33); net at 7 bp -3.55 bp, at 10 bp -5.64 bp
* S1/S7 D-PN-ret-4: IC 0.0481 (t 13.62); net at 7 bp -0.90 bp, at 10 bp -2.76 bp
* S1/S7 ridge-ret-4: IC 0.0479 (t 11.75); net at 7 bp -0.24 bp, at 10 bp -1.13 bp
* S1/S7 gbm-ret-4: IC 0.0345 (t 10.74); net at 7 bp -3.34 bp, at 10 bp -6.24 bp
* S1/S7 D-PnoX-ret-4: IC 0.0325 (t 9.99); net at 7 bp -3.14 bp, at 10 bp -5.68 bp
* S1/S7 D-PN-pca-ret-4: IC 0.0449 (t 13.03); net at 7 bp -1.86 bp, at 10 bp -3.84 bp
* S1/S7 D-PN-noCC-ret-4: IC 0.0502 (t 14.54); net at 7 bp 0.13 bp, at 10 bp -1.86 bp
* S1/S7 D-P-2020-ret-4: IC 0.0361 (t 11.12); net at 7 bp -2.55 bp, at 10 bp -4.96 bp
* S2 book-4 D-P minus D-PnoX (hL): -0.00 bp per period (t -0.00)
* S3 book-4 D-PN minus D-PN-pca (hL): 0.97 bp per period (t 1.32)
* S8 book-4 D-P minus D-P-2020 (hL): -0.60 bp per period (t -0.71)
* S1/S7 D-PN-ret-24: IC 0.0590 (t 6.85); net at 7 bp 9.08 bp, at 10 bp 7.32 bp
* S1/S7 ridge-ret-24: IC 0.0599 (t 6.05); net at 7 bp 8.43 bp, at 10 bp 7.56 bp
* S1/S7 gbm-ret-24: IC 0.0441 (t 5.70); net at 7 bp 8.81 bp, at 10 bp 5.67 bp
* S1/S7 D-PnoX-ret-24: IC 0.0385 (t 5.20); net at 7 bp 14.97 bp, at 10 bp 11.40 bp
* S1/S7 D-PN-pca-ret-24: IC 0.0627 (t 7.13); net at 7 bp 14.14 bp, at 10 bp 12.43 bp
* S1/S7 D-PN-noCC-ret-24: IC 0.0612 (t 7.18); net at 7 bp 15.03 bp, at 10 bp 13.15 bp
* S1/S7 D-P-2020-ret-24: IC 0.0440 (t 5.95); net at 7 bp 9.46 bp, at 10 bp 6.29 bp
* S2 book-24 D-P minus D-PnoX (hL): -7.90 bp per period (t -1.57)
* S3 book-24 D-PN minus D-PN-pca (hL): -5.06 bp per period (t -1.29)
* S8 book-24 D-P minus D-P-2020 (hL): -2.39 bp per period (t -0.54)
* S B-ret-1: R² gain -0.00005, CW t 0.22
* S5 vol-target D-P: Sharpe scaled -0.65, unscaled -0.59
* S5 vol-target V0: Sharpe scaled -0.54, unscaled -0.59

## Refits

| refit | train rows | fit | stop | seconds |
|---|---:|---:|---:|---:|
| 2025-01-01 | 1588450 | 1349486 | 238274 | 2457 |
| 2025-04-01 | 1652489 | 1403906 | 247893 | 2232 |
| 2025-07-01 | 1717846 | 1459466 | 257690 | 2103 |
| 2025-10-01 | 1784086 | 1515795 | 267624 | 2097 |
| 2026-01-01 | 1850326 | 1572070 | 277566 | 2622 |
| 2026-04-01 | 1915126 | 1627148 | 287288 | 2712 |
| 2026-07-01 | 1980646 | 1682856 | 297100 | 2713 |
| 2026-10-01 | 2046122 | 1738486 | 306946 | 2980 |

Run time 20429 s.
