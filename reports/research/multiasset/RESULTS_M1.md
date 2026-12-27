# M-1 results: diversified trend overlay, 1976-01 – 2026-11 (locked read of 2026-12-27)

An in-project read run by an AI session (Claude) under `LOCK_M1.json`; it is not an outside review. Every number below
is copied from `RESULTS_M1.json` (commit d7d1b586), rounded to 2 decimals; per-year means are the record's `mean_year`
(12 × the monthly mean). Mode: precision estimate. M-1 admits nothing and does not count in N (97).

## Verdict (section 10, as amended 2026-12-26)

* 95% interval of the annual Sharpe, net at **L**: [0.15, 0.68]; upper bound ≥ 0, so not stopped.
* 95% interval at **R**: [0.09, 0.62]; lower bound > 0.
* **Verdict: "propose a powered read on new data".** h_L 0.062 and h_R 0.136, recorded only.
* Required beside a "propose" (section 10): S9's lag-0 vs lag-1 gap, below. The read fills at the signal's own
  month-end close (lag 0), which is not executable.

## Registered rows

| Series | Months | Mean a year | Vol a year | Sharpe |
|---|---|---|---|---|
| A1 net at L | 611 | +0.45% | 1.08% | +0.41 |
| A2 net at R | 611 | +0.39% | 1.09% | +0.36 |
| A3 own-time placebo (mean of 13) | 611 | -0.11% | 0.59% | -0.18 |

* A1 Newey–West t 3.07 (lag 5); block-bootstrap p 0.0016 (20000 draws, 12-month blocks).
* A3 book − placebo: 0.046% a month.
* A4 against the 1.3×/0.7× core (excess): alpha +0.35% a year, beta 0.010, NW t 2.38 (610 months).
* A5 (mean without each third): flag False; without 1976-01..1992-12: 0.030%/month; without 1993-01..2009-12: 0.022%/month; without 2010-01..2026-11: 0.060%/month.
* Book: mean gross 0.18, max 0.40, turnover 0.13 a month, cost 0.048% a year.
  Realized volatility 1.08% a year against the 1.5% ex-ante budget.

## What qualifies the verdict (secondaries, measurement only)

**The return is all before 2010.**

| S3 subperiod | Months | Mean a year | Vol a year | Sharpe |
|---|---|---|---|---|
| 1976-01..1992-12 | 204 | +0.62% | 1.09% | +0.57 |
| 1993-01..2009-12 | 204 | +0.81% | 1.06% | +0.77 |
| 2010-01..2026-11 | 203 | -0.09% | 1.09% | -0.08 |
| 2013-01..2026-11 | 167 | -0.24% | 1.12% | -0.21 |

**On ETF prices (S9, daily ETF closes, 2007-04 – 2026-11) the book is flat, at either fill.**

| S9 | Months | Mean a year | Vol a year | Sharpe |
|---|---|---|---|---|
| lag 0 (signal's close) | 236 | +0.06% | 1.11% | +0.05 |
| lag 1 (next session) | 236 | -0.04% | 1.11% | -0.03 |

S9's lag-0 minus lag-1 gap: 0.09% a year (computed from the two `mean_year` fields).

Other secondaries (Sharpe at L unless named):

| Secondary | Sharpe |
|---|---|
| S1 equity alone (611 months) | +0.30 |
| S1 bond alone (611 months) | +0.20 |
| S1 currency alone (611 months) | +0.22 |
| S1 commodity alone (251 months) | +0.27 |
| S2 1-month lookback alone | +0.11 |
| S2 3-month lookback alone | +0.14 |
| S2 12-month lookback alone | +0.43 |
| S4 at 2R | +0.26 |
| S5 borrow fee 2% | +0.35 |
| S6 levered financing | +0.30 |
| S7 without US | +0.41 |
| S8 long-flat | +0.62 |
| S11 gross capped at the average room (0.36) | +0.42 |
| S12a carry | +0.13 |
| S12d 50/50 trend and carry | +0.38 |
| S13 cross-wired placebo | -0.41 |

* S10 deflated Sharpe: 0.66 (monthly SR 0.120 against SR0 0.102).
* S12c correlation of carry with trend: 0.27. S13 correlation with the core: 0.15.
* S14: not run (D7).

## Reading (reasoning, not a registered test)

* The registered verdict is "propose a powered read on new data": the full-span interval at R excludes zero.
* The full-span result rests on 1976–2009. From 2010 the book's Sharpe is below zero, and on ETF closes (2007–2026),
  the instruments a sleeve would trade, it is about zero at lag 0 and below zero at lag 1. A powered read on new
  data would meet the regime of the last 17 years, not the one that produced the interval.
* Size: about 0.45% a year net at L, at a realized 1.08% volatility.
* The 12-month lookback carries most of the result (S2); the 1-month lookback alone is near zero.
* Not claimed: that trend has an edge on these ETFs now; that the post-2010 weakness is or is not noise (no test of
  a break was registered); anything about the fund, whose D2, D3, D6 and D7 are still open.

## Owner decision (2026-12-27)

The owner closed the line (in chat: "close the M-1 line in the ledger"). No powered read on new data will be made for this design, and nothing changes in the fund. The results above stand as read. DATA_USE row m-1-closed; N stays 97.
