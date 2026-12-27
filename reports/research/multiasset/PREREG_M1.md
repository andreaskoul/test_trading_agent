# Pre-registration DRAFT: read M-1, a diversified trend overlay on 1976–2026 (action 13)

**Status: DRAFT, not locked.** Drafted 2026-12-14 by Claude. Nothing in it is fitted, and no return of any market
in the window has been computed with any signal. It becomes binding only when the owner has answered D1–D7, the
data are frozen (actions 7 and 8), the dry run is inspected (action 16), and the owner signs it at the lock
(actions 15 and 17). Until then every number and rule here may change; each change is dated in the change log at the end.
An in-project draft by an AI session; nobody outside the project has reviewed it.

**Locked 2026-12-27 with the owner's sign-off** (section 13, item 8; `LOCK_M1.json`). D2, D3, D6 and D7 were still
open; the owner signed the read with the draft's settings for them: D2 long-short (the Alpaca long-flat list
applies), D3 a 1.5% volatility budget, D6 no crypto, D7 no commodity index (S14 not run). From here a change is a
new dated amendment and a new lock, before any return of the window is computed.

**Mode: precision estimate (section 10), decided by the owner on 2026-12-15** (change log). M-1 admits nothing and
does not count in N, which stays at 97. Sections 2 and 7 still define what the read computes and reports; their
bar and their "all must hold" rule no longer decide anything.

**Inputs this draft rests on** (all in `reports/research/multiasset/` unless named):
* `DECISIONS.md`: the memo's published Sharpe ratios and correlations, and options D1–D7.
* `DATA_SOURCES.md`: which free series reach 1975.
* `OVERLAP.md`: how each proxy tracks its ETF over 2007–2026.
* `BOOK.md`: the engine.
* `WINDOWS.md`: what has already been read.
* `reports/research/DESIGN_RULES.md`: rules 1–7.

## 1. What depends on the owner

| decision | what this draft assumes | why | if the owner chooses otherwise |
|---|---|---|---|
| D1 instruments | **Decided 2026-12-15 (owner, in chat): the 14-market book.** **14 markets from free data:** 7 equity indices, the US 10-year Treasury, 5 currencies and gold. No broad commodities, no dollar index, no crypto. | The memo's 6-market book (D1a) has power 0.35 at the paper's ratio (section 9). Free commodity data fail the overlap study. The 5 currency trusts replace UUP and add 4 markets. | D1(a) makes M-1 a precision estimate (section 10). |
| D2 direction | Long-short. | P1 and P2 are long-short; rule 5. | A long-flat book is the secondary S8; its power is not computed. |
| D3 budget | The sleeve runs at 1.5% ex-ante volatility, with no gross cap inside the read. **Note 2026-12-26 (owner):** a live sleeve is capped at each rebalance on the fund's netted gross (core and sleeve positions in the same instrument netted, e.g. SPY), not on average room; the read cannot apply that cap, since the fund's other books did not exist before 2020. | The memo's largest budget that fits with E2. Sharpe barely depends on the budget (section 5). | Only the budget changes; the test does not. |
| D4 read budget | M-1 is the only 2027 read; one decision, so N = 98. **2026-12-15: precision estimate, not counted; N stays 97.** | Memo. | — |
| D5 haircut | **Decided 2026-12-15 (owner, in chat): option (b).** Power at least 0.5 at the paper's own 2010–16 ratio of 0.55. | Memo recommendation; no number of our own. | At (a) every book passes; at (c), half, none does (section 9). |
| D6 crypto | Not in M-1. | Memo finding 3. | — |
| D7 futures history | Not bought: no commodity leg. | Free spot data miss GSG by 3–8% a year (OVERLAP.md). | If bought and a broad commodity index tracks GSG or DBC, it joins as a 15th market (power 0.61). |

**Three changes from the roadmap.** Change 3 was accepted with the 14-market book (2026-12-15). Change 2 follows from
that book's data, which reach 1976 only as monthly series. Change 1 is still for the owner to accept or reject at the
sign-off:
1. **Trend only in the primary cell; carry is a secondary.** No paper gives a trend–carry correlation, and P3's carry
   Sharpe ratios were not scaled to our markets (memo, "not done"). A carry sleeve with an unknown δ cannot enter a
   power table. Adding a zero-Sharpe sleeve at equal risk would lower the book's Sharpe by √2.
2. **Monthly data.** The French country files, the gold candidates and the par-bond construction are monthly. Only a
   monthly book reaches 1976 for every market.
3. **Currencies as five markets, not one dollar index.** They track their trusts closely (corr 0.99–1.00) and add
   power. UUP is not in the book.

## 2. The question and the one decision

**Question.** Over 1976-01 to 2026-11, does a time-series trend book across these 14 markets earn a positive return
over bills, net of the costs and financing it would pay as traded ETFs?

**One decision, with five conditions. All must hold to admit** (an intersection–union rule, counted once in N):

| | condition | kind |
|---|---|---|
| A1 | Mean monthly net excess return > 0, at the L cost: one-sided p ≤ 0.10 / 98 = 0.00102 (z 3.084). p is the larger of the two in section 7. | test |
| A2 | Mean monthly net excess return at the R cost > 0 | point estimate (rule 1) |
| A3 | Book minus the cross-wired placebo (section 6): mean > 0 | point estimate (rule 5, drift baseline) |
| A4 | Alpha against the core > 0: the intercept of the sleeve's excess return on the core's | point estimate |
| A5 | No single sub-period carries the result | flag only, reported, not a condition |

