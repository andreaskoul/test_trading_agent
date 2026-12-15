# BTC and ETH premium convergence | Unsigned measurement design

**Status on 15 December 2026**  •  Proposed for the separate D6 lab only. No strategy read has been opened. This document does not count as a signature, a lock, a data manifest, a request to trade or a change to the instruments of the frozen fund. M-1 stays separate. This draft cannot admit capital.

## One question and one portfolio

Does a strictly causal, one-direction spot–perpetual premium rule earn a positive annual excess over cash on the entire reserve, and does it add value relative to plain continuous carry? The primary quantity is annualized arithmetic USD P&L on the fixed committed reserve, net of execution, all fees, realized funding and FX conversion, minus the matched cash return. The mechanism comparison is the same quantity minus a continuous long-spot, short-perpetual book with the same initial capital, assets, collateral and fee assumptions. Report both. A positive primary result without a premium over the continuous control cannot establish that the gate adds value.

Only the joint portfolio is evaluated. Individual BTC and ETH figures are diagnostics. No maximization over directions, coins, leverage, horizons, entry levels or funding forecasts. No paper or broker orders. The one-direction rule here is different from the two-sided academic strategy and cannot inherit its significance.

## Proposed observation window and lock

* Proposed first full three-calendar-year window beginning after the owner has approved the venue, process, and lock. If the lock predates 1 January 2027 the illustrative window is 2027–2029 inclusive. Otherwise use the next full January start decided before observation. Do not select start dates by looking at outcomes. All earlier evidence is development or context.
* Lock instrument IDs, venue eligibility, settlement currency, collateral rules, quantity and price ladders, applicable fee schedule and rebates, local receipt clock, as-of cash source, USDT/USD conversion and haircuts, data manifest and expected records, outage handling, reference mode, program hashes, inference, economic hurdles and precision. Preserve immutable inputs on first use. Freeze common calendar dates for the comparator. Any amendments are dated and prospective.
* A possible data format is the native Binance spot and USD-M book_ticker archive with local receipt timestamps. Full replay needs independently checked mark, funding, contract terms, settlement calendar, reference FX, margin tiers, statuses and order-book coverage. An isolated monthly sample or a trades file cannot validate paired execution. quote_check.py accepts exactly one typed daily CSV or gzip file and tests 96 scheduled instants. It never forms pairs. Example syntax for an already authorized file is below.

```bash
python3 -I quote_check.py 2026-01-01 binance BTCUSDT BTC-spot.csv.gz
```

It requires microsecond timestamps, matching exchange and symbol, UTC local file date, ordered receipts and a two-sided uncrossed book. It reports uncovered instants rather than carrying a stale quote forward. It does not certify full sequence coverage, identify queue position, detect all outages or prove a fill. For an actual study verify source-specific schema, heartbeat, duplicates, sequence numbers and unambiguous microsecond ordering. Convert timestamps after as-of comparisons, never rounding future messages down into an earlier decision.

## Signal and execution conventions

