# xa-2 dry run (2024, open window; checks the pipeline and the gate only)

Written by `research/xasset2/read2.py`. Code a196a52885f9. D-P and D-PN: d = 32, L = 2; 4 quarterly refits; 262,784 forecast rows.

Quality gate: passed

The B cells here are in-sample (centroids fitted on every development decision, A5 item 3) and no cell of this run is read as a result.

## Coverage (years of this read)

| year, horizon | eligible | expected | scored | share |
|---|---:|---:|---:|---:|
| 2024 H1 | 263,520 | 262,782 | 262,782 | 0.9972 |
| 2024 H4 | 263,430 | 262,686 | 262,686 | 0.9972 |
| 2024 H24 | 262,830 | 262,050 | 262,050 | 0.9970 |

Eligible symbols by month: {'2024-01': 30, '2024-02': 30, '2024-03': 30, '2024-04': 30, '2024-05': 30, '2024-06': 30, '2024-07': 30, '2024-08': 30, '2024-09': 30, '2024-10': 30, '2024-11': 30, '2024-12': 30}.

News-on forecast rows by set: {'umap10': 262784, 'pca10': 262784, 'nocc': 262784}.

## Primary cells

| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |
|---|---:|---:|---:|---:|---|---|---|---|---|
| P-vol-1 | 0.0195191 | 3.33 | 0.0004375 | 0.006563 | ratio<=0.99 ✓, every_year ✓ | no | no | [0.008023, 0.03102] | propose a powered read on new data |
| P-vol-4 | 0.0126256 | 3.17 | 0.0007589 | 0.01063 | ratio<=0.99 ✓, every_year ✓ | no | no | [0.004822, 0.02043] | propose a powered read on new data |
| P-vol-24 | 0.016363 | 2.49 | 0.006388 | 0.07051 | ratio<=0.99 ✓, every_year ✓ | no | no | [0.003483, 0.02924] | propose a powered read on new data |
| B-vol-1 | 0.00121081 | 2.52 | 0.005875 | 0.07051 | ratio<=0.99 ✗, every_year ✓ | no | no | [0.0002689, 0.002153] | propose a powered read on new data |
| B-vol-4 | 0.00196098 | 2.68 | 0.003681 | 0.04785 | ratio<=0.99 ✗, every_year ✓ | no | no | [0.0005268, 0.003395] | propose a powered read on new data |
| B-vol-24 | 0.00193417 | 1.43 | 0.07683 | 0.7683 | ratio<=0.99 ✗, every_year ✓ | no | no | [-0.000723, 0.004591] | measurement only |
| P-ret-4 | -0.000232939 | -1.08 | 0.8591 | 1 | net_hR>=0 ✗, every_year ✗, ic>0 ✓ | no | no | [-0.0006571, 0.0001912] | measurement only |
| P-ret-24 | 0.00104829 | 0.72 | 0.2364 | 1 | net_hR>=0 ✓, every_year ✓, ic>0 ✓ | no | no | [-0.001813, 0.00391] | measurement only |
| B-ret-4 | 1.91651e-07 | 0.56 | 0.2877 | 1 | timing_beats_long_hR ✗, every_year ✗ | no | no | [-4.788e-07, 8.621e-07] | measurement only |
| B-ret-24 | 5.05641e-06 | 0.44 | 0.329 | 1 | timing_beats_long_hR ✗, every_year ✗ | no | no | [-1.734e-05, 2.745e-05] | measurement only |
| N-vol-1 | -0.00509557 | -2.98 | 0.9986 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.008447, -0.001745] | stop |
| N-vol-4 | -0.00434832 | -1.44 | 0.9254 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.01026, 0.00156] | measurement only |
| N-vol-24 | -0.0078758 | -2.46 | 0.9931 | 1 | ratio<=0.99 ✗, every_year ✗ | no | no | [-0.01414, -0.001612] | stop |
| N-ret-4 | -7.27685e-05 | -0.39 | 0.6535 | 1 | pn_net_hR>=0 ✗, every_year ✗ | no | no | [-0.0004341, 0.0002885] | measurement only |
| N-ret-24 | 0.00015905 | 0.16 | 0.4362 | 1 | pn_net_hR>=0 ✓, every_year ✓ | no | no | [-0.001783, 0.002101] | measurement only |

