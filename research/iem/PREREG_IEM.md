# Option-implied earnings move as a risk input · pre-registration DRAFT

**17 December 2026 · unsigned · no option price, implied move or report-day outcome has been read.** Risk question
only: no return signal, no option trading, no change to the fund until a signed protocol says so.

## Owner decisions recorded before any price was read

* **2026-12-17:** confirmation window **2026-01-01 → 2026-11-27** for this question (owner: "yes", in chat). The
  earnings-aware width has run in shadow only since 2026-11-16, and its out-of-sample read used 2020–25, so 2026 has
  not been read for report-day variance.
* Development window: **2024-03-01 → 2025-12-31** (the free option trade history starts in early 2024).

## 1. Question

Does the variance the option market implies for a report day improve the fund's adopted report-day variance forecast
(`research/eventrisk`, decisions 1–2: firm-specific shrunk multiple c* × normal-day variance σ_d²)?

The mechanism is documented: option prices treat the announcement as a jump on a known date, and the anticipated jump
variance is large, time-varying and informative (Dubinsky, Johannes, Kaeck and Seeger, 2019, *Review of Financial
Studies*). The incumbent uses only past report days, so it cannot see a firm-specific change in expected uncertainty.

## 2. Events and data

* **Events.** S&P 500 point-in-time members (`data/raw/stocks/sp500_membership.csv`, plus the dated changes after
  2026-08-18 in `research/amf/DATA_RECEIPT_20261215.md`) with an SEC 8-K Item 2.02 acceptance time (typed field,
  `edgar_202.json`, private store `volforecast` revision 6a033f08). Timing from the acceptance time in New York:
  before 09:30 → the report session is that day; at or after 16:00 → the next session; during hours → flagged, the
  report session is that day and the option window is the previous session.
* **Option window.** 15:30–15:55 New York on the last session before the report session. Expiry: the first listed
  expiry on or after the report session (monthly-only names have longer expiries). Strike: the listed strike with
  both a call and a put nearest the stock's close on the session before the window session.
* **Option prices.** Alpaca historical option *trades* (no historical quotes exist there: probe of 2026-12-17).
  Straddle price = volume-weighted trade price of the call plus that of the put in the window; stock price = the
  volume-weighted stock trade price in the same window.
* **Coverage rule (fixed from trade counts alone, before any price is read).** An event is covered if both legs
  have at least K trades in the window and the expiry is at most 35 calendar days after the window. K is set from
  the census of counts (`iem_census.py`, counts only) as the largest of {1, 3, 5} that keeps at least 60% of
  development events. Uncovered events are recorded and excluded from both arms (same events, same weights). The
  answer therefore speaks only to covered (liquid) names.

## 3. Forecasts

Let n be the number of sessions from the window close through expiry and σ_d² the incumbent's normal-day residual
variance at the window session. With the straddle-to-price ratio s, the at-the-money approximation gives total
implied variance V ≈ (π/2)·s².

* **Implied event variance.** I = V − (n − 1)·σ_d² − β²·σ_m², where β is the incumbent's shrunk beta and σ_m² the
  market's daily variance from the same estimator. If I ≤ 0 the event takes the incumbent (recorded as a fallback).
* **H0 (incumbent).** F0 = c*·σ_d², exactly as `research/eventrisk/study.py` computes it at the window session.
* **H1 (candidate).** log F1 = a + b·log F0 + g·log I, with (a, b, g) fitted once on covered development events by
  minimising QLIKE, then frozen. One fixed combination, no search over forms.

Target: the incumbent's residual return on the report session, e (close to close). One target, one horizon.

## 4. Loss, inference and the bar

* QLIKE per event, L(F) = e²/F − log(e²/F) − 1 (Patton 2011). Paired difference D = L(F0) − L(F1); positive means
  the candidate is better.
