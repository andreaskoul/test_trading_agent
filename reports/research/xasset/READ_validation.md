# xa-1 locked validation read (2022–24)

Written by `research/xasset/read.py`. Code ae08d780797a. D: d = 32, L = 2; trained on every 2nd decision time; 12 quarterly refits.

Quality gate: passed

## Coverage (A1)

| year, horizon | eligible | expected | scored | share |
|---|---:|---:|---:|---:|
| 2020 H1 | 201,144 | 198,267 | 198,267 | 0.9857 |
| 2021 H1 | 262,800 | 260,070 | 260,070 | 0.9896 |
| 2022 H1 | 262,800 | 262,015 | 262,012 | 0.9970 |
| 2023 H1 | 262,800 | 262,710 | 262,709 | 0.9997 |
| 2024 H1 | 263,520 | 262,782 | 262,782 | 0.9972 |
| 2020 H4 | 201,144 | 197,696 | 197,696 | 0.9829 |
| 2021 H4 | 262,800 | 259,560 | 259,560 | 0.9877 |
| 2022 H4 | 262,800 | 262,009 | 262,009 | 0.9970 |
| 2023 H4 | 262,800 | 262,650 | 262,650 | 0.9994 |
| 2024 H4 | 263,430 | 262,686 | 262,686 | 0.9972 |
| 2020 H24 | 201,144 | 196,394 | 196,394 | 0.9764 |
| 2021 H24 | 262,800 | 258,300 | 258,300 | 0.9829 |
| 2022 H24 | 262,800 | 261,973 | 261,973 | 0.9969 |
| 2023 H24 | 262,800 | 262,770 | 262,770 | 0.9999 |
| 2024 H24 | 262,830 | 262,050 | 262,050 | 0.9970 |

## Primary cells

| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |
|---|---:|---:|---:|---:|---|---|---|---|---|
| D-vol-1 | 0.0115738 | 3.73 | 9.682e-05 | 0.0007745 | ratio<=0.99 ✓, 2of3years ✓ | yes | **yes** | [0.005488, 0.01766] | – |
| D-vol-4 | 0.00895225 | 3.06 | 0.001095 | 0.00657 | ratio<=0.99 ✓, 2of3years ✓ | no | no | [0.003224, 0.01468] | propose a powered read on new data |
| D-vol-24 | 0.0103038 | 3.30 | 0.0004864 | 0.003405 | ratio<=0.99 ✓, 2of3years ✓ | no | no | [0.004181, 0.01643] | propose a powered read on new data |
| B-vol-1 | 0.00184565 | 3.96 | 3.75e-05 | 0.000375 | ratio<=0.99 ✗, 2of3years ✓ | no | no | [0.0009321, 0.002759] | propose a powered read on new data |
| B-vol-4 | 0.00222015 | 3.82 | 6.718e-05 | 0.0006046 | ratio<=0.99 ✗, 2of3years ✓ | no | no | [0.001081, 0.00336] | propose a powered read on new data |
| B-vol-24 | 0.00192321 | 1.58 | 0.05683 | 0.2518 | ratio<=0.99 ✗, 2of3years ✓ | yes | no | [-0.0004596, 0.004306] | – |
| D-ret-4 | 7.41901e-06 | 0.06 | 0.4743 | 0.4743 | net_hR>=0 ✗, 2of3years ✗, ic>0 ✓ | no | no | [-0.000218, 0.0002329] | measurement only |
| D-ret-24 | 0.000896636 | 1.27 | 0.1022 | 0.3067 | net_hR>=0 ✓, 2of3years ✓, ic>0 ✓ | no | no | [-0.0004884, 0.002282] | measurement only |
| B-ret-4 | 3.07701e-07 | 1.14 | 0.1275 | 0.3067 | timing_beats_long_hR ✓, 2of3years ✗ | no | no | [-2.221e-07, 8.375e-07] | measurement only |
| B-ret-24 | 1.66005e-05 | 1.64 | 0.05037 | 0.2518 | timing_beats_long_hR ✓, 2of3years ✓ | no | no | [-3.224e-06, 3.642e-05] | measurement only |

Volatility cells: QLIKE ratio (model / V0) and the statistic by year:

