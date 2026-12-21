# xa-1 development pass (open window, 2020-02 – 2021-12)

Written by `research/xasset/dev.py`. Inner fit: decisions to 2021-07-02 less 24 h; inner evaluation: 2021-07-02 – 2021-12-31. D trained on every 2nd decision time. Development numbers are leads, not evidence (RESEARCH_STATE §1 rule 4).

## D configuration (grid, 3 seeds each; inner-evaluation multi-task loss)

| d | L | loss (seeds) | mean | epochs |
|---:|---:|---|---:|---|
| 32 | 1 | 0.58296, 0.58500, 0.58543 | 0.58446 | [6, 5, 7] |
| 32 | 2 | 0.58377, 0.58304, 0.58489 | 0.58390 | [11, 5, 7] |
| 64 | 1 | 0.58680, 0.58601, 0.58509 | 0.58597 | [8, 5, 7] |
| 64 | 2 | 0.58605, 0.58448, 0.58379 | 0.58477 | [6, 5, 7] |

Chosen: d = 32, L = 2.

## Primary cells on the inner evaluation span

| cell | statistic | NW se | t | one-sided p | conditions | power on 2022–24 | confirmatory |
|---|---:|---:|---:|---:|---|---:|---|
| D-vol-1 | 0.0161984 | 0.00584 | 2.77 | 0.0028 | ratio<=0.99 ✓, 2of3years ✗ | 0.619 | yes |
| D-vol-4 | 0.0125648 | 0.00709 | 1.77 | 0.0382 | ratio<=0.99 ✓, 2of3years ✗ | 0.177 | no |
| D-vol-24 | 0.0130464 | 0.0117 | 1.12 | 0.1316 | ratio<=0.99 ✓, 2of3years ✗ | 0.042 | no |
| B-vol-1 | 0.000972462 | 0.00114 | 0.85 | 0.1977 | ratio<=0.99 ✗, 2of3years ✗ | 0.020 | no |
| B-vol-4 | 0.00279953 | 0.00225 | 1.24 | 0.1070 | ratio<=0.99 ✓, 2of3years ✗ | 0.057 | no |
| B-vol-24 | 0.0133644 | 0.00529 | 2.53 | 0.0057 | ratio<=0.99 ✓, 2of3years ✗ | 0.506 | yes |
| D-ret-4 | 0.000523432 | 0.000317 | 1.65 | 0.0495 | net_hR>=0 ✓, 2of3years ✗, ic>0 ✓ | 0.141 | no |
| D-ret-24 | 0.00102396 | 0.00185 | 0.55 | 0.2904 | net_hR>=0 ✓, 2of3years ✗, ic>0 ✓ | 0.008 | no |
| B-ret-4 | -8.31823e-07 | 6.5e-07 | -1.28 | 0.8997 | timing_beats_long_hR ✗, 2of3years ✗ | 0.000 | no |
| B-ret-24 | 7.44634e-06 | 2.31e-05 | 0.32 | 0.3738 | timing_beats_long_hR ✗, 2of3years ✗ | 0.003 | no |

Volatility statistic: mean over decision times of the cross-coin mean QLIKE(V0) − QLIKE(model) (> 0: the model is better). D-ret: mean net per period of the E1 book at 7 bp per side. B-ret: Clark–West adjusted loss difference.

### Volatility cells: QLIKE ratio (model / V0)

* D-vol-1: ratio 0.9347; by year {'2021': 0.01619835439890092}
* D-vol-4: ratio 0.9452; by year {'2021': 0.012564752355144617}
* D-vol-24: ratio 0.9367; by year {'2021': 0.013046394662760068}
* B-vol-1: ratio 0.9961; by year {'2021': 0.0009724616854732614}
* B-vol-4: ratio 0.9878; by year {'2021': 0.0027995297102624515}
* B-vol-24: ratio 0.9352; by year {'2021': 0.013364433933235153}

### Return cells

* D-ret-4: rank IC 0.0511 (t 8.98); book at 7 bp: net 5.23 bp per period (gross 10.49, turnover 0.75); at 10 bp: net 2.98 bp
* D-ret-24: rank IC 0.0366 (t 2.52); book at 7 bp: net 10.24 bp per period (gross 16.22, turnover 0.85); at 10 bp: net 7.68 bp
* B-ret-4: R² gain -0.00356, CW t -1.28; timing net at 10 bp -3.28 bp vs long 5.70 bp
* B-ret-24: R² gain -0.00751, CW t 0.32; timing net at 10 bp -19.89 bp vs long 34.04 bp

## Secondary (measurement)