* **A4 is the roadmap's co-primary** (core + overlay against the core alone) in its local form. Adding a small amount
  of the sleeve raises the combined Sharpe ratio exactly when this alpha is positive.
* The core is P3 of `research/exposure/`: 1.3× the US market when its total-return index is above its 200-session
  average, else 0.7×. It is rebuilt monthly from Ken French's daily file.
* **Why A3 and A4 are point estimates, not tests:** testing a difference instead of the book's own return roughly
  halves the power; section 9 shows that power is already marginal.

**N.** The programme stands at N = 97. M-1 counts once: N = 98, bar z = 3.084 (DESIGN_RULES rule 2).
**2026-12-15:** as a precision estimate M-1 does not count; N stays 97. A1's p is still computed against 0.10/98 and
reported, as a measurement.

## 3. Markets and data

| market | traded ETF (Alpaca status: section 13, item 4) | before the ETF's first full month: proxy | proxy from |
|---|---|---|---|
| US equity | SPY | French US market (Mkt-RF + RF) | 1926-07 |
| Japan, Germany, UK, France, Australia | EWJ, EWG, EWU, EWQ, EWA | French country "Mkt", USD, value-weighted, dividends included | 1975-01 |
| Canada | EWC | French country file | 1977-01 |
| US 10-year Treasury | IEF | par bond priced from month-end DGS10, plus one month of coupon | 1962-01 |
| JPY, GBP, CHF, CAD, AUD | FXY, FXB, FXF, FXC, FXA | FRED month-end spot (DEXJPUS, DEXUSUK, DEXSZUS, DEXCAUS, DEXUSAL), plus the foreign 3-month rate (rule in the third bullet) | 1971-01 |
| Gold | IAU | none: no candidate qualified under the gold rule below (DATA_M1.md, 2026-12-15) | gold joins in 2005-02 |

* **Window:** returns from 1976-01 to 2026-11 (611 months). A market joins the book once it has 12 months of
  history; Canada joins in 1978-01. Data before 1976 are used only to warm up signals and volatilities.
* **The traded ETF takes over from its first full month.** The overlap study shows tracking error of 1.0–5.4% a year
  with correlation 0.94–1.00. Proxy months have the ETF's expense ratio subtracted (fee ÷ 12 a month).
* **Currencies:** the trusts earn the foreign deposit rate. A currency's proxy adds its foreign 3-month rate from
  FRED (`IR3TIB01..M156N`) only if that series covers every month from 1975-01 to the trust's start. Otherwise the
  proxy is spot only for that currency's whole history, and the gap is reported. Action 7 records which applies.
  **Applied 2026-12-15 (DATA_M1.md):** GBP, CAD and AUD add their rate; JPY (series starts 2002-04) and CHF (starts
  1999-07) are spot only. The month's rate ÷ 1200 is added to that month's spot return, as for the DTB4WK bills.
* **Month-end prices only.** A monthly-average series (Shiller, the World Bank Pink Sheet, WTISPLC) is never used
  for a signal or a return. Averaging creates spurious positive autocorrelation, which a 1-month trend signal would
  earn.
* **Gold:** candidates are the Bundesbank daily fixing (1968–1998) converted at a daily DEM/USD rate, and the datahub
  monthly series if its values are month-end. A source qualifies only if its month-end returns track IAU at
  correlation ≥ 0.95 and tracking error ≤ 3% a year wherever they overlap, or, with no overlap, track the other
  candidate. If no source qualifies, gold joins in 2005-02 from IAU. Power then follows the "without gold" row.
  **Applied 2026-12-15 (DATA_M1.md):** the fixing ends in 1998 and datahub is a monthly average, so no source
  qualifies. Gold joins in 2005-02 from IAU and enters the book in 2006-02.
