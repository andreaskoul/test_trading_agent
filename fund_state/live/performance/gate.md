# Go-live gate (live)

**CONTINUE (5 weeks scored; next look at 13 weeks).**

Protocol 7B (lifecycle book with the 7B rules) from 2026-10-28: the clock restarted; the Protocol 6 record (2026-09-30 to 2026-10-07) and the Protocol 7 record (2026-10-14 to 2026-10-21) stay in weekly_books.csv. Protocol 7B vs the weekly book (c0_weekly): 5 weeks, mean +0.730%/wk, NW t (lag 4) 1.09

No look yet. The rows below are running values and change no decision.

| item | value | rule |
|---|---:|---|
| weeks scored since first live book (2026-10-28) | 5 | looks at 13 / 26 / 39 / 52 |
| fund excess return, mean %/wk | 0.262 | after 5 bp/side and cash |
| NW t (lags 2) | 0.29 | GO if ≥ 4.05 at this look; STOP if ≤ −2 |
| fund − quant NW t | -1.47 | STOP if ≤ −2 |
| analyst-score slope NW t | -2.40 | adjusted version: STOP if ≤ −2 |
| decisions on time | 100% | ≥ 90% |
| weeks fully executed | 100% | ≥ 90% |
| median abs slippage vs close | 6.2 bp | ≤ 10 bp |
| signed cost vs close, value-weighted (lifecycle fills: 297, 32 sessions) | +1.73 bp (95% upper +5.17) | reported; the registered model cost is 5 bp/side |
| risk halt | no | 10% drawdown or 5% weekly loss on broker NAV |

Broker (paper) NAV 87,145 vs 100,000 at the start of its history; model fund net cumulative -1.23%.

Horizon-end review (Amendment 8): 31 reviews, 6 extended, 25 exited (exit rules {'1': 10, '2': 10, '5': 2, 'slot': 2, '3': 1}). Closed extensions 4: P&L after the horizon $316 vs $0 for exiting at it, after costs; open extensions marked $-146. Switch-off test at 50 reviews (31 so far).

**Protocol 9 (from 2026-11-16), 14 sessions.** Fidelity OK (|account − model composite| ≤ 30 bp a month). No alpha verdict on the core (PROTOCOL_fund.md).

| line | return |
|---|---:|
| account | -83.0%/yr (-9.38%) |
| SPY buy-and-hold | -37.1%/yr (-2.54%) |
| risk-matched SPY (0.663×) | -25.5%/yr (-1.63%) |
| fidelity by month, bp | 2026-11 -26, 2026-12 -3 |
