# Decision ledger: what followed each decision

Updated 2026-12-10T01:16:37+00:00. Reporting only. y = the position side x the stock's residual return after the decision's close; for exits, y > 0 means the stock kept moving the position's way after we left. t is clustered by week. Small samples: read n before the mean.

## 5 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 24 | 6 | -54 | -113 | -0.43 | 38% |
| control | capacity | other | 5 | 3 | +196 | +46 |  | 60% |
| control | capacity | soft | 2 | 2 | -227 | -227 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -89 | +21 |  | 50% |
| control | entry | hard | 71 | 8 | -98 | -119 | -0.81 | 45% |
| control | entry | other | 19 | 5 | -51 | -63 | -0.41 | 42% |
| control | entry | soft | 23 | 7 | +34 | +134 | +0.30 | 61% |
| control | flip_close | hard | 3 | 2 | +480 | +246 |  | 100% |
| control | flip_close | other | 1 | 1 | -833 | -833 |  | 0% |
| control | horizon | hard | 27 | 6 | -62 | +85 | -0.37 | 56% |
| control | horizon | other | 8 | 4 | -310 | -294 |  | 38% |
| control | horizon | soft | 16 | 5 | -181 | -118 | -0.79 | 25% |
| control | horizon_extend | hard | 5 | 3 | +7 | -4 |  | 40% |
| control | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| control | news_exit | hard | 5 | 4 | -139 | -221 |  | 20% |
| control | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| control | news_exit | soft | 2 | 2 | -323 | -323 |  | 50% |
| control | news_increase | hard | 37 | 8 | -6 | +52 | -0.09 | 54% |
| control | news_increase | other | 5 | 4 | +228 | +29 |  | 60% |
| control | news_increase | soft | 6 | 5 | +396 | +364 | +2.08 | 83% |
| control | news_reduce | hard | 11 | 6 | -323 | -248 | -1.65 | 36% |
| control | news_reduce | other | 1 | 1 | +639 | +639 |  | 100% |
| control | news_reduce | soft | 2 | 2 | +501 | +501 |  | 100% |
| control | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| live | capacity | hard | 15 | 6 | +223 | -65 | +0.94 | 47% |
| live | capacity | other | 5 | 3 | +193 | +46 |  | 60% |
| live | entry | hard | 53 | 8 | -94 | -97 | -0.70 | 47% |
| live | entry | other | 19 | 5 | -51 | -63 | -0.41 | 42% |
| live | entry | soft | 17 | 4 | -8 | +50 |  | 53% |
| live | flip_close | hard | 3 | 3 | +537 | +414 |  | 100% |
| live | flip_close | other | 1 | 1 | -833 | -833 |  | 0% |
| live | horizon | hard | 13 | 6 | -328 | -187 | -1.29 | 46% |
| live | horizon | other | 9 | 5 | -335 | -314 | -1.66 | 33% |
| live | horizon | soft | 16 | 4 | -237 | -146 |  | 19% |
| live | horizon_extend | hard | 3 | 2 | +171 | -4 |  | 33% |
| live | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| live | news_exit | hard | 5 | 4 | -139 | -221 |  | 20% |
| live | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| live | news_exit | soft | 1 | 1 | +40 | +40 |  | 100% |
| live | news_increase | hard | 24 | 8 | +17 | -124 | +0.21 | 46% |
| live | news_increase | other | 4 | 3 | +349 | +305 |  | 75% |
| live | news_increase | soft | 3 | 2 | +516 | +766 |  | 67% |
| live | news_reduce | hard | 9 | 5 | -221 | -248 | -1.29 | 33% |
| live | news_reduce | other | 1 | 1 | +639 | +639 |  | 100% |
| live | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| not_entered | a3_soft | soft | 7 | 3 | +93 | +313 |  | 71% |
| not_entered | not_entered | hard | 27 | 5 | -115 | -254 | -0.97 | 41% |
| not_entered | not_entered | other | 1 | 1 | -256 | -256 |  | 0% |
| not_entered | not_entered | soft | 1 | 1 | -760 | -760 |  | 0% |
| not_entered | stale | hard | 4 | 3 | -198 | -449 |  | 25% |
| not_entered | stale | other | 6 | 5 | -411 | -317 | -1.24 | 50% |
| not_entered | stale | soft | 25 | 8 | -61 | -57 | -0.27 | 40% |

