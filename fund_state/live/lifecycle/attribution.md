# Decision ledger: what followed each decision

Updated 2026-12-22T01:13:09+00:00. Reporting only. y = the position side x the stock's residual return after the decision's close; for exits, y > 0 means the stock kept moving the position's way after we left. t is clustered by week. Small samples: read n before the mean.

## 5 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 33 | 8 | -120 | -149 | -1.31 | 36% |
| control | capacity | other | 7 | 5 | +203 | +46 | +1.15 | 57% |
| control | capacity | soft | 2 | 2 | -227 | -227 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -89 | +21 |  | 50% |
| control | entry | hard | 88 | 10 | -92 | -87 | -0.95 | 45% |
| control | entry | other | 24 | 7 | -36 | -38 | -0.34 | 46% |
| control | entry | soft | 27 | 9 | -0 | +60 | -0.00 | 59% |
| control | flip_close | hard | 4 | 3 | +539 | +481 |  | 100% |
| control | flip_close | other | 2 | 2 | -60 | -60 |  | 50% |
| control | flip_close | soft | 1 | 1 | +592 | +592 |  | 100% |
| control | horizon | hard | 33 | 8 | -76 | +85 | -0.45 | 55% |
| control | horizon | other | 8 | 4 | -310 | -294 |  | 38% |
| control | horizon | soft | 18 | 5 | -169 | -118 | -0.83 | 28% |
| control | horizon_extend | hard | 6 | 4 | -149 | -19 |  | 33% |
| control | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| control | news_exit | hard | 7 | 6 | +16 | -65 | +0.09 | 29% |
| control | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| control | news_exit | soft | 2 | 2 | -323 | -323 |  | 50% |
| control | news_increase | hard | 42 | 10 | -40 | -27 | -0.50 | 50% |
| control | news_increase | other | 8 | 6 | +181 | +2 | +1.23 | 50% |
| control | news_increase | soft | 6 | 5 | +396 | +364 | +2.08 | 83% |
| control | news_reduce | hard | 13 | 7 | -162 | -196 | -0.69 | 46% |
| control | news_reduce | other | 4 | 3 | +38 | +20 |  | 50% |
| control | news_reduce | soft | 2 | 2 | +501 | +501 |  | 100% |
| control | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| live | capacity | hard | 18 | 7 | +197 | +33 | +1.01 | 50% |
| live | capacity | other | 5 | 3 | +193 | +46 |  | 60% |
| live | entry | hard | 56 | 9 | -84 | -35 | -0.66 | 50% |
| live | entry | other | 22 | 6 | -18 | -38 | -0.16 | 45% |
| live | entry | soft | 17 | 4 | -8 | +50 |  | 53% |
| live | flip_close | hard | 3 | 3 | +537 | +414 |  | 100% |
| live | flip_close | other | 1 | 1 | -833 | -833 |  | 0% |
| live | horizon | hard | 16 | 7 | -454 | -421 | -1.96 | 38% |
| live | horizon | other | 9 | 5 | -335 | -314 | -1.66 | 33% |
| live | horizon | soft | 16 | 4 | -237 | -146 |  | 19% |
| live | horizon_extend | hard | 5 | 3 | -416 | -89 |  | 20% |
| live | horizon_extend | other | 2 | 2 | +355 | +355 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| live | news_exit | hard | 7 | 6 | +126 | -64 | +0.62 | 43% |
| live | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| live | news_exit | soft | 1 | 1 | +40 | +40 |  | 100% |
| live | news_increase | hard | 27 | 9 | -2 | -175 | -0.02 | 44% |
| live | news_increase | other | 6 | 5 | +249 | +305 | +1.13 | 67% |
| live | news_increase | soft | 3 | 2 | +516 | +766 |  | 67% |
| live | news_reduce | hard | 10 | 6 | -154 | -217 | -0.94 | 40% |
| live | news_reduce | other | 3 | 3 | +226 | +523 |  | 67% |
| live | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| not_entered | a3_soft | soft | 12 | 5 | -105 | +105 | -0.59 | 58% |
| not_entered | not_entered | hard | 45 | 7 | -183 | -263 | -2.31 | 36% |
| not_entered | not_entered | other | 3 | 3 | -242 | -256 |  | 33% |
| not_entered | not_entered | soft | 1 | 1 | -760 | -760 |  | 0% |
| not_entered | stale | hard | 5 | 4 | -308 | -500 |  | 20% |
| not_entered | stale | other | 11 | 7 | -78 | +247 | -0.33 | 64% |
| not_entered | stale | soft | 28 | 10 | +1 | -50 | +0.01 | 43% |

