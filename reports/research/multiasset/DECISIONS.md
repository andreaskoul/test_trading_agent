# Decision memo for read M-1 (action 1 of the action plan)

Drafted 2026-12-14 by Claude for the owner. Decisions D1–D7 are the owner's (CLAUDE.md rule 17 for instruments and
hedges). Nothing here computes a strategy return. Every number in the table at the end is computed by
`research/multiasset/memo_numbers.py` from `research/multiasset/memo_inputs.json` and frozen price files. The script's
`--check` fails if a number in that table differs from its output.

How this was made: four separate AI sessions (a cheaper model, briefed by this session) collected:

* published figures from four papers;
* long-history data sources;
* ETF issuer facts and Alpaca's rules;
* a comparison of the two `DATA_USE.md` copies.

This session re-opened the PDFs and Alpaca pages for the facts the conclusions rest on (marked ✓ below). Nobody
outside the project has reviewed this memo.

## The three findings that change the action plan

1. **A half haircut makes M-1 unpowerable as designed.**
   * At the published Sharpe, scaled down to a 6-market book (rules 3 and 5), M-1 has power 0.99 over 50 years and
     0.74 over 25 years.
   * At half of it, power is 0.33 over 50 years. A 25-year window has no book size that passes.
   * The trend paper's own 2010–2016 figures are 0.55 of its full-sample figures. That ratio is the paper's, not a
     guess: 0.73 against 1.32 gross for the 12-month signal.
   * At that ratio, 8 markets are needed over 50 years.
   * **D5 therefore decides whether M-1 is a confirmatory read at all.**
2. **The gross cap leaves room for a sleeve of only about 1.5% volatility, not 10%.**
   * A 6-market inverse-volatility book at 10% volatility needs about 2.4 of gross (an upper estimate).
   * With E2 the fund has about 0.36 of room on average.
   * The largest budget that fits is 1.5% volatility; without E2 it is 0.5%.
3. **BTC and ETH cannot be in a long-history read, and cannot be shorted on Alpaca.**
   * Crypto spot is "non-marginable" on Alpaca (✓ support page).
   * Daily history on Binance starts in 2017.
   * Under rule 5 (the read tests the book that trades), the M-1 book should exclude them. They move to the lab (D6).

## D1 · Instruments

* **As written:** US and international equity, Treasuries, gold, broad commodities, the dollar, BTC, ETH (8 ETFs).
* **Problems found:**
  * Crypto: finding 3.
  * The fund's core is already a 200-day S&P 500 trend rule (Protocol 9, `research/exposure/`). An M-1 US-equity trend
    leg would partly repeat it, and its SPY position nets with the core's.
  * One ETF per class gives 6 markets. The papers used 58 (P1) and 67 (P2). The published portfolio Sharpe does not
    transfer to 6 markets. Scaling the papers' per-market Sharpe of about 0.4 (✓ P2 p.5) by their cross-class
    correlation of 0.14 gives 0.75 for 6 markets and 0.71 for 5.
* **Options:**
  * (a) the 6 traditional classes;
  * (b) (a) without US equity, 5 markets;
  * (c) more ETFs per class (countries, maturities, commodity sectors), to reach the 8–13 markets that D5 may need.
    This costs gross (D3) and needs histories that free data may not have (D7).
* **Recommended:** (a), with BTC and ETH moved to the lab. Choose (c) only together with D5 at a haircut.
* **Effect:**
  * Power: see the table (6 markets vs 5).
  * Cost: ETF expense ratios 0.03%–0.40% and spreads 0.00%–0.03% (issuer pages, read 2026-12-14). At the sleeve's
    volatility these are small against a Sharpe of 0.7. The overlap study (action 9) measures tracking.
  * Gross: D3.

## D2 · Direction

* **Recommended:** long-short for the six traditional ETFs.
  * P1 builds long-short time-series momentum (✓ PDF).
  * Easy-to-borrow ETF shorts cost $0 in locate and borrow fees on Alpaca (✓ margin page).
  * Hard-to-borrow shares carry a daily fee with no published schedule.
  * Paper trading does not charge borrow fees ("Coming Soon", ✓ paper page). The cost model must add them, and the
    fund's paper record will understate them.
* **Long-flat** is forced for crypto, and would be needed for any ETF found hard to borrow. Such a sleeve runs
  long-flat in both the read and the fund.

## D3 · Room under the 1.9 gross cap

* **The cap.** `fund/core.py` sums |weight| over the whole account against `GROSS_CAP = 1.9`. Every M-1 position counts.
* **Room.** `research/sharpe/RESULT_CAPITAL.md` gives an average gross of 1.77 now and 1.54 with E2. That leaves 0.13
  and 0.36. These are averages: a sleeve that fits on average will breach the cap in high-gross weeks unless the gross
  guard also scales it.