## 10 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 23 | 5 | -143 | -149 | -0.69 | 35% |
| control | capacity | other | 5 | 3 | +122 | -243 |  | 20% |
| control | capacity | soft | 2 | 2 | -158 | -158 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -538 | -354 |  | 25% |
| control | entry | hard | 65 | 7 | -81 | -105 | -0.57 | 40% |
| control | entry | other | 18 | 4 | -230 | -313 |  | 28% |
| control | entry | soft | 20 | 6 | +41 | -80 | +0.13 | 45% |
| control | flip_close | hard | 3 | 2 | -277 | +17 |  | 67% |
| control | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| control | horizon | hard | 25 | 5 | +4 | -46 | +0.01 | 48% |
| control | horizon | other | 7 | 3 | -380 | -277 |  | 14% |
| control | horizon | soft | 15 | 4 | -89 | -224 |  | 40% |
| control | horizon_extend | hard | 4 | 2 | -42 | +28 |  | 50% |
| control | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| control | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| control | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| control | news_exit | soft | 2 | 2 | +48 | +48 |  | 50% |
| control | news_increase | hard | 33 | 7 | -212 | -118 | -0.81 | 36% |
| control | news_increase | other | 4 | 3 | +268 | +358 |  | 75% |
| control | news_increase | soft | 4 | 3 | +679 | +729 |  | 75% |
| control | news_reduce | hard | 10 | 5 | -313 | +103 | -0.91 | 70% |
| control | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| control | news_reduce | soft | 2 | 2 | +1333 | +1333 |  | 100% |
| control | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| live | capacity | hard | 14 | 5 | -84 | -294 | -0.22 | 29% |
| live | capacity | other | 4 | 2 | +231 | -166 |  | 25% |
| live | entry | hard | 49 | 7 | -74 | -119 | -0.44 | 37% |
| live | entry | other | 18 | 4 | -230 | -313 |  | 28% |
| live | entry | soft | 17 | 4 | -71 | -104 |  | 41% |
| live | flip_close | hard | 3 | 3 | -244 | +17 |  | 67% |
| live | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| live | horizon | hard | 12 | 5 | -218 | -110 | -0.53 | 42% |
| live | horizon | other | 8 | 4 | -436 | -385 |  | 12% |
| live | horizon | soft | 15 | 3 | -147 | -224 |  | 33% |
| live | horizon_extend | hard | 1 | 1 | -411 | -411 |  | 0% |
| live | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| live | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| live | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| live | news_exit | soft | 1 | 1 | +435 | +435 |  | 100% |
| live | news_increase | hard | 21 | 7 | -421 | -452 | -1.19 | 33% |
| live | news_increase | other | 4 | 3 | +268 | +358 |  | 75% |
| live | news_increase | soft | 3 | 2 | +500 | +243 |  | 67% |
| live | news_reduce | hard | 9 | 5 | -142 | +101 | -0.62 | 67% |
| live | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| live | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| not_entered | a3_soft | soft | 4 | 2 | +412 | +329 |  | 50% |
| not_entered | not_entered | hard | 23 | 4 | -223 | -210 |  | 43% |
| not_entered | not_entered | soft | 1 | 1 | +219 | +219 |  | 100% |
| not_entered | stale | hard | 2 | 2 | -401 | -401 |  | 0% |
| not_entered | stale | other | 4 | 4 | -1434 | -1350 |  | 0% |
| not_entered | stale | soft | 22 | 7 | +65 | +121 | +0.23 | 59% |

## Does the desk's side match the news-day move?

Share of names whose side equals the sign of the residual move on the news session. Break-even for a follow-through trade: (2a - 1) x mu >= the round-trip cost.

| book | decision | news | agree / n | share | 95% interval |
|---|---|---|---:|---:|---|
| control | entry | hard | 48/79 | 61% | 50%-71% |
| control | entry | other | 14/23 | 61% | 41%-78% |
| control | entry | soft | 15/24 | 62% | 43%-79% |
| live | entry | hard | 33/56 | 59% | 46%-71% |
| live | entry | other | 14/22 | 64% | 43%-80% |
| live | entry | soft | 11/17 | 65% | 41%-83% |
| not_entered | a3_soft | soft | 7/12 | 58% | 32%-81% |
| not_entered | not_entered | hard | 33/44 | 75% | 61%-85% |
| not_entered | not_entered | other | 1/3 | 33% | 6%-79% |
| not_entered | not_entered | soft | 1/1 | 100% | 21%-100% |
| not_entered | stale | hard | 3/5 | 60% | 23%-88% |
| not_entered | stale | other | 7/11 | 64% | 35%-85% |
| not_entered | stale | soft | 19/28 | 68% | 49%-82% |

## Where the result comes from: residual return per session held

