# Decision ledger: what followed each decision

Updated 2026-12-31T01:15:26+00:00. Reporting only. y = the position side x the stock's residual return after the decision's close; for exits, y > 0 means the stock kept moving the position's way after we left. t is clustered by week. Small samples: read n before the mean.

## 5 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 35 | 9 | -112 | -149 | -1.28 | 37% |
| control | capacity | other | 10 | 6 | +194 | +148 | +1.59 | 60% |
| control | capacity | soft | 3 | 3 | -269 | -354 |  | 33% |
| control | caps_rebalance | hard | 4 | 1 | -89 | +21 |  | 50% |
| control | entry | hard | 97 | 11 | -121 | -107 | -1.30 | 43% |
| control | entry | other | 26 | 8 | -92 | -38 | -0.81 | 46% |
| control | entry | soft | 29 | 10 | -25 | +54 | -0.27 | 55% |
| control | flip_close | hard | 4 | 3 | +539 | +481 |  | 100% |
| control | flip_close | other | 2 | 2 | -60 | -60 |  | 50% |
| control | flip_close | soft | 2 | 2 | +551 | +551 |  | 100% |
| control | horizon | hard | 42 | 9 | -137 | -61 | -1.02 | 48% |
| control | horizon | other | 9 | 5 | -295 | -274 | -1.50 | 33% |
| control | horizon | soft | 19 | 6 | -158 | -114 | -0.84 | 32% |
| control | horizon_extend | hard | 6 | 4 | -149 | -19 |  | 33% |
| control | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| control | news_exit | hard | 7 | 6 | +16 | -65 | +0.09 | 29% |
| control | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| control | news_exit | soft | 2 | 2 | -323 | -323 |  | 50% |
| control | news_increase | hard | 46 | 11 | -80 | -127 | -0.94 | 46% |
| control | news_increase | other | 8 | 6 | +181 | +2 | +1.23 | 50% |
| control | news_increase | soft | 8 | 7 | +345 | +233 | +2.30 | 88% |
| control | news_reduce | hard | 17 | 9 | -44 | +32 | -0.21 | 53% |
| control | news_reduce | other | 4 | 3 | +38 | +20 |  | 50% |
| control | news_reduce | soft | 4 | 4 | +298 | +184 |  | 100% |
| control | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| live | capacity | hard | 18 | 7 | +197 | +33 | +1.01 | 50% |
| live | capacity | other | 6 | 4 | +121 | -95 |  | 50% |
| live | entry | hard | 63 | 10 | -95 | -72 | -0.85 | 48% |
| live | entry | other | 23 | 7 | -12 | -13 | -0.11 | 48% |
| live | entry | soft | 17 | 4 | -8 | +50 |  | 53% |
| live | flip_close | hard | 4 | 4 | +530 | +463 |  | 100% |
| live | flip_close | other | 1 | 1 | -833 | -833 |  | 0% |
| live | horizon | hard | 17 | 8 | -429 | -414 | -1.98 | 35% |
| live | horizon | other | 9 | 5 | -335 | -314 | -1.66 | 33% |
| live | horizon | soft | 16 | 4 | -237 | -146 |  | 19% |
| live | horizon_extend | hard | 7 | 4 | -305 | -89 |  | 29% |
| live | horizon_extend | other | 3 | 3 | +143 | +32 |  | 67% |
| live | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| live | news_exit | hard | 8 | 7 | +140 | +88 | +0.79 | 50% |
| live | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| live | news_exit | soft | 1 | 1 | +40 | +40 |  | 100% |
| live | news_increase | hard | 29 | 10 | -25 | -196 | -0.34 | 41% |
| live | news_increase | other | 6 | 5 | +249 | +305 | +1.13 | 67% |
| live | news_increase | soft | 3 | 2 | +516 | +766 |  | 67% |
| live | news_reduce | hard | 13 | 8 | +3 | -130 | +0.01 | 46% |
| live | news_reduce | other | 3 | 3 | +226 | +523 |  | 67% |
| live | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| not_entered | a3_soft | soft | 15 | 6 | -126 | +54 | -0.90 | 53% |
| not_entered | not_entered | hard | 49 | 8 | -214 | -263 | -2.73 | 35% |
| not_entered | not_entered | other | 5 | 4 | -423 | -256 |  | 40% |
| not_entered | not_entered | soft | 1 | 1 | -760 | -760 |  | 0% |
| not_entered | stale | hard | 7 | 5 | -300 | -500 | -1.89 | 14% |
| not_entered | stale | other | 11 | 7 | -78 | +247 | -0.33 | 64% |
| not_entered | stale | soft | 29 | 11 | -11 | -57 | -0.06 | 41% |

