# Go-live gate (live)

**CONTINUE (8 weeks scored; next look at 13 weeks).**

Protocol 7B (lifecycle book with the 7B rules) from 2026-10-28: the clock restarted; the Protocol 6 record (2026-09-30 to 2026-10-07) and the Protocol 7 record (2026-10-14 to 2026-10-21) stay in weekly_books.csv. Protocol 7B vs the weekly book (c0_weekly): 8 weeks, mean +0.713%/wk, NW t (lag 4) 1.69

No look yet. The rows below are running values and change no decision.

| item | value | rule |
|---|---:|---|
| weeks scored since first live book (2026-10-28) | 8 | looks at 13 / 26 / 39 / 52 |
| fund excess return, mean %/wk | 0.053 | after 5 bp/side and cash |
| NW t (lags 2) | 0.10 | GO if ≥ 4.05 at this look; STOP if ≤ −2 |
| fund − quant NW t | -1.66 | STOP if ≤ −2 |
| analyst-score slope NW t | -2.34 | adjusted version: STOP if ≤ −2 |
| decisions on time | 100% | ≥ 90% |
| weeks fully executed | 88% | ≥ 90% |
| median abs slippage vs close | 5.9 bp | ≤ 10 bp |
| signed cost vs close, value-weighted (lifecycle fills: 351, 42 sessions) | +1.31 bp (95% upper +4.41) | reported; the registered model cost is 5 bp/side |
| risk halt | no | 10% drawdown or 5% weekly loss on broker NAV |

Broker (paper) NAV 88,192 vs 100,000 at the start of its history; model fund net cumulative -1.89%.

Horizon-end review (Amendment 8): 39 reviews, 11 extended, 28 exited (exit rules {'1': 11, '2': 10, 'slot': 3, '5': 2, '3': 1, 'limit': 1}). Closed extensions 8: P&L after the horizon $344 vs $0 for exiting at it, after costs; open extensions marked $-549. Switch-off test at 50 reviews (39 so far).

**Protocol 9 (from 2026-11-16), 28 sessions.** Fidelity OK (|account − model composite| ≤ 30 bp a month). No alpha verdict on the core (PROTOCOL_fund.md).

| line | return |
|---|---:|
| account | -54.1%/yr (-8.29%) |
| SPY buy-and-hold | +1.3%/yr (+0.14%) |
| risk-matched SPY (0.743×) | +1.6%/yr (+0.18%) |
| fidelity by month, bp | 2026-11 -26, 2026-12 -16 |