## 10 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 28 | 7 | -196 | -179 | -1.07 | 36% |
| control | capacity | other | 6 | 4 | +150 | -166 |  | 33% |
| control | capacity | soft | 2 | 2 | -158 | -158 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -538 | -354 |  | 25% |
| control | entry | hard | 79 | 9 | -141 | -130 | -1.09 | 38% |
| control | entry | other | 23 | 6 | -131 | -308 | -0.74 | 35% |
| control | entry | soft | 24 | 8 | -10 | -79 | -0.04 | 46% |
| control | flip_close | hard | 3 | 2 | -277 | +17 |  | 67% |
| control | flip_close | other | 2 | 2 | -407 | -407 |  | 50% |
| control | horizon | hard | 28 | 6 | +28 | -1 | +0.13 | 50% |
| control | horizon | other | 8 | 4 | -290 | -233 |  | 25% |
| control | horizon | soft | 18 | 5 | +18 | -221 | +0.07 | 44% |
| control | horizon_extend | hard | 5 | 3 | +101 | +143 |  | 60% |
| control | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| control | news_exit | hard | 6 | 5 | -291 | -203 | -2.76 | 0% |
| control | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| control | news_exit | soft | 2 | 2 | +48 | +48 |  | 50% |
| control | news_increase | hard | 39 | 8 | -288 | -221 | -1.23 | 33% |
| control | news_increase | other | 8 | 6 | -65 | -97 | -0.29 | 50% |
| control | news_increase | soft | 6 | 5 | +593 | +421 | +3.21 | 83% |
| control | news_reduce | hard | 11 | 6 | -286 | +101 | -0.93 | 64% |
| control | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| control | news_reduce | soft | 2 | 2 | +1333 | +1333 |  | 100% |
| control | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| live | capacity | hard | 18 | 7 | -122 | -294 | -0.43 | 33% |
| live | capacity | other | 5 | 3 | +144 | -201 |  | 20% |
| live | entry | hard | 56 | 9 | -156 | -144 | -0.95 | 32% |
| live | entry | other | 22 | 6 | -123 | -259 | -0.65 | 36% |
| live | entry | soft | 17 | 4 | -71 | -104 |  | 41% |
| live | flip_close | hard | 3 | 3 | -244 | +17 |  | 67% |
| live | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| live | horizon | hard | 14 | 6 | -123 | -110 | -0.35 | 43% |
| live | horizon | other | 9 | 5 | -349 | -277 | -1.83 | 22% |
| live | horizon | soft | 16 | 4 | -133 | -221 |  | 38% |
| live | horizon_extend | hard | 3 | 2 | +524 | +676 |  | 67% |
| live | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| live | news_exit | hard | 6 | 5 | -20 | -78 | -0.07 | 17% |
| live | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| live | news_exit | soft | 1 | 1 | +435 | +435 |  | 100% |
| live | news_increase | hard | 26 | 8 | -328 | -356 | -1.09 | 35% |
| live | news_increase | other | 5 | 4 | +74 | +6 |  | 60% |
| live | news_increase | soft | 3 | 2 | +500 | +243 |  | 67% |
| live | news_reduce | hard | 9 | 5 | -142 | +101 | -0.62 | 67% |
| live | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| live | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| not_entered | a3_soft | soft | 9 | 4 | -13 | -102 |  | 44% |
| not_entered | not_entered | hard | 33 | 6 | -210 | -210 | -1.50 | 45% |
| not_entered | not_entered | other | 2 | 2 | -265 | -265 |  | 0% |
| not_entered | not_entered | soft | 1 | 1 | +219 | +219 |  | 100% |
| not_entered | stale | hard | 5 | 4 | +67 | -55 |  | 40% |
| not_entered | stale | other | 9 | 6 | -591 | -130 | -1.15 | 44% |
| not_entered | stale | soft | 26 | 9 | +36 | +118 | +0.15 | 58% |

## Does the desk's side match the news-day move?

Share of names whose side equals the sign of the residual move on the news session. Break-even for a follow-through trade: (2a - 1) x mu >= the round-trip cost.

| book | decision | news | agree / n | share | 95% interval |
|---|---|---|---:|---:|---|
| control | entry | hard | 65/97 | 67% | 57%-76% |
| control | entry | other | 15/26 | 58% | 39%-74% |
| control | entry | soft | 17/29 | 59% | 41%-74% |
| live | entry | hard | 39/63 | 62% | 50%-73% |
| live | entry | other | 14/23 | 61% | 41%-78% |
| live | entry | soft | 11/17 | 65% | 41%-83% |
| not_entered | a3_soft | soft | 9/15 | 60% | 36%-80% |
| not_entered | not_entered | hard | 37/49 | 76% | 62%-85% |
| not_entered | not_entered | other | 2/5 | 40% | 12%-77% |
| not_entered | not_entered | soft | 1/1 | 100% | 21%-100% |
| not_entered | stale | hard | 4/7 | 57% | 25%-84% |
| not_entered | stale | other | 7/11 | 64% | 35%-85% |
| not_entered | stale | soft | 20/29 | 69% | 51%-83% |

## Where the result comes from: residual return per session held

