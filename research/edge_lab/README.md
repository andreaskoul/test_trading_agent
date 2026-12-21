# Edge audit | 15 December 2026

This is independent research on archived statistics, published numbers and synthetic examples. It contains no trading credentials, market data, production fund changes or authorization to trade. Nothing here registers an experiment, opens a holdout, takes a position, changes the trial count or implements M-1. Start with the [testing handoff](../../reports/research/edge_lab/STATUS.md). The multi-asset scenarios below concern the earlier memo. The newer draft has 14 markets.

## Run locally

From research/edge_lab use Python 3.9 or later. Run python3 -I -B check.py for a single offline check. All commands here use the standard library except the optional reproduction. They write to stdout or stderr. The files named below are already included. Redirect output to a different file for a comparison.

```bash
python3 -I test_lab.py
python3 -I bounds.py
python3 -I bounds.py --csv
python3 -I exposure.py
python3 -I financing.py
python3 -I capacity.py
python3 -I reference.py
shasum -a 256 -c SHA256SUMS
```

The optional test below needs numpy, pandas and a trusted checkout at the pinned branch revision. Use the root folder as the argument. No credentials or market data are needed. It verifies source hashes before executing only the named function definitions from the archive. It does not import the archived runners. Two git revisions are used for the overall review, but only the first one is needed for this test.

```bash
python3 -I reproduce.py /path/to/test_trading_agent
```

| File | Purpose |
| --- | --- |
| inputs.json | Pinned source hashes, archived aggregate extracts and external parameters. All E1 series use basis points per period. |
| synthetic_audit.json | Output from reproduce.py on the pinned code with made-up observations. |
| summary.json, fee_bounds.csv | Output from bounds.py with no arguments and with --csv. The CSV covers 15 xa-1 and 24 xa-2 fixed books. |
| exposure.json | Moment identities for the original exposure study, with rounding allowances. |
| financing.json | Comparison of E2 with margin at constant historical positions. |
| reference.py, reference.json | Equations 17, 19 and 23 of the academic signal on fictional prices. |
| capacity.json | Scenario arithmetic for the proposed two-coin research design. |
| basis.py | Illustrative decision, fill, cost, settlement, margin and exposure functions. No production execution loop. |
| quote_check.py | Optional single-file feasibility check without pairing quotes or computing returns. |
| test_lab.py, check.py | Synthetic and summary tests plus an end-to-end fabricated two-asset example. |
| DRAFT.md | Unsigned single-portfolio measurement proposal, limitations and prerequisites. |
| SOURCES.md | Source links, research map, caveats and tests for transfer. |

## Finding 1 | The forecast and the book see different information

The locked xa-2 code maps future target validity to a pre-ranking filter. The set allowed to compete for positions can change after the decision. For six synthetic names with scores 6 to 1, an unchanged 10% fall in A and zero in the others, replacing only A's future minute count of 60 with 53 switches the chosen long from A to B. The losing return disappears. The sign of bias in real history is unknown. This example tests a code path and cannot establish the number of affected observations. The same issue should be audited independently wherever the shared function is called.

An acceptable causal alternative freezes point-in-time eligibility, model coverage, rankings, current holdings and intended orders before advancing the market clock. A later missing return becomes a valuation, halt or delisting event. There is no replacement from the old ranks. See frozen_targets in basis.py. The optional score-book audit deliberately bypasses the repository's real-date window check for a three-hour fictional input. It exercises only the ranking and accounting functions.

The SPY check uses a fixed start and a rolling signal. In the similar 2016-start synthetic fixture both portfolios have 679 rows but only the trend portfolio has 159 unavailable returns. The years field still counts all 679. The long French study aligns its start separately. Audit the actual modern cache start and total-return adjustments, then require contiguous common eligible dates and the next executable fill time in any future study. No archived results were overwritten.

## Finding 2 | How far can fee changes move an archived result?