* D-vol-1: ratio 0.9576; by year {'2022': 0.00361, '2023': 0.01138, '2024': 0.0197}
* D-vol-4: ratio 0.9625; by year {'2022': 0.00219, '2023': 0.01017, '2024': 0.01448}
* D-vol-24: ratio 0.9469; by year {'2022': 0.00377, '2023': 0.01053, '2024': 0.01662}
* B-vol-1: ratio 0.9932; by year {'2022': 0.00203, '2023': 0.00203, '2024': 0.00147}
* B-vol-4: ratio 0.9907; by year {'2022': 0.0027, '2023': 0.00197, '2024': 0.00199}
* B-vol-24: ratio 0.9901; by year {'2022': 0.0024, '2023': 0.00069, '2024': 0.00268}

Return cells:

* D-ret-4: rank IC 0.0444 (t 16.91); net 0.07 bp per period at 7 bp (gross 5.04, turnover 0.71), -2.05 bp at 10 bp; by year at 7 bp {'2022': 2.56, '2023': -1.07, '2024': -1.26} bp
* D-ret-24: rank IC 0.0515 (t 7.80); net 8.97 bp per period at 7 bp (gross 13.74, turnover 0.68), 6.92 bp at 10 bp; by year at 7 bp {'2022': 23.15, '2023': 0.73, '2024': 3.04} bp
* B-ret-4: R² gain 0.00017 (CW t 1.14); timing net at 10 bp 1.30 bp vs long 0.84 bp per period
* B-ret-24: R² gain 0.00033 (CW t 1.64); timing net at 10 bp 16.24 bp vs long 4.63 bp per period

## Secondary (measurement only)