Per unit of position, side x (r - beta x r_SPY), bp per lot-session. 'before entry' is one value per lot: the move from the as-of close to the entry close (not P&L). Earnings sessions are split out only where one fell inside a holding (calendar recorded from the 2026-10-28 cohort).

| book | segment | split | lot-sessions | lots | weeks | mean bp | t |
|---|---|---|---:|---:|---:|---:|---:|
| control | before entry | all | 152 | 152 | 11 | +2.5 | +0.10 |
| control | before entry | long | 75 | 75 | 11 | +9.4 | +0.25 |
| control | before entry | short | 77 | 77 | 11 | -4.2 | -0.17 |
| control | 1-3 | all | 436 | 152 | 12 | +6.0 | +0.79 |
| control | 1-3 | long | 216 | 75 | 12 | +11.9 | +0.72 |
| control | 1-3 | short | 220 | 77 | 12 | +0.2 | +0.03 |
| control | 4-15 | all | 399 | 98 | 11 | -33.5 | -2.17 |
| control | 4-15 | earnings | 3 | 3 | 2 | +372.7 |  |
| control | 4-15 | other | 396 | 97 | 11 | -36.6 | -2.35 |
| control | 4-15 | long | 191 | 46 | 11 | -31.9 | -1.49 |
| control | 4-15 | short | 208 | 52 | 11 | -35.0 | -1.78 |
| control | 16+ | all | 27 | 3 | 5 | -113.6 | -1.69 |
| control | 16+ | earnings | 1 | 1 | 1 | -324.3 |  |
| control | 16+ | other | 26 | 3 | 5 | -105.5 | -1.73 |
| control | 16+ | long | 23 | 2 | 4 | -52.4 |  |
| control | 16+ | short | 4 | 1 | 1 | -465.7 |  |
| live | before entry | all | 103 | 103 | 10 | -21.0 | -0.55 |
| live | before entry | long | 48 | 48 | 10 | -18.8 | -0.32 |
| live | before entry | short | 55 | 55 | 10 | -23.0 | -0.84 |
| live | 1-3 | all | 294 | 103 | 12 | +13.7 | +1.25 |
| live | 1-3 | long | 138 | 48 | 12 | +19.1 | +0.86 |
| live | 1-3 | short | 156 | 55 | 12 | +9.0 | +0.92 |
| live | 4-15 | all | 432 | 71 | 11 | -25.7 | -1.32 |
| live | 4-15 | earnings | 3 | 3 | 3 | +456.5 |  |
| live | 4-15 | other | 429 | 71 | 11 | -29.1 | -1.52 |
| live | 4-15 | long | 211 | 31 | 11 | -23.2 | -0.90 |
| live | 4-15 | short | 221 | 40 | 11 | -28.1 | -1.04 |
| live | 16+ | all | 146 | 16 | 7 | +26.0 | +0.69 |
| live | 16+ | earnings | 1 | 1 | 1 | -179.4 |  |
| live | 16+ | other | 145 | 16 | 7 | +27.5 | +0.72 |
| live | 16+ | long | 82 | 10 | 7 | +50.9 | +1.40 |
| live | 16+ | short | 64 | 6 | 6 | -5.9 | -0.13 |

## Entries by structural label and 'priced in' at entry

7B Amendment 2 exempts structural lots from B1, so a structural name enters even when its move since the news is already the typical full reaction (p >= 1). Measurement only, before any rule change.

| book | structural | priced in | h | n | weeks | mean bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | False | False | 5 | 25 | 5 | +230 | +1.53 | 68% |
| control | False | False | 10 | 25 | 5 | +117 | +0.69 | 56% |
| control | False | True | 5 | 15 | 5 | -64 | -0.45 | 47% |
| control | False | True | 10 | 15 | 5 | -278 | -1.71 | 20% |
| control | True | False | 5 | 13 | 5 | -72 | -0.74 | 46% |
| control | True | False | 10 | 13 | 5 | -117 | -0.60 | 38% |
| control | True | True | 5 | 12 | 5 | +48 | +0.57 | 50% |
| control | True | True | 10 | 12 | 5 | +471 | +3.36 | 58% |
| live | False | False | 5 | 13 | 5 | +438 | +2.05 | 77% |
| live | False | False | 10 | 13 | 5 | +164 | +0.72 | 54% |
| live | False | True | 5 | 10 | 5 | +38 | +0.28 | 50% |
| live | False | True | 10 | 10 | 5 | -287 | -1.23 | 20% |
| live | True | False | 5 | 6 | 4 | +43 |  | 67% |
| live | True | False | 10 | 6 | 4 | +4 |  | 33% |
| live | True | True | 5 | 7 | 3 | -50 |  | 43% |
| live | True | True | 10 | 7 | 3 | +368 |  | 29% |

Rank IC of the desk's weights vs the next 5 sessions' residual return: mean -0.050 over 10 cohorts.
Rank IC of the desk's weights vs the next 10 sessions' residual return: mean -0.088 over 9 cohorts.
