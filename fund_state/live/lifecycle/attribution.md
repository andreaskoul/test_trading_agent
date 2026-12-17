# Decision ledger: what followed each decision

Updated 2026-12-17T01:17:21+00:00. Reporting only. y = the position side x the stock's residual return after the decision's close; for exits, y > 0 means the stock kept moving the position's way after we left. t is clustered by week. Small samples: read n before the mean.

## 5 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 28 | 7 | -94 | -135 | -0.87 | 36% |
| control | capacity | other | 6 | 4 | +315 | +276 |  | 67% |
| control | capacity | soft | 2 | 2 | -227 | -227 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -89 | +21 |  | 50% |
| control | entry | hard | 79 | 9 | -105 | -97 | -0.97 | 46% |
| control | entry | other | 23 | 6 | -11 | -13 | -0.10 | 48% |
| control | entry | soft | 24 | 8 | +4 | +97 | +0.04 | 58% |
| control | flip_close | hard | 3 | 2 | +480 | +246 |  | 100% |
| control | flip_close | other | 2 | 2 | -60 | -60 |  | 50% |
| control | horizon | hard | 31 | 7 | -108 | +85 | -0.68 | 55% |
| control | horizon | other | 8 | 4 | -310 | -294 |  | 38% |
| control | horizon | soft | 18 | 5 | -169 | -118 | -0.83 | 28% |
| control | horizon_extend | hard | 6 | 4 | -149 | -19 |  | 33% |
| control | horizon_extend | other | 1 | 1 | +679 | +679 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| control | news_exit | hard | 7 | 6 | +16 | -65 | +0.09 | 29% |
| control | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| control | news_exit | soft | 2 | 2 | -323 | -323 |  | 50% |
| control | news_increase | hard | 39 | 8 | -34 | +18 | -0.39 | 51% |
| control | news_increase | other | 8 | 6 | +181 | +2 | +1.23 | 50% |
| control | news_increase | soft | 6 | 5 | +396 | +364 | +2.08 | 83% |
| control | news_reduce | hard | 13 | 7 | -162 | -196 | -0.69 | 46% |
| control | news_reduce | other | 2 | 2 | +77 | +77 |  | 50% |
| control | news_reduce | soft | 2 | 2 | +501 | +501 |  | 100% |
| control | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| live | capacity | hard | 18 | 7 | +197 | +33 | +1.01 | 50% |
| live | capacity | other | 5 | 3 | +193 | +46 |  | 60% |
| live | entry | hard | 56 | 9 | -84 | -35 | -0.66 | 50% |
| live | entry | other | 22 | 6 | -18 | -38 | -0.16 | 45% |
| live | entry | soft | 17 | 4 | -8 | +50 |  | 53% |
| live | flip_close | hard | 3 | 3 | +537 | +414 |  | 100% |
| live | flip_close | other | 1 | 1 | -833 | -833 |  | 0% |
| live | horizon | hard | 15 | 7 | -406 | -414 | -1.77 | 40% |
| live | horizon | other | 9 | 5 | -335 | -314 | -1.66 | 33% |
| live | horizon | soft | 16 | 4 | -237 | -146 |  | 19% |
| live | horizon_extend | hard | 4 | 3 | -104 | -47 |  | 25% |
| live | horizon_extend | other | 2 | 2 | +355 | +355 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | -361 | -361 |  | 0% |
| live | news_exit | hard | 7 | 6 | +126 | -64 | +0.62 | 43% |
| live | news_exit | other | 2 | 2 | -537 | -537 |  | 0% |
| live | news_exit | soft | 1 | 1 | +40 | +40 |  | 100% |
| live | news_increase | hard | 26 | 8 | +10 | -124 | +0.14 | 46% |
| live | news_increase | other | 5 | 4 | +399 | +581 |  | 80% |
| live | news_increase | soft | 3 | 2 | +516 | +766 |  | 67% |
| live | news_reduce | hard | 10 | 6 | -154 | -217 | -0.94 | 40% |
| live | news_reduce | other | 2 | 2 | +77 | +77 |  | 50% |
| live | stop | other | 1 | 1 | +529 | +529 |  | 100% |
| not_entered | a3_soft | soft | 9 | 4 | -129 | +157 |  | 56% |
| not_entered | not_entered | hard | 33 | 6 | -157 | -254 | -1.50 | 36% |
| not_entered | not_entered | other | 2 | 2 | -56 | -56 |  | 50% |
| not_entered | not_entered | soft | 1 | 1 | -760 | -760 |  | 0% |
| not_entered | stale | hard | 5 | 4 | -308 | -500 |  | 20% |
| not_entered | stale | other | 9 | 6 | -188 | +237 | -0.68 | 56% |
| not_entered | stale | soft | 26 | 9 | -10 | -50 | -0.05 | 42% |

## 10 sessions after the decision

