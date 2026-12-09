# hq-1 application: every headline scored once

Written by `research/headline_quality/apply.py`. Scores are frozen at `$CRYPTO_DATA/hq/scores.parquet` (sha256 `79dd51d26741da8b…`); threshold t = 0.61.

Unique titles scored: 430,736; informative: 102,451. Coverage of kept 2020–2024 headlines: **complete** (0 missing).

| year | kept | informative | share |
|---|---|---|---|
| 2020 | 15,850 | 4,170 | 26.3% |
| 2021 | 34,561 | 10,150 | 29.4% |
| 2022 | 51,584 | 13,861 | 26.9% |
| 2023 | 78,710 | 17,914 | 22.8% |
| 2024 | 162,409 | 33,263 | 20.5% |

| archive | kept | informative | share |
|---|---|---|---|
| cryptocompare | 187,937 | 31,881 | 17.0% |
| cryptopanic | 82,821 | 19,874 | 24.0% |
| cryptovision | 72,356 | 27,603 | 38.1% |

| coin tag, 2020–21 | kept | informative |
|---|---|---|
| BTC | 14,089 | 2,369 |
| ETH | 16,447 | 2,677 |