* Reports cluster in seasons, so events are aggregated to a **weekly** mean of D (by report session, ISO week). The
  primary statistic is the mean over weeks with at least 10 covered events. Inference: the larger of the one-sided
  Newey–West p-value (4 lags) and a centred circular block bootstrap p-value (4-week blocks, 99,999 draws, seed
  20261217).
* **Bar:** one admission cell at N = 98, z = 3.084, unless the ledger has moved when this is signed (re-check then).
* **Failure control:** shift each firm's option window by 21 sessions (a placebo with no report). The candidate's
  gain must vanish (|t| < 2). A test that cannot fail is not a test.
* **Secondary, descriptive:** the earnings-aware width with H1 in place of H0 (position variance at equal gross, the
  P-E1 measure), and the realised-to-forecast ratio in report windows.

## 5. Power before lock

On development only: fit (a, b, g) on 2024-03 → 2025-06, estimate D on 2025-07 → 2025-12 (an inner holdout inside
development), and compute power for the 2026 covered-event count with δ = half the inner-holdout mean and the weekly
long-run SD. Rule 3: P ≥ 0.5 to read as an admission test, aim 0.8. Below 0.5 it is measurement only, with a target
95% half-width stated before the read.

## Amendment 1 · 17 December 2026 · before any option price is read

Mechanical reason: the §2 coverage rule cannot be met. Census v1 (`iem_census.py`, counts only, 5,814 member events)
kept 41.7% / 24.5% / 18.6% of development events at K = 1 / 3 / 5, all below 60%. Two causes, both found from
counts alone:

1. **Defect in v1:** strikes were chosen from split- and dividend-adjusted closes (`adjustment=all`), so events before
   a split searched the wrong strike range (156 `no_contracts`, including AVGO, NFLX, CMG, LRCX, ORLY, SMCI) and
   other events were pointed at a strike a few percent away from the money.
2. **A 25-minute window is thin** for names that trade their options sporadically.

On a random sample of 300 development events (`iem_census2.py`, seed 20261217, counts only), with the strike taken
from the unadjusted 1-minute stock price at 15:30 New York: v1 window 74.0%, whole session with the nearest strike
92.3%, either of the two nearest strikes 94.0%. Median whole-session trades: call 49, put 37.

Changes (replace the corresponding parts of §2–§3):

* **Strike:** nearest listed strike with both a call and a put to the **unadjusted** stock price (Alpaca 1-minute bar,
  `adjustment=raw`, SIP) at 15:30 New York on the window session; if that pair fails coverage, the second-nearest
  pair. Recorded per event.
* **Window:** the whole regular session of the window day, 09:30–15:55 New York.
* **Price → implied variance:** for every option trade, the Black–Scholes implied volatility using the stock's
  unadjusted 1-minute price in the same minute, the time to expiry in trading-day fractions and the then-current
  3-month T-bill rate (frozen at first use); American early exercise ignored for the at-the-money pair (disclosed).
  The event's implied volatility σ_IV is the trade-size-weighted mean over both legs; total implied variance
  V = σ_IV²·(n / 252), replacing (π/2)·s².
* **Coverage:** both legs of the chosen pair have at least K trades in the session, with K the largest of {1, 3, 5, 10}
  that keeps at least 80% of development events, set from the full census v2 (counts only) before any price is read.

### Amendment 1 result · census v2 (counts only, 5,812 events) · K fixed

`census_v2.jsonl` (private): 5,739 events with a priced pair, 68 `no_contracts`, 4 `no_pair`, 1 `no_stock_bar`.
Coverage (either pair, expiry ≤ 35 days):

| K | development | confirmation |
|---:|---:|---:|
| 1 | 3,501 / 3,727 = 93.9% | 1,970 / 2,085 = 94.5% |
| 3 | 3,248 = 87.1% | 1,796 = 86.1% |
| **5** | **3,053 = 81.9%** | **1,655 = 79.4%** |
| 10 | 2,673 = 71.7% | 1,381 = 66.2% |

