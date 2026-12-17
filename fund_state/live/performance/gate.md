# Go-live gate (live)

**CONTINUE (6 weeks scored; next look at 13 weeks).**

Protocol 7B (lifecycle book with the 7B rules) from 2026-10-28: the clock restarted; the Protocol 6 record (2026-09-30 to 2026-10-07) and the Protocol 7 record (2026-10-14 to 2026-10-21) stay in weekly_books.csv. Protocol 7B vs the weekly book (c0_weekly): 6 weeks, mean +0.758%/wk, NW t (lag 4) 1.32

No look yet. The rows below are running values and change no decision.

| item | value | rule |
|---|---:|---|
| weeks scored since first live book (2026-10-28) | 6 | looks at 13 / 26 / 39 / 52 |
| fund excess return, mean %/wk | 0.294 | after 5 bp/side and cash |
| NW t (lags 2) | 0.38 | GO if ≥ 4.05 at this look; STOP if ≤ −2 |
| fund − quant NW t | -1.42 | STOP if ≤ −2 |
| analyst-score slope NW t | -2.09 | adjusted version: STOP if ≤ −2 |
| decisions on time | 100% | ≥ 90% |
| weeks fully executed | 100% | ≥ 90% |
| median abs slippage vs close | 6.2 bp | ≤ 10 bp |
| signed cost vs close, value-weighted (lifecycle fills: 306, 36 sessions) | +1.71 bp (95% upper +5.13) | reported; the registered model cost is 5 bp/side |
| risk halt | no | 10% drawdown or 5% weekly loss on broker NAV |

Broker (paper) NAV 84,909 vs 100,000 at the start of its history; model fund net cumulative -0.71%.

Horizon-end review (Amendment 8): 35 reviews, 9 extended, 26 exited (exit rules {'1': 11, '2': 10, '5': 2, 'slot': 2, '3': 1}). Closed extensions 5: P&L after the horizon $257 vs $0 for exiting at it, after costs; open extensions marked $301. Switch-off test at 50 reviews (35 so far).

**Protocol 9 (from 2026-11-16), 19 sessions.** Fidelity OK (|account − model composite| ≤ 30 bp a month). No alpha verdict on the core (PROTOCOL_fund.md).

| line | return |
|---|---:|
| account | -80.8%/yr (-11.70%) |
| SPY buy-and-hold | -54.4%/yr (-5.75%) |
| risk-matched SPY (0.668×) | -40.3%/yr (-3.82%) |
| fidelity by month, bp | 2026-11 -26, 2026-12 -2 |
