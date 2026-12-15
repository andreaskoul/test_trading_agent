# Testing handoff | 15 December 2026

**D6 is a separate measurement proposal. No owner signature, lock, market replay or allocation.** This branch is based on [4507e7d8](https://github.com/andreaskoul/test_trading_agent/commit/4507e7d8dc7a6910297bf1d7c41a79fcf0788d8b). The fund and all archived study code and results are unchanged. The ledger stays at 97. M-1 remains the only proposed admission read for 2027.

## Start here from another checkout

A detached worktree avoids any merge or interference with work already running. Inspect the fetched revision and use an unused sibling folder.

```bash
git fetch origin research/edge-lab-20261215
git log -1 --oneline FETCH_HEAD
git worktree add --detach ../edge-lab-review FETCH_HEAD
cd ../edge-lab-review
python3 -I -B research/edge_lab/check.py --check-archive
```

With numpy and pandas this runs the 24 checks, verifies the arithmetic and source hashes, reproduces the future-eligibility and SPY warm-up examples, and exercises a fictional two-coin trade with funding, an unwind and a cash charge. Omit the flag for standard-library checks without the archive reproduction. Neither command opens a raw price file. The synthetic net totals of 8.769756 and 0.971196 quote units are accounting fixtures only.

## Testing queue in priority order

1. **Reproduce the xa-2 defect before reusing E1.** Keep the old result and lock intact. With six unchanged scores, changing only A's future coverage from 60 to 53 minutes changes the long from A to B. The loss of 10% disappears on the toy tape. The impact on the real sample is unknown. The [data flow and exact links](../../../research/edge_lab/SOURCES.md) lead from future label validity to ranking. Freeze eligibility, scores and order targets at the decision clock. Preserve later halts and forced exits in a separate accounting stage. Future coverage must never change desired orders. Use a prospective amendment for a new read.
2. **Check D6 feasibility without measuring returns.** Read the [unsigned design](../../../research/edge_lab/DRAFT.md). Verify permissible venue, account tier, synchronized spot and USD-M bid/ask with sizes and local receipt times, funding calendar and signed payments, maintenance schedule, continuous marks, FX and tick/lot changes. The five-minute futures metrics in [the previous content check](../crypto_news/FUTURES_CHECK.md) cannot replace executable quotes. Run [quote_check.py](../../../research/edge_lab/quote_check.py) separately on authorized daily files. This is coverage only. Archive missing intervals and hashes. Do not rank, pair or choose thresholds on future results.
3. **Build the valuation and event adapters on synthetic fixtures.** Retain failed second legs and emergency exits. Measure net profit on all committed capital, including idle periods, versus cash and a continuously hedged control. Require hourly receipts, fill latency, full funding calendar, side-specific fees, margin events, failed hedges, FX and mark-to-market accounting. Preserve unresolved losses as defects. The current module contains research primitives, not an exchange simulator.
4. **Before a market replay**, obtain owner D6 and venue decisions and freeze the measurement specification, implementation, input contracts, controls, cash terms, precision and quality gates. The proposal cannot admit capital. If it is underpowered, apply rule 6. Replacing it with an admission test requires a separate signed, powered, fresh-window design. No M-1 returns until its own signature and lock.

## Why this test

The candidate buys spot and shorts equal coin units only when the executable premium covers both stressed trading costs and seven days of capital cost. Close at executable convergence or 168 hours. Funding is a separate signed cash flow. No added leverage.

* [He et al., September 2026, Table 9](https://arxiv.org/pdf/2212.06888v7#page=45) report higher-fee plus spread alpha t-statistics of 5.85 BTC and 5.77 ETH through March 2024. The paper trades both directions. Its annualization, daily spread estimates and borrow assumptions do not establish achievable account returns. Compare [reference.py](../../../research/edge_lab/reference.py) and [basis.py](../../../research/edge_lab/basis.py). At a hypothetical 4.25% annual cash rate, the fee-only paper threshold is about 11.78 bp over spot and the fully funded gate is about 64.56 bp. A zero-fill result is possible.
* With unchanged paper exposures, cycles, original spreads and alpha standard errors, replacing the paper's 16.38 bp round-trip fees with 48 bp gives approximate ratios of 2.71 and 2.87. This is a sensitivity, not a replication. At 20 full cycles per coin annually with zero idle yield, net profit per cycle must average 62.5 bp of one leg to earn cash plus two percentage points on all reserves.
* [39 fixed-book bounds](../../../research/edge_lab/fee_bounds.csv) show why cheaper execution alone is insufficient. In xa-2 the one-hour price model had rank IC t = 18.70 and lost 4.48 bp per hour at 7 bp per unit of turnover. Even the most favorable 1h/4h necessary charge ceiling for the next one-cell z diagnostic is 0.5422 bp per side. All eight daily zero-fee t upper bounds are below 2.784. See the [derivation](../../../research/edge_lab/README.md). These are archived paths with the original eligibility problem.
* Stocks, 2000–26. The broad-market rule earned 9.18% CAGR vs 8.53% unscaled. Relative to the same realized mean weight of 1.141, the timing contribution to annual arithmetic mean lies between −0.92 and −0.20 pp, while annual volatility falls from about 22.3% to 18.75%. Bounds describe sample accounting, not statistical precision. [Financing](../../../research/edge_lab/financing.json) crosses zero near bills plus 1.443 pp for the fixed core and plus 1.288 pp for the old fund positions. At +2.43 pp the core gap is +23.52 bp/year with HAC SE 4.67. This compares implementations of the same exposure. It does not show excess growth versus SPY.

## M-1 pre-lock review for the testing session

Use the [current 14-market draft](../multiasset/PREREG_M1.md) and its [power JSON](../../../research/multiasset/power_m1.json) ahead of the older six- and eight-market illustrations. Both memo and power checks and planted-fault tests passed on this base.

* With the draft inputs, net modeled Sharpe is 0.89716089 × (0.73/1.32) − 0.05767656 = 0.43848060. The 50% threshold is 3.084227 / √(611/12) = 0.43223148. At exactly 150 bp annual volatility the additional cost capacity is only 0.9374 bp/year. A variance inflation above 1.0291 relative to the independent-year model would also erase the buffer. This is power for A1 alone under the Gaussian simplification. It omits the larger-of-two p rule and A2–A4. Simulate joint pass rates on synthetic paths with dependence and the actual cost schedule before treating 0.518 as a probability of admission.
* Section 6 says cyclic score rotations preserve each asset’s own mean. With complete observations the placebo mean score for i is the mean across the other K−1 series. It generally differs from the original mean of i. The placebo may retain common trend. Assess this with deliberately unequal synthetic drifts and specify missing-market handling. Decide any correction before lock.
* Section 10 should compare gross to gross hurdles or live-net to zero and the incremental stress drag. Subtracting live drag again would double count costs. Apply both hurdles on a common scale. A close observed at the decision timestamp also needs an executable fill convention. S9 is valuable for diagnosing that gap.
* Prior windows extend beyond the ledger-only map. See the [dated addition](../multiasset/WINDOWS.md) and address the overlap in section 12. Earlier inspection alone does not determine the hypothesis count. Cap any integrated book on total netted positions at each decision, not on average available room.

The calculations here are diagnostic. Only the owner can amend the draft decisions.

## Second handoff · 15 December 2026 · read this before starting

**Concurrent M-1 update.** On the source branch, [the owner's recorded decisions](https://github.com/andreaskoul/test_trading_agent/blob/a6cea0c42a75eab16920ea482caa4cd85224263f/reports/research/multiasset/DECISIONS.md#owner-answers) and the [updated unsigned draft](https://github.com/andreaskoul/test_trading_agent/blob/a6cea0c42a75eab16920ea482caa4cd85224263f/reports/research/multiasset/PREREG_M1.md#change-log) at `a6cea0c4` supersede the D1/D5 open flags in the original snapshot. D1 is the 14-market book. D5 is option (b), requiring power ≥ 0.5 at P2's own 0.55 ratio. Recompute before locking with gold source, ETF availability and currency trust spreads. Below 0.5 the read converts to the section 10 precision estimate. D2, D3 and D6 remain open for 15 January 2027, D7 for 22 January. Roadmap change 1 remains open. Follow the source branch for subsequent owner decisions. This branch neither merges it nor changes its pre-registration.

**Next testing work.** Run the D6 archive checker above, then run the following in the same detached checkout.

```bash
python3 -I -B research/microstructure/check.py
```

If the checkout was made at `fbc6b216`, fetch the branch again and use a fresh detached worktree at the new tip. The second checker runs 40 tests with the Python standard library. The [seven-project audit](MICROSTRUCTURE.md) explains the research case. The [complete draft](../../../research/microstructure/DESIGN.md) defines signal timing, controls, power and remaining data contracts.

| Question | Work ready to run offline | Before a real test |
|---|---|---|
| D6 BTC/ETH basis convergence | Reproduce the prior eligibility fault and the paired-leg synthetic checks. This remains the first crypto measurement candidate. | Verify coverage, authorized venue and fee tier, funding, collateral, gap risk and owner D6 decision. |
| A · US stock selection | Replay the one-second flow veto at the first five-minute range break. Check 20 fixed slots, stop gaps, missed winners, calendar wealth and exposure controls. | Point-in-time universe and shorts, received trade/quote feed, actual order path, all-day cash and SPY total return, explicit halt exits and matched controls. |
| B · Crypto execution | Check passive queue depletion, cancellation races, residual crossings, signed fees and required-notional weights against all three controls. | An independent stream of eligible orders, own acknowledgements or market-by-order validation, latency and account costs. Never delay a D6 hedge or a closing auction. |

No new strategy is validated. The D6 and microstructure components are research prototypes. Keep all outcome windows closed until each applicable registration, owner approval, implementation, data contract and lock is complete. Neither A nor B is an M-1 cell. No new count, capital, live orders or change to the fund.

## Data readiness review · 15 December 2026

**This order supersedes the earlier testing priorities.** [Vendor prices, coverage evidence and clock checks](DATA_COSTS.md). No subscription, account access, trial, market replay or new pre-registration. Current proposed spend is $0.

1. **D6 first for a data audit.** Existing minute spot candles, futures metrics and funding records cannot establish bid/ask sizes at 250 ms intervals. Verify separate quote archives or prospective collection, venue and collateral terms. The proposed three-year window is prospective. Its owner decision remains open. Initial free samples can establish schema and some clock properties only.
2. **Park the stock outcome test.** The 41.6% and Sharpe 2.81 headline is in-sample, with a volume filter selected on that period and up to 4× exposure. The gate requires every relevant update within a second. Delayed historical SIP is available at a free tier, but point-in-time selection, receipt clocks, short availability, unused locate fees and execution remain unresolved. Include all matched control sessions in any cost estimate. Do not write a new pre-registration on these assumptions.
3. **Passive routing remains a design.** No required crypto orders means zero possible current fund contribution. Do not make trades or delay hedges to manufacture an order stream.

Run `python3 -I -B research/feed_checks/check.py` for eight additional offline checks. The two earlier suites remain unchanged. The new [single-feed checker](../../../research/feed_checks/receipts.py) distinguishes quote age from a new message in each interval. Use it only on an authorized file and retain any coverage exceptions. Neither checker certifies fills, matched clocks or a profitable strategy. The fund and N = 97 are unchanged.
