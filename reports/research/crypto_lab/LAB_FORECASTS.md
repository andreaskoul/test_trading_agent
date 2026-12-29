# Crypto lab, step 2b: check of the saved D-vol-24 forecast file (2026-12-29)

**Result: the file passed.** It holds what xa-1's read scored, in known units, at the right hours, for the right coins. The check
also turned up three points about L1's design, below. No strategy return was computed.

Code `research/crypto_lab/lab_forecasts.py`; numbers `LAB_FORECASTS.json`; tests `research/crypto_lab/test_lab_forecasts.py`.

## What was checked

* **The file:** pinned by sha256 (74a75715…). 26,303 hours per coin, 2022-01-01 – 2024-12-31. One hour is absent, 2023-03-24
  14:00, right after the known exchange outage. All 1,096 midnights are there.
* **Origin:** each of the 52,606 rows' four values is found in its own quarter's cached refit; no D-vol-24 value is found in the next
  quarter's. (One-off trace against the 12 cached files, which exist only in this container; not part of the committed test.)
* **Units:** a forecast is the variance of 1-minute log returns over the next 1 or 24 hours, not annualised.
* **Timing:** past volatility was rebuilt from the candles and compared with the forecasts, moving the candles by up to 3 hours
  either way. The match is best at the stated hour for both forecasts and both coins:

  | R² by shift | −1 h | **0** | +1 h | other coin, 0 |
  |---|---|---|---|---|
  | BTC V0 | 0.941 | **0.9994** | 0.978 | 0.891 |
  | BTC D-vol-24 | 0.874 | **0.905** | 0.897 | 0.818 |
  | ETH V0 | 0.937 | **0.9992** | 0.976 | 0.868 |
  | ETH D-vol-24 | 0.862 | **0.898** | 0.888 | 0.787 |

  V0 is almost fully explained by data up to its own hour. D is a neural network with more inputs, so this shows its label is
  right, not that nothing later entered it. That rests on xa-1's code: its look-ahead test (`test_xasset.py`, `t_future`) and
  fits that stop 24 hours before each quarter.
* **Tests:** 16 on the real file with planted faults; 31 of 31 deliberate code errors caught.

One bound was changed during the check: my first range for implied volatility (5% – 600%) refused a quiet hour of V0's 1-hour
forecast at 3.5%. The 1-hour columns, which L1 does not use, now have their own range (2% – 1000%).

The third forecast, the 30-day trailing volatility, is now defined in the same units: the mean daily variance of 1-minute returns
over the 30 days before the decision.

## Three points for L1's design

1. **A close relative of L1 has already been read.** xa-1's S4 sized a basket of 30 coins to a 60% volatility target, daily, on
   the same forecasts and years: −3.4% a year with D, −2.0% with V0, +16.9% without sizing (RESULTS_xa1.md). BTC and ETH were
   in that basket. L1 changes the coins, target, costs and measure, but its answer is not unseen.
2. **D holds more, not only better-timed.** At a 20% target its average position is 6.3% (BTC) and 5.2% (ETH) larger than
   V0's. Unadjusted, the gain of D over V0 would mix timing with holding more of the coin.
3. **Daily resizing trades a lot, and some positions exceed 100%.**

   | Position at a 20% target, before any cap | BTC D | BTC V0 | BTC 30-day | ETH D | ETH V0 | ETH 30-day |
   |---|---|---|---|---|---|---|
   | Average | 0.444 | 0.418 | 0.408 | 0.371 | 0.353 | 0.348 |
   | Traded a year (× capital) | 28.1 | 30.0 | 2.6 | 21.5 | 22.7 | 2.1 |
   | Taker fee a year at 25 bp | 7.0% | 7.5% | 0.7% | 5.4% | 5.7% | 0.5% |
   | Days above 100% | 15 | 14 | 0 | 7 | 8 | 0 |

   Alpaca does not lend on crypto (DECISIONS.md), so positions above 100% cannot be held. Against the 30-day forecast, D starts
   about 5 to 6 points a year behind on fees alone.