* **Gross needed** for a 6-market inverse-volatility book, at zero correlation (an upper estimate):
  * 2.44 at 10% volatility;
  * 1.22 at 5%.
* **Largest budget that fits:**
  * 1.5% volatility with E2;
  * 0.5% without.
* **Why so much gross.** Low-volatility legs take most of it: Treasuries at 6.7% (IEF) and the dollar at 5.4%. Using
  TLT (13.3%) for Treasuries lowers the need to 2.13 at 10%.
* **Options:**
  * (a) adopt E2 and run M-1 at about 1.5% volatility. It adds little to the fund, but it is the honest size.
  * (b) also hold 2× ETFs for the low-volatility legs. Alpaca requires 50% maintenance on them (✓); their fees are
    higher (SSO 0.88% gross). Which 2× bond or dollar ETFs exist was not checked this session. This is an instrument
    choice, so it is the owner's under rule 17.
  * (c) cut the stock book's λ of 1/3.
* **Recommended:** (a) now. Decide (b) after the read; it changes the instrument, not the signal.

## D4 · Read budget for 2027

* **Recommended:** M-1 only (unchanged).
* **The ledger audit confirms N = 97.** That counts 16 rows, including the five that are only in the copy on
  `research/volforecast-20261128`.
* **One open reading.**
  * If clust-2 (public text, no market data) is excluded under rule 6, N = 95.
  * The bar barely moves: z 3.084 at N = 98, 3.078 at N = 96.
  * The owner confirms the reading when the ledgers are merged (action 3).

## D5 · Haircut in the power table

* **Rule 3** sets δ to "the literature value when there is no fit". Rule 5 requires that value for the book that
  trades, so it is scaled to the book's market count.
* **Power for 6 markets** (bar at N = 98):

  | window | published | half | paper's own 2010–16 ratio |
  |---|---|---|---|
  | 50 years | 0.99 | 0.33 | 0.44 |
  | 25 years | 0.74 | 0.11 | 0.15 |

* **The years since publication alone cannot power anything.** For 2013–2026 and 2017–2026 (P1 and P2 published), even
  the published value gives power of about 0.24 over 10 years. A powered read is mostly a re-test of history the
  papers saw.