Per unit of position, side x (r - beta x r_SPY), bp per lot-session. 'before entry' is one value per lot: the move from the as-of close to the entry close (not P&L). Earnings sessions are split out only where one fell inside a holding (calendar recorded from the 2026-10-28 cohort).

| book | segment | split | lot-sessions | lots | weeks | mean bp | t |
|---|---|---|---:|---:|---:|---:|---:|
| control | before entry | all | 126 | 126 | 9 | -3.8 | -0.12 |
| control | before entry | long | 59 | 59 | 9 | -2.6 | -0.06 |
| control | before entry | short | 67 | 67 | 9 | -4.9 | -0.17 |
| control | 1-3 | all | 371 | 126 | 10 | +8.6 | +1.05 |
| control | 1-3 | long | 175 | 59 | 10 | +17.2 | +0.85 |
| control | 1-3 | short | 196 | 67 | 10 | +1.0 | +0.12 |
| control | 4-15 | all | 325 | 89 | 9 | -29.6 | -1.66 |
| control | 4-15 | earnings | 3 | 3 | 2 | +372.7 |  |
| control | 4-15 | other | 322 | 88 | 9 | -33.4 | -1.83 |
| control | 4-15 | long | 161 | 40 | 9 | -27.1 | -1.07 |
| control | 4-15 | short | 164 | 49 | 9 | -32.1 | -1.45 |
| control | 16+ | all | 22 | 2 | 4 | -48.7 |  |
| control | 16+ | long | 22 | 2 | 4 | -48.7 |  |
| live | before entry | all | 95 | 95 | 9 | -19.4 | -0.46 |
| live | before entry | long | 44 | 44 | 9 | -14.9 | -0.23 |
| live | before entry | short | 51 | 51 | 9 | -23.3 | -0.78 |
| live | 1-3 | all | 278 | 95 | 10 | +11.8 | +1.03 |
| live | 1-3 | long | 130 | 44 | 10 | +18.0 | +0.77 |
| live | 1-3 | short | 148 | 51 | 10 | +6.3 | +0.64 |
| live | 4-15 | all | 374 | 71 | 9 | -21.8 | -1.05 |
| live | 4-15 | earnings | 3 | 3 | 3 | +456.5 |  |
| live | 4-15 | other | 371 | 71 | 9 | -25.7 | -1.27 |
| live | 4-15 | long | 190 | 31 | 9 | -20.8 | -0.73 |
| live | 4-15 | short | 184 | 40 | 9 | -22.8 | -0.81 |
| live | 16+ | all | 82 | 11 | 5 | +62.3 | +1.55 |
| live | 16+ | earnings | 1 | 1 | 1 | -179.4 |  |
| live | 16+ | other | 81 | 11 | 5 | +65.3 | +1.62 |
| live | 16+ | long | 47 | 7 | 5 | +71.7 | +1.37 |
| live | 16+ | short | 35 | 4 | 4 | +49.7 |  |

## Entries by structural label and 'priced in' at entry

7B Amendment 2 exempts structural lots from B1, so a structural name enters even when its move since the news is already the typical full reaction (p >= 1). Measurement only, before any rule change.

| book | structural | priced in | h | n | weeks | mean bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | False | False | 5 | 20 | 4 | +250 |  | 65% |
| control | False | False | 10 | 14 | 3 | +381 |  | 57% |
| control | False | True | 5 | 12 | 4 | +5 |  | 42% |
| control | False | True | 10 | 10 | 3 | -158 |  | 20% |
| control | True | False | 5 | 9 | 4 | +10 |  | 56% |
| control | True | False | 10 | 8 | 3 | +87 |  | 50% |
| control | True | True | 5 | 11 | 4 | +55 |  | 55% |
| control | True | True | 10 | 10 | 3 | +426 |  | 60% |
| live | False | False | 5 | 9 | 4 | +566 |  | 78% |
| live | False | False | 10 | 7 | 3 | +469 |  | 57% |
| live | False | True | 5 | 9 | 4 | +20 |  | 44% |
| live | False | True | 10 | 7 | 3 | -120 |  | 29% |
| live | True | False | 5 | 5 | 3 | +39 |  | 60% |
| live | True | False | 10 | 5 | 3 | +78 |  | 40% |
| live | True | True | 5 | 7 | 3 | -50 |  | 43% |
| live | True | True | 10 | 6 | 2 | +449 |  | 33% |

Rank IC of the desk's weights vs the next 5 sessions' residual return: mean -0.040 over 8 cohorts.
Rank IC of the desk's weights vs the next 10 sessions' residual return: mean -0.111 over 7 cohorts.
