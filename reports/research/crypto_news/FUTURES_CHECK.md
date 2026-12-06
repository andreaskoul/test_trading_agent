# Binance USD-M futures files for M+ (BTCUSDT): content check

Written by `research/crypto_news/futures_check.py`. Counts cover every year; values cover only the development window 2020-09-01 .. 2021-12-31 (no validation-window value is examined before the lock).

* Metrics files: 2282 days, 2020-09-01 .. 2026-11-30 (first posted day; earlier days return 404). ETHUSDT metrics start 2021-12-01.
* Rows 731,837; distinct 5-minute stamps 656,582; stamps with duplicate rows 75,255, of which with conflicting values 0. Rows outside their file's day: 0. Off-grid stamps: 0.
* Missing 5-minute stamps by year: {'2020': 33, '2021': 468, '2023': 3, '2024': 127, '2025': 3} (of {'2020': 35136, '2021': 105120, '2022': 105120, '2023': 105120, '2024': 105408, '2025': 105120, '2026': 96192}).
* Development blanks: {'sum_open_interest': 0, 'sum_open_interest_value': 0, 'count_toptrader_long_short_ratio': 411, 'sum_toptrader_long_short_ratio': 411, 'count_long_short_ratio': 410, 'sum_taker_long_short_vol_ratio': 421}.
* Development non-positive values: {'sum_open_interest': 10, 'sum_open_interest_value': 10, 'count_toptrader_long_short_ratio': 0, 'sum_toptrader_long_short_ratio': 0, 'count_long_short_ratio': 0, 'sum_taker_long_short_vol_ratio': 1} (span 2020-09-27 11:35:00+00:00 .. 2021-05-22 05:10:00+00:00).
* Largest day-over-day change of daily medians (development):
  * sum_open_interest: ×0.629 on 2021-05-20, ×1.134 on 2021-12-21
  * sum_open_interest_value: ×0.594 on 2021-12-04, ×1.309 on 2021-02-09
  * count_toptrader_long_short_ratio: ×0.535 on 2021-12-21, ×1.504 on 2021-10-21
  * sum_toptrader_long_short_ratio: ×0.832 on 2021-01-11, ×1.233 on 2021-01-08
  * count_long_short_ratio: ×0.475 on 2021-12-21, ×1.639 on 2021-10-21
  * sum_taker_long_short_vol_ratio: ×0.766 on 2020-10-16, ×1.331 on 2020-10-17
* The account long/short ratios (`count_*`) were 3.5–5.4 from 2021-11-25 to 2021-12-03 and fell after the 2021-12-04 crash; the value 4.15 on 2021-12-01 is not a level break. Daily medians, 2021-11-25 .. 12-06, are in the JSON.
* Funding: 7,488 settlements, duplicates 0, intervals (hours) {'8.0': 7487}, interval column {'8': 7488}, hours of day {'0': 2496, '8': 2496, '16': 2496}. Development range [-0.003, 0.003].
