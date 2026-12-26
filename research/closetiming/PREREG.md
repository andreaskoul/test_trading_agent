# Pre-registration: trade at 15:30 or at the close?

Registered 2026-12-26, before any intraday price was downloaded for it. Research only; owner asked for it in chat.

**Question.** The fund's orders fill near 16:00. In the last half hour, the day's losers tend to beat the day's winners
(arXiv 2611.09286: about 3 bp a day in 2023–26 outside the most traded names, 0.33 bp, t 0.18, among the 80 largest;
absent in 2020–22). Would sending some of our orders at 15:30 instead have got better prices?

**Rule.** For stock i on day t, relative to SPY:
* D = return from the previous close to 15:00; L = return from 15:30 to the last trade before 16:00.
* Send early (15:30) a **buy with D < 0** and a **sell with D > 0**. Everything else waits for the close.
* Gain of an early order = side × L, in bp. A waiting order gains 0.

**Prices.** Alpaca SIP 30-minute bars, split-adjusted: the closes of the 14:30, 15:00 and 15:30 bars (New York). Early
closes are dropped (no 15:30 bar for SPY). A stock-day needs all three prices and the previous close; price ≥ $5;
|D| ≤ 40%. Less than 95% coverage of the expected stock-days stops the read.

| | sample | statistic |
|---|---|---|
| **Q1** | the fund's own filled stock orders since 2026-10-01, netted by stock and day | mean gain of the early orders, equal weight, the actual fill in place of the 16:00 price; t over sessions |
| **Q2 (decides)** | every stock the fund has ordered, 2023-01-03 to 2026-10-30 | daily mean of −sign(D) × L: the rule's gain per early order if side is unrelated to D |
| **Q3** | S&P 500 members (the 2026-12-16 screen), 2026-11-02 to 2026-12-24, after the paper's sample | as Q2; also the 80 largest by dollar volume in October 2026, and the rest |

Intervals: 95%, Newey–West (5 lags) on daily means. Q2 is also shown by year.

**Power, from the paper's standard errors.** Q2 about ± 2 bp; Q3 about ± 8 bp; Q1 about ± 10 bp. Q1 and Q3 cannot
decide anything alone.

**Decision, on Q2.** All cells are precision estimates (`DESIGN_RULES.md` §6); N stays 97.
* Upper bound < 1 bp: drop the idea.
* Lower bound > 0 and mean ≥ 1 bp, and Q1 and Q3 not significantly negative: propose a paper record to the owner.
* Otherwise: measurement only, no change.

**Known limits.** Q2's stocks were chosen by the 2026 fund, so they lean to names in the news now. Trade prices, not
quotes: up to half a spread of bias in favour of reversal. The fund's last news checks run about 20 minutes before the
close, so orders they trigger could not be sent at 15:30 at all.

## Correction 1 (2026-12-26, after the read)

The registered rule drops early closes, detected by a missing 15:30 bar for SPY. SPY trades after hours, so none was
missing and 10 early closes stayed in. They are now listed by date. The result was already known when this was fixed.
The first result is kept (`RESULT.json`); the corrected one is `RESULT_corrected.json`. The decision is the same.

## Result

| bp per early order | mean | 95% interval | t |
|---|---:|---|---:|
| **Q2, fund's 82 stocks, 2023 – Oct 2026 (decides)** | **+0.54** | **[+0.03, +1.05]** | **2.1** |
| of which 2023 | +1.48 | [+0.80, +2.16] | 4.3 |
| 2024 / 2025 / 2026 | −0.48 / +0.49 / +0.68 | each includes 0 | −1.1 / 1.0 / 1.0 |
| Q3, S&P 500, Nov–Dec 2026 | +1.21 | [−3.82, +6.23] | 0.5 |
| Q1, own orders (156 early of 332) | −8.33 | [−19.55, +2.90] | −1.5 |

**Decision by the registered rule: measurement only, no change.** The mean is below 1 bp, and the upper bound (1.05)
just misses the 1 bp line for dropping the idea outright. Q1 averages by session; per order its mean is −0.10 bp.