* vol-1 D vs ridge: statistic 0.0216178, t 4.56, ratio 0.9147
* vol-1 D vs gbm: statistic 0.000876965, t 0.21, ratio 0.9962
* vol-1 D vs DnoNews: statistic -0.000708817, t -0.93, ratio 1.0031
* vol-1 D vs DnoX: statistic 0.0074351, t 3.67, ratio 0.9689
* vol-1 ridge vs V0: statistic -0.00541943, t -1.59, ratio 1.0219
* vol-1 gbm vs V0: statistic 0.0153214, t 4.91, ratio 0.9382
* S5 vol-1 D vs V0 BTC/ETH: statistic 0.0184199, t 2.91, ratio 0.9226
* S5 vol-1 D vs V0 alts: statistic 0.0160397, t 2.73, ratio 0.9355
* S5 vol-1 D vs V0 bucket 0: statistic 0.0276492, t 1.68, ratio 0.9180
* S5 vol-1 D vs V0 bucket 1: statistic 0.00623735, t 1.35, ratio 0.9795
* S5 vol-1 D vs V0 bucket 2: statistic 0.00611054, t 1.38, ratio 0.9674
* S5 vol-1 D vs V0 bucket 3: statistic 0.171642, t 1.60, ratio 0.6943
* S5 vol-1 D vs V0 bucket 4: statistic 0.0591107, t 2.62, ratio 0.7858
* S5 vol-1 D vs V0 bucket 5: statistic -0.00315494, t -1.18, ratio 1.0158
* vol-4 D vs ridge: statistic 0.0121707, t 2.39, ratio 0.9468
* vol-4 D vs gbm: statistic 0.00496351, t 0.82, ratio 0.9776
* vol-4 D vs DnoNews: statistic -0.00052804, t -0.36, ratio 1.0024
* vol-4 D vs DnoX: statistic 0.00578298, t 3.09, ratio 0.9740
* vol-4 ridge vs V0: statistic 0.000394081, t 0.10, ratio 0.9983
* vol-4 gbm vs V0: statistic 0.00760124, t 3.00, ratio 0.9668
* S5 vol-4 D vs V0 BTC/ETH: statistic 0.0126016, t 1.71, ratio 0.9410
* S5 vol-4 D vs V0 alts: statistic 0.0125621, t 1.76, ratio 0.9455
* S5 vol-4 D vs V0 bucket 0: statistic 0.0655899, t 1.73, ratio 0.8472
* S5 vol-4 D vs V0 bucket 1: statistic 0.0173338, t 3.39, ratio 0.9206
* S5 vol-4 D vs V0 bucket 2: statistic -0.00572072, t -0.95, ratio 1.0369
* S5 vol-4 D vs V0 bucket 3: statistic 0.0533646, t 1.64, ratio 0.8171
* S5 vol-4 D vs V0 bucket 4: statistic 0.0490887, t 1.78, ratio 0.8616
* S5 vol-4 D vs V0 bucket 5: statistic -0.0121581, t -4.17, ratio 1.0726
* vol-24 D vs ridge: statistic -0.00328216, t -0.58, ratio 1.0173
* vol-24 D vs gbm: statistic 0.0122909, t 3.17, ratio 0.9401
* vol-24 D vs DnoNews: statistic 0.00468637, t 1.43, ratio 0.9763
* vol-24 D vs DnoX: statistic 0.00859598, t 3.41, ratio 0.9574
* vol-24 ridge vs V0: statistic 0.0163286, t 2.04, ratio 0.9208
* vol-24 gbm vs V0: statistic 0.000755454, t 0.07, ratio 0.9963
* S5 vol-24 D vs V0 BTC/ETH: statistic 0.0133692, t 0.92, ratio 0.9294
* S5 vol-24 D vs V0 alts: statistic 0.0130233, t 1.12, ratio 0.9372
* S5 vol-24 D vs V0 bucket 0: statistic 0.116573, t 1.45, ratio 0.7494
* S5 vol-24 D vs V0 bucket 1: statistic 0.00251685, t 0.60, ratio 0.9813
* S5 vol-24 D vs V0 bucket 2: statistic -0.00292671, t -0.66, ratio 1.0206
* S5 vol-24 D vs V0 bucket 3: statistic 0.00152559, t 0.06, ratio 0.9922
* S5 vol-24 D vs V0 bucket 4: statistic 0.019908, t 1.26, ratio 0.9117
* S5 vol-24 D vs V0 bucket 5: statistic 0.000422368, t 0.02, ratio 0.9980
* S1/S6 D-ret-1: IC 0.0586 (t 17.03); net at 7 bp -2.26 bp, at 10 bp -4.75 bp
* S1/S6 ridge-ret-1: IC 0.0678 (t 19.89); net at 7 bp -4.75 bp, at 10 bp -8.13 bp
* S1/S6 gbm-ret-1: IC 0.0608 (t 18.45); net at 7 bp -2.04 bp, at 10 bp -5.60 bp
* S1/S6 DnoNews-ret-1: IC 0.0556 (t 15.90); net at 7 bp -1.54 bp, at 10 bp -3.59 bp
* S1/S6 DnoX-ret-1: IC 0.0558 (t 16.30); net at 7 bp -0.75 bp, at 10 bp -2.78 bp
* S1/S6 ridge-ret-4: IC 0.0018 (t 0.30); net at 7 bp 3.28 bp, at 10 bp 2.46 bp
* S1/S6 gbm-ret-4: IC 0.0428 (t 8.61); net at 7 bp 3.48 bp, at 10 bp 0.18 bp
* S1/S6 DnoNews-ret-4: IC 0.0494 (t 8.33); net at 7 bp 2.98 bp, at 10 bp 1.06 bp
* book-4 D minus DnoNews (hL): 2.26 bp per period, t 1.35
* S1/S6 DnoX-ret-4: IC 0.0563 (t 9.96); net at 7 bp 3.88 bp, at 10 bp 1.71 bp
* book-4 D minus DnoX (hL): 1.35 bp per period, t 0.70
* S1/S6 ridge-ret-24: IC 0.0083 (t 0.59); net at 7 bp 9.57 bp, at 10 bp 7.39 bp
* S1/S6 gbm-ret-24: IC 0.0418 (t 3.12); net at 7 bp -1.08 bp, at 10 bp -4.33 bp
* S1/S6 DnoNews-ret-24: IC 0.0364 (t 2.40); net at 7 bp 6.75 bp, at 10 bp 4.77 bp
* book-24 D minus DnoNews (hL): 3.49 bp per period, t 0.39
* S1/S6 DnoX-ret-24: IC 0.0538 (t 3.97); net at 7 bp 11.83 bp, at 10 bp 9.00 bp
* book-24 D minus DnoX (hL): -1.60 bp per period, t -0.15
* S B-ret-1: R² gain -0.00069, CW t -0.80

Run time 886 s.