Volatility cells: QLIKE ratio and the statistic by year:

* P-vol-1: ratio 0.9149; by year {'2024': 0.01952}
* P-vol-4: ratio 0.9436; by year {'2024': 0.01263}
* P-vol-24: ratio 0.9155; by year {'2024': 0.01636}
* B-vol-1: ratio 0.9947; by year {'2024': 0.00121}
* B-vol-4: ratio 0.9913; by year {'2024': 0.00196}
* B-vol-24: ratio 0.9900; by year {'2024': 0.00193}
* N-vol-1: ratio 1.0243; by year {'2024': -0.0051}
* N-vol-4: ratio 1.0205; by year {'2024': -0.00435}
* N-vol-24: ratio 1.0442; by year {'2024': -0.00788}

Return cells:

* P-ret-4: rank IC 0.0562 (t 13.05); net -2.33 bp per period at 7 bp (gross 6.12, turnover 1.21), -5.95 bp at 10 bp; by year at 7 bp {'2024': -2.33} bp
* P-ret-24: rank IC 0.0591 (t 5.54); net 10.48 bp per period at 7 bp (gross 17.29, turnover 0.97), 7.57 bp at 10 bp; by year at 7 bp {'2024': 10.48} bp
* B-ret-4: R² gain -0.00005 (CW t 0.56); timing net at 10 bp -1.18 bp vs long 2.34 bp
* B-ret-24: R² gain -0.00296 (CW t 0.44); timing net at 10 bp -12.70 bp vs long 12.68 bp
* N-ret-4: difference -0.73 bp per covered period at 7 bp (t -0.39, 2196 periods), 0.46 bp at 10 bp; D-PN's own net at 10 bp -5.49 bp
* N-ret-24: difference 1.59 bp per covered period at 7 bp (t 0.16, 366 periods), 2.78 bp at 10 bp; D-PN's own net at 10 bp 10.34 bp

## Secondary (measurement only)