1. The illustrative reserve is USD 10,000. Each coin gets 2,500 per leg at entry. Spot and the isolated cash margin for the short are funded separately. Spare cash earns zero unless a contractual yield is locked. No margin borrowing or collateral credit for spot gains. Maintain separate daily USD and USDT books. Reject infeasible funding, unit, legal and account assumptions before evaluating results.
2. At HH:01:00 UTC check only the last received best bid and ask, with sizes, age at most one second and cross-leg receipt difference at most 250 ms. Calculate q as the largest common tradable coin step no greater than B/max(F_bid,S_ask). B is the leg budget converted to quote currency, capped by actual reserves after fees. Both visible sizes must exceed or equal q. Check actual tick, lot and minimum order rules. This draft does not permit reverse spot borrowing.
3. Enter only if q(F_bid−S_ask) > 2q×0.0012×(F_bid+S_ask) + 2B×r×7/365. Use the last available cash opportunity rate r, frozen before the decision. The model reserves 12 bp per execution under stress. At 4.25% and exact full sizing the threshold is 64.56 bp over spot. This is a gate under unchanged prices, not a profit floor. Do not deduct the threshold from the outcome as a second cash charge.
4. Send no orders. Model a fill-or-kill short perpetual at t+250 ms and an equal-unit spot buy at t+500 ms using receipt-time books. Check for fresh updates within each interval. If the first order misses, record zero participation. If the second lacks depth, buy back the short at t+750 ms and retain both fees and any adverse move. Missing or unrecoverable exposure is a defect and invalidates a clean performance claim. No substitutions.
5. Exit at the first HH:01 where F_ask ≤ S_bid or the holding time reaches 168 hours. At the end of the observation window flatten all remaining positions at real modeled executable prices using a pre-reserved final schedule. No immediate re-entry at the same decision. Use the same latency convention. Preserve actual residual inventory if one side fails. Block the study from promotion on unresolved states.
6. Actual settled funding for a short linear perpetual equals q times the sum of mark × signed rate at the relevant settlements. Use actual timestamps and a separately verified calendar, including changes in interval. Reject duplicates, missing cash flows and ambiguous boundaries. No predicted rate enters a decision. The price component is q times the difference between the opening premium and closing premium using fills. Keep trade fees, failed hedges, funding, FX conversion, collateral and opportunity charge in separate ledger fields.
7. Mark the short on every available margin event, including while legs are unmatched. Use the actual maintenance and liquidation schedule. Never assume that offsetting spot profit is available to the isolated margin account. Any liquidation or unresolvable loss is a failure of risk feasibility and stays in the ledger. Bound the total independently from any fund gross. If integration were ever proposed, sum actual positions after netting, stress drift and check the whole 1.9 cap and broker requirements at every event.
8. The base illustration uses 10 bp spot and 5 bp perpetual per fill before observed spreads. A stress replay on identical order intent charges 10 bp each plus 2 bp each for additional adverse execution. This is 48 bp per two-leg round trip at equal prices. Use the genuine account schedule for a live-cost estimate, including a one-sided 95% upper cost bound. Raise stressed costs if that bound exceeds the illustration. Confirm availability for the account and jurisdiction. Never assume access to a particular venue.
9. Continuous control enters the two pairs once at the first common scheduled instant, carries the same initial units without discretionary resets and exits at the end. Use identical forced-close rules with no unplanned recapitalization. If an initial attempt cannot fill, retry hourly until filled and log misses. If either account breaches its margin constraint, the comparison fails feasibility. No outcome deletion.

## Precision, power and decision

For the primary outcome define pre-friction annual gain G on total committed capital including bid/ask and actual funding, less cash. Define h_L as the sum of actual fill-by-fill upper live-cost allowances on the same denominator and h_R as the corresponding stressed bill, never below h_L. Count both failed and routine orders. Use matched capital-day comparisons of G−h_L and G−h_R. Book FX and spreads exactly once. The additional commercial scenario in capacity.py asks what would be required to exceed cash by 2 percentage points. It is an illustration, not an owner mandate.

Aggregate all days including idle days, weekends and loss days. Pre-specify UTC daily marked P&L, shared date blocks across assets and comparators, 365-day annualization, a Bartlett HAC lag of 28 days and a stationary bootstrap with mean block length 28 days, 100,000 draws and seed 20261215. Report a conservative 95% interval spanning both limits. Preserve a lost-data flag and economic loss estimates. No inference from unresolved positions or gaps. Trade counts and active hours are not independent observations.

| Input | Design illustration |
| --- | --- |
| Annual volatility and design effect | 4% and 2, assumed, not estimated for this book |
| Years, annual standard error, 95% target half-width | 3, 3.27 pp, 6.40 pp approximately |
| Net annual mean needed for 50% power if next z = 3.084 | 10.07 pp, or an annual information ratio of 2.52 |
| Illustrative net mean of 4% and power | About 3.15% power, with SE 3.27 pp |
| Precision for a 2 pp half-width at those inputs | About 30.73 years, before structural drift |

The planning values cannot justify a pass/fail experiment. The trial count and critical value must be recomputed at any future lock. A pass/fail test would require measured variance, serial dependence, realistic selection decay, matching eligible exposures and a signed power table. A precision interval this wide has limited utility. Prioritize a no-P&L feasibility audit of data access, costs, settlement integrity and available collateral before spending on full history.

* Stop or limit the activity if the upper 95% limit on G−h_L is below zero. If there are no eligible fills, record that fact and idle cash drag. Never loosen the gate to create trades.
* Propose a separate powered read on new data only if the lower 95% limit on G−h_R exceeds zero, the matched comparison supports the gate, precision is achieved and no material risk or coverage defect remains. The proposal still requires an independent lock and the programme's inference rules.
* Otherwise retain measurement status and make no change in capital. Report exposure concentration, days active, number of independent event clusters, turnover, worst shortfall, funding dependence, fees and the calendar share of P&L by year.

## What exists

basis.py is a tested set of primitives for synthetic cases. The default 0.001 lot step and 4.25% simple rate are fixtures. The module uses floating point and single-quote depth proxies. A complete historical replay still requires a source adapter, exact integer tick/lot and account cash ledgers, a continuous collateral and event timeline, liquidation and recovery data, the full baseline and valuation engines, data-quality records and inference implementation. No venue, history or margin terms were assumed to be available. This design neither launches a scheduled run nor alters the owner's D1–D7 decisions.
