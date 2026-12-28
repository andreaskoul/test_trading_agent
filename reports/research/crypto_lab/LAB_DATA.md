# Crypto lab, step 2a: content checks on the BTC/ETH spot candles (2026-12-28)

**Result: passed.** All 222 monthly files (BTCUSDT and ETHUSDT, 2017-08 – 2026-10, 1-minute) meet the contract. Midnight
prices are usable on every day of L1 (2022–24) and every Monday of L3. No return was computed.

Code `research/crypto_lab/lab_data.py`; numbers `LAB_DATA.json`; tests `research/crypto_lab/test_lab_data.py`.

## The contract (any breach stops the run; nothing is repaired)

* **Files:** a declared month list, each file matching the sha256 in `BINANCE_MANIFEST.json`. The folder also holds 2026-11,
  which is not in that manifest and is not read.
* **Form:** one named CSV per zip, 12 numeric columns, no blanks, timestamps inside the month and in the expected unit
  (Binance changed to microseconds in 2025-01), in order, no repeats, no overlapping bars.
* **Coverage:** the missing minutes of each month must equal the known count exactly. BTC lacks 31,841 minutes in all and ETH
  31,842: 23,280 before the listing in 2017-08, the rest exchange outages. The last month with a gap is 2023-03 (80 minutes).
* **Prices:** positive, open and close inside the bar's range, average traded price inside it too, volume and trade count
  agree, no price move in a bar without trades, at most 120 minutes in a row without a trade (longest found: 93).

## What the files contain that a simple reader would get wrong

* **Bars that start off the minute.** From 2017-12-04 to 2017-12-18 every bar starts 20.8 s after the minute, and on
  2018-02-09/10 14.8 s after. The "23:59" bar is then still open at midnight, so its close would look ahead. It is not used.
* **Bars without trades** (24,003 for BTC, 32,237 for ETH) repeat an older price. They are never used as a price.
* **Bars cut short by an outage** (18 per coin). Their number is pinned by month.

## Daily prices the lab will use (fixed here, before any outcome)

* **Decision price** at 00:00 UTC: close of the last bar that traded and had ended by then.
* **Fill price:** close of the first bar that traded and opened at or after 00:00, about one minute later.
* **A day is not tradable** if either is more than 60 minutes away: 2018-02-09 (both coins, a 33-hour outage) and 2017-08-20
  (ETH). Neither is a Monday and neither is in 2022–24.
* On 2022–24 both prices are the adjacent bars on all 1,096 days. On the 480 Mondays the oldest decision price is 4 minutes old
  and the longest wait for a fill is 7 minutes.

## Cross-check against a second source

Yahoo's daily BTC-USD and ETH-USD closes (frozen in `research/crypto_lab/data/yahoo_20261228/`):

| | BTC | ETH |
|---|---|---|
| Days compared | 3,362 | 3,278 |
| Median gap | 0.09% | 0.09% |
| Days over 3% | 23 | 29 |
| … of which 2017–18 | 21 | 26 |
| Largest gap in 2022–24 | 0.86% | 1.95% |

* The five later cases (2020–21) were looked at. Two are the crash night of 2020-03-13. In the three of 2021 Binance's price
  was steady around midnight, and Yahoo's value was a level Binance had last traded 5 to 14 hours earlier, so Yahoo's looks stale.
* **2017–18 is weaker evidence.** Gaps reach 9.5% (BTC) and 11% (ETH) on 2017-12-24. Binance quotes in USDT and Yahoo in USD,
  and the files alone do not say which is closer to a price the fund could have had. This touches L3's first months, not L1.

## Tests

36 tests on real files, with planted faults, all pass. 43 of 43 deliberate code errors are caught.

## Limits

* These are Binance USDT prices. The fund would trade USD pairs at Alpaca; the cost step has to cover that difference.
* The hashes match Binance's own checksums at download time. They show the files are unchanged, not that Binance's record is right.

## Still open in step 2

The saved D-vol-24 forecast file has no contract yet.