* S1 vol-1 D-P vs ridge: statistic 0.0237487 (t 5.26), ratio 0.8984
* S1 vol-1 D-P vs gbm: statistic 0.000390345 (t 0.25), ratio 0.9981
* S2 vol-1 D-P vs D-PnoX: statistic 0.00509225 (t 4.80), ratio 0.9763
* S3 vol-1 D-PN vs D-PN-pca: statistic 0.00294949 (t 3.28), ratio 0.9865
* S8 vol-1 D-P vs D-P-2020: statistic 0.000845351 (t 1.10), ratio 0.9960
* S4 vol-1 D-PN-noCC vs D-P: statistic -0.0103195 (t -4.08), ratio 1.0491
* S6 vol-1 D-P vs V0 BTC/ETH: statistic 0.0217028 (t 3.55), ratio 0.9227
* S6 vol-1 D-P vs V0 alts: statistic 0.0193663 (t 3.24), ratio 0.9142
* S6 vol-1 D-P vs V0 bucket 0: statistic 0.00236708 (t 0.65), ratio 0.9874
* S6 vol-1 D-P vs V0 bucket 1: statistic 0.0359394 (t 1.61), ratio 0.8799
* S6 vol-1 D-P vs V0 bucket 2: statistic 0.0201139 (t 1.14), ratio 0.9256
* S6 vol-1 D-P vs V0 bucket 3: statistic 0.00471903 (t 1.88), ratio 0.9709
* S6 vol-1 D-P vs V0 bucket 4: statistic 0.0134455 (t 2.28), ratio 0.9352
* S6 vol-1 D-P vs V0 bucket 5: statistic 0.10701 (t 4.00), ratio 0.6940
* S1 vol-4 D-P vs ridge: statistic 0.0190298 (t 4.14), ratio 0.9174
* S1 vol-4 D-P vs gbm: statistic -0.00163476 (t -0.75), ratio 1.0077
* S2 vol-4 D-P vs D-PnoX: statistic 0.00259711 (t 1.71), ratio 0.9878
* S3 vol-4 D-PN vs D-PN-pca: statistic 0.00332962 (t 2.53), ratio 0.9848
* S8 vol-4 D-P vs D-P-2020: statistic -0.000627853 (t -0.43), ratio 1.0029
* S4 vol-4 D-PN-noCC vs D-P: statistic -0.0110507 (t -4.20), ratio 1.0522
* S6 vol-4 D-P vs V0 BTC/ETH: statistic 0.016433 (t 4.11), ratio 0.9348
* S6 vol-4 D-P vs V0 alts: statistic 0.0123544 (t 3.04), ratio 0.9443
* S6 vol-4 D-P vs V0 bucket 0: statistic 0.00256834 (t 0.84), ratio 0.9833
* S6 vol-4 D-P vs V0 bucket 1: statistic 0.0153914 (t 0.91), ratio 0.9560
* S6 vol-4 D-P vs V0 bucket 2: statistic 0.00625418 (t 0.71), ratio 0.9724
* S6 vol-4 D-P vs V0 bucket 3: statistic 0.0116305 (t 3.92), ratio 0.9137
* S6 vol-4 D-P vs V0 bucket 4: statistic 0.0052866 (t 1.78), ratio 0.9764
* S6 vol-4 D-P vs V0 bucket 5: statistic 0.102286 (t 3.82), ratio 0.7111
* S1 vol-24 D-P vs ridge: statistic 0.0144223 (t 2.47), ratio 0.9247
* S1 vol-24 D-P vs gbm: statistic 0.00577441 (t 1.07), ratio 0.9685
* S2 vol-24 D-P vs D-PnoX: statistic 0.00542093 (t 1.19), ratio 0.9703
* S3 vol-24 D-PN vs D-PN-pca: statistic -0.00101244 (t -0.33), ratio 1.0055
* S8 vol-24 D-P vs D-P-2020: statistic 0.00111189 (t 0.45), ratio 0.9937
* S4 vol-24 D-PN-noCC vs D-P: statistic -0.0159493 (t -4.21), ratio 1.0899
* S6 vol-24 D-P vs V0 BTC/ETH: statistic 0.0169278 (t 2.65), ratio 0.9160
* S6 vol-24 D-P vs V0 alts: statistic 0.0163197 (t 2.42), ratio 0.9154
* S6 vol-24 D-P vs V0 bucket 0: statistic 0.0073086 (t 1.37), ratio 0.9479
* S6 vol-24 D-P vs V0 bucket 1: statistic 0.0355688 (t 2.41), ratio 0.8760
* S6 vol-24 D-P vs V0 bucket 2: statistic 0.0234933 (t 1.69), ratio 0.8743
* S6 vol-24 D-P vs V0 bucket 3: statistic 0.0221207 (t 5.47), ratio 0.8096
* S6 vol-24 D-P vs V0 bucket 4: statistic 0.00181528 (t 0.16), ratio 0.9913
* S6 vol-24 D-P vs V0 bucket 5: statistic 0.0205441 (t 0.36), ratio 0.9308
* S1/S7 D-P-ret-1: IC 0.0510 (t 18.27); net at 7 bp -4.66 bp, at 10 bp -7.75 bp
* S1/S7 D-PN-ret-1: IC 0.0489 (t 17.85); net at 7 bp -4.77 bp, at 10 bp -7.36 bp
* S1/S7 ridge-ret-1: IC 0.0480 (t 18.42); net at 7 bp -6.22 bp, at 10 bp -8.88 bp
* S1/S7 gbm-ret-1: IC 0.0427 (t 16.44); net at 7 bp -6.65 bp, at 10 bp -10.47 bp
* S1/S7 D-PnoX-ret-1: IC 0.0431 (t 15.76); net at 7 bp -2.96 bp, at 10 bp -5.50 bp
* S1/S7 D-PN-pca-ret-1: IC 0.0423 (t 16.00); net at 7 bp -5.43 bp, at 10 bp -7.95 bp
* S1/S7 D-PN-noCC-ret-1: IC 0.0441 (t 16.76); net at 7 bp -5.21 bp, at 10 bp -7.68 bp
* S1/S7 D-P-2020-ret-1: IC 0.0453 (t 16.33); net at 7 bp -3.89 bp, at 10 bp -6.50 bp
* S1/S7 D-PN-ret-4: IC 0.0521 (t 11.31); net at 7 bp -3.06 bp, at 10 bp -5.49 bp
* S1/S7 ridge-ret-4: IC 0.0480 (t 9.16); net at 7 bp -3.33 bp, at 10 bp -4.95 bp
* S1/S7 gbm-ret-4: IC 0.0536 (t 12.50); net at 7 bp 1.04 bp, at 10 bp -2.23 bp
* S1/S7 D-PnoX-ret-4: IC 0.0502 (t 11.52); net at 7 bp 0.99 bp, at 10 bp -2.09 bp
* S1/S7 D-PN-pca-ret-4: IC 0.0466 (t 10.22); net at 7 bp -4.65 bp, at 10 bp -7.09 bp
* S1/S7 D-PN-noCC-ret-4: IC 0.0469 (t 9.96); net at 7 bp -4.05 bp, at 10 bp -6.18 bp
* S1/S7 D-P-2020-ret-4: IC 0.0497 (t 11.02); net at 7 bp -1.01 bp, at 10 bp -3.62 bp
* S2 book-4 D-P minus D-PnoX (hL): -3.32 bp per period (t -1.99)
* S3 book-4 D-PN minus D-PN-pca (hL): 1.59 bp per period (t 1.17)
* S8 book-4 D-P minus D-P-2020 (hL): -1.32 bp per period (t -1.01)
* S1/S7 D-PN-ret-24: IC 0.0641 (t 5.33); net at 7 bp 12.07 bp, at 10 bp 10.34 bp
* S1/S7 ridge-ret-24: IC 0.0430 (t 3.52); net at 7 bp -1.26 bp, at 10 bp -2.83 bp
* S1/S7 gbm-ret-24: IC 0.0546 (t 4.91); net at 7 bp 9.51 bp, at 10 bp 6.66 bp
* S1/S7 D-PnoX-ret-24: IC 0.0478 (t 4.75); net at 7 bp 18.86 bp, at 10 bp 15.30 bp
* S1/S7 D-PN-pca-ret-24: IC 0.0603 (t 4.94); net at 7 bp 4.32 bp, at 10 bp 2.45 bp
* S1/S7 D-PN-noCC-ret-24: IC 0.0613 (t 4.99); net at 7 bp 10.27 bp, at 10 bp 8.67 bp
* S1/S7 D-P-2020-ret-24: IC 0.0511 (t 4.67); net at 7 bp 8.23 bp, at 10 bp 5.80 bp
* S2 book-24 D-P minus D-PnoX (hL): -8.38 bp per period (t -0.89)
* S3 book-24 D-PN minus D-PN-pca (hL): 7.75 bp per period (t 1.08)
* S8 book-24 D-P minus D-P-2020 (hL): 2.25 bp per period (t 0.35)
* S B-ret-1: R² gain -0.00017, CW t -0.57
* S5 vol-target D-P: Sharpe scaled 0.11, unscaled 0.59
* S5 vol-target V0: Sharpe scaled 0.10, unscaled 0.59

## Refits

| refit | train rows | fit | stop | seconds |
|---|---:|---:|---:|---:|
| 2024-01-01 | 1325666 | 1126106 | 198870 | 1813 |
| 2024-04-01 | 1391186 | 1181816 | 208680 | 2046 |
| 2024-07-01 | 1456706 | 1237496 | 218520 | 1964 |
| 2024-10-01 | 1522233 | 1293206 | 228337 | 2263 |

Run time 2590 s.
