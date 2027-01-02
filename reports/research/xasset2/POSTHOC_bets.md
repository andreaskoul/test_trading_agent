# Frequent bets out of sample: can the better coinflips be found in advance? (EXPLORATORY)

Written by `research/xasset2/posthoc_bets.py note` from `POSTHOC_bets.json` and `POSTHOC_bets_extra.json`. Not registered, no verdict, admits nothing; N unchanged at 97. The rules were committed in b90146bc before any figure was computed; the `extra` figures were added after. Owner's request, 2027-01-02.

Coins: 30 most traded, each bet one coin against the basket; chosen on 2022-24, scored on 2025-01 to 2026-11. BTC alone: thresholds from 2022, scored on 2023-24. Costs 14 bp a bet (coins), 10 bp (BTC). Funding is not modelled. The test span was already read by xa-2, so it is out of sample but not unseen. t of net: the mean against its Newey-West error; 2 is the usual minimum for one test, and this note makes about 30.

| bet | rule | bets | win rate: found | win rate: later | gross bp | net bp | t of net | pays below (bp per side) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| coins 1 h | every bet | 501,529 | 51.9% | 51.3% | +0.5 | -13.5 | -105.2 | 0.3 |
| coins 1 h | top 10% by confidence | 44,288 | 55.2% | 53.8% | +2.2 | -11.8 | -15.0 | 1.1 |
| coins 1 h | top 1% by confidence | 3,303 | 57.0% | 55.6% | +2.0 | -12.0 | -3.2 | 1.0 |
| coins 1 h | top 10%, all 3 models agree | 38,991 | 55.5% | 54.1% | +2.5 | -11.5 | -13.6 | 1.2 |
| coins 1 h | 10 coins with the best past win rate | 0 | 57.0% | too few | | | | |
| coins 1 h | learned chooser, top 10% | 34,119 | 55.2% | 54.6% | +2.6 | -11.4 | -11.1 | 1.3 |
| coins 1 h | learned chooser, top 1% | 3,369 | 57.8% | 55.7% | +8.7 | -5.3 | -1.0 | 4.4 |
| coins 4 h | every bet | 125,380 | 52.5% | 51.4% | +1.2 | -12.8 | -24.8 | 0.6 |
| coins 4 h | top 10% by confidence | 11,039 | 54.2% | 53.0% | +3.5 | -10.5 | -4.3 | 1.8 |
| coins 4 h | top 1% by confidence | 970 | 52.1% | 50.9% | -8.7 | -22.7 | -2.4 | -4.4 |
| coins 4 h | top 10%, all 3 models agree | 10,029 | 54.3% | 53.2% | +4.4 | -9.6 | -3.5 | 2.2 |
| coins 4 h | 10 coins with the best past win rate | 2,010 | 57.1% | 52.2% | +2.3 | -11.7 | -4.2 | 1.1 |
| coins 4 h | learned chooser, top 10% | 9,404 | 56.2% | 54.4% | +2.9 | -11.1 | -3.1 | 1.5 |
| coins 4 h | learned chooser, top 1% | 949 | 58.3% | 56.2% | +0.1 | -13.9 | -0.8 | 0.1 |
| coins 24 h | every bet | 20,897 | 53.5% | 52.5% | +4.1 | -9.9 | -3.4 | 2.0 |
| coins 24 h | top 10% by confidence | 1,933 | 53.7% | 54.2% | +18.1 | +4.1 | +0.3 | 9.0 |
| coins 24 h | top 1% by confidence | 223 | 52.0% | 50.7% | +8.9 | -5.1 | -0.2 | 4.4 |
| coins 24 h | top 10%, all 3 models agree | 1,759 | 53.7% | 54.0% | +7.0 | -7.0 | -0.5 | 3.5 |
| coins 24 h | 10 coins with the best past win rate | 1,787 | 56.7% | 54.3% | -0.9 | -14.9 | -1.7 | -0.4 |
| coins 24 h | learned chooser, top 10% | 1,686 | 58.1% | 54.4% | +0.3 | -13.7 | -0.5 | 0.2 |
| coins 24 h | learned chooser, top 1% | 231 | 57.8% | 60.2% | +47.3 | +33.3 | +0.3 | 23.7 |
| BTC 15m | every bet | 70,151 | 51.9% | 51.4% | -0.1 | -10.1 | -104.8 | -0.0 |
| BTC 15m | top 10% by confidence | 1,872 | 53.1% | 55.1% | +3.1 | -6.9 | -4.8 | 1.6 |
| BTC 15m | top 1% by confidence | 77 | 55.8% | 63.6% | +28.0 | +18.0 | +1.4 | 14.0 |
| BTC 1h | every bet | 17,538 | 53.5% | 51.8% | +0.2 | -9.8 | -26.1 | 0.1 |
| BTC 1h | top 10% by confidence | 438 | 56.4% | 60.7% | +13.3 | +3.3 | +0.7 | 6.7 |
| BTC 1h | top 1% by confidence | 32 | 50.0% | 65.6% | +50.2 | +40.2 | +1.6 | 25.1 |
| BTC 4h | every bet | 4,384 | 53.8% | 52.3% | +2.3 | -7.7 | -5.1 | 1.1 |
| BTC 4h | top 10% by confidence | 110 | 59.4% | 55.5% | +21.8 | +11.8 | +0.7 | 10.9 |
| BTC 4h | top 1% by confidence | 4 | too few | too few | | | | |