* vol-1 D vs ridge: statistic 0.0160734 (t 6.67), ratio 0.9421
* vol-1 D vs gbm: statistic -0.00376896 (t -2.52), ratio 1.0146
* vol-1 D vs DnoNews: statistic -0.00147895 (t -1.73), ratio 1.0057
* vol-1 D vs DnoX: statistic 0.00496261 (t 6.76), ratio 0.9814
* vol-1 ridge vs V0: statistic -0.00449961 (t -3.45), ratio 1.0164
* vol-1 gbm vs V0: statistic 0.0153427 (t 6.24), ratio 0.9437
* S5 vol-1 D vs V0 BTC/ETH: statistic 0.0088332 (t 2.88), ratio 0.9759
* S5 vol-1 D vs V0 alts: statistic 0.0117698 (t 3.65), ratio 0.9558
* S5 vol-1 D vs V0 bucket 0: statistic 0.014096 (t 1.28), ratio 0.9556
* S5 vol-1 D vs V0 bucket 1: statistic 0.0268554 (t 2.67), ratio 0.9212
* S5 vol-1 D vs V0 bucket 2: statistic -0.000161327 (t -0.08), ratio 1.0008
* S5 vol-1 D vs V0 bucket 3: statistic -0.00048592 (t -0.25), ratio 1.0019
* S5 vol-1 D vs V0 bucket 4: statistic 0.139864 (t 2.06), ratio 0.6924
* S5 vol-1 D vs V0 bucket 5: statistic 0.00612094 (t 2.18), ratio 0.9764
* vol-4 D vs ridge: statistic 0.0141114 (t 6.30), ratio 0.9421
* vol-4 D vs gbm: statistic -0.0010718 (t -0.57), ratio 1.0047
* vol-4 D vs DnoNews: statistic -0.00153238 (t -1.24), ratio 1.0068
* vol-4 D vs DnoX: statistic 0.00231976 (t 3.19), ratio 0.9900
* vol-4 ridge vs V0: statistic -0.00515912 (t -2.88), ratio 1.0216
* vol-4 gbm vs V0: statistic 0.0100241 (t 5.53), ratio 0.9579
* S5 vol-4 D vs V0 BTC/ETH: statistic 0.0104346 (t 3.04), ratio 0.9661
* S5 vol-4 D vs V0 alts: statistic 0.008845 (t 2.95), ratio 0.9621
* S5 vol-4 D vs V0 bucket 0: statistic 0.0106984 (t 1.24), ratio 0.9610
* S5 vol-4 D vs V0 bucket 1: statistic 0.0137509 (t 1.56), ratio 0.9571
* S5 vol-4 D vs V0 bucket 2: statistic 0.00538702 (t 2.42), ratio 0.9665
* S5 vol-4 D vs V0 bucket 3: statistic 0.000508165 (t 0.21), ratio 0.9977
* S5 vol-4 D vs V0 bucket 4: statistic 0.0766533 (t 3.04), ratio 0.7724
* S5 vol-4 D vs V0 bucket 5: statistic 0.0074575 (t 1.64), ratio 0.9688
* vol-24 D vs ridge: statistic 0.0120488 (t 4.56), ratio 0.9387
* vol-24 D vs gbm: statistic 0.00624798 (t 2.39), ratio 0.9672
* vol-24 D vs DnoNews: statistic -0.000366674 (t -0.20), ratio 1.0020
* vol-24 D vs DnoX: statistic 0.00265756 (t 1.50), ratio 0.9859
* vol-24 ridge vs V0: statistic -0.00174498 (t -0.71), ratio 1.0087
* vol-24 gbm vs V0: statistic 0.00405586 (t 1.18), ratio 0.9790
* S5 vol-24 D vs V0 BTC/ETH: statistic 0.0150501 (t 2.60), ratio 0.9334
* S5 vol-24 D vs V0 alts: statistic 0.00996257 (t 3.21), ratio 0.9481
* S5 vol-24 D vs V0 bucket 0: statistic 0.0201838 (t 1.60), ratio 0.8982
* S5 vol-24 D vs V0 bucket 1: statistic 0.013522 (t 2.17), ratio 0.9401
* S5 vol-24 D vs V0 bucket 2: statistic 0.0103896 (t 2.71), ratio 0.9191
* S5 vol-24 D vs V0 bucket 3: statistic 0.00636388 (t 1.61), ratio 0.9676
* S5 vol-24 D vs V0 bucket 4: statistic -0.0225756 (t -0.53), ratio 1.0774
* S5 vol-24 D vs V0 bucket 5: statistic 0.0116607 (t 2.31), ratio 0.9446
* S1/S6 D-ret-1: IC 0.0522 (t 33.45); net -3.63 bp at 7 bp, -6.10 bp at 10 bp
* S1/S6 ridge-ret-1: IC 0.0492 (t 32.68); net -5.54 bp at 7 bp, -8.32 bp at 10 bp
* S1/S6 gbm-ret-1: IC 0.0352 (t 24.67); net -6.03 bp at 7 bp, -9.55 bp at 10 bp
* S1/S6 DnoNews-ret-1: IC 0.0523 (t 33.25); net -3.10 bp at 7 bp, -5.58 bp at 10 bp
* S1/S6 DnoX-ret-1: IC 0.0411 (t 26.44); net -1.83 bp at 7 bp, -3.57 bp at 10 bp
* S1/S6 ridge-ret-4: IC 0.0202 (t 7.36); net 0.25 bp at 7 bp, -0.93 bp at 10 bp
* S1/S6 gbm-ret-4: IC 0.0290 (t 12.34); net -0.48 bp at 7 bp, -3.39 bp at 10 bp
* S1/S6 DnoNews-ret-4: IC 0.0493 (t 19.15); net 1.47 bp at 7 bp, -1.12 bp at 10 bp
* book-4 D minus DnoNews (hL): -1.40 bp per period (t -2.02)
* S1/S6 DnoX-ret-4: IC 0.0390 (t 14.76); net 2.03 bp at 7 bp, 0.27 bp at 10 bp
* book-4 D minus DnoX (hL): -1.95 bp per period (t -2.47)
* S1/S6 ridge-ret-24: IC 0.0277 (t 4.22); net 1.55 bp at 7 bp, -0.31 bp at 10 bp
* S1/S6 gbm-ret-24: IC 0.0251 (t 4.73); net -3.47 bp at 7 bp, -6.42 bp at 10 bp
* S1/S6 DnoNews-ret-24: IC 0.0545 (t 9.11); net 16.74 bp at 7 bp, 13.80 bp at 10 bp
* book-24 D minus DnoNews (hL): -7.78 bp per period (t -1.82)
* S1/S6 DnoX-ret-24: IC 0.0495 (t 7.91); net 13.89 bp at 7 bp, 11.26 bp at 10 bp
* book-24 D minus DnoX (hL): -4.92 bp per period (t -1.09)
* S B-ret-1: R² gain -0.00010 (CW t 0.52)
* S4 vol-target D: scaled Sharpe -0.06 (-3.4%/yr, leverage 0.82); unscaled Sharpe 0.22
* S4 vol-target V0: scaled Sharpe -0.04 (-2.0%/yr, leverage 0.81); unscaled Sharpe 0.22
* S7 coin groups: net -14.19 bp at 7 bp (t -2.27), -20.78 bp at 10 bp; turnover 2.20

Run time 3654 s.
