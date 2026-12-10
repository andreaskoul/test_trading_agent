# xa-1 dry run (2021, open window)

Written by `research/xasset/read.py`. Code ae08d780797a. D: d = 32, L = 2; trained on every 2nd decision time; 4 quarterly refits.

Quality gate: passed

## Coverage (A1)

| year, horizon | eligible | expected | scored | share |
|---|---:|---:|---:|---:|
| 2020 H1 | 201,144 | 198,267 | 198,267 | 0.9857 |
| 2021 H1 | 262,800 | 260,070 | 260,070 | 0.9896 |
| 2020 H4 | 201,144 | 197,696 | 197,696 | 0.9829 |
| 2021 H4 | 262,710 | 259,470 | 259,470 | 0.9877 |
| 2020 H24 | 201,144 | 196,394 | 196,394 | 0.9764 |
| 2021 H24 | 262,110 | 257,610 | 257,610 | 0.9828 |

## Primary cells

| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |
|---|---:|---:|---:|---:|---|---|---|---|---|
| D-vol-1 | 0.0104295 | 2.99 | 0.001394 | 0.01255 | ratio<=0.99 ✓, 2of3years ✗ | yes | no | [0.003593, 0.01727] | – |
| D-vol-4 | 0.0106471 | 2.79 | 0.002665 | 0.01978 | ratio<=0.99 ✓, 2of3years ✗ | no | no | [0.003158, 0.01814] | propose a powered read on new data |
| D-vol-24 | 0.00602098 | 0.80 | 0.2133 | 0.4266 | ratio<=0.99 ✓, 2of3years ✗ | no | no | [-0.008822, 0.02086] | measurement only |
| B-vol-1 | 0.00110788 | 1.97 | 0.02447 | 0.1223 | ratio<=0.99 ✗, 2of3years ✗ | no | no | [5.17e-06, 0.002211] | propose a powered read on new data |
| B-vol-4 | 0.00324742 | 2.13 | 0.01673 | 0.1004 | ratio<=0.99 ✓, 2of3years ✗ | no | no | [0.0002544, 0.00624] | propose a powered read on new data |
| B-vol-24 | 0.00843422 | 1.83 | 0.03331 | 0.1332 | ratio<=0.99 ✓, 2of3years ✗ | yes | no | [-0.0005782, 0.01745] | – |
| D-ret-4 | 0.000839584 | 3.04 | 0.001183 | 0.01183 | net_hR>=0 ✓, 2of3years ✗, ic>0 ✓ | no | no | [0.0002983, 0.001381] | propose a powered read on new data |
| D-ret-24 | 0.0052461 | 2.81 | 0.002473 | 0.01978 | net_hR>=0 ✓, 2of3years ✗, ic>0 ✓ | no | no | [0.001588, 0.008905] | propose a powered read on new data |
| B-ret-4 | -1.63594e-07 | -0.30 | 0.6162 | 0.6162 | timing_beats_long_hR ✗, 2of3years ✗ | no | no | [-1.248e-06, 9.21e-07] | measurement only |
| B-ret-24 | 2.79716e-05 | 1.40 | 0.08062 | 0.2419 | timing_beats_long_hR ✗, 2of3years ✗ | no | no | [-1.116e-05, 6.711e-05] | measurement only |

Volatility cells: QLIKE ratio (model / V0) and the statistic by year:

* D-vol-1: ratio 0.9553; by year {'2021': 0.01043}
* D-vol-4: ratio 0.9514; by year {'2021': 0.01065}
* D-vol-24: ratio 0.9720; by year {'2021': 0.00602}
* B-vol-1: ratio 0.9953; by year {'2021': 0.00111}
* B-vol-4: ratio 0.9852; by year {'2021': 0.00325}
* B-vol-24: ratio 0.9608; by year {'2021': 0.00843}

Return cells:

