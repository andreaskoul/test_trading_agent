# Crypto lab (action 23): draft plan, unsigned

**Status on 2026-12-27.** This is a draft for the owner, not a pre-registration, a lock or a signature. The owner's choices of
2026-12-27 to 12-30 are recorded in section 7: the draft defaults, and L2 and L1 dropped. Only L3 remains (`PREREG_L3.md`). No return of any strategy in
it has been computed. No data was opened to write it beyond the file manifest
(`reports/research/crypto_news/BINANCE_MANIFEST.json`). The fund is unchanged. N stays 97.

**Mandate (owner, D6, 2026-12-27):** "the lab, measurement only". Precision estimates under DESIGN_RULES rule 6, no capital,
not counted in N, no derivatives venue (DECISIONS.md, commit fc48cfce). D4 (commit 70cab482): no admission read is planned for
2027, so a "propose" outcome here can only lead to a proposal you would have to sign separately. D7: free data only, no spend.

## 1. What the lab can and cannot inform

| Activity | Tradable for the fund? | Why |
|---|---|---|
| Long BTC/ETH spot, sized by a volatility forecast | Yes, on Alpaca, long only | Alpaca trades crypto spot; it does not short it (DECISIONS.md D1, D2) |
| Long-flat weekly momentum on BTC/ETH | Yes, long only | as above |
| Long-short momentum | No | no crypto shorts on Alpaca |
| Funding carry or basis (long spot, short perpetual) | No | needs a perpetual short; D6 plans no derivatives venue |

So L2 below is informational only: whatever it shows, the fund cannot act on it unless you later choose a venue.

## 2. Windows: nothing fresh remains for BTC/ETH

From WINDOWS.md section 3 (applied 2026-12-14): for BTC and ETH "nothing between 2020-04-01 and 2026-11-30 is a fresh window;
only 2018-01 – 2020-03 has no registered read". xa-1 read hourly BTC/ETH (and the altcoin panel) on 2022–24; xa-2 read
2025-01 – 2026-11; vol-1 read 8 coins' volatility through 2026-11-27.

Rule 6 allows a precision estimate on all the data when nothing is selected on it. Every estimate below therefore uses the
full available span, states which parts were read before, and cannot count as fresh evidence. Its "propose" branch can only
lead to a read on data after the lock.

## 3. Data on hand (manifest fetched 2026-12-06 from data.binance.vision, stored in the private research store)

| Series | Files | Span |
|---|---|---|
| Spot 1-minute candles, BTCUSDT and ETHUSDT | 111 monthly each | 2017-08 – 2026-10 |
| USD-M funding rate, BTCUSDT and ETHUSDT | 82 monthly each | 2020-01 – 2026-10 |
| USD-M 5-minute metrics (open interest, ratios) | daily | BTC 2020-09-01, ETH 2021-12-01 – 2026-11-30 |

Gaps: no perpetual prices (klines, mark or index), so a basis or carry P&L needs a mark proxy; funding before 2020-01 (the
BTCUSDT perpetual started in 2019-09) and after 2026-10 is not on hand; data.binance.vision is not on this environment's
allowlist, so new downloads run on the Mac or from the research store. Each series gets the usual content contract before use
(CLAUDE.md rules 1–4): expected-calendar coverage, no stale runs, funding at its documented settlement times.

## 4. The measurements (L3 only; the owner dropped L2 on 2026-12-27 and L1 on 2026-12-30)

All three: Alpaca crypto costs (0.15% maker / 0.25% taker at the lowest tier, DECISIONS.md), signal at a UTC close, fill at the
next bar, cash earns the 3-month bill (DTB3, frozen as in M-1). Annualization 365 days. Inference: Newey–West (lag fixed in
advance) and a stationary block bootstrap; the decision uses the wider interval.

**Hurdles (draft).** h_L = 2 × (25 bp taker fee + the one-sided 95% upper bound of the measured half-spread), measured before
the read from Alpaca's own quotes. h_R = 2 × 35 bp = 70 bp per round trip (taker fee plus 10 bp stress per side). Both are
restated in each measurement's annual units via its turnover.

### L1 · D-vol sizing of a long BTC/ETH position (dropped by the owner, 2026-12-30; kept here as written for the record)

* **Forecasts (owner, 2026-12-28).** D-vol-24, xa-1's 24-hour forecast, against V0 at the same 24-hour horizon and against a
  30-day trailing realized volatility. It replaces the draft's D-vol-1 because its horizon matches a daily rebalance. The
  values are the read's own, saved in `dvol_forecasts_btc_eth_2022_2024.npz` (D_vol24, V0_F24). xa-1 refitted each quarter on
  data before that quarter, so every forecast is out of sample. (The first draft said "fitted on 2020-02 – 2021-12"; that was
  the development window, not the only training window.)
* **Disclosure: the choice was made on seen data.** D-vol-24 did not pass in xa-1 (not confirmatory; Holm p 0.0034 against a
  bar of 0.00095). It was chosen after its QLIKE ratio on 2022–24 (0.947, D-vol-1 0.958) was known, and L1 measures the same
  window. L1 therefore reports what the forecast was worth on data where it is known to forecast well. It is not fresh
  evidence, and its interval does not allow for the choice.
* **Disclosure: a close relative has been read (added 2026-12-29).** xa-1's S4 sized a 30-coin basket, BTC and ETH included, to
  a 60% target with the same forecasts on the same years: −3.4% a year with D, −2.0% with V0, +16.9% unsized.
