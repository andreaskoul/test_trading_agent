# When should the risk halt end? Result of the one read (2026-11-29)

Registered in `research/halt/PREREG.md` (commit ca77ccb) before any code. Data: Ken French daily market and bill
returns, 1926-07-01 to 2026-09-30, evaluated from 1927-06-01 (26,064 sessions). The policy is the fund's
1.3×/0.7× 200-day core, with the halt at 10% drawdown or −5% over 5 sessions. Costs are 2 bp per side, and leverage
pays bills + 1%/yr. Full numbers: `results.json`.

## Registered verdicts (each rule vs the core with no halt)

| re-entry rule | verdict | Sharpe diff (90% CI) | max drawdown gain | p (better) |
|---|---|---:|---:|---:|
| after 20 flat sessions | inconclusive | −0.013 (−0.115, +0.090) | +7.0 pts | 0.59 |
| **close above the 200-day average, after ≥ 5 flat sessions** | **supported** | +0.037 (−0.066, +0.142) | **+29.5 pts** | 0.29 |
| unhalted core back within 5% of its peak, after ≥ 5 flat sessions | inconclusive | −0.035 (−0.201, +0.127) | +46.3 pts | 0.64 |

No rule is significantly better or worse in Sharpe (Holm, both directions). The registered proposal is the **trend
re-entry**.

## Full sample, 1927–2026

| rule | CAGR %/yr | vol %/yr | Sharpe | max drawdown | worst 12 months | time flat | halts |
|---|---:|---:|---:|---:|---:|---:|---:|
| no halt | **12.18** | 17.2 | 0.578 | −75.2% | −50.4% | 0% | 0 |
| never resume (the fund today) | 3.37 | 1.3 | 0.237 | −7.2% | −2.8% | 98.9% | 1 |
| after 20 sessions | 10.37 | 13.8 | 0.566 | −68.2% | −40.2% | 16.0% | 208 |
| trend re-entry | 11.22 | 13.9 | **0.616** | −45.7% | −36.1% | 22.6% | 210 |
| recover within 5% | 8.22 | 9.9 | 0.544 | **−28.9%** | **−22.7%** | 50.8% | 111 |

## How to read it

* **The current halt is the worst choice by far.** Never resuming turns the core into cash after its first halt (in
  1929): 3.4%/yr instead of 12.2%/yr. Any re-entry rule beats it.
* **What the trend re-entry buys and costs.**
  * It cuts the worst drawdown from −75% to −46% and the worst year from −50% to −36%.
  * It does this for about 1.0%/yr of compound growth (11.2 vs 12.2) and a Sharpe that is not distinguishable
    (+0.04).
  * At 10 bp costs, Sharpe is 0.573 vs 0.563.
* **The return-seeking view.** At the same risk budget, the highest-growth choice is no halt: 12.2%/yr. The halt is
  insurance that costs about 1%/yr. It is worth having only if a 75% drawdown would force the owner to stop.
* **The modern period argues against it.** Over 2000–2026, the trend re-entry made 6.4%/yr against 9.2%/yr for the
  core with no halt (Sharpe 0.36 vs 0.46), with a drawdown of −34% vs −49%. The 200-day rule inside the core already
  cuts exposure in falls, so the halt partly doubles it, and whipsaws cost more since 2000.

| period | no halt: CAGR, Sharpe, max DD | trend re-entry |
|---|---|---|
| 1926–1962 | 11.4%/yr, 0.62, −75% | 11.1%/yr, 0.74, −46% |
| 1963–1999 | 15.2%/yr, 0.65, −40% | 15.0%/yr, 0.69, −24% |
| 2000–2026 | 9.2%/yr, 0.46, −49% | 6.4%/yr, 0.36, −34% |

The sub-period Sharpe of "never" (−35.8, −14.3) is an artefact of near-zero volatility in cash, not a result.

## Limits

* **Core only.** The fund's halt reads the whole account. This tests a halt on the core, not on the stock book.
* **Thresholds are policy.** The 10% and 5% thresholds were not varied.
* **Lenient criterion.** The registered "supported" criterion asks for no loss of Sharpe plus a ≥ 5-point drawdown
  gain. It does not require a significant gain. The verdict is "the insurance is not paid for in risk-adjusted
  terms over a century"; it is not "it adds return".

## For the owner

The decision is yours, along with when to resume the account (issues #193 and #201). The evidence supports:

1. Replace "never resume" with a re-entry rule. That much is clear.
2. If you keep the halt at all, use the trend re-entry: resume at the first close above the 200-day average, after at
   least 5 flat sessions.
3. Weigh 2000–2026 against the century. The no-halt core did better there, at the cost of the deeper drawdown.

Any change to `fund/execute.py` or `fund/lifecycle.py` would be a new protocol, with contract tests on
`fund/tests/test_halt_margin.py`.