| book | decision | news | n | weeks | mean bp | median bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | capacity | hard | 24 | 6 | -128 | -145 | -0.65 | 38% |
| control | capacity | other | 5 | 3 | +122 | -243 |  | 20% |
| control | capacity | soft | 2 | 2 | -158 | -158 |  | 50% |
| control | caps_rebalance | hard | 4 | 1 | -538 | -354 |  | 25% |
| control | entry | hard | 71 | 8 | -98 | -119 | -0.75 | 39% |
| control | entry | other | 19 | 5 | -164 | -308 | -0.76 | 32% |
| control | entry | soft | 23 | 7 | -6 | -56 | -0.02 | 48% |
| control | flip_close | hard | 3 | 2 | -277 | +17 |  | 67% |
| control | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| control | horizon | hard | 27 | 6 | +17 | -46 | +0.07 | 48% |
| control | horizon | other | 8 | 4 | -290 | -233 |  | 25% |
| control | horizon | soft | 16 | 5 | -158 | -266 | -0.55 | 38% |
| control | horizon_extend | hard | 5 | 3 | +101 | +143 |  | 60% |
| control | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| control | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| control | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| control | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| control | news_exit | soft | 2 | 2 | +48 | +48 |  | 50% |
| control | news_increase | hard | 37 | 8 | -214 | -118 | -0.93 | 35% |
| control | news_increase | other | 5 | 4 | +174 | +6 |  | 60% |
| control | news_increase | soft | 6 | 5 | +593 | +421 | +3.21 | 83% |
| control | news_reduce | hard | 11 | 6 | -286 | +101 | -0.93 | 64% |
| control | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| control | news_reduce | soft | 2 | 2 | +1333 | +1333 |  | 100% |
| control | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| live | capacity | hard | 15 | 6 | -132 | -294 | -0.38 | 27% |
| live | capacity | other | 5 | 3 | +144 | -201 |  | 20% |
| live | entry | hard | 53 | 8 | -105 | -130 | -0.66 | 34% |
| live | entry | other | 19 | 5 | -164 | -308 | -0.76 | 32% |
| live | entry | soft | 17 | 4 | -71 | -104 |  | 41% |
| live | flip_close | hard | 3 | 3 | -244 | +17 |  | 67% |
| live | flip_close | other | 1 | 1 | -925 | -925 |  | 0% |
| live | horizon | hard | 13 | 6 | -213 | -135 | -0.58 | 38% |
| live | horizon | other | 9 | 5 | -349 | -277 | -1.83 | 22% |
| live | horizon | soft | 16 | 4 | -133 | -221 |  | 38% |
| live | horizon_extend | hard | 3 | 2 | +524 | +676 |  | 67% |
| live | horizon_extend | other | 1 | 1 | +839 | +839 |  | 100% |
| live | horizon_extend | soft | 1 | 1 | +4 | +4 |  | 100% |
| live | news_exit | hard | 5 | 4 | -284 | -83 |  | 0% |
| live | news_exit | other | 2 | 2 | -434 | -434 |  | 0% |
| live | news_exit | soft | 1 | 1 | +435 | +435 |  | 100% |
| live | news_increase | hard | 24 | 8 | -327 | -356 | -1.00 | 33% |
| live | news_increase | other | 4 | 3 | +268 | +358 |  | 75% |
| live | news_increase | soft | 3 | 2 | +500 | +243 |  | 67% |
| live | news_reduce | hard | 9 | 5 | -142 | +101 | -0.62 | 67% |
| live | news_reduce | other | 1 | 1 | +1189 | +1189 |  | 100% |
| live | stop | other | 1 | 1 | +589 | +589 |  | 100% |
| not_entered | a3_soft | soft | 7 | 3 | +98 | +367 |  | 57% |
| not_entered | not_entered | hard | 27 | 5 | -182 | -1 | -1.06 | 48% |
| not_entered | not_entered | other | 1 | 1 | -208 | -208 |  | 0% |
| not_entered | not_entered | soft | 1 | 1 | +219 | +219 |  | 100% |
| not_entered | stale | hard | 4 | 3 | -186 | -176 |  | 25% |
| not_entered | stale | other | 6 | 5 | -1074 | -944 | -1.94 | 17% |
| not_entered | stale | soft | 25 | 8 | +32 | +102 | +0.13 | 56% |

## Does the desk's side match the news-day move?

Share of names whose side equals the sign of the residual move on the news session. Break-even for a follow-through trade: (2a - 1) x mu >= the round-trip cost.

| book | decision | news | agree / n | share | 95% interval |
|---|---|---|---:|---:|---|
| control | entry | hard | 57/88 | 65% | 54%-74% |
| control | entry | other | 14/24 | 58% | 39%-76% |
| control | entry | soft | 16/27 | 59% | 41%-75% |
| live | entry | hard | 33/56 | 59% | 46%-71% |
| live | entry | other | 14/22 | 64% | 43%-80% |
| live | entry | soft | 11/17 | 65% | 41%-83% |
| not_entered | a3_soft | soft | 9/15 | 60% | 36%-80% |
| not_entered | not_entered | hard | 43/56 | 77% | 64%-86% |
| not_entered | not_entered | other | 2/6 | 33% | 10%-70% |
| not_entered | not_entered | soft | 1/1 | 100% | 21%-100% |
| not_entered | stale | hard | 4/7 | 57% | 25%-84% |
| not_entered | stale | other | 7/11 | 64% | 35%-85% |
| not_entered | stale | soft | 20/29 | 69% | 51%-83% |