## 10 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 33 | 8 | -197 | -209 | -1.28 | 33% |
| control | capacity | other | 7 | 5 | +62 | -243 | +0.28 | 29% |
| control | capacity | soft | 2 | 2 | -158 | -158 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -538 | -354 |  | 25% |
| control | entry | hard | 88 | 10 | -137 | -132 | -1.19 | 39% |
| control | entry | other | 24 | 7 | -141 | -313 | -0.84 | 33% |
| control | entry | soft | 27 | 9 | -20 | -56 | -0.09 | 48% |
| control | flip_close | hard | 4 | 3 | +60 | +188 |  | 75% |
| control | flip_close | other | 2 | 2 | -407 | -407 |  | 50% |
| control | flip_close | soft | 1 | 1 | -265 | -265 |  | 0% |
| control | horizon | hard | 37 | 8 | -14 | -70 | -0.08 | 46% |
| control | horizon | other | 8 | 4 | -290 | -233 |  | 25% |
| control | horizon | soft | 18 | 5 | +18 | -221 | +0.07 | 44% |
| control | horizon_extend | hard | 6 | 4 | -100 | +28 |  | 50% |
| control | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| control | news_exit | hard | 7 | 6 | -165 | -83 | -1.06 | 14% |
| control | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| control | news_exit | soft | 2 | 2 | +48 | +48 |  | 50% |
| control | news_increase | hard | 42 | 10 | -299 | -193 | -1.38 | 33% |
| control | news_increase | other | 8 | 6 | -65 | -97 | -0.29 | 50% |
| control | news_increase | soft | 7 | 6 | +516 | +353 | +2.90 | 86% |
| control | news_reduce | hard | 13 | 7 | -69 | +105 | -0.20 | 69% |
| control | news_reduce | other | 4 | 3 | +16 | +24 |  | 50% |
| control | news_reduce | soft | 2 | 2 | +1333 | +1333 |  | 100% |
| control | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| live | capacity | hard | 18 | 7 | -122 | -294 | -0.43 | 33% |
| live | capacity | other | 5 | 3 | +144 | -201 |  | 20% |
| live | entry | hard | 56 | 9 | -156 | -144 | -0.95 | 32% |
| live | entry | other | 22 | 6 | -123 | -259 | -0.65 | 36% |
| live | entry | soft | 17 | 4 | -71 | -104 |  | 41% |
| live | flip_close | hard | 3 | 3 | -244 | +17 |  | 67% |
| live | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| live | horizon | hard | 16 | 7 | -191 | -111 | -0.61 | 38% |
| live | horizon | other | 9 | 5 | -349 | -277 | -1.83 | 22% |
| live | horizon | soft | 16 | 4 | -133 | -221 |  | 38% |
| live | horizon_extend | hard | 5 | 3 | -145 | -411 |  | 40% |
| live | horizon_extend | other | 3 | 3 | +14 | -398 |  | 33% |
| live | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| live | news_exit | hard | 7 | 6 | +67 | -74 | +0.25 | 29% |
| live | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| live | news_exit | soft | 1 | 1 | +435 | +435 |  | 100% |
| live | news_increase | hard | 27 | 9 | -322 | -259 | -1.12 | 33% |
| live | news_increase | other | 6 | 5 | +11 | -150 | +0.04 | 50% |
| live | news_increase | soft | 3 | 2 | +500 | +243 |  | 67% |
| live | news_reduce | hard | 10 | 6 | -74 | +106 | -0.35 | 70% |
| live | news_reduce | other | 3 | 3 | +134 | +385 |  | 67% |
| live | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| not_entered | a3_soft | soft | 12 | 5 | -35 | +27 | -0.20 | 50% |
| not_entered | not_entered | hard | 45 | 7 | -241 | -268 | -2.30 | 42% |
| not_entered | not_entered | other | 3 | 3 | -298 | -322 |  | 0% |
| not_entered | not_entered | soft | 1 | 1 | +219 | +219 |  | 100% |
| not_entered | stale | hard | 5 | 4 | +67 | -55 |  | 40% |
| not_entered | stale | other | 11 | 7 | -466 | -72 | -1.13 | 45% |
| not_entered | stale | soft | 28 | 10 | +42 | +118 | +0.19 | 57% |

## Does the desk's side match the news-day move?

Share of names whose side equals the sign of the residual move on the news session. Break-even for a follow-through trade: (2a - 1) x mu >= the round-trip cost.

| book | decision | news | agree / n | share | 95% interval |
|---|---|---|---:|---:|---|
| control | entry | hard | 71/109 | 65% | 56%-73% |
| control | entry | other | 15/26 | 58% | 39%-74% |
| control | entry | soft | 18/31 | 58% | 41%-74% |
| live | entry | hard | 42/67 | 63% | 51%-73% |
| live | entry | other | 14/23 | 61% | 41%-78% |
| live | entry | soft | 11/17 | 65% | 41%-83% |
| not_entered | a3_soft | soft | 10/18 | 56% | 34%-75% |
| not_entered | not_entered | hard | 52/72 | 72% | 61%-81% |
| not_entered | not_entered | other | 3/6 | 50% | 19%-81% |
| not_entered | not_entered | soft | 1/1 | 100% | 21%-100% |
| not_entered | stale | hard | 5/9 | 56% | 27%-81% |
| not_entered | stale | other | 8/13 | 62% | 36%-82% |
| not_entered | stale | soft | 23/32 | 72% | 55%-84% |