* **Open, for the owner before the lock (2026-12-29; `LAB_FORECASTS.md`).** (a) Whether L1 still runs, given S4. (b) If it does:
  compare D and V0 at equal average position (D's is 5–6% larger), the scale taken from the forecasts only. (c) Cap positions at
  100%, since Alpaca does not lend on crypto. Proposed: (b) and (c) as written.
* **Book.** One long position per coin, rebalanced daily to a fixed volatility target, each forecast sizing its own copy.
* **Quantity.** The annual certainty-equivalent gain of D over V0, net of the extra turnover cost: ΔCE = Δmean − (γ/2)·Δvariance,
  with γ fixed before the read.
* **Span (owner, 2026-12-28).** 2022-01-01 – 2024-12-31, 3 years. No refit on 2025–26.
* **Precision (illustration, assumed inputs).** Gains from better volatility timing are small next to BTC's ~60% volatility;
  over 3 years the interval on ΔCE will be several percentage points wide. The power table at lock uses measured inputs.

### L2 · Funding carry (dropped by the owner, 2026-12-27; kept here as written for the record)

* **Book.** Long spot, short perpetual in equal units, held continuously (the "continuous carry" control of the unsigned basis
  draft, `research/edge_lab/DRAFT.md`), plus a gated version that holds only when the trailing 7-day funding exceeds its cost.
* **Quantity.** Annual excess over cash on committed capital: funding received less entry/exit and rebalancing costs, with the
  spot–perpetual price gap marked through a stated proxy, since perpetual prices are not on hand.
* **Span.** 2020-01 – 2026-10, 6.8 years.
* **Precision (illustration).** With an assumed 4% annual volatility and design effect 2 (the edge-lab assumption), SE ≈
  4% × √(2/6.8) ≈ 2.2 pp, so a 95% half-width of about 4.2 pp.

### L3 · Long-flat weekly momentum on BTC/ETH

* **Rule (fixed now, nothing fitted).** Each Monday 00:00 UTC, hold a coin long at a fixed volatility target if its trailing
  4-week return is positive, else hold cash; equal risk across the two coins. The 4-week lookback is the draft's single choice,
  stated before any outcome. No grid.
* **Quantity.** Annual excess over cash, net of costs; Sharpe as a secondary.
* **Span.** 2017-09 – 2026-10 (about 9.1 years after the 4-week warm-up).
* **Precision (illustration).** A Sharpe estimate over 9 years has a standard error of about 1/√9 ≈ 0.33, so a 95% half-width
  near 0.65; BTC and ETH move together, so the second coin adds little.

## 5. Decision rule (rule 6), for each measurement separately

* Upper 95% bound below h_L: stop or limit the activity.
* Lower 95% bound above h_R: propose a powered read on data after the lock. Under D4 that proposal needs your separate
  signature, and in L2's case also a venue decision.
* Otherwise: measurement only, no change in capital.

None of them can admit anything, so none counts in N.

## 6. Deferred: basis convergence

The unsigned premium-convergence design (`research/edge_lab/DRAFT.md`) needs bid/ask quote archives with local receipt times,
a verified venue and fee tier, and a perpetual short. None is available under D6 (no derivatives venue) and D7 (no spend), so it
stays parked.

## 7. Owner choices (2026-12-27, in chat: "use the draft defaults and drop L2")

1. **L2 dropped.** The fund cannot act on funding carry without a derivatives venue. The lab keeps L1 and L3.
2. **L1:** γ = 3 for ΔCE; volatility target 20% a year per coin.
3. **L3:** 4-week lookback, long-flat.
4. **Hurdles:** h_L = 2 × (25 bp taker fee + the one-sided 95% upper bound of the measured half-spread), measured from Alpaca's
   quotes before any read; h_R = 70 bp per round trip.

5. **L1 forecast and span** (2026-12-28, in chat: "use D-vol-24 and keep L1 to 2022–24"): D-vol-24 replaces D-vol-1; 2022–24 only.
6. **L1 dropped** (2026-12-30, in chat: "drop L1 and go on with L3"), before any of its returns was computed. Reasons put to the owner:
   xa-1's S4 is a close relative already read, D holds 5–6% more than V0, and daily resizing costs 5–7% a year in fees.

These fix the design for the lock. The lock itself still needs the steps in section 8 and your sign-off.

## 8. Next steps (Claude, no outcome opened)

1. ~~Check D-vol-1's model files.~~ Done 2026-12-27 (`DVOL_CHECK.md`): no weights exist; the read's cached 2022–24 forecasts
   reproduce xa-1's recorded statistics exactly, cover BTC and ETH every hour, and are saved in this folder. The owner then
   chose D-vol-24 and 2022–24 only (section 7), so no refit is needed.
2. Content contracts and tests with planted faults. **Spot candles: done 2026-12-28** (`LAB_DATA.md`): all 222 files pass, and
   the midnight decision and fill prices are defined there. **Forecast file: done 2026-12-29** (`LAB_FORECASTS.md`): passed;
   it raised the open points now listed under L1. Funding is no longer needed.
3. ~~L3's costs, turnover and precision table.~~ Done 2026-12-30 (`PREREG_L3.md`, section 6; `L3_COSTS.json`, `L3_BOOK.json`).
4. ~~Dry run on the first year, positions and costs only.~~ Done 2026-12-30 (`L3_DRY.md`).
5. ~~The read script with tests on synthetic returns.~~ Done 2026-12-30 (`l3_read.py`; `PREREG_L3.md`, section 8).
6. ~~The lock with the owner's sign-off, then the read.~~ Done 2027-01-02: verdict "propose" (`RESULTS_L3.md`).
7. ~~The owner decides what follows L3.~~ 2027-01-02: a forward record with no capital (`PREREG_L3_FORWARD.md`), first review January 2028.
