# Go-live gate (live)

**CONTINUE (7 weeks scored; next look at 13 weeks).**

Protocol 7B (lifecycle book with the 7B rules) from 2026-10-28: the clock restarted; the Protocol 6 record (2026-09-30 to 2026-10-07) and the Protocol 7 record (2026-10-14 to 2026-10-21) stay in weekly_books.csv. Protocol 7B vs the weekly book (c0_weekly): 7 weeks, mean +0.443%/wk, NW t (lag 4) 1.03

No look yet. The rows below are running values and change no decision.

| item | value | rule |
|---|---:|---|
| weeks scored since first live book (2026-10-28) | 7 | looks at 13 / 26 / 39 / 52 |
| fund excess return, mean %/wk | -0.054 | after 5 bp/side and cash |
| NW t (lags 2) | -0.08 | GO if ≥ 4.05 at this look; STOP if ≤ −2 |
| fund − quant NW t | -1.63 | STOP if ≤ −2 |
| analyst-score slope NW t | -1.52 | adjusted version: STOP if ≤ −2 |
| decisions on time | 100% | ≥ 90% |
| weeks fully executed | 86% | ≥ 90% |
| median abs slippage vs close | 5.9 bp | ≤ 10 bp |
| signed cost vs close, value-weighted (lifecycle fills: 330, 40 sessions) | +1.77 bp (95% upper +5.09) | reported; the registered model cost is 5 bp/side |
| risk halt | no | 10% drawdown or 5% weekly loss on broker NAV |

Broker (paper) NAV 87,808 vs 100,000 at the start of its history; model fund net cumulative -2.75%.

Horizon-end review (Amendment 8): 38 reviews, 11 extended, 27 exited (exit rules {'1': 11, '2': 10, 'slot': 3, '5': 2, '3': 1}). Closed extensions 7: P&L after the horizon $168 vs $0 for exiting at it, after costs; open extensions marked $-179. Switch-off test at 50 reviews (38 so far).

**Protocol 9 (from 2026-11-16), 24 sessions.** Fidelity OK (|account − model composite| ≤ 30 bp a month). No alpha verdict on the core (PROTOCOL_fund.md).

| line | return |
|---|---:|
| account | -61.5%/yr (-8.69%) |
| SPY buy-and-hold | -8.3%/yr (-0.82%) |
| risk-matched SPY (0.675×) | -4.9%/yr (-0.48%) |
| fidelity by month, bp | 2026-11 -26, 2026-12 -20 |