Let G be the vector of gross basis points. U is total target turnover between books whose absolute weights sum to two or less, so 0 ≤ U ≤ 4. On this same path, Y(c) = G − cU for a constant one-way cost c in bp. With n common observations and Bartlett lag five, write s(Y) = sqrt((Y−mean Y)' K (Y−mean Y)) / n. K has entries max(1−|i−j|/6,0). It is positive semidefinite because it is a moving-sum Gram matrix. Its spectral norm is at most six by its row sums. These facts give both bounds without a price read.

* Y(c) = [(10−c)Y(7) − (7−c)Y(10)] / 3. For 0 ≤ c ≤ 7, the reverse triangle inequality gives s(c) ≥ L(c) = [(10−c)s(7) − (7−c)s(10)] / 3. L is positive on the archived rows.
* For t(c) ≥ z a necessary inequality is mean(G) − c mean(U) ≥ z L(c). Solving it gives the ceiling in the last numeric CSV column. A blank means even zero cannot clear this screen. The exact cost that passes may be smaller or nonexistent.
* Since s(c)^2 is quadratic, s(0)^2 = [10s(7)^2 − 7s(10)^2]/3 + 70s(U)^2. The turnover bounds give s(U)^2 ≤ 6 mean(U)(4−mean(U))/n. For positive gross means this produces the lower endpoint of the zero-fee t interval. Both endpoints are algebraic, not confidence limits.
* The calculations require identical positions, timestamps and nonmissing rows at 7 and 10 bp. The code checks the means at both prices and the archived book formula. They exclude effects from different fills, latency, market impact, return-dependent trading, financing, borrow, drift in weights and funding. Different holdings require a new experiment.
* The reference z = 3.084227 is the next one-cell normal diagnostic if N goes from 97 to 98. No p-values are being promoted retroactively. A later test also needs its economic bars, max across registered inference methods, Holm where applicable, audit controls and approved power.

## Finding 3 | Separating leverage from timing

The original code reports annualized standard deviations of total returns and annualized Sharpe ratios of excess returns. Directly multiplying those two does not give the exact excess mean. Define X as the one-day market return minus the daily cash rate f. Use the archived 252-day convention, full-period total standard deviations v and annual excess standard deviations s. The risk-matched constant control has exact weight c = v3/v0 > 1, not the rounded display value. It earns cX minus the constant annual financing charge (c−1) × 1%. Denote its Sharpe and total volatility by Sc and vc. Then

    sX = (c−1) × 0.01 / [c(S0−Sc)]
    sf² = c sX² − (vc²−c v0²)/(c−1)

The second equality eliminates the covariance of X and f by subtracting c times Var(X+f) from Var(cX+f). The implied annual volatility of the daily risk-free return is 0.1951%. This inversion needs the unrounded JSON. Use of a different rounded report or a different financing rule is invalid.

For any subperiod, its centered sum of squares is at most the full centered sum of squares. Therefore sf,sub ≤ sf sqrt((n−1)/(n_sub−1)). The code widens the limits for rounded sample years. The triangle inequality gives |s_i−v_i| ≤ sf,sub. Multiply by each archived Sharpe to bound each arithmetic excess mean M_i. For mean weight w, the costed timing contribution is

    M3 − w M0 + (w−1) × 0.01

For the gross timing covariance add back the actual financing and switch costs instead of the constant financing charge. The unobserved first switch in a subperiod is bounded by 0.6 × 2 bp, annualized. Constant-weight volatility is bounded by w v0 ± (w−1) sf,sub. The comparator uses hindsight to attribute the average exposure. It cannot be used as a preselected portfolio. These algebraic ranges describe the realized sample and omit sampling risk. There is no inference on the sign of a future effect. Gross covariance and risk reduction are distinct.

## Finding 4 | Funding the equity exposure

The difference in arithmetic return between E2 and margin on fixed holdings is affine in the assumed borrowing spread. The squared HAC standard error is quadratic because it is a quadratic form in a centered vector affine in that spread. The calculator verifies both on the archived grid including a held-out fourth point. All rates in financing.py are percentage points over the bill proxy. The ratio crossing is a scale diagnostic, not a new registered test. The 0.5 point case is an extrapolation. Changing positions, daily resets, fee tiers, collateral treatment or execution can change the result. Comparing an APR with a contemporaneous discount-basis Treasury bill quotation is only a rough illustration.

## Finding 5 | The published signal and the measurement proposal

He et al. define a financing wedge, rather than a fixed percentage gap between spot S and perpetual F. In annual-decimal units for their eight-hour convention, κ = 1095, ι = 0.0001κ and γ = 0.0005κ. Their equation 17 gives

    ρ = κ(F−S)/F + sign(ι−r)γ − r

For a high perpetual the relevant r is the financing rate for purchasing spot. For the other side the proceeds can earn a supply rate and spot borrow has to be available. The kappa-times-cost approximation in Table 3 gives open boundaries ±κc, with c the four-fill cost fraction. The position closes when ρ crosses zero. reference.py implements that formula, its state convention and the effective-spread term from equation 23. An execution-day spread estimate can contain data from later in that day. Never supply it to a live decision. Verify the venue-specific funding convention, applicable rates, tick sizes and contract clocks before a replication.

At a fictional 4.25% cash borrowing rate and the high fee tier with zero assumed spread, the positive-side boundary corresponds to F/S − 1 of about 11.78 bp. The separate restricted lab gate uses a roughly 64.56 bp executable premium at full size and the same illustrative annual rate. It deliberately covers seven days of opportunity cost and higher fee assumptions, foregoes reverse positions and has a timeout. It could generate no trades. This is a material obstacle to transferring the high historical Sharpe.

For a matched long spot and short linear perpetual of q units, write B_in = F_sell − S_buy and B_out = F_buy − S_sell. Then realized trading profit in the quote currency, before any collateral recovery or FX conversion, is

    q(B_in − B_out) + q Σ_j mark_j × funding_rate_j − execution fees − financing

At fixed positions linear exposure to the common underlying cancels. The basis and funding remain random, and the short can liquidate despite an offsetting spot profit. If positive leverage L simply scales every net observation, mean(LY)/SE(LY) = mean(Y)/SE(Y). Leverage cannot create statistical significance. Margin events and nonlinear costs make the leveraged path different and can erase gross gains.

## Finding 6 | Capacity and power

For an external study with active fraction f and average open-to-close duration h hours, J ≈ 8760f/h cycles per year. For a fixed schedule, break-even extra cost against a t threshold is (annual alpha in bp − z × alpha SE in bp)/J. This sensitivity holds the regression SE, original spreads, return denominator, trades and one unit per leg fixed. It cannot replicate changed entry thresholds. In capacity.py the separate proposed test has 25% of total capital per leg per coin. For J equal full cycles per coin annually, 0.5 × J × net bp per cycle is the annual bp on the full reserve before charging cash. No idle yield is assumed.

In the multi-asset illustration, k equal-risk signal streams have pre-cost Sharpe 0.4 k / sqrt(1'R1) multiplied by 0.73/1.32 or 0.5. Cross-block correlations use the memo mean, with within-group scenarios for equity, rates and FX. The rates, FX and equity inputs are assumptions about co-movement of strategy profits, never measured return correlations for M-1. The two other exposures in the small examples are singletons. Independent annual increments are optimistic. A feasible comparator must include the same position constraints and correlation with the existing portfolio.

The trial convention is binding as written. If an expanding programme repeatedly uses 0.1/i with no common final denominator, that alone does not give an anytime 10% error guarantee. Under independent uniform null p-values at each step from 1 through 98, 1−product(1−0.1/i) = 40.86%. This is a counterexample to the general guarantee, not an estimate of the project's realized error rate. A fixed final family or a forward summable error schedule would need an owner-approved amendment.
