# Candidate management rules, replayed on every recorded lot (in sample)

89 lots (69 closed), 35 sessions. Δ = change in residual $ net of cost; %/yr of the $100k book, annualised from the sample (noisy); t over entry-cohort sums.

Exposure cut = share of $-sessions the rule removes; null = what removing that share at random would have saved, given the base lost money (any rule that trades less 'wins' when the base loses); vs null = Δ − null, the part that is selection rather than less exposure.

| rule | issue | Δ $ | Δ %/yr | t (cohorts) | exposure cut | vs null $ | lots changed | losers helped | winners hurt | losers hurt | Δ $ pre-7B | Δ $ 7B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| skip_disagreed | S1 | +3,462 | +24.9 | +1.55 (8) | 40% | +1,524 | 34 | 21 | 13 | 0 | +3,255 | +208 |
| skip_chased | S2 | +835 | +6.0 | +1.56 (8) | 18% | -41 | 11 | 8 | 3 | 0 | +23 | +812 |
| skip_crowded | K2 | +1,619 | +11.7 | +1.40 (8) | 8% | +1,246 | 15 | 12 | 3 | 0 | +1,554 | +65 |
| skip_hard | S3 | +6,359 | +45.8 | +2.28 (8) | 82% | +2,410 | 53 | 38 | 15 | 0 | +4,620 | +1,738 |
| skip_soft | S3 | -1,232 | -8.9 | -1.85 (8) | 18% | -2,112 | 36 | 19 | 17 | 0 | -366 | -866 |
| no_recycled_inc | Z1 | +929 | +6.7 | +2.03 (8) | 11% | +401 | 17 | 9 | 6 | 1 | +605 | +324 |
| no_inc | Z1/Z2 | +1,055 | +7.6 | +2.05 (8) | 16% | +265 | 28 | 14 | 10 | 1 | +679 | +376 |
| cut3_1sd | S5 | +113 | +0.8 | +0.87 (8) | 1% | +77 | 4 | 3 | 0 | 1 | -1 | +114 |
| cut5_1sd | S5 | +497 | +3.6 | +1.27 (8) | 14% | -164 | 6 | 4 | 0 | 2 | +393 | +103 |
| cap3 | seg | +5,908 | +42.5 | +1.85 (8) | 66% | +2,707 | 61 | 31 | 17 | 6 | +4,862 | +1,046 |
| cap5 | seg | +4,294 | +30.9 | +1.77 (8) | 48% | +1,969 | 26 | 12 | 8 | 2 | +2,710 | +1,584 |
| cap3_unless_news | seg | +6,076 | +43.7 | +1.99 (8) | 64% | +2,970 | 60 | 32 | 16 | 5 | +4,733 | +1,343 |
| stop_1W | E1 | +225 | +1.6 | +1.11 (8) | 7% | -116 | 7 | 4 | 0 | 3 | +269 | -44 |
| trail_1W | E2 | -7 | -0.1 | -1.00 (8) | 0% | -23 | 1 | 0 | 1 | 0 | -0 | -7 |

* **skip_disagreed**: do not enter when the market moved against the thesis before entry.
* **skip_chased**: do not enter when the move is already made.
* **skip_crowded**: at most two lots a side per sector per cohort (largest desk weights).
* **skip_hard**: diagnostic: no earnings / guidance / capital-return entries.
* **skip_soft**: diagnostic: no soft entries (live since 2026-11-05).
* **no_recycled_inc**: no increase on news that repeats the thesis or names no company.
* **no_inc**: no news increases at all.
* **cut3_1sd**: close at session 3 if the residual is <= -1 sigma sqrt(3).
* **cut5_1sd**: close at session 5 if the residual is <= -1 sigma sqrt(5).
* **cap3**: close every lot at its 3rd session.
* **cap5**: close every lot at its 5th session.
* **cap3_unless_news**: from session 3, hold only while each day's check finds new hard news in the lot's direction.
* **stop_1W**: stop at -1 W instead of -2 W.
* **trail_1W**: after +1 W, close on a 1 W give-back.

## Adaptive manager (walk-forward, out of sample per cohort)

Bar: Δ > 0, t ≥ 1.5 over ≥ 3 cohorts, ≥ 6 lots changed, on trades closed before the cohort's entry day.

| cohort | closed trades seen | rules on | lots | Δ $ |
|---|---:|---|---:|---:|
| 2026-10-07 | 0 | — | 14 | -0 |
| 2026-10-14 | 8 | — | 14 | -0 |
| 2026-10-21 | 18 | — | 18 | +0 |
| 2026-10-28 | 36 | skip_crowded | 13 | -69 |
| 2026-11-04 | 45 | skip_crowded | 10 | +0 |
| 2026-11-11 | 52 | skip_disagreed, no_recycled_inc, no_inc, cap3, cap3_unless_news | 6 | +339 |
| 2026-11-18 | 57 | skip_disagreed, no_recycled_inc, no_inc, cap3, cap3_unless_news | 9 | -472 |
| 2026-11-25 | 66 | skip_disagreed, no_recycled_inc, no_inc, cap3, cap3_unless_news | 5 | +0 |

Out of sample: Δ -202 $ (-1.5 %/yr), t -0.33, 14 lots changed, 6 losers helped, 5 winners hurt.