**K = 5** by the rule (largest with ≥ 80% of development). Pair choice: the nearest pair if both legs have ≥ 5 trades,
otherwise the second pair. Typed defects, not repaired by guessing: share-class tickers BF.B and BRK.B (option root
mapping), and NVR, EQR, BK, MMC, PARA/PSKY with no listed contracts in the source on some dates (73 events).

## Amendment 2 · 18 December 2026 · before any implied volatility is computed

* **Correction to §3.** Option-implied variance V covers the market and the stock's own variance on every one of
  the n sessions to expiry. The residual report-day variance is therefore
  **I = V − n·β²·σ_m² − (n − 1)·σ_d²** (the draft subtracted the market term once). n counts the sessions after
  the window session through expiry, on the exchange calendar.
* **Per-trade implied volatility.** Stock price = the volume-weighted price of the unadjusted 1-minute bar of the
  trade's minute (its close if no volume-weighted price); time to expiry = (n + f)/252 with f the share of the window
  session left at the trade; rate = the 3-month T-bill (DTB3) of the window session; dividends ignored for the
  at-the-money pair (disclosed). Trades whose price admits no volatility (below intrinsic value or above the
  stock price) are dropped and counted. σ_IV = the trade-size-weighted mean over both legs.
* **Baseline reproduced** before use: `research/eventrisk/study.py` `build()` on the private P8 inputs gives the
  pooled multiple 17.58 at 2020-01-02 and 14.88 at 2025-12-31, shrinkage constant 8.53 (published 17.6, 14.9, 8.5).
* **QLIKE difference** per event, D = e²/F0 − e²/F1 + log(F0/F1); the target's own log cancels, so a zero return
  needs no floor.

## Development result and Amendment 3 · 18 December 2026 · confirmation window unread

`DEV_RESULT.json` (code `iem_dev.py` committed in 32bcf32c before it ran). Development only, nothing after
2025-12-31 read.

* 3,053 covered development events fetched (0 failures; 22 with fewer than 5 individual trades in a leg although
  the census's one-minute counts showed 5 or more: kept, as the rule is defined on census counts). 3,020 mapped to
  the baseline (15 tickers absent from the baseline panel, 18 with an undefined baseline). Implied report-day
  variance positive in 2,866 (154 fall back to the baseline). 1,603,266 option trades priced, 4,094 dropped.
* Fit to 2025-06 (2,027 events): log F1 = −0.730 + 0.383·log F0 + 0.444·log I.
* Inner holdout 2025-07..12 (864 events): QLIKE ratio **0.940**; realised ÷ forecast variance 1.17 for the
  baseline, **1.04** for the candidate; mean event improvement D = 0.102 (event SD 1.04; 40% of events improve).
  Weekly statistic (13 weeks with ≥ 10 events): t 1.55. Cluster-robust event mean: t 2.26 (weekly clusters),
  **t 2.62 (report-day clusters, 95)**.

**Amendment 3 (design, chosen on development variance, not on its mean):**

1. **Primary statistic:** the mean of D over covered events, with standard errors clustered by report session
   (replaces the weekly mean of §4). Same one-sided test, same bootstrap with report sessions as the resampling
   unit (blocks of 4 consecutive report sessions), seed 20261217.
2. **Power (rule 3):** 2026 has 1,655 covered events. With δ = half the holdout mean, power at z 3.084 is **0.10**
   (0.71 at the full holdout effect). Below 0.5, so **the 2026 read is a measurement, not an admission test**, unless
   the owner sets a different bar for risk inputs before it is read. Target: 95% interval for the QLIKE ratio, and
   the realised ÷ forecast ratio for both forecasts.
3. **Failure control** (21-session shift of the option window) still required, with its option trades fetched
   before the read; the candidate's gain must vanish there.

## 6. What this does not do

No option position, no short volatility, no return prediction. Instruments and exposure are the owner's policy. A
pass would justify proposing H1 as the report-day input to the shadow earnings-aware width, under a new protocol.
