# L3: long-flat weekly momentum on BTC and ETH (draft pre-registration, unsigned)

Written 2026-12-30, before any position or return of this rule was computed. A precision estimate under DESIGN_RULES rule 6: no
capital, not counted in N (97). It needs the owner's sign-off and a lock before the read.

## 1. Question

After costs, how much a year did this rule earn above cash, and how much of that came from timing rather than from owning crypto?

## 2. Rule (one version, nothing fitted)

* **When.** Every Monday 00:00 UTC. Entries 2017-09-18 – 2026-10-19 (475 weeks); the last week ends 2026-10-26.
* **Signal.** A coin is on if its price is above its price 28 days earlier, otherwise off (cash). Owner's choice of 2026-12-27.
* **Size.** Each coin has half of the capital. If on, it holds min(100%, 20% / volatility) of its half. Volatility: hourly log returns
  over the last 30 days, annualised. The 20% target is the one the owner chose for L1, carried over. No borrowing (Alpaca does
  not lend on crypto).
* **Prices.** As fixed in `LAB_DATA.md`: decide on the last trade before 00:00, fill at the close of the first bar after it.
* **Cash.** The 3-month bill (DTB3, the copy frozen for M-1), on everything not invested: the last rate dated before the Monday, as a
  bond-equivalent yield, times 7/365 for the week.
* **Booking.** A week runs from one Monday's fill to the next. Targets are shares of the whole capital just before the trade, so the two
  halves are evened out weekly. Every trade to target pays the cost on its full size, including the trades that undo price drift.
  The first purchase and the final sale on 2026-10-26 pay too. The final sale's cost falls in the last week.
* **Costs.** Live: half of h_L per side, measured (`L3_COSTS.json`). Stress: 35 bp per side.

## 3. What is measured

* **Main: excess.** Annual mean of weekly returns above cash, after costs.
* **Timing.** The same minus an always-long book with the same volatility sizing, each coin scaled so that its average position
  equals L3's. Both after their own costs. The scale comes from positions only (the targets of all 475 Mondays).
* **Interval.** 95%, from Newey–West (8 weekly lags) and a stationary block bootstrap of the mean (mean block 8 weeks, 10,000 draws,
  seed 20261230). The lower end used is the lower of the two, the upper end the higher of the two. Annual = weekly mean × 365/7.
* **Secondary, no decision:** Sharpe ratio, worst drawdown, each coin, each calendar year, and the span from 2019 on.

## 4. Decision rule

Costs are inside the returns, so the bar is zero, as in M-1's signed verdict. Comparing net returns with h_L again would count costs
twice.

* **Stop** if the upper bound of the excess at live cost is below 0.
* **Propose** a powered read on data after the lock if the lower bound of the excess at stress cost is above 0 **and** the lower bound
  of the timing difference, also at stress cost, is above 0. The owner accepted the second condition on 2026-12-30 ("keep the stricter
  bar"): without it, crypto's rise since 2017 alone could trigger a proposal. Any proposal still needs the owner's separate
  signature (D4).
* **Otherwise** measurement only.

## 5. What is already known, and what this cannot show

* No earlier read here tested a multi-week trend on BTC or ETH (searched on 2026-12-30; L1's lesson). xa-1 and others read these prices
  at horizons up to one day (WINDOWS.md), and xa-1's S4 showed a sized long crypto basket on 2022–24.
* **The span is not fresh.** That BTC and ETH rose strongly over 2017–2026 is common knowledge, so a positive excess is expected and says
  little about the rule. Crypto momentum over one to four weeks is also a published pattern, so the 28-day choice was made
  knowing that literature.
* Only two coins, both survivors. The result does not carry to other coins.
* Binance USDT prices stand in for Alpaca USD prices. Early prices are weaker: Yahoo differed by up to 11% in 2017-12.
* Today's costs are applied to all years. Alpaca did not offer crypto in 2017.

## 6. Costs, turnover and precision (computed 2026-12-30 after sections 1–5 were written; no return was computed)

* **Costs** (`L3_COSTS.json`, Alpaca's public quotes, 52 Mondays of 2026, 00:00–00:02 UTC). Half-spread, average and 95% upper bound:
  BTC 4.6 and 6.3 bp, ETH 3.6 and 4.0 bp. h_L = 2 × (25 + 6.32) = **62.6 bp** a round trip, so 31.3 bp per side live and 35 bp in
  stress. One book snapshot priced a $50,000 order at 5.1 bp (BTC) and 7.1 bp (ETH) from the middle.
  The first run failed its own coverage gate on 4 quiet ETH Mondays because it ignored the quote already standing at midnight. That
  was corrected; no threshold was changed. BTC on 2026-01-19 (54 bp) is real and stays in.
* **Positions** (`L3_BOOK.json`; first year in `L3_DRY.md`). BTC is on in 258 of 475 weeks, ETH in 257. On average 19% of the capital is
  invested, because the coins' volatility averages 63% and 80%. The 100% limit is never reached.
* **Turnover** 4.75 × capital a year, before price drift within the week: about 1.5% a year at live cost, 1.7% in stress. The
  always-long comparison trades 1.0 × and costs 0.3%.
* **Precision** from expected volatility (positions, past volatility and past correlation, average 0.83):

  | | expected volatility | 95% interval | needed for an even chance of a lower bound above 0 |
  |---|---|---|---|
  | Excess over cash | 13.5% | ± 8.8 points a year | 8.8% a year |
  | Timing difference | 8.9% | ± 5.7 points a year | 5.7% a year |

  With an average of 19% invested, a timing gain of 5.7% of capital a year would be very large. **"Measurement only" is the likely
  outcome**; "stop" is likely only if the rule truly loses more than about 9% a year.

## 7. Clarified on 2026-12-30, before the read script was run and before any return was computed

Four points the first draft left open, now written into sections 2–4: the bill rate's date, how a week is booked, the exact meaning of the
wider interval (the outer ends of the two), and the cost used for the timing condition (stress).

## 8. The read script and its trial on simulated prices (2026-12-30)

`research/crypto_lab/l3_read.py`. It runs once, only with the owner's lock, and saves and pushes its record before a failed quality gate
stops it. The gate re-books the whole run in dollars with separate code. The trial used the real calendar, positions and bill rates
with made-up prices (1,000 runs each; `L3_READ_DRY.json`). The real fill prices were not used.

| Simulated world | excess condition met | timing condition met | propose | stop |
|---|---|---|---|---|
| Crypto goes nowhere | 0.8% | 1.0% | 0.1% | 7.7% |
| Crypto rises 60% a year, no timing | 52.3% | 0.9% | 0.9% | 0% |
| Rises 100% a year only while the rule is on | 95.8% | 66.8% | 66.1% | 0% |
| Falls 120% a year only while the rule is on | 0% | 0% | 0% | 100% |

(Drifts are simple yearly rates, spread evenly over the weeks.) The second row is why the owner's stricter bar matters.