* D-ret-4: rank IC 0.0459 (t 11.60); net 8.40 bp per period at 7 bp (gross 12.85, turnover 0.64), 6.49 bp at 10 bp; by year at 7 bp {'2021': 8.4} bp
* D-ret-24: rank IC 0.0407 (t 4.06); net 52.46 bp per period at 7 bp (gross 57.93, turnover 0.78), 50.12 bp at 10 bp; by year at 7 bp {'2021': 52.46} bp
* B-ret-4: R² gain -0.00091 (CW t -0.30); timing net at 10 bp 3.54 bp vs long 9.78 bp per period
* B-ret-24: R² gain 0.00252 (CW t 1.40); timing net at 10 bp 13.43 bp vs long 60.02 bp per period

## Secondary (measurement only)

* vol-1 D vs ridge: statistic 0.0124633 (t 4.90), ratio 0.9471
* vol-1 D vs gbm: statistic -0.00613969 (t -2.78), ratio 1.0283
* vol-1 D vs DnoNews: statistic -0.00345575 (t -3.74), ratio 1.0157
* vol-1 D vs DnoX: statistic 0.00537049 (t 5.01), ratio 0.9765
* vol-1 ridge vs V0: statistic -0.00203384 (t -1.10), ratio 1.0087
* vol-1 gbm vs V0: statistic 0.0165692 (t 6.39), ratio 0.9290
* S5 vol-1 D vs V0 BTC/ETH: statistic 0.0109572 (t 2.61), ratio 0.9493
* S5 vol-1 D vs V0 alts: statistic 0.0103918 (t 2.98), ratio 0.9557
* S5 vol-1 D vs V0 bucket 0: statistic 0.00844753 (t 1.50), ratio 0.9673
* S5 vol-1 D vs V0 bucket 1: statistic 0.0440341 (t 3.34), ratio 0.8376
* S5 vol-1 D vs V0 bucket 2: statistic 0.00262732 (t 0.84), ratio 0.9887
* S5 vol-1 D vs V0 bucket 3: statistic -0.0051597 (t -1.61), ratio 1.0246
* S5 vol-1 D vs V0 bucket 4: statistic 0.0732358 (t 1.89), ratio 0.7957
* S5 vol-1 D vs V0 bucket 5: statistic 0.000673053 (t 0.15), ratio 0.9963
* vol-4 D vs ridge: statistic 0.00679201 (t 2.72), ratio 0.9684
* vol-4 D vs gbm: statistic 0.00362381 (t 1.27), ratio 0.9829
* vol-4 D vs DnoNews: statistic 0.000488468 (t 0.37), ratio 0.9977
* vol-4 D vs DnoX: statistic 0.00442073 (t 2.35), ratio 0.9792
* vol-4 ridge vs V0: statistic 0.00385512 (t 1.48), ratio 0.9824
* vol-4 gbm vs V0: statistic 0.00702331 (t 2.39), ratio 0.9679
* S5 vol-4 D vs V0 BTC/ETH: statistic 0.0104202 (t 2.24), ratio 0.9477
* S5 vol-4 D vs V0 alts: statistic 0.0106633 (t 2.80), ratio 0.9516
* S5 vol-4 D vs V0 bucket 0: statistic 0.0199199 (t 2.19), ratio 0.9232
* S5 vol-4 D vs V0 bucket 1: statistic 0.0309002 (t 2.02), ratio 0.8985
* S5 vol-4 D vs V0 bucket 2: statistic 0.0118413 (t 3.83), ratio 0.9313
* S5 vol-4 D vs V0 bucket 3: statistic -0.0076652 (t -1.86), ratio 1.0415
* S5 vol-4 D vs V0 bucket 4: statistic 0.0497226 (t 2.49), ratio 0.8972
* S5 vol-4 D vs V0 bucket 5: statistic -0.000999061 (t -0.19), ratio 1.0066
* vol-24 D vs ridge: statistic -0.00627556 (t -1.25), ratio 1.0309
* vol-24 D vs gbm: statistic 0.011635 (t 4.06), ratio 0.9473
* vol-24 D vs DnoNews: statistic 0.000459461 (t 0.18), ratio 0.9978
* vol-24 D vs DnoX: statistic 0.0043428 (t 1.72), ratio 0.9797
* vol-24 ridge vs V0: statistic 0.0122965 (t 2.59), ratio 0.9428
* vol-24 gbm vs V0: statistic -0.00561398 (t -0.74), ratio 1.0261
* S5 vol-24 D vs V0 BTC/ETH: statistic 0.000747369 (t 0.06), ratio 0.9961
* S5 vol-24 D vs V0 alts: statistic 0.00639767 (t 0.87), ratio 0.9705
* S5 vol-24 D vs V0 bucket 0: statistic 0.0413207 (t 1.73), ratio 0.8576
* S5 vol-24 D vs V0 bucket 1: statistic 0.0094138 (t 0.96), ratio 0.9559
* S5 vol-24 D vs V0 bucket 2: statistic -0.0139777 (t -0.72), ratio 1.0754
* S5 vol-24 D vs V0 bucket 3: statistic -0.00099724 (t -0.13), ratio 1.0048
* S5 vol-24 D vs V0 bucket 4: statistic 0.0152146 (t 0.67), ratio 0.9483
* S5 vol-24 D vs V0 bucket 5: statistic -0.00115681 (t -0.12), ratio 1.0069
* S1/S6 D-ret-1: IC 0.0671 (t 27.07); net 0.50 bp at 7 bp, -2.05 bp at 10 bp
* S1/S6 ridge-ret-1: IC 0.0756 (t 31.11); net -2.48 bp at 7 bp, -5.86 bp at 10 bp
* S1/S6 gbm-ret-1: IC 0.0680 (t 28.73); net 0.85 bp at 7 bp, -3.01 bp at 10 bp
* S1/S6 DnoNews-ret-1: IC 0.0740 (t 29.63); net 2.15 bp at 7 bp, -0.28 bp at 10 bp
* S1/S6 DnoX-ret-1: IC 0.0575 (t 23.72); net 1.04 bp at 7 bp, -1.03 bp at 10 bp
* S1/S6 ridge-ret-4: IC 0.0155 (t 3.75); net 6.98 bp at 7 bp, 5.73 bp at 10 bp
* S1/S6 gbm-ret-4: IC 0.0554 (t 15.40); net 8.93 bp at 7 bp, 5.42 bp at 10 bp
* S1/S6 DnoNews-ret-4: IC 0.0697 (t 17.45); net 10.64 bp at 7 bp, 8.20 bp at 10 bp
* book-4 D minus DnoNews (hL): -2.24 bp per period (t -1.19)
* S1/S6 DnoX-ret-4: IC 0.0554 (t 13.89); net 11.22 bp at 7 bp, 9.06 bp at 10 bp
* book-4 D minus DnoX (hL): -2.82 bp per period (t -1.45)
* S1/S6 ridge-ret-24: IC 0.0212 (t 2.14); net 38.55 bp at 7 bp, 36.37 bp at 10 bp
* S1/S6 gbm-ret-24: IC 0.0564 (t 6.29); net 49.65 bp at 7 bp, 46.12 bp at 10 bp
* S1/S6 DnoNews-ret-24: IC 0.0626 (t 6.19); net 43.31 bp at 7 bp, 40.88 bp at 10 bp
* book-24 D minus DnoNews (hL): 9.15 bp per period (t 0.97)
* S1/S6 DnoX-ret-24: IC 0.0555 (t 5.72); net 58.76 bp at 7 bp, 56.15 bp at 10 bp
* book-24 D minus DnoX (hL): -6.30 bp per period (t -0.59)
* S B-ret-1: R² gain -0.00017 (CW t -0.12)
* S4 vol-target D: scaled Sharpe 1.69 (93.0%/yr, leverage 0.56); unscaled Sharpe 2.00
* S4 vol-target V0: scaled Sharpe 1.90 (104.0%/yr, leverage 0.57); unscaled Sharpe 2.00
* S7 coin groups: net -50.78 bp at 7 bp (t -3.10), -57.01 bp at 10 bp; turnover 2.08

Run time 1386 s.