## Where the result comes from: residual return per session held

Per unit of position, side x (r - beta x r_SPY), bp per lot-session. 'before entry' is one value per lot: the move from the as-of close to the entry close (not P&L). Earnings sessions are split out only where one fell inside a holding (calendar recorded from the 2026-10-28 cohort).

| book | segment | split | lot-sessions | lots | weeks | mean bp | t |
|---|---|---|---:|---:|---:|---:|---:|
| control | before entry | all | 139 | 139 | 10 | +1.8 | +0.06 |
| control | before entry | long | 68 | 68 | 10 | +4.9 | +0.12 |
| control | before entry | short | 71 | 71 | 10 | -1.1 | -0.04 |
| control | 1-3 | all | 410 | 139 | 11 | +10.6 | +1.26 |
| control | 1-3 | long | 202 | 68 | 11 | +20.6 | +1.16 |
| control | 1-3 | short | 208 | 71 | 11 | +0.9 | +0.13 |
| control | 4-15 | all | 372 | 98 | 10 | -32.8 | -2.03 |
| control | 4-15 | earnings | 3 | 3 | 2 | +372.7 |  |
| control | 4-15 | other | 369 | 97 | 10 | -36.1 | -2.21 |
| control | 4-15 | long | 179 | 46 | 10 | -31.1 | -1.35 |
| control | 4-15 | short | 193 | 52 | 10 | -34.5 | -1.73 |
| control | 16+ | all | 26 | 3 | 5 | -112.3 | -1.64 |
| control | 16+ | earnings | 1 | 1 | 1 | -324.3 |  |
| control | 16+ | other | 25 | 3 | 5 | -103.8 | -1.69 |
| control | 16+ | long | 23 | 2 | 4 | -52.4 |  |
| control | 16+ | short | 3 | 1 | 1 | -571.9 |  |
| live | before entry | all | 95 | 95 | 9 | -19.4 | -0.46 |
| live | before entry | long | 44 | 44 | 9 | -14.9 | -0.23 |
| live | before entry | short | 51 | 51 | 9 | -23.3 | -0.78 |
| live | 1-3 | all | 278 | 95 | 10 | +11.8 | +1.03 |
| live | 1-3 | long | 130 | 44 | 10 | +18.0 | +0.77 |
| live | 1-3 | short | 148 | 51 | 10 | +6.3 | +0.64 |
| live | 4-15 | all | 417 | 71 | 10 | -23.9 | -1.25 |
| live | 4-15 | earnings | 3 | 3 | 3 | +456.5 |  |
| live | 4-15 | other | 414 | 71 | 10 | -27.4 | -1.46 |
| live | 4-15 | long | 206 | 31 | 10 | -23.3 | -0.88 |
| live | 4-15 | short | 211 | 40 | 10 | -24.5 | -0.95 |
| live | 16+ | all | 121 | 14 | 6 | +33.6 | +0.88 |
| live | 16+ | earnings | 1 | 1 | 1 | -179.4 |  |
| live | 16+ | other | 120 | 14 | 6 | +35.4 | +0.92 |
| live | 16+ | long | 68 | 9 | 6 | +61.3 | +1.65 |
| live | 16+ | short | 53 | 5 | 5 | -1.9 | -0.03 |

## Entries by structural label and 'priced in' at entry

7B Amendment 2 exempts structural lots from B1, so a structural name enters even when its move since the news is already the typical full reaction (p >= 1). Measurement only, before any rule change.

| book | structural | priced in | h | n | weeks | mean bp | t | share > 0 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| control | False | False | 5 | 25 | 5 | +230 | +1.53 | 68% |
| control | False | False | 10 | 20 | 4 | +240 |  | 60% |
| control | False | True | 5 | 15 | 5 | -64 | -0.45 | 47% |
| control | False | True | 10 | 12 | 4 | -230 |  | 17% |
| control | True | False | 5 | 13 | 5 | -72 | -0.74 | 46% |
| control | True | False | 10 | 9 | 4 | +95 |  | 56% |
| control | True | True | 5 | 12 | 5 | +48 | +0.57 | 50% |
| control | True | True | 10 | 11 | 4 | +377 |  | 55% |
| live | False | False | 5 | 13 | 5 | +438 | +2.05 | 77% |
| live | False | False | 10 | 9 | 4 | +411 |  | 56% |
| live | False | True | 5 | 10 | 5 | +38 | +0.28 | 50% |
| live | False | True | 10 | 9 | 4 | -225 |  | 22% |
| live | True | False | 5 | 6 | 4 | +43 |  | 67% |
| live | True | False | 10 | 5 | 3 | +78 |  | 40% |
| live | True | True | 5 | 7 | 3 | -50 |  | 43% |
| live | True | True | 10 | 7 | 3 | +368 |  | 29% |

Rank IC of the desk's weights vs the next 5 sessions' residual return: mean -0.044 over 9 cohorts.
Rank IC of the desk's weights vs the next 10 sessions' residual return: mean -0.094 over 8 cohorts.