## Where the result comes from: residual return per session held

Per unit of position, side x (r - beta x r_SPY), bp per lot-session. 'before entry' is one value per lot: the move from the as-of close to the entry close (not P&L). Earnings sessions are split out only where one fell inside a holding (calendar recorded from the 2026-10-28 cohort).

| book | segment | split | lot-sessions | lots | weeks | mean bp | t |
|---|---|---|---:|---:|---:|---:|---:|
| control | before entry | all | 166 | 166 | 12 | +6.0 | +0.25 |
| control | before entry | long | 82 | 82 | 12 | +6.0 | +0.18 |
| control | before entry | short | 84 | 84 | 12 | +6.0 | +0.24 |
| control | 1-3 | all | 489 | 166 | 13 | +0.8 | +0.08 |
| control | 1-3 | long | 242 | 82 | 13 | +1.2 | +0.06 |
| control | 1-3 | short | 247 | 84 | 13 | +0.5 | +0.07 |
| control | 4-15 | all | 449 | 105 | 12 | -27.3 | -1.88 |
| control | 4-15 | earnings | 3 | 3 | 2 | +372.7 |  |
| control | 4-15 | other | 446 | 104 | 12 | -30.0 | -2.03 |
| control | 4-15 | long | 212 | 49 | 12 | -30.6 | -1.59 |
| control | 4-15 | short | 237 | 56 | 12 | -24.4 | -1.24 |
| control | 16+ | all | 30 | 4 | 6 | -104.3 | -1.76 |
| control | 16+ | earnings | 1 | 1 | 1 | -324.3 |  |
| control | 16+ | other | 29 | 4 | 6 | -96.7 | -1.82 |
| control | 16+ | long | 26 | 3 | 5 | -48.7 | -4.05 |
| control | 16+ | short | 4 | 1 | 1 | -465.7 |  |
| live | before entry | all | 107 | 107 | 11 | -20.8 | -0.56 |
| live | before entry | long | 50 | 50 | 11 | -20.6 | -0.37 |
| live | before entry | short | 57 | 57 | 11 | -21.0 | -0.79 |
| live | 1-3 | all | 314 | 107 | 13 | +10.1 | +0.97 |
| live | 1-3 | long | 148 | 50 | 13 | +11.0 | +0.52 |
| live | 1-3 | short | 166 | 57 | 13 | +9.3 | +1.00 |
| live | 4-15 | all | 475 | 79 | 12 | -24.7 | -1.40 |
| live | 4-15 | earnings | 3 | 3 | 3 | +456.5 |  |
| live | 4-15 | other | 472 | 79 | 12 | -27.7 | -1.61 |
| live | 4-15 | long | 228 | 35 | 12 | -23.5 | -0.99 |
| live | 4-15 | short | 247 | 44 | 12 | -25.8 | -1.07 |
| live | 16+ | all | 199 | 19 | 8 | +25.2 | +0.92 |
| live | 16+ | earnings | 1 | 1 | 1 | -179.4 |  |
| live | 16+ | other | 198 | 19 | 8 | +26.2 | +0.95 |
| live | 16+ | long | 113 | 11 | 8 | +49.1 | +1.88 |
| live | 16+ | short | 86 | 8 | 7 | -6.3 | -0.18 |

## Entries by structural label and 'priced in' at entry

7B Amendment 2 exempts structural lots from B1, so a structural name enters even when its move since the news is already the typical full reaction (p >= 1). Measurement only, before any rule change.

| book | structural | priced in | h | n | weeks | mean bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | False | False | 5 | 29 | 6 | +221 | +1.75 | 69% |
| control | False | False | 10 | 25 | 5 | +117 | +0.69 | 56% |
| control | False | True | 5 | 16 | 6 | -70 | -0.54 | 44% |
| control | False | True | 10 | 15 | 5 | -278 | -1.71 | 20% |
| control | True | False | 5 | 15 | 6 | -100 | -1.15 | 40% |
| control | True | False | 10 | 13 | 5 | -117 | -0.60 | 38% |
| control | True | True | 5 | 18 | 6 | -293 | -1.04 | 33% |
| control | True | True | 10 | 12 | 5 | +471 | +3.36 | 58% |
| live | False | False | 5 | 16 | 6 | +423 | +2.48 | 81% |
| live | False | False | 10 | 13 | 5 | +164 | +0.72 | 54% |
| live | False | True | 5 | 11 | 6 | +19 | +0.16 | 45% |
| live | False | True | 10 | 10 | 5 | -287 | -1.23 | 20% |
| live | True | False | 5 | 8 | 5 | +8 | +0.10 | 50% |
| live | True | False | 10 | 6 | 4 | +4 |  | 33% |
| live | True | True | 5 | 9 | 4 | -252 |  | 33% |
| live | True | True | 10 | 7 | 3 | +368 |  | 29% |

Rank IC of the desk's weights vs the next 5 sessions' residual return: mean -0.082 over 11 cohorts.
Rank IC of the desk's weights vs the next 10 sessions' residual return: mean -0.112 over 10 cohorts.