## Win rate by confidence (coins, later span; tenths cut on 2022-24)

| tenth | 1 h | 4 h | 24 h |
|---:|---:|---:|---:|
| 1 | 50.2% (-0.2 bp) | 50.1% (+1.5 bp) | 51.5% (+10.3 bp) |
| 2 | 50.4% (+0.4 bp) | 50.8% (+0.8 bp) | 51.9% (+0.8 bp) |
| 3 | 50.7% (+0.6 bp) | 50.4% (+0.0 bp) | 51.5% (-8.8 bp) |
| 4 | 50.5% (+0.1 bp) | 51.0% (-0.4 bp) | 51.0% (-3.3 bp) |
| 5 | 50.5% (+0.1 bp) | 49.9% (-1.0 bp) | 53.7% (-1.9 bp) |
| 6 | 51.0% (+0.0 bp) | 52.0% (-0.2 bp) | 52.7% (+8.0 bp) |
| 7 | 51.8% (+0.6 bp) | 52.3% (+1.3 bp) | 52.0% (-0.6 bp) |
| 8 | 52.4% (+1.0 bp) | 52.7% (+3.3 bp) | 52.9% (+0.8 bp) |
| 9 | 52.8% (+1.0 bp) | 52.7% (+3.5 bp) | 54.0% (+19.4 bp) |
| 10 | 53.8% (+1.8 bp) | 53.0% (+4.6 bp) | 54.2% (+19.4 bp) |

## Leverage (24 h books, gross 1 before leverage, 7 bp per side on changes)

| book | Sharpe found | Sharpe later | half-Kelly leverage from 2022-24 | 1 becomes, unlevered | 1 becomes, at that leverage | worst fall at that leverage |
|---|---:|---:|---:|---:|---:|---:|
| every bet | 1.35 | 0.22 | 3.00 | 1.05 | 0.96 | 46% |
| top 10% by confidence | 1.98 | 0.26 | 2.57 | 1.04 | 0.52 | 81% |
| top 10%, all 3 models agree | 2.17 | -0.15 | 2.85 | 0.74 | 0.15 | 92% |
| learned chooser, top 10% | 0.31 | -0.42 | 0.34 | 0.56 | 0.86 | 30% |
| sized by edge | 0.82 | 0.27 | 1.64 | 1.07 | 1.04 | 56% |

Every 1 h and 4 h book lost money after costs in 2022-24, so the rule gave each of them leverage 0.

## Why the win rate misleads (top 10% by confidence, later span)

| bet | average win bp | average loss bp | long bets | bets a week | years of data for t = 2 at the same net |
|---|---:|---:|---:|---:|---:|
| coins 1h | 68.9 | 76.2 | 38% | 443.5 | never: net below 0 |
| coins 4h | 117.0 | 122.5 | 59% | 110.5 | never: net below 0 |
| coins 24h | 281.3 | 290.2 | 64% | 19.4 | 67 |
| BTC 15m | 42.2 | 44.8 | 77% | 17.9 | never: net below 0 |
| BTC 1h | 74.1 | 80.6 | 78% | 4.2 | 19 |
| BTC 4h | 134.4 | 118.3 | 91% | 1.1 | 15 |

## Checks

The xa-2 books recomputed here equal DEV2.json and READ2_test.json; the BTC rows and hit rates equal POSTHOC_direction.json; a planted score won every bet and a shuffled one 50.1%, 49.8%, 50.1% (1, 4, 24 h).
