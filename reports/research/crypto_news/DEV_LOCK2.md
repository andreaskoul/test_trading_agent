# Development choices for lock 2 (PREREG A6 §4, A8; 2020-21, scored 2021)

Written by `research/crypto_news/dev_lock2.py`. The 2021 numbers are diagnostics on the window used for the choice; they are not evidence.

## W = 30 days: the A3-loose state

2,923 states over 2020–21 (0 undefined), median 1525 headlines and 12 clusters per state; 50,410 flow headlines; novelty threshold q95 of 'far' = **0.55774**.

## Expected headline counts (unique titles by year of availability, L = 30)

| stream | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| union | 5,220 | 16,067 | 34,971 | 52,253 | 79,332 | 164,994 | 51,797 | 25,407 |
| noCC | 3,633 | 5,879 | 23,471 | 30,847 | 39,689 | 57,280 | 47,925 | 25,407 |
| CV | 3,253 | 5,498 | 15,636 | 17,233 | 17,118 | 20,476 | 14,272 | 0 |

M+ columns defined over 2021 (share of candles): oi_d1h 0.9980, oi_d4h 0.9972, oi_d1d 0.9971, oiv_rel30 0.9986, l_top_acc 0.9949, l_top_pos 0.9949, l_acc 0.9949, l_taker_1h 0.9948, fund_last 1.0000, fund_mean3 1.0000.

## W = 30: M + A3-loose(W30) (trained from 2020-01-01)

| horizon | cell | chosen | rows | R² | R² of benchmark, same hp | CW t |
|---|---|---|---:|---:|---:|---:|
| 15m | A3:loose ridge | 1.0 | 34,692 | 0.00092 | 0.00111 | -0.62 |
| 15m | A3:loose trees | (3, 20) | 34,692 | 0.00078 | 0.00095 | 0.22 |
| 1h | A3:loose ridge | 1.0 | 34,674 | 0.00122 | 0.00220 | -1.14 |
| 1h | A3:loose trees | (3, 50) | 34,674 | 0.00190 | 0.00221 | 1.49 |
| 4h | A3:loose ridge | 10.0 | 34,590 | -0.00013 | 0.00053 | -1.38 |
| 4h | A3:loose trees | (3, 20) | 34,590 | 0.00491 | -0.00108 | 3.34 |
| 1d | A3:loose ridge | 100000.0 | 34,030 | -0.00334 | -0.00334 | -0.51 |
| 1d | A3:loose trees | (3, 10) | 34,030 | -0.00085 | -0.00765 | 1.97 |

## M+ (trained from 2020-09-01); benchmark M from 2020-09-01 at the same hyper-parameter

| horizon | cell | chosen | rows | R² | R² of benchmark, same hp | CW t |
|---|---|---|---:|---:|---:|---:|
| 15m | MP ridge | 1.0 | 34,404 | 0.00124 | 0.00092 | 3.11 |
| 15m | MP trees | (5, 10) | 34,404 | 0.00044 | 0.00009 | 2.93 |
| 1h | MP ridge | 1.0 | 34,389 | 0.00291 | 0.00212 | 3.39 |
| 1h | MP trees | (5, 10) | 34,389 | 0.00042 | 0.00027 | 2.66 |
| 4h | MP ridge | 1.0 | 34,317 | 0.00292 | 0.00015 | 3.30 |
| 4h | MP trees | (3, 10) | 34,317 | 0.00033 | -0.00120 | 2.49 |
| 1d | MP ridge | 10.0 | 33,837 | -0.00376 | -0.00825 | 1.56 |
| 1d | MP trees | (3, 10) | 33,837 | -0.00424 | -0.01825 | 2.58 |

## M+ + A_k (trained from 2020-09-01); benchmark M+ at the same hyper-parameter

| horizon | cell | chosen | rows | R² | R² of benchmark, same hp | CW t |
|---|---|---|---:|---:|---:|---:|
| 15m | A1 ridge | 100.0 | 34,404 | 0.00002 | -0.00003 | 1.46 |
| 15m | A2:umap10 ridge | 1.0 | 34,404 | 0.00099 | 0.00124 | 0.99 |
| 15m | A3:loose ridge | 1.0 | 34,404 | 0.00074 | 0.00124 | -1.15 |
| 15m | A3:tight ridge | 1.0 | 34,404 | 0.00104 | 0.00124 | 0.51 |
| 15m | A2:umap10 trees | (3, 10) | 34,404 | 0.00047 | 0.00039 | 1.34 |
| 15m | A3:loose trees | (5, 10) | 34,404 | 0.00048 | 0.00044 | 1.64 |
| 15m | A3:tight trees | (5, 10) | 34,404 | 0.00050 | 0.00044 | 1.89 |
| 1h | A1 ridge | 100.0 | 34,389 | -0.00021 | -0.00024 | 1.37 |
| 1h | A2:umap10 ridge | 1.0 | 34,389 | 0.00136 | 0.00291 | 1.03 |
| 1h | A3:loose ridge | 10.0 | 34,389 | 0.00100 | 0.00118 | -0.80 |
| 1h | A3:tight ridge | 1.0 | 34,389 | 0.00173 | 0.00291 | -0.34 |
| 1h | A2:umap10 trees | (3, 10) | 34,389 | 0.00001 | 0.00030 | 0.92 |
| 1h | A3:loose trees | (3, 10) | 34,389 | 0.00024 | 0.00030 | 1.18 |
| 1h | A3:tight trees | (3, 20) | 34,389 | 0.00135 | -0.00063 | 4.79 |
| 4h | A1 ridge | 1000.0 | 34,317 | -0.00168 | -0.00189 | 0.97 |
| 4h | A2:umap10 ridge | 10.0 | 34,317 | 0.00033 | 0.00088 | 0.32 |
| 4h | A3:loose ridge | 10.0 | 34,317 | -0.00038 | 0.00088 | -1.90 |
| 4h | A3:tight ridge | 10.0 | 34,317 | 0.00015 | 0.00088 | -1.22 |
| 4h | A2:umap10 trees | (3, 10) | 34,317 | -0.00112 | 0.00033 | 1.13 |
| 4h | A3:loose trees | (5, 10) | 34,317 | -0.00037 | -0.00110 | 2.86 |
| 4h | A3:tight trees | (3, 10) | 34,317 | 0.00028 | 0.00033 | 2.02 |
| 1d | A1 ridge | 1000.0 | 33,837 | -0.00972 | -0.01099 | 1.10 |
| 1d | A2:umap10 ridge | 10.0 | 33,837 | -0.00451 | -0.00376 | 0.64 |
| 1d | A3:loose ridge | 10.0 | 33,837 | -0.00773 | -0.00376 | -0.93 |
| 1d | A3:tight ridge | 10.0 | 33,837 | -0.00796 | -0.00376 | -1.38 |
| 1d | A2:umap10 trees | (3, 10) | 33,837 | -0.01032 | -0.00424 | 0.54 |
| 1d | A3:loose trees | (3, 10) | 33,837 | -0.01816 | -0.00424 | -0.28 |
| 1d | A3:tight trees | (3, 10) | 33,837 | -0.01365 | -0.00424 | 0.11 |

