# Decision ledger: what followed each decision

Updated 2026-12-05T01:13:03+00:00. Reporting only. y = the position side x the stock's residual return after the decision's close; for exits, y > 0 means the stock kept moving the position's way after we left. t is clustered by week. Small samples: read n before the mean.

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
| control | horizon | hard | 26 | 5 | -49 | +95 | -0.28 | 58% |
| control | horizon | other | 8 | 4 | -310 | -294 |  | 38% |
| control | horizon | soft | 15 | 4 | -158 | -114 |  | 27% |
| control | horizon_extend | hard | 4 | 2 | +10 | +12 |  | 50% |
| control | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| control | news_exit | hard | 5 | 4 | -139 | -221 |  | 20% |
| control | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| control | news_exit | soft | 2 | 2 | -323 | -323 |  | 50% |
| control | news_increase | hard | 33 | 7 | +40 | +53 | +0.80 | 58% |
| control | news_increase | other | 5 | 4 | +228 | +29 |  | 60% |
| control | news_increase | soft | 5 | 4 | +455 | +604 |  | 80% |
| control | news_reduce | hard | 10 | 5 | -368 | -254 | -1.74 | 30% |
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
| live | horizon | hard | 12 | 5 | -321 | -76 | -1.14 | 50% |
| live | horizon | other | 9 | 5 | -335 | -314 | -1.66 | 33% |
| live | horizon | soft | 15 | 3 | -228 | -122 |  | 20% |
| live | horizon_extend | hard | 1 | 1 | -89 | -89 |  | 0% |
| live | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| live | news_exit | hard | 5 | 4 | -139 | -221 |  | 20% |
| live | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| live | news_exit | soft | 1 | 1 | +40 | +40 |  | 100% |
| live | news_increase | hard | 21 | 7 | -7 | -73 | -0.07 | 48% |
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
| control | horizon | hard | 17 | 4 | -37 | -46 |  | 47% |
| control | horizon | other | 7 | 3 | -380 | -277 |  | 14% |
| control | horizon | soft | 15 | 4 | -89 | -224 |  | 40% |
| control | horizon_extend | hard | 4 | 2 | -42 | +28 |  | 50% |
| control | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| control | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| control | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| control | news_exit | soft | 2 | 2 | +48 | +48 |  | 50% |
| control | news_increase | hard | 26 | 6 | -345 | -170 | -1.08 | 31% |
| control | news_increase | other | 3 | 2 | +121 | +6 |  | 67% |
| control | news_increase | soft | 4 | 3 | +679 | +729 |  | 75% |
| control | news_reduce | hard | 9 | 5 | -384 | +101 | -1.06 | 67% |
| control | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| control | news_reduce | soft | 1 | 1 | +1133 | +1133 |  | 100% |
| control | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| live | capacity | hard | 14 | 5 | -84 | -294 | -0.22 | 29% |
| live | capacity | other | 4 | 2 | +231 | -166 |  | 25% |
| live | entry | hard | 49 | 7 | -74 | -119 | -0.44 | 37% |
| live | entry | other | 18 | 4 | -230 | -313 |  | 28% |
| live | entry | soft | 17 | 4 | -71 | -104 |  | 41% |
| live | flip_close | hard | 3 | 3 | -244 | +17 |  | 67% |
| live | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| live | horizon | hard | 10 | 4 | -218 | -110 |  | 40% |
| live | horizon | other | 8 | 4 | -436 | -385 |  | 12% |
| live | horizon | soft | 15 | 3 | -147 | -224 |  | 33% |
| live | horizon_extend | hard | 1 | 1 | -411 | -411 |  | 0% |
| live | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| live | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| live | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| live | news_exit | soft | 1 | 1 | +435 | +435 |  | 100% |
| live | news_increase | hard | 19 | 6 | -488 | -476 | -1.31 | 32% |
| live | news_increase | other | 3 | 2 | +121 | +6 |  | 67% |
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
| not_entered | a3_soft | soft | 6/9 | 67% | 35%-88% |
| not_entered | not_entered | hard | 23/33 | 70% | 53%-83% |
| not_entered | not_entered | other | 1/2 | 50% | 9%-91% |
| not_entered | not_entered | soft | 1/1 | 100% | 21%-100% |
| not_entered | stale | hard | 3/5 | 60% | 23%-88% |
| not_entered | stale | other | 5/9 | 56% | 27%-81% |
| not_entered | stale | soft | 17/26 | 65% | 46%-81% |

## Where the result comes from: residual return per session held

Per unit of position, side x (r - beta x r_SPY), bp per lot-session. 'before entry' is one value per lot: the move from the as-of close to the entry close (not P&L). Earnings sessions are split out only where one fell inside a holding (calendar recorded from the 2026-10-28 cohort).

| book | segment | split | lot-sessions | lots | weeks | mean bp | t |
|---|---|---|---:|---:|---:|---:|---:|
| control | before entry | all | 126 | 126 | 9 | -3.8 | -0.12 |
| control | before entry | long | 59 | 59 | 9 | -2.6 | -0.06 |
| control | before entry | short | 67 | 67 | 9 | -4.9 | -0.17 |
| control | 1-3 | all | 345 | 126 | 9 | +8.7 | +0.97 |
| control | 1-3 | long | 165 | 59 | 9 | +22.1 | +1.06 |
| control | 1-3 | short | 180 | 67 | 9 | -3.7 | -0.52 |
| control | 4-15 | all | 296 | 77 | 8 | -26.2 | -1.38 |
| control | 4-15 | earnings | 3 | 3 | 2 | +372.7 |  |
| control | 4-15 | other | 293 | 76 | 8 | -30.3 | -1.54 |
| control | 4-15 | long | 145 | 35 | 8 | -26.6 | -0.94 |
| control | 4-15 | short | 151 | 42 | 8 | -25.9 | -1.13 |
| control | 16+ | all | 19 | 2 | 3 | -59.0 |  |
| control | 16+ | long | 19 | 2 | 3 | -59.0 |  |
| live | before entry | all | 95 | 95 | 9 | -19.4 | -0.46 |
| live | before entry | long | 44 | 44 | 9 | -14.9 | -0.23 |
| live | before entry | short | 51 | 51 | 9 | -23.3 | -0.78 |
| live | 1-3 | all | 266 | 95 | 9 | +7.9 | +0.73 |
| live | 1-3 | long | 126 | 44 | 9 | +16.8 | +0.69 |
| live | 1-3 | short | 140 | 51 | 9 | -0.1 | -0.01 |
| live | 4-15 | all | 349 | 65 | 8 | -18.8 | -0.86 |
| live | 4-15 | earnings | 3 | 3 | 3 | +456.5 |  |
| live | 4-15 | other | 346 | 65 | 8 | -22.9 | -1.07 |
| live | 4-15 | long | 175 | 29 | 8 | -15.6 | -0.51 |
| live | 4-15 | short | 174 | 36 | 8 | -22.1 | -0.74 |
| live | 16+ | all | 64 | 10 | 4 | +62.5 |  |
| live | 16+ | long | 38 | 6 | 4 | +75.1 |  |
| live | 16+ | short | 26 | 4 | 3 | +44.2 |  |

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