* **Options:**
  * (a) published value, half shown (the plan's default);
  * (b) require power ≥ 0.5 also at the paper's own post-2010 ratio. That needs at least 8 markets with 50 years of
    data.
  * (c) half. That needs at least 13 markets with 50 years; no book size passes over 25 years, because the half-haircut
    Sharpe approaches 0.53 at most.
* **Recommended:** (b). It uses no number of our own: the ratio is the paper's own, and it prices the decay the papers
  themselves report. If no 8-market, 50-year book can be built (D1, D7), register M-1 as a precision estimate. That
  spends no read and changes no capital (rule 6).

## D6 · Crypto beyond the M-1 sleeve

* **Recommended:** the lab, measurement only (unchanged). BTC and ETH leave the M-1 sleeve too (finding 3).
* **Funding carry:** history since 2019-09 is about 7.2 years. Only a true Sharpe above 1.15 passes with even odds.
* **Venue:** no futures or perpetuals were found on Alpaca's pages. Alpaca Derivatives LLC "has not yet commenced
  regulated business operations" (agent reading of Alpaca's FCM page, not re-opened).
* **Fees:** crypto fees are 0.15%/0.25% maker/taker at the lowest tier.

## D7 · Paid futures history

**Recommended:** decide after the survey (unchanged), now with a sharper question: can 8 tradable markets reach 50
years?

| class | free history from 1975 or earlier (agent survey, 2026-12-14) |
|---|---|
| US equity | yes: Shiller monthly since 1871 (page text; file not opened) |
| Treasuries | yes: yields since 1953–1962, but as yields, not returns |
| non-US government bonds | yields: Germany 1956, UK 1960, Canada 1955, Australia 1969 |
| dollar, FX | dollar index 1973 (discontinued series); JPY and GBP since 1971 |
| international equity indices | not established: MSCI and Stooq pages blocked; French library only "1975 to 2006" |
| gold | not established: FRED removed LBMA gold in 2022; LBMA page blocked |
| commodities | not established: no free futures source found |

* Norgate's futures history starts about 1980 (USD 270 for 12 months, agent reading). No vendor page opened reached
  1975.
* So gold, commodities and international equity, three of the six classes, depend on D7.
* Rule 5 also matters: a bond leg read from yields is not the ETF that trades. The overlap study (action 9) must show
  the two track on 2007–2026.

## What was not done or not checked

* **P2's combined gross Sharpe is not tabulated in the paper.** P2's exhibits 3, 4 and 8–10 were not read.
* **P3's final journal text was blocked**, so the accepted manuscript was used. Its numbers differ from the 2012
  working paper.
* **No paper gives a trend–carry correlation or Sharpe against market count.** The scaling formula is ours
  (`reasoning`). It uses P1's correlations between class portfolios as a stand-in for single ETFs.
  * Check: the correlation that reproduces P2's 67-market 1.32 is 0.08, inside P1's range.
  * At that correlation the 6-market figure would be higher, about 0.83.
* **Volatility proxies:**
  * SPX and the dollar are FRED index proxies: SP500 price index, and DTWEXBGS, the broad dollar, not UUP.
  * BTC and ETH are Binance spot.
  * All are 36 monthly returns to 2026-10. The issuer volatilities are the pages' own 3-year figures.
* **Pages that did not open:**
  * Invesco pages (DBC, PDBC, UUP) were script-rendered; only inception dates were readable.
  * NBER, ScienceDirect, CME, SSRN and AQR PDFs were blocked.
  * Stooq, LBMA, MSCI, CSI, Pinnacle, Barchart and Nasdaq Data Link were blocked or not found.
* **The ledger merge and windows register** (actions 3–4) are drafts in the session scratchpad, not committed.
  * The audit found an open 1995–2021 S&P window in the volforecast copy's pre-registration that the ledger lacks.
  * The BTC/ETH windows have no fresh span left after 2020-04.

## Numbers

Key, value, meaning. Values are rounded as shown, from `research/multiasset/memo_numbers.json`.

<!-- numbers:begin -->
| key | value | meaning |
|---|---|---|
| `n_m1` | 98 | N for M-1 with one cell (97 + 1) |
| `z_m1` | 3.084 | bar z at N = 98 |
| `z_m1_without_clust2` | 3.078 | bar z if clust-2 is excluded (N = 96) |
| `even_odds_sharpe_50y` | 0.44 | true Sharpe passing with even odds over 50 years |
| `even_odds_sharpe_25y` | 0.62 | same over 25 years |
| `even_odds_sharpe_7.2y` | 1.15 | same over 7.2 years (funding history) |
| `rho_across` | 0.14 | mean of P1 Table 4 Panel B |
| `rho_implied_p2_67` | 0.08 | correlation that reproduces P2's 1.32 with 67 markets |
| `decay_2010_2016` | 0.55 | P2 gross 12-month Sharpe, 2010–16 over full sample |
| `s_k5` | 0.71 | scaled published Sharpe, 5 markets |
| `s_k6` | 0.75 | scaled published Sharpe, 6 markets |
| `s_k8` | 0.80 | scaled published Sharpe, 8 markets |
| `s_k13` | 0.87 | scaled published Sharpe, 13 markets |
| `s_k_limit_half` | 0.53 | half-haircut Sharpe with unlimited markets |
| `power_k6_pub_50y` | 0.99 | power, 6 markets, published, 50 years |
| `power_k6_pub_25y` | 0.74 | power, 6 markets, published, 25 years |
| `power_k6_pub_10y` | 0.24 | power, 6 markets, published, 10 years |
| `power_k6_half_50y` | 0.33 | power, 6 markets, half, 50 years |
| `power_k6_half_25y` | 0.11 | power, 6 markets, half, 25 years |
| `power_k6_decay_50y` | 0.44 | power, 6 markets, paper's own ratio, 50 years |
| `power_k6_decay_25y` | 0.15 | power, 6 markets, paper's own ratio, 25 years |
| `power_k5_pub_25y` | 0.68 | power, 5 markets, published, 25 years |
| `power_k5_half_50y` | 0.29 | power, 5 markets, half, 50 years |
| `k_needed_half_50y` | 13 | fewest markets for power 0.5, half, 50 years |
| `k_needed_half_25y` | none | no market count suffices, half, 25 years |
| `k_needed_decay_50y` | 8 | fewest markets, paper's own ratio, 50 years |
| `vol_SPX` | 0.123 | S&P 500 price index, 36 monthly returns to 2026-10 |
| `vol_USD` | 0.054 | broad dollar index, same window |
| `vol_BTC` | 0.49 | BTC, same window |
| `vol_ETH` | 0.73 | ETH, same window |
| `room_now` | 0.13 | 1.9 − 1.77 |
| `room_e2` | 0.36 | 1.9 − 1.54 |
| `gross_D1_no_crypto_10pct` | 2.44 | gross, 6-market book at 10% volatility |
| `gross_D1_no_crypto_5pct` | 1.22 | same at 5% |
| `gross_D1_no_crypto_TLT_10pct` | 2.13 | same at 10%, TLT for Treasuries |
| `budget_max_D1_no_crypto_e2` | 0.015 | largest volatility budget within 0.36 |
| `budget_max_D1_no_crypto_now` | 0.005 | largest volatility budget within 0.13 |
| `gross_D1_as_written_10pct` | 2.23 | gross, 8-market book with crypto, at 10% |
<!-- numbers:end -->

Formulas, in `memo_numbers.py`:

* z(N) = Φ⁻¹(1 − 0.10/N).
* S_K = S₁·√(K / (1 + (K−1)ρ)).
* Power = Φ(δ√T − z): rule 3 with h_L = 0 and the standard error of an annual Sharpe taken as 1/√T.
* Gross = b/√K · Σ 1/σᵢ.

Papers:

* P1: Moskowitz, Ooi, Pedersen, "Time series momentum", JFE 104 (2012). Read directly.
* P2: Hurst, Ooi, Pedersen, "A Century of Evidence on Trend-Following Investing", JPM 44(1) (2017). Read directly.
* P3: Koijen, Moskowitz, Pedersen, Vrugt, "Carry". The JFE 2018 accepted manuscript was read.
* P4: Asness, Moskowitz, Pedersen, "Value and Momentum Everywhere", JF 68(3) (2013). Read directly.

## Owner answers

* 2026-12-14 (in chat): clust-2 counts in N with its 2 hypotheses, and E-soft counts as 1. The ledger merge (action 3) is applied, so N = 97, and M-1's bar is N = 98 (z 3.084). D1–D3 and D5–D7 are open.
* 2026-12-15 (in chat): "accept the 14-market book and D5 option b".
  * **D1:** the 14-market book of `PREREG_M1.md` section 3: 7 equity indices (US, Japan, Germany, UK, France,
    Australia, Canada), the US 10-year Treasury, 5 currencies (JPY, GBP, CHF, CAD, AUD) and gold, each traded
    through its ETF. No broad commodities, no dollar index (UUP), no crypto. This is option (c) of D1, not the memo's
    recommended (a).
  * **D5:** option (b), power at least 0.5 at P2's own 2010–16 ratio of 0.55. The draft book's power is 0.52
    (`research/multiasset/power_m1.json`); it is recomputed before the lock, and below 0.5 M-1 becomes a precision
    estimate (PREREG_M1 section 10).
  * Open: D2, D3, D6 (by 2027-01-15), D7 (by 2027-01-22).
* 2026-12-15 (in chat): "switch M-1 to the precision estimate". Recomputed power with the measured currency spreads is 0.49 for the book without gold (below 0.5 at D5b), so M-1 is section 10's precision estimate: it admits nothing and N stays 97 (PREREG_M1 change log).
* 2026-12-26 (in chat): "write the amendment" (option a). The Alpaca read of 2026-12-26 (`ALPACA_M1.json`) puts 7 of the 14 ETFs long-flat (EWG, EWU, EWQ, FXY, FXB, FXC, FXA). The lock carries that list; h_L 0.062 and h_R 0.136 stay as fixed on 2026-12-15 (long-short drags, a long-flat cost model not added); D2 stays open (PREREG_M1 change log).
* 2026-12-26 (in chat): "use the own-time placebo and realized net hurdles, rewrite section 12". From the pre-lock review (`PRELOCK_REVIEW_M1.md`): A3's placebo is the own-time placebo; the precision verdict is on realized net returns against zero (stop if the L interval's upper bound < 0, propose if the R interval's lower bound > 0; h_L, h_R recorded only); section 12 lists the prior reads of 1990–2026. N stays 97 (PREREG_M1 change log).
* 2026-12-26 (in chat): "relabel S11 as average room and add the D3 note". S11 is labelled as the average-room cap (0.36, applied monthly); a live sleeve is capped at each rebalance on the fund's netted gross (D3 row). D3 stays open (PREREG_M1 change log).
* 2026-12-27 (in chat): "yes, write the lock with my sign-off". M-1 locked (`LOCK_M1.json`): precision, 7 long-flat markets, verdict on realized net returns against zero. Signed with the draft's settings for the still-open D2 (long-short), D3 (1.5%), D6 (no crypto) and D7 (no commodity index); those stay open for the fund. N stays 97.
* 2026-12-27 (in chat): "close the M-1 line in the ledger". After the read (`RESULTS_M1.md`): action 20 is "stop". No powered read on new data is proposed; no protocol change; actions 21 and 22 are not needed. DATA_USE row m-1-closed. N stays 97.
* 2026-12-27 (owner, in chat, answering Claude's three questions):
  * **D2 · Direction: closed with M-1.** No sleeve exists, so no direction is chosen; a later multi-asset line decides
    direction in its own pre-registration. M-1's lock used long-short with the Alpaca long-flat list for that read only.
  * **D3 · Room under the gross cap: closed, no change.** E2 is not adopted and the stock book's λ stays at 1/3; the
    fund's gross runs as now (`fund/` unchanged).
  * **D6 · Crypto: the lab, measurement only.** Precision estimates under DESIGN_RULES rule 6 (D-vol sizing, funding
    carry, weekly momentum); no capital, not counted in N. No derivatives venue is planned.
  * Still open: D4 (read budget for 2027) and D7 (paid futures history), neither answered so far. N stays 97.
* 2026-12-27 (owner, in chat, answering Claude's two questions):
  * **D4 · Read budget for 2027: none planned.** No admission read is budgeted for 2027; any new one needs the
    owner's sign-off on its own pre-registration first. Precision estimates (the D6 lab) do not count and stay allowed.
  * **D7 · Paid futures history: free sources only.** Nothing is bought. Reopened only if a future pre-registration
    shows that free data cannot power it, with a named vendor and price.
  * D1–D7 are all answered. N stays 97.
* 2026-12-27 (in chat): "use the draft defaults and drop L2". Crypto lab (`reports/research/crypto_lab/PLAN_LAB.md`):
  L2 (funding carry) dropped; L1 γ = 3 and a 20% volatility target; L3 4-week lookback, long-flat; hurdles as drafted
  (h_L measured from Alpaca quotes, h_R 70 bp). Measurement only; N stays 97.
* 2026-12-28 (in chat): "use D-vol-24 and keep L1 to 2022–24". Crypto lab L1 sizes with xa-1's 24-hour forecast instead of
  D-vol-1, on 2022–24 only. D-vol-24 did not pass in xa-1 and was chosen after its result on that window was known;
  PLAN_LAB.md discloses it. Measurement only; N stays 97.
* 2026-12-30 (in chat): "drop L1 and go on with L3". Crypto lab L1 (D-vol sizing) is dropped before any of its returns was
  computed; L3 (weekly momentum) goes on. Measurement only; N stays 97.
* 2026-12-30 (in chat): "keep the stricter bar and write the read script". L3 is proposed for a powered read only if it also beats an
  always-long book with the same average position (PREREG_L3.md, section 4).
* 2027-01-02 (in chat): "yes, write the lock with my sign-off and run the read". L3 locked (`crypto_lab/LOCK_L3.json`).
* 2027-01-02 (in chat): "start the forward record for L3 with no capital". Registered (`crypto_lab/PREREG_L3_FORWARD.md`).
* 2027-01-02 (in chat): "prepare the Mac runner job for the Monday record". Prepared (Amendment 1; `research/crypto_lab/mac_runner/`), not merged.
* 2027-01-02 (in chat): "yes, push the l3-mac-runner branch and open the pull request". Opened as pull request 242; the owner merges it.

## Research update · 2026-12-15 · no owner decision

See the [D6 testing queue and M-1 pre-lock review](../edge_lab/STATUS.md). The separate BTC/ETH convergence proposal is measurement only and has no allocation. The 14-market draft's modeled power of 0.518 covers A1 under its simplified assumptions. The estimated remaining cost capacity at 1.5% volatility is about 0.94 bp of NAV per year. Review the placebo, hurdle units, prior windows and power of the joint decision before lock. The D1–D7 answers recorded above stand as written.

## Later source-branch decision · 2026-12-15

For the latest owner answers at handoff, follow [the owner's recorded decisions](https://github.com/andreaskoul/test_trading_agent/blob/a6cea0c42a75eab16920ea482caa4cd85224263f/reports/research/multiasset/DECISIONS.md#owner-answers) and the [updated unsigned draft](https://github.com/andreaskoul/test_trading_agent/blob/a6cea0c42a75eab16920ea482caa4cd85224263f/reports/research/multiasset/PREREG_M1.md#change-log) at `a6cea0c4`. They supersede the D1 and D5 open flags on this snapshot. D1 accepts the 14-market book. D5 accepts option (b) with the 0.5 power floor at P2's 0.55 ratio. D2, D3, D6, D7 and roadmap change 1 are still open there. This is a pointer only. The branches remain separate and the draft is unlocked.
