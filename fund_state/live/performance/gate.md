# Go-live gate (live)

**HALTED: a risk stop fired (see fund_state/live/HALT). It ends by the trend re-entry (Protocol 12: 5 flat sessions and SPY above its 200-session mean) or a resume by hand.**

Protocol 7B (lifecycle book with the 7B rules) from 2026-10-28: the clock restarted; the Protocol 6 record (2026-09-30 to 2026-10-07) and the Protocol 7 record (2026-10-14 to 2026-10-21) stay in weekly_books.csv. Protocol 7B vs the weekly book (c0_weekly): 4 weeks, mean -0.333%/wk, NW t (lag 4) -1.54

No look yet. The rows below are running values and change no decision.

| item | value | rule |
|---|---:|---|
| weeks scored since first live book (2026-10-28) | 4 | looks at 13 / 26 / 39 / 52 |
| fund excess return, mean %/wk | -0.870 | after 5 bp/side and cash |
| NW t (lags 2) | -1.70 | GO if ≥ 4.05 at this look; STOP if ≤ −2 |
| fund − quant NW t | -0.86 | STOP if ≤ −2 |
| analyst-score slope NW t | -2.61 | adjusted version: STOP if ≤ −2 |
| decisions on time | 100% | ≥ 90% |
| weeks fully executed | 100% | ≥ 90% |
| median abs slippage vs close | 6.3 bp | ≤ 10 bp |
| signed cost vs close, value-weighted (lifecycle fills: 260, 28 sessions) | +1.73 bp (95% upper +5.96) | reported; the registered model cost is 5 bp/side |
| risk halt | yes | 10% drawdown or 5% weekly loss on broker NAV |

Broker (paper) NAV 89,927 vs 100,000 at the start of its history; model fund net cumulative -5.81%.

Horizon-end review (Amendment 8): 27 reviews, 5 extended, 22 exited (exit rules {'1': 9, '2': 9, 'slot': 2, '5': 1, '3': 1}). Closed extensions 3: P&L after the horizon $109 vs $0 for exiting at it, after costs; open extensions marked $-12. Switch-off test at 50 reviews (27 so far).

**Protocol 9 (from 2026-11-16), 10 sessions.** Fidelity BREACH (|account − model composite| ≤ 30 bp a month). No alpha verdict on the core (PROTOCOL_fund.md).

| line | return |
|---|---:|
| account | -79.2%/yr (-6.04%) |
| SPY buy-and-hold | -74.0%/yr (-5.21%) |
| risk-matched SPY (1.0×) | -71.8%/yr (-4.90%) |
| fidelity by month, bp | 2026-11 +486, 2026-12 -137 |
