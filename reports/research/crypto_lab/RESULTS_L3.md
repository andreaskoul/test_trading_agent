# L3 result: long-flat weekly momentum on BTC and ETH (read 2027-01-02)

**Verdict by the locked rule: propose a powered read on data after the lock.** Both conditions were met at stress cost. Quality gate
passed. This is a precision estimate on a span that is not fresh: it admits nothing, changes no capital and N stays 97. A further
read needs the owner's separate signature, and none is planned for 2027 (D4).

Lock `LOCK_L3.json` (commit 3c36b7ab); record `L3_READ.json` (commit 293560b1); rule `PREREG_L3.md`. 475 weeks, 2017-09-18 – 2026-10-26.

| Points a year, share of the sleeve's capital | mean | 95% interval |
|---|---|---|
| L3 above cash, live cost | +19.5 | +6.3 to +33.1 |
| **L3 above cash, stress cost (condition 1)** | **+19.3** | **+6.1 to +32.9** |
| L3 minus always-long with the same average position, live cost | +10.4 | +4.2 to +16.6 |
| **The same, stress cost (condition 2)** | **+10.3** | **+4.1 to +16.5** |

Secondary, no decision: Sharpe 1.15 for L3 and 0.70 for the always-long book; worst drawdown −21% and −22%. BTC and ETH each add about
half (+10.0 and +9.5). L3 was ahead of the always-long book in each of the ten calendar years, and it lost in 2018 (−15) and 2022 (−9).

## Checks made after the read (`l3_after_read.py`, `L3_AFTER_READ.json`; they cannot change the verdict)

* **Not an accounting or data error, as far as these checks reach.** A rebuild from Yahoo's daily closes with separate code gives, on the
  462 weeks both cover, +16.7 above cash and +9.3 from timing, against +17.6 and +10.0 in the locked book. Weekly correlation 0.97.
* **Trading a day late changes little:** +19.2 and +10.0. **A week late, the timing gain is no longer clear:** +2.6 (−3.5 to +8.9).
* **The gains are concentrated.** Without its best 20 of 475 weeks the excess is +2.5 a year and the timing gain +1.1. That is usual for
  trend rules, but it means a few weeks decide the result.
* **The last three years alone are not conclusive:** +15.1 (−4.0 to +34.2) above cash, timing +7.7 (−1.0 to +16.4).

## How far to trust it

* **For it:** one rule, fixed in advance, no variants tried; costs measured and stressed; a comparison that removes crypto's rise.
* **Against it:** the rule was not chosen blind. Momentum over one to four weeks in crypto is a published pattern, found partly on these years,
  and everyone knows how BTC and ETH did. The interval does not allow for that. Only two coins, both survivors, moving closely together
  (0.83). Binance USDT prices and today's costs stand in for years when the fund could not have traded.
* A fair reading is that the true effect is probably smaller than measured.

## What a confirmation would take

On new data, if the true effect were as large as measured, an 80% chance of meeting each condition takes about 6 years (excess) and
7 years (timing); if it is half as large, about four times as long. BTC and ETH alone therefore cannot confirm it soon.