* **Bills:** French RF (the 1-month T-bill) to its last month, then FRED DTB4WK (the month's average yield ÷ 12).
* **Content contracts** (action 7, CLAUDE.md rules 1–3), per series:
  * month-end dates complete from the series' first month to 2026-11, with no gap;
  * values positive and finite;
  * no month where |return| > 50%, unless confirmed (added 2026-12-15, change log): for an equity market, its OECD
    share-price index on FRED (SPASTT01…M661N, a monthly average used only for this check) moves the same way by
    more than half as much from the month before to the month after. Other markets have no confirming source;
  * coverage counted against the expected markets × months, not against zero.
  A failure is an input defect and the read does not run.
* **Freeze** (action 8): a sha256 manifest of every file, and a `DATA_USE.md` row (data preparation, N unchanged).
  Ken French files are hashed, not committed: their terms bar redistribution.

## 4. The signal (fixed in advance, from P2)

For market i at month-end t, with x the monthly excess return (total return minus bills):
* trend_k = sign(x summed over the last k months), for k = 1, 3, 12;
* score_i = (trend_1 + trend_3 + trend_12) / 3, one of −1, −1/3, +1/3 or +1.

Nothing is chosen from data. The lookbacks are P2's, and averaging the three is P2's combined portfolio.

## 5. The book

* **Volatility:** σ̂_i = √(12 × EWMA of x²), centre of mass 12 months, at least 12 months of history, mean taken as
  zero (`book.ewma_vol`, `periods_per_year=12`).
* **Risk budgets:** equal risk for each asset class present that month, and equal risk for each market within its
  class. The within-class correlations are P1's (equities 0.37, bonds 0.38, currencies 0.10, commodities 0.07) and the
  across-class correlation is P1's 0.14. These are literature values, not fitted:
  * r_c = 1 / √(n_c (1 + (n_c − 1) ρ_c)) per market of a class with n_c markets;
  * scale = budget / √(C + C(C − 1) × 0.14), with C the number of classes present;
  * the weight of market i is w_i = score_i × scale × r_c / σ̂_i.
* **Budget:** 1.5% a year (D3). The book's Sharpe barely depends on it, because cash, costs and fees scale with it.
  The budget matters only through financing above a gross of 1, which this budget never reaches.
* **Trading:** month-end rebalance; the fill is at the signal's month-end close (lag 0). Monthly data cannot
  represent a fill one session later. Secondary S9 measures that timing on daily ETF data, 2007–2026. No no-trade
  band (band 0), since a band is a choice the literature does not fix.
* **Financing** (`book.run`, all instruments "funded"):
  * cash earns bills; borrowing (never reached at 1.5%) pays bills + 1%;
  * short proceeds earn nothing (rebate 0);
  * every short pays a 0.5% a year borrow fee. That is an assumption: Alpaca charges $0 on easy-to-borrow ETFs.
    S5 shows 0% and 2%.
* **Costs per side** (rule 1, in the book's own units):
  * **L** (tested) = half the 30-day median spread + 1 bp, at least 2 bp. Spreads as of 2026-12-11, from
    OVERLAP.md: 2 bp for every equity ETF but EWA (3 bp), IEF and IAU. The currency trusts' spreads could not be
    read (Invesco pages blocked), so they get 5 bp. **Read 2026-12-15 (`SPREADS_M1.md`):** FXY 2.0, FXB 6.0,
    FXF 3.0, FXC 5.5, FXA 6.5 bp (Invesco's median spread, window not stated).
  * **R** (economic condition A2) = the larger of 5 bp and 2 × L.
* **Engine:** `research/multiasset/book.py` at the locked commit: 14 contract tests, 18 planted faults caught
  (BOOK.md).
* **Statistic:** the book's monthly return minus the month's bill return, net of costs, fees and financing.

## 6. Placebo (rule 5)

* A trend book on assets with positive drift earns part of that drift: bonds rallied for much of 1981–2020.
* **Placebo book:** the same markets, budgets and sizing. Market i trades the score of market (i + k) mod K in the
  registered order (section 3 table order), for each k = 1 … K − 1. The placebo return is the mean of these K − 1
  books.
* This keeps each market's average long bias and destroys its own timing. A3 requires the book's mean to beat it.
* **Amended 2026-12-26 (owner; change log).** The sentence above is false: averaged over k, market i's placebo
  score is the mean of the *other* markets' scores, so the cross-wired placebo does not keep each market's long
  bias (`PRELOCK_REVIEW_M1.md`, point 2). **A3 now uses the own-time placebo:**
  * for each market i, take its scores on the months where it has one, in order: s_0 … s_{n−1} (n months);
  * for k = 1 … 13, shift d_k = ⌊k·n / 14⌋; the placebo score at i's j-th scored month is s_{(j − d_k) mod n};
    months without a score keep none;
  * the shift must leave no overlap with the score's own 12-month window and no look-ahead: if d_k < 12 or
    n − d_k < 13 for any k, the read stops with an input defect (on the panel: gold, n = 251, is the tightest,
    17 and 18 months);
  * book k uses those scores with the book's own volatilities, presence, budgets, long-flat list and L costs;
    the placebo return is the mean of the 13 books' net excess returns; A3 = mean(book − placebo) > 0.
  It keeps each market's own scores (so its long bias exactly) and its own presence, so no missing-market rule is
  needed. The cross-wired placebo above is still computed and reported in S13.

## 7. Inference

* **Newey–West** t on the mean monthly net excess return, lag 5 (⌊4 (T/100)^{2/9}⌋ with T = 611), one-sided.
* **Stationary block bootstrap** of the monthly series:
  * mean block 12 months, 20,000 draws, seed 20261214;
  * one-sided p = the share of centred bootstrap means at or above the observed mean.
* The registered p is the larger of the two. The bar is p ≤ 0.00102.

## 8. Before any outcome: what is fixed now

Fixed by this draft, before any of the window's returns are computed:
* the markets, proxies and splice;
* the signal, volatility, budgets, timing, costs, fees and financing;
* the placebo, the statistic, the inference and the conditions.

The power table (section 9) uses no market return. It needs only the memo's literature values, the overlap study's
ETF volatilities and a simulation on synthetic iid data (`research/multiasset/power_m1.py`).

## 9. Power table (action 14, DESIGN_RULES rule 3)

Generated by `python3 -I -W ignore research/multiasset/power_m1.py`. `--check` fails if this table differs from a
fresh computation. `--selftest` catches 9 of 9 planted faults (two added 2026-12-15 for h_R and the lock row).

* δ = scale × the book's Sharpe, from P2's 0.4 per market and P1's correlations, with equal risk per class and per
  market (formulas in the script). h_L is the cost drag at the L costs, from turnover simulated on iid data; it
  overstates the drag. P = Φ((δ − h_L)√T − z).
* `reasoning` labels: the class model (one market standing in for its class portfolio, as in the memo) and the cost
  model are ours; the papers do not give them.

<!-- power:begin -->
Bar: N = 98, z = 3.084. Window T = 50.92 years (611 months). Paper's ratio = 0.55.

| book | markets | Sharpe, published | h_L (Sharpe) | h_R (Sharpe) | P, published | P, paper's ratio | P, half | P over 25 y, paper's ratio |
|---|---|---|---|---|---|---|---|---|
| draft book: 7 equity, US 10-year, 5 currencies, gold | 14 | 0.90 | 0.055 | 0.121 | 1.00 | 0.53 | 0.39 | 0.19 |
| B14 without US equity (D1 option b) | 13 | 0.89 | 0.055 | 0.121 | 1.00 | 0.52 | 0.39 | 0.19 |
| B14 without gold (no month-end gold before 2005) (lock row: h_L, h_R) | 13 | 0.89 | 0.062 | 0.136 | 1.00 | 0.49 | 0.36 | 0.17 |
| B14 plus a commodity index (needs D7) | 15 | 0.96 | 0.056 | 0.124 | 1.00 | 0.62 | 0.47 | 0.24 |
| memo D1(a): six markets, one per class | 6 | 0.75 | 0.036 | 0.081 | 0.98 | 0.35 | 0.25 | 0.12 |
<!-- power:end -->

**Reading.**
* Under D5(b), the draft book passes rule 3, but only just: 0.52.
* Power falls below 0.5 if gold has no month-end series before 2005 (0.48). It rises to 0.61 with a commodity index
  (D7).
* The currency trusts' unread spreads cost the most. At 5 bp they are about half of h_L. Measured spreads below
  that raise the power. **2026-12-15:** the table now uses the measured spreads (mean 4.6 bp). The "without gold" row,
  which applies, moves from 0.48 to 0.49: still below 0.5.
* Under half the published value (D5c), no book here passes.
* The memo's six-market book does not pass under D5(b).

## 10. Fallback: a precision estimate (rule 6)

If the book fixed at the lock has P < 0.5 under the owner's D5, M-1 is registered as a precision estimate and not
as a pass/fail read:
* the 95% interval of the annual Sharpe ratio of the net excess return, with target half-width 1.96 / √50.9 ≈ 0.27;
* **upper bound < h_L:** stop the line;
* **lower bound > the Sharpe drag at R:** propose a powered read on new data;
* **otherwise:** measurement only, with no change to capital.

It then does not count in N, since it cannot admit anything.

**Applied 2026-12-15 (owner, in chat: "switch M-1 to the precision estimate").** The lock file's `mode` is
`precision`. h_L and h_R are still fixed at the lock, after the Alpaca status (section 13, item 4).
**Which row (owner, 2026-12-15: "use the without-gold row for h_L and h_R"):** the lock copies h_L and h_R from the
row "B14 without gold" of the power table recomputed at the lock (`power_m1.json`, field `lock_row`). It is the row
that set the power. h_R is the same cost drag at the R costs (section 5). On today's table: h_L = 0.062, h_R =
0.136. So the verdict reads: upper bound < 0.062, stop the line; lower bound > 0.136, propose a powered read on new
data; otherwise measurement only. `read_m1.py` refuses a lock whose h_L or h_R differ from `lock_row`.
**Amended 2026-12-26 (owner, in chat: "realized net hurdles"; change log).** The rule above compared the interval
of a Sharpe ratio already net of the L costs with h_L and h_R, which are themselves cost drags, so costs were
counted twice (`PRELOCK_REVIEW_M1.md`, point 3). **The verdict is now on realized net returns, against zero:**
* I_L = the 95% interval of the annual Sharpe ratio of the net excess return at the **L** costs; I_R = the same at
  the **R** costs (A2's series). Both use the same 20,000 bootstrap draws.
* **upper bound of I_L < 0:** stop the line;
* **otherwise, lower bound of I_R > 0:** propose a powered read on new data;
* **otherwise:** measurement only, with no change to capital.
h_L and h_R stay in the lock as recorded (the `lock_row` check stands) and are reported beside the intervals; they
no longer enter the verdict. Disclosure: the read fills at the signal's own month-end close (lag 0), which is not
executable; a "propose" verdict is reported together with S9's lag-0 vs lag-1 gap.

## 11. Secondary analyses (measurement only, not counted in N, no decision)

* **S1** each class sleeve alone.
* **S2** each lookback (1, 3, 12 months) alone.
* **S3** sub-periods 1976-01 – 1992-12, 1993-01 – 2009-12, 2010-01 – 2026-11; also 2013-01 – 2026-11, the years after
  P1's publication. A5's flag is raised if dropping any one of the three thirds turns the full-sample mean ≤ 0.
* **S4** costs at R and at 2 × R.
* **S5** borrow fee 0% and 2%.
* **S6** levered-account financing: long positions pay bills + 1%, as in an account already borrowing for the core.
* **S7** without US equity: the core is already a US trend rule.
* **S8** long-flat: every short set to zero.
* **S9** ETF era 2007-04 – 2026-11 on daily ETF closes, monthly signal, fill one session after the signal (lag 1),
  against the same months at lag 0.
* **S10** deflated Sharpe ratio at N = 98, as a diagnostic.
* **S11** the sleeve's gross capped at 0.36: the fund's **average** room with E2 (1.9 − 1.54, D3), applied as a fixed
  cap every month. Relabelled 2026-12-26 (owner): it measures the sleeve under the average room, not under the room
  at each decision, which is smaller when the core is at 1.3×.
* **S12** carry, where data exist: bond term spread (10-year minus 3-month) and currency rate gaps. Construction
  written 2026-12-15, before any carry signal or carry return was computed (change log):
  * **US 3-month rate:** FRED `DTB3` (daily 3-month bill, discount basis), each day converted to a bond-equivalent
    yield, 365·d / (360 − 91·d). FRED's US interbank series (`IR3TIB01USM156N`) stops in 2020-03 and is not used.
  * **Bond (UST10):** score at month-end t = sign(DGS10 − DTB3) on the month's last session, both daily closes.
  * **Currencies:** score at month-end t = sign(foreign 3-month rate − US 3-month rate), both for month t−1: the
    foreign `IR3TIB01` value for t−1 (an OECD monthly average, published during month t) and the mean of the daily
    DTB3 bond-equivalent yields in t−1 (at least 15 days). If the foreign value for t−1 is missing, the latest value
    of t−2 or t−3 is used, against the US mean of that same month; with none, the currency has no carry score.
    JPY has a rate from 2002-04, CHF from 1999-07; GBP's series ends 2026-01, so GBP has no score after 2026-04.
  * **Equities and gold** have no carry score.
  * **The book:** the same as the trend book except for the scores. A market is present when it has a carry score and
    a volatility. Same weights function (classes present, equal risk per class and per market), 1.5% budget, L
    costs, financing, ETFs that run long-flat and window. sign(0) = 0.
  * **Reported:** the carry book (S12a), the bond and currency sleeves alone (S12b), its monthly correlation with the
    trend book (S12c), and a 50/50 book: each month's target is the mean of the two books' targets, run once, so
    trades that offset are not paid twice (S12d). Measurement only; it changes neither A1–A5 nor the decision.
* **S13** the placebo's own return, and the book's correlation with the core. From 2026-12-26 also the
  cross-wired placebo (section 6, first construction): its return and the book's mean minus it.
* **S14** with a commodity index, if D7 buys one.

## 12. Disclosures

* **The papers saw most of this history.** P1 reaches back at least to 1966 and ends in 2009; P2 covers 1880–2016. A pass partly repeats them;
  D5(b) prices the decay they report, and S3 shows the years since P1.
* **What this programme has already read** (rewritten 2026-12-26, owner; the earlier text is in the change log). Sources:
  `WINDOWS.md` (section 8) and PR 200's scope memo (`research/xasset/SCOPE.md` at 1773a604, section 1), plus
  `research/sharpe/PREREG.md` on main:
  * **US equity:** the exposure study read a 200-day trend rule on 1927–2026 and found it worked (it is now the
    core); the constituent-level reads cover 2012–2026. Not fresh, which is why S7 drops it.
  * **International equity indices (DE, UK, FR, JP, AU):** the adaptive-exposure study read time-series momentum
    over 1–12 months, among other rules, on French developed Europe, Japan and Asia Pacific ex Japan, 1990-07 –
    2025-12 (read once, 2026-11-09/10; it failed against the 200-day rule). vol-1 read their volatility on 2022–2026,
    with a development window 1995–2021. Trend on these regions is therefore read from 1990.
  * **US 10-year, gold and the dollar:** the cross-asset trend sleeve X1 traded IEF, TLT, GLD, DBC and UUP on a
    12-month sign, development 2003-07 – 2019-12 (statistics examined) and test 2020–2025 (read once at fund level,
    p 0.154). The daily gold study read rules including sign(250-day return) on GC and GLD, development 2006-06 –
    2018-12 and holdout 2019-01 – 2026-03 (0 of 14 pass).
  * **Currencies:** the cross-sectional FX study read 17 currencies against the dollar (carry, 1–12 month momentum,
    value) with confirmation 1990–2003, development 2004–2015 and holdout 2016-01 – 2026-03 (0 of 16 pass; carry
    failed only the deflated Sharpe ratio). That was cross-sectional, not time-series, but the same currencies and,
    for S12, the same carry signal.
  * **Rates as signals:** DTB3 and DGS10 were used as timing state variables in development, 2015–2019 (S12 uses
    their spread).
  * **What is left fresh:** no earlier read touches M-1's markets in 1976-01 – 1989-12 except US equity. The rest of
    the window repeats, for some markets, exposures this programme has already read. M-1 counts in no case
    (precision estimate), so N is not changed; the overlap is disclosed for reading the interval.
* **This draft session has computed no return of the window with any signal.** The overlap study computed ETF and
  proxy returns, without signals, for tracking. The book check re-ran the exposure study's US policies.

## 13. Before the lock (checklist; each item recorded, not planned)

1. The owner's answers to D1–D7, recorded in DECISIONS.md, and this draft amended to match.
2. Data downloaded under the contracts (action 7). The gold source chosen by section 3's rule. Each currency's
   carry rule recorded. **Done 2026-12-15:** `DATA_M1.md`, `research/multiasset/data_m1.json` (status ok).
3. Frozen manifest and `DATA_USE.md` row (action 8). **Done 2026-12-15:** `research/multiasset/data/m1_20261215/manifest.json`, row `data-m1`.
4. Alpaca: for each of the 14 ETFs, tradable, shortable and easy-to-borrow, checked through the redacting wrapper.
   An ETF that is not easy-to-borrow runs long-flat in the read and in the fund (memo D2). This is fixed before the
   power table is final. **Script written 2026-12-15, not yet run:** `research/multiasset/alpaca_m1.py` (tests:
   `test_alpaca.py`). Rule: both directions if active, tradable, shortable and easy to borrow; long-flat if
   tradable but not shortable or hard to borrow; a defect (owner's decision) if inactive, not tradable or a typed
   field is missing. The first read is frozen in `ALPACA_M1.json`. No Alpaca key could be given to the cloud session.
   **Read 2026-12-26 19:11:50 UTC** (owner's machine, redacting wrapper; `ALPACA_M1.json`, commit `e8ac5aed`):
   status ok, 14 of 14 answered, no defect. Long-flat (not shortable, hard to borrow): EWG, EWU, EWQ, FXY, FXB,
   FXC, FXA. Both directions: SPY, EWJ, EWA, EWC, IEF, FXF, IAU. Use at the lock: change log, 2026-12-26.
5. The currency trusts' spreads, read from a source that opens. L and the power table are recomputed before the
   lock, never after. **Read 2026-12-15:** `SPREADS_M1.md`, status ok 5 of 5. Median spreads (window not
   stated by Invesco) FXY 0.02%, FXB 0.10%, FXF 0.04%, FXC 0.09%, FXA 0.11%; L 2.0, 6.0, 3.0, 5.5, 6.5 bp (mean
   4.6 bp, draft 5 bp). L and the power table are not yet recomputed (item 4 is still open).
6. The read script (`read_m1.py`) with its own contract tests and planted faults: a look-ahead in the signal, a
   splice in the wrong month, a placebo that uses the market's own score. **Written 2026-12-15:** `research/multiasset/read_m1.py` and
   `test_read.py` (`READ_SCRIPT_M1.md`). Not yet run on the window: `--read` refuses without the lock. S12 added
   2026-12-15 (section 11), with its own tests and planted faults.
7. Dry run on 1976–1978 (action 16): positions and costs only, no returns shown. 20 positions checked by hand
   against the source prices. **Done 2026-12-15:** `DRY_M1.md`; 20 of 20 targets agree with an independent
   recomputation from the source files (`research/multiasset/dry_check_m1.py`).
8. Lock (action 17): sha256 of code, data and this file; the owner's sign-off.
   **Signed 2026-12-27 (owner, in chat: "yes, write the lock with my sign-off").** `LOCK_M1.json` holds the sha256 of
   this file as it stands with this paragraph, of the code, data, power table and Alpaca record; mode precision; the
   L cost per ETF (section 5); the 7 long-flat markets; h_L and h_R as recorded. For this read the sign-off fixes the
   settings the draft assumes where the owner's roadmap decisions are still open: D2 long-short (with the Alpaca
   long-flat list), D3 a 1.5% volatility budget, D6 no crypto and D7 no commodity index. Those decisions stay open
   for the fund. Before the lock: the
   read-script tests (27 tests, 44 planted faults, all caught), `power_m1.py --check` and `data_m1.py --check` passed.

## 14. Records and gate

* The read writes its results, commits and pushes them, then exits non-zero if any input contract failed (CLAUDE.md
  rule 9). A failed condition A1–A4 is a result, not an error: it is recorded and the job exits 0.
* `DATA_USE.md` gets the M-1 row with N = 98. **2026-12-15:** as a precision estimate, the row records N unchanged
  at 97.

## Change log

* 2026-12-14: draft written (Claude). Not locked.
* 2026-12-15: owner decisions recorded (in chat: "accept the 14-market book and D5 option b"). D1 = the 14-market
  book of section 3; D5 = option (b). With them, the read is a pass/fail read only if the book fixed at the lock
  keeps P ≥ 0.5 at the paper's ratio (now 0.52). The power table is recomputed before the lock with the gold source
  (section 3), each ETF's Alpaca status (section 13, item 4) and the currency trusts' spreads (item 5). If P falls
  below 0.5 at that point, M-1 becomes the precision estimate of section 10, by this rule and without a new
  decision. D2, D3, D6 and D7, and roadmap change 1, are open. Not locked.
* 2026-12-15: data for action 7 downloaded and checked (`DATA_M1.md`). No signal was computed and no strategy return
  was looked at. Four changes, fixed before any outcome:
  1. **Large months.** French's UK file has +54.9% for 1975-01 (the rebound after the 1974 low). The 50% contract as
     written made this a defect. Added: a month over 50% stands if the market's OECD share-price index moves the
     same way by more than half as much over the surrounding months. UK 1975-01 is confirmed (+69.9%, 1974-12 to
     1975-02); no other month in any market exceeds 50%.
  2. **Gold:** by the rule, gold joins in 2005-02 from IAU. Power follows the "without gold" row (0.48 at the paper's
     ratio, below 0.5). It is recomputed before the lock with items 4 and 5 of section 13; if it is still below 0.5,
     M-1 becomes the precision estimate of section 10. A gold source outside the two registered candidates would be
     a new amendment for the owner.
  3. **Carry:** GBP, CAD and AUD add their foreign rate (the month's rate ÷ 1200); JPY and CHF are spot only.
  4. **A4 window:** French's daily file, frozen at the 202610 vintage, ends 2026-10-30, so the core has no 2026-11
     return. A4 is estimated on 1976-01 – 2026-10. A1–A3 keep 1976-01 – 2026-11.
  Not locked.
* 2026-12-15: owner, in chat: "keep the rule as written, start the read script". The gold rule stands as applied.
  `read_m1.py` written and tested on synthetic panels only; no window return was computed. Points the draft left
  open, fixed now by the script (`READ_SCRIPT_M1.md`):
  1. sign(0) = 0. A market has a score once it has 12 monthly returns. This holds for every lookback, including
     S2's 1-month lookback alone.
  2. A placebo partner with no score yet (Canada before 1977-12, gold before 2006-01) gives market i a weight of 0.
     Market i still counts in its class's budget, so the placebo's budgets equal the book's.
  3. The first trade is at 1975-12. Its cost is added to 1976-01, so the window's 611 months carry every cost.
  4. A4: OLS of the sleeve's monthly excess return on the core's, 1976-01 – 2026-10. The core is P3, run through
     `check_exposure.engine` (2 bp per unit traded, borrowing at bills + 1%), compounded to calendar months, less
     French's daily bills compounded. The Newey–West t (lag 5) is reported, not tested.
  5. Section 10's interval is the percentile interval of the annual Sharpe ratio over the same 20,000 stationary
     bootstrap draws as A1.
  6. S1: each class alone, built the same way with that class as the only class present. S6: the base net excess
     less 1%/12 on the long gross held over the month. S9: daily closes on SPY's calendar; a missing day carries
     the last price. Bills are spread evenly over the month's sessions, and the month-end targets come from the
     monthly panel. S10: the deflated Sharpe ratio in monthly units, N = 98, with null variance 1/T. S12 (carry):
     the construction is still to be written before the lock. S14: not run (D7).
  7. The lock file (`LOCK_M1.json`) holds the sha256 of read_m1.py, book.py, data_m1.py, data_m1.json, the data
     manifest and this file (and, from 2026-12-15, power_m1.py and power_m1.json). It also holds the mode (pass_fail
     or precision), h_L and h_R (the Sharpe drag at the L and R costs, from power_m1.py recomputed at the lock; from
     2026-12-15, the `lock_row` of the book without gold), the L cost per ETF, the ETFs that run long-flat, and
     the owner's sign-off.
  Not locked.

* 2026-12-15: owner, in chat: "write the S12 carry construction". Section 11's S12 written before any carry signal or
  carry return was computed. Two points of section 3 bear on it:
  1. **The monthly-average ban** (section 3) is about returns and trend signals built from averaged prices, where
     averaging creates spurious autocorrelation. A rate *level* used one month late has no such effect. The OECD
     3-month rates exist only as monthly averages. S12's currency gaps therefore use month t−1's average, which is
     published during month t, and trade from month-end t. The US leg is the mean of month t−1 on the same basis, so
     both sides of the gap are averages of the same month. The bond spread uses month-end daily closes only.
     This exception is for S12 alone. It is measurement only and not counted in N.
  2. **One series added to the frozen folder:** FRED `DTB3`, fetched by `data_m1.py --download` in its resume mode.
     The 36 files already saved are not fetched again, and their sha256 must still match. Contract: typed header;
     values finite and in [−2%, 25%]; a month-end within 7 days of every month-end from 1975-01 to 2026-11; at least
     15 days in every month. Values after 2026-11-30 are never read. The frozen file is FRED's current vintage. Later
     revisions of the OECD rates are not modelled (disclosure).
  Not locked.

* 2026-12-15: owner, in chat: "start the currency trusts' spreads check" (section 13, item 5). Source and rule, written
  before the figures were frozen and before L or the power table was recomputed. The five figures had been seen
  once in a probe while finding the source; the rule does not depend on them (it is section 5's formula):
  1. **Source:** Invesco's own data service (`dng-api.invesco.com`, the `priceListing` record that its product pages
     render), field `medianBidAskSpread` (percent, two decimals), dated by `effectiveDate`. The pages' script needs
     a browser; the API answers the same record directly.
  2. **One deviation from section 5:** Invesco labels it "Median bid/ask spread" and states no window. The trusts
     are grantor trusts, not 1940-Act funds, so the SEC's 30-day median rule does not bind them. The figure is used
     as the spread in L's formula all the same (half the spread + 1 bp, at least 2 bp), with this gap disclosed.
     Its two decimals bound each trust's L to within ±0.25 bp.
  3. **Contract per trust:** a JSON object; `effectiveDate` within 7 days of the read; `medianBidAskSpread` a number
     in [0, 1]; `closingPrice` within 0.1% of Yahoo's unadjusted close for the same ticker and day (the identity
     check: the API echoes the ticker in its `cusip` field, so the price ties the answer to the fund). A trust that
     fails keeps 5 bp and is reported.
  4. Frozen at first use (`research/multiasset/data/spreads_20261215/`, sha256 manifest; `SPREADS_M1.json`).
  Not locked.

* 2026-12-15: owner, in chat: "switch M-1 to the precision estimate". Recorded before the lock and before any return
  of the window was computed with a signal.
  1. **Why:** section 10's condition. Power is recomputed with the measured spreads (`power_m1.py`, table in section
     9; `--check` passes). The "without gold" row, which applies since gold joins only in 2005-02, is 0.49 at the
     paper's ratio (D5b): below 0.5. The Alpaca status (section 13, item 4) is still open, but it can only lower
     power: a long-flat ETF trades less of its signal.
  2. **What changes:** the read's verdict is section 10's: the 95% interval of the annual Sharpe ratio against h_L
     and h_R. It admits nothing and changes no capital. N stays at 97, and the M-1 row of `DATA_USE.md` will say so.
  3. **What does not change:** the book, data, costs, placebo, inference and S1–S14. A1–A5 are still computed and
     reported, as measurements. S10 stays at N = 98, as written: it is a diagnostic of how many reads the
     programme has run, and M-1 is one of them.
  Not locked.

* 2026-12-15: owner, in chat: "use the without-gold row for h_L and h_R". Section 10's thresholds come from the power
  table's "B14 without gold" row recomputed at the lock. `power_m1.py` now also gives h_R (the drag at R = the larger
  of 5 bp and 2 × L per ETF) and names that row `lock_row`. `read_m1.py` adds `power_m1.py` and `power_m1.json` to
  the locked files and refuses a lock whose h_L or h_R differ from `lock_row`. Today's values: h_L 0.062, h_R 0.136.
  No window return was computed. Not locked.

* 2026-12-26: owner, in chat: "write the amendment" (option (a): keep h_L and h_R, carry the long-flat list into the
  lock). Written after the Alpaca read (section 13, item 4) and before the lock. No signal, weight or return of the
  window was computed for it.
  1. **The record.** `ALPACA_M1.json` (read 2026-12-26 19:11:50 UTC, first and only read, frozen): 7 of the 14 ETFs
     run long-flat under item 4's rule: EWG, EWU, EWQ (equity: DE, UK, FR) and FXY, FXB, FXC, FXA (currency: JPY,
     GBP, CAD, AUD). The read was made on a Saturday of a holiday week; borrow status changes from day to day, and
     by rule 4 this first read is the one used. A second read needs its own dated amendment.
  2. **The lock's `long_flat`** is the list of market names (section 3 table) whose ETF `ALPACA_M1.json` lists as
     long-flat, in the registered order: DE, UK, FR, JPY, GBP, CAD, AUD. `read_m1.py` sets those markets' negative
     targets to zero in the trend book, the placebos and every secondary that uses the book's weights (as written
     since 2026-12-15). `read_m1.py` adds `ALPACA_M1.json` to the locked files and refuses a lock whose `long_flat`
     differs from that list, or whose Alpaca record is not status ok.
  3. **h_L and h_R stay as fixed on 2026-12-15:** 0.062 and 0.136, the `lock_row` (B13 without gold) of
     `power_m1.json`, computed for a long-short book. `power_m1.py` gets no long-flat model, and the power table
     is not recomputed for the long-flat list: in precision mode (section 10) power decides nothing, and a
     long-flat cost model would be a new modelling choice.
  4. **What this leaves unproven (disclosed).** Clipping a position at zero never increases its change
     (|max(a,0) - max(b,0)| <= |a - b|), so the long-flat book's cost per unit of capital is at most the long-short
     book's. h_L and h_R are in Sharpe units, though, and the long-flat book's volatility is also lower. The drag
     per unit of volatility is therefore expected to be lower, since cost scales about with the time a position is
     held and volatility with its square root, but this is not proven. If it is lower, the thresholds lean towards
     "stop" and against "propose a powered read". The power of the long-flat book is not computed; it is lower
     than the table's long-short figures.
  5. **What does not change:** mode (precision), N (97), the book's rules, data, costs L and R, placebo, inference,
     S1-S14. D2 (direction) stays open with the owner. Before the lock, the points of the pre-lock review in
     `reports/research/edge_lab/STATUS.md` (placebo, hurdle units, prior windows, power of the joint decision) are
     still to be answered.
  Not locked.

* 2026-12-26: owner, in chat: "use the own-time placebo and realized net hurdles, rewrite section 12". The
  pre-lock review (`PRELOCK_REVIEW_M1.md`, points 2–4) proposed these; they are written here before any code change.
  1. **Placebo (section 6):** A3 uses the own-time placebo, with shifts d_k = ⌊k·n/14⌋ over each market's own scored
     span. The review's synthetic check used a fixed 37-month shift; that shift fails on gold's 251-month span (k = 7
     gives 9 months, inside the 12-month window), so the registered rule spaces the shifts over the span and refuses
     any shift under 12 months back or 13 forward. The check is re-run on the registered rule before the lock. The
     cross-wired placebo moves to S13.
  2. **Verdict (section 10):** on realized net returns, against zero: stop if I_L's upper bound < 0; else propose if
     I_R's lower bound > 0; else measurement only. h_L and h_R are recorded, not used in the verdict. This replaces
     their role in the verdict set on 2026-12-15 ("use the without-gold row for h_L and h_R") and kept in the first amendment of 2026-12-26.
     Lag-0 fill disclosed; "propose" is reported with S9.
  3. **Section 12** rewritten (prior reads of 1990–2026 on the equity regions, currencies, bonds and gold). The
     replaced text read: "International indices: vol-1 read the volatility of 9 indices on 2022–2026, with an open
     development window 1995–2021 (outside the ledger). That was volatility, not trend returns." and "Bonds,
     currencies and gold: no recorded read." Both were wrong.
  4. **Not chosen:** a 1976–1989 secondary (review 4b). The S11 relabel and the D3 note on a per-decision cap are
     not decided.
  5. **Seen for this amendment:** each market's first and last scored month and the count of scored months (to
     check the shift limits), from the real panel. No score value, weight or return was printed or examined.
  Not locked. N stays 97.

* 2026-12-26: owner, in chat: "relabel S11 as average room and add the D3 note" (pre-lock review, point 4). S11's
  text now says its 0.36 cap is the fund's average room with E2, applied as a fixed monthly cap; the computation is
  unchanged (`read_m1.py` key `S11_gross_capped`). D3's row records that a live sleeve is capped at each rebalance on
  the fund's netted gross. D3 itself (the budget) stays open. No outcome seen. Not locked; N stays 97.
