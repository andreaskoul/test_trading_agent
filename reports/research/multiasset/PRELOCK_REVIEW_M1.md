# M-1 pre-lock review: four points, findings and proposed amendments (2026-12-26)

**Decided 2026-12-26 (owner, in chat): "use the own-time placebo and realized net hurdles, rewrite section 12".**
So 2b, 3a and 4a, recorded as a dated amendment in `PREREG_M1.md` (commit b3b7c23d). The registered own-time
placebo spaces its shifts over each market's span (⌊k·n/14⌋), not at the fixed 37 months checked below; the check
is re-run on the registered rule. Not chosen: 4b. The S11 relabel and the D3 note: decided later on 2026-12-26 (owner, in chat), recorded in
`PREREG_M1.md`.
**Re-run on the registered rule (2026-12-26, `PRELOCK_PLACEBO_M1_REGISTERED.json`, same seeds):** book −
own-time placebo -1.6 ± 3.1 bp a year on the drift panel (zero within noise) and +334.4 ± 2.5
on the trend panel; the book and cross-wired figures reproduce the first run exactly.

**Status.** A review of the four M-1 points in `reports/research/edge_lab/STATUS.md` ("M-1 pre-lock review for the
testing session", written by another session on 2026-12-15). This note proposes; **the owner decides**, and nothing
in `PREREG_M1.md` changes until a dated amendment records the decision. No return of the window was computed with
any signal. The only computation is a synthetic check (point 2), on simulated data.

An in-project reading by an AI session. It is not an outside review. The reviewing session wrote neither the
points nor (for points 2 and 3) the text they criticise; it did write `read_m1.py`.

| # | point | finding | proposal | owner decision |
|---|---|---|---|---|
| 1 | Power of the joint decision | Correct for pass/fail; moot since the switch to a precision estimate | No amendment; report the realized interval half-width against the 0.27 target | confirm |
| 2 | Placebo keeps each market's long bias | **Confirmed false**: section 6's claim does not hold | 2b: an own-time placebo for A3; the cross-wired one stays as a secondary | 2a, 2b or 2c |
| 3 | Hurdles on a common scale | **Confirmed**: the verdict compares a net Sharpe with cost drags, so it counts costs twice | 3a: realized net at L against 0, realized net at R against 0 | 3a, 3b or 3c |
| 4 | Prior windows | **Confirmed and wider than stated**: section 12 misses the regional equity trend read of 1990–2025 | 4a: rewrite section 12; 4b: an optional secondary on 1976–1989 | 4a, and 4b yes or no |

## 1. Power of the joint decision

**The point.** The 0.518 power figure covers A1 alone under a Gaussian, independent-years model. It ignores the
larger-of-two p (section 7) and A2–A4, so the chance of admission is lower.

**Finding.** True for a pass/fail read. Since 2026-12-15 M-1 is a precision estimate: power with the measured
spreads is 0.49 (below the owner's 0.5), it can admit nothing and N stays 97. A joint pass rate no longer drives any
decision. Today's Alpaca read (7 of 14 ETFs long-flat) lowers power further; that is already disclosed.

**What still matters.** The interval's target half-width, 1.96 / √50.9 ≈ 0.27, assumes independent months. The
read's interval comes from the stationary bootstrap (12-month blocks), so it will be wider if returns are
dependent. **Proposal:** no amendment. The read already reports the interval; the results note will state its
realized half-width beside the 0.27 target.

## 2. The placebo does not keep each market's long bias

**The point.** Section 6 says the cross-wired placebo "keeps each market's average long bias and destroys its own
timing". In the placebo, market i trades market (i + k) mod K's score. Averaged over k = 1 … K − 1, its mean score
is the mean of the **other** markets' mean scores, not its own.

**Finding: confirmed.** Two consequences:
* A market with a strong drift (bonds 1981–2020) is held long more often in the book than in the placebo. The book
  then beats the placebo by part of the drift, and A3 credits drift as timing. The bias favours the book.
* A market whose own long bias is negative (a currency that fell against the dollar) gets a positive bias in the
  placebo. That cuts the other way, by market.

**Synthetic check** (`research/multiasset/prelock_placebo_m1.py`; result `PRELOCK_PLACEBO_M1.json`). Simulated
monthly returns only, no market data. Two panels:
* **drift:** iid returns with unequal drifts (annual Sharpe from −0.2 to 0.6 by market) and no timing. A fair
  placebo leaves the book − placebo gap at about 0 here.
* **trend:** the tests' timing panel, without drift. Here both placebos must leave a large positive gap.

Read with `read_m1.py`'s own scores, volatilities, weights, book engine and placebo function, at zero trading cost
(the 0.5% borrow fee and the zero short rebate still apply, as in section 5).

Results (`PRELOCK_PLACEBO_M1.json`; mean ± standard error across runs, bp a year of the net excess return):

| panel | runs | book | book − cross-wired placebo | book − own-time placebo | book volatility |
|---|---|---|---|---|---|
| drift (no timing) | 20 | -15.7 ± 3.3 | **+13.4 ± 3.2** | -1.6 ± 3.0 | 84.7 |
| trend (timing, no drift) | 5 | +284.0 ± 2.6 | +308.9 ± 2.8 | +334.4 ± 2.6 | 83.7 |

* With drift and no timing, the cross-wired placebo leaves a gap of 13.4 bp a year, about
  0.16 in Sharpe units: more than twice h_L (0.062). A3 would credit it
  as timing. The own-time placebo (option 2b below) leaves -1.6 ± 3.0: zero within noise.
* With timing, both placebos leave a large gap, so both still detect timing.
* On the trend panel the own-time placebo itself returns about −50 bp a year (284.0 − 334.4): the panel's
  regimes are periodic (18–44 months), so a 37-month shift can land in the opposite phase. Real trends are not
  periodic, but a shifted own score is not guaranteed to have zero timing either.
* Mean score, drift panel (book / cross-wired / own-time): UST10 0.278 /
  0.087 / 0.278; GOLD
  0.258 / 0.095 / 0.258;
  JPY -0.109 / 0.117 / -0.109.
  The cross-wired placebo pulls every market's long bias towards the cross-market average (about 0.1).
* The book's own mean is negative at zero trading cost because shorts pay the 0.5% fee and their proceeds earn
  nothing (section 5). Both placebos bear the same terms.
* The drift sizes are illustrative, not estimates of the real markets' drifts.

**Missing markets.** Canada starts in 1977-01 and gold in 2005-02. Before then, the markets paired with them in
the placebo have no score that month: they get weight 0, but still count in their class's risk budget (as coded
since 2026-12-15, `weights(..., present)`). The section 6 text does not say so.

**Options.**
* **2a.** Keep the cross-wired placebo. Correct section 6's sentence and record the missing-market rule. A3 then
  measures timing plus the difference in long bias, and is labelled so.
* **2b (proposed).** A3 uses an **own-time placebo**: market i trades its **own** score, shifted cyclically in time
  by k × 37 months within its own scored span, for k = 1 … 13, and the placebo is the mean of the 13 books. It keeps
  each market's own score distribution (so its long bias exactly) and destroys its timing: 37 months exceeds the
  12-month lookback, so the shifted score uses no return of the month it trades. Each market keeps its own
  presence, so there is no missing-market rule to add. The cross-wired placebo stays as a reported secondary (S13).
  The cost: one more registered construction, written now, before any outcome.
* **2c.** Report both as A3a and A3b.

In precision mode A3 is a measurement and does not enter the verdict (section 10), so the choice changes what A3
means, not the verdict.

## 3. The verdict counts costs twice

**The point.** Section 10 compares the interval of the Sharpe ratio of the **net** excess return (net of the L
costs) with h_L and h_R, which are themselves the Sharpe **drag** of the L and R costs. Costs are taken off twice.

**Finding: confirmed in the code.** `decide()` in `read_m1.py` takes `sharpe_ci(x)` with x the net excess return at
L, and compares it with h_L (stop) and h_R (propose). In DESIGN_RULES, h_L and h_R are cost hurdles for a **gross**
effect: rule 1 tests "H0: μ ≤ h_L", with μ the effect before costs, and rule 6 reuses the same hurdles. Two
consequences:
* **Stop** fires when the net upper bound is below 0.062, that is, when the gross upper bound is below about
  2 × h_L. A book that still covers its costs could be stopped.
* **Propose** needs a net lower bound above 0.136, that is, a gross edge above about h_L + h_R. A book that survives
  the R costs could fail to be proposed.

Both errors make the read stricter than rule 6 intends. Neither makes it admit more.

**Options** (each on one scale):
* **3a (proposed): realized, net against zero.** Stop if the upper bound of the Sharpe of the net excess return at
  **L** is below 0. Propose if the lower bound of the Sharpe of the net excess return at **R** is above 0. Both
  intervals use the same bootstrap draws. No modelled drag enters the verdict; h_L and h_R stay in the lock as
  recorded values and are reported beside the realized drags.
* **3b: gross against the modelled drags.** The interval of the gross Sharpe (the same book at zero cost) against
  h_L and h_R. It keeps the owner's lock-row values in the verdict, but leans on the iid turnover model, which
  overstates the drag (section 9).
* **3c: net at L against zero and the extra drag.** Stop if the net-at-L upper bound is below 0. Propose if the
  net-at-L lower bound is above h_R − h_L (0.074). This mixes a realized and a modelled cost.

3a or 3c replaces the role the owner gave h_L and h_R on 2026-12-15 ("use the without-gold row for h_L and h_R").
3b keeps it. `read_m1.py` and its tests change with the choice, with planted faults for the new rule.

**Fill convention.** The read fills at the signal's own month-end close (lag 0, section 5). That close is not
executable when the signal is computed from it. Monthly data cannot hold a lag-1 fill. S9 measures the lag-0 vs
lag-1 gap on daily ETF data for 2007-04 – 2026-11. **Proposal:** no change to the verdict, plus one disclosure. A
"propose" verdict is reported together with S9's gap, and any powered read on new data fills at lag 1.

## 4. Prior windows: section 12 is incomplete

**The point.** `WINDOWS.md` (section 8, added 2026-12-15) lists prior uses outside the ledger: PR 200's scope memo
(`research/xasset/SCOPE.md` at 1773a604, section 1) names 13 earlier studies.

**Finding: confirmed, and one more than the point names.** Read from that memo (`repo`) and, for S3, from
`research/sharpe/PREREG.md` on main:

| prior use (SCOPE §1) | instruments | years | what was read | overlap with M-1 |
|---|---|---|---|---|
| S1 cross-asset trend sleeve X1 | IEF, TLT, GLD, DBC, UUP; 12-month sign | development 2003-07 – 2019-12 (statistics examined); test 2020–2025, read once | whole-fund level, fail (p 0.154) | the US 10-year and gold legs, and the dollar, with the same signal family, 2003–2025 |
| S3 adaptive exposure rules | French developed Europe, Japan, Asia Pacific ex Japan; time-series momentum 1–12 months among the rules | 1990-07 – 2025-12 (evaluated from 1993-06) | read once, 2026-11-09/10, fail against the 200-day rule | **DE, UK, FR, JP and AU equity trend, 1990–2025.** Not named in the point. Section 12 says the international indices had only a volatility read: wrong |
| S6 cross-sectional FX | 17 currencies; carry, momentum 1–12 months, value | confirmation 1990–2003, development 2004–2015, holdout 2016-01 – 2026-03 | 0 of 16 pass; carry failed only the DSR | the five currencies, 1990–2026, cross-sectional rather than time-series; carry overlaps S12 directly |
| S7 daily gold | GC futures, GLD; rules include sign(250-day return) | development 2006-06 – 2018-12; holdout 2019-01 – 2026-03 | 0 of 14 pass | gold trend, 2006–2026 |
| S2 leveraged trend core | US market | 1926–2026 | passed: the core | US equity, already disclosed (S7 drops it) |
| S9 complexity timing | DTB3, DGS10 as predictors | development 2015–2019 | development only | S12's term spread uses the same series as a signal |

**What is left fresh.** No prior read in this programme touches M-1's markets in **1976-01 – 1989-12** except the
US equity leg (S2). From 1990 the equity regions and currencies are read; from 2003 the bond, gold and dollar legs.

**Options.**
* **4a (proposed).** Rewrite section 12's "What this programme has already read" with the table above, as a dated
  correction. N is not changed: earlier inspection does not by itself decide the hypothesis count, and M-1 counts
  in no case (precision).
* **4b (optional).** A secondary S15: the book over 1976-01 – 1989-12, with and without US equity, as a measurement
  of the only stretch no earlier read touched. Measurement only, not counted.

**The sleeve cap (S11).** S11 caps the sleeve's gross at 0.36, the fund's **average** room with E2 (DECISIONS.md:
1.9 − 1.54). The point says a cap must hold on the netted positions at each decision, not on average room. True for
a live sleeve: room is smaller when the core is at 1.3×. The read cannot apply a per-decision cap, because the
fund's other books did not exist before 2020. **Proposal:** keep S11 as written, relabelled "average room". Record
for D3 (budget, open with the owner) that a live sleeve is capped each rebalance on the fund's netted gross.

## What the owner is asked

1. Point 1: confirm no amendment.
2. Point 2: 2a, 2b or 2c.
3. Point 3: 3a, 3b or 3c, and the lag-1 disclosure.
4. Point 4: 4a; 4b yes or no; the S11 relabel and the D3 note.

After the answers: one dated amendment in `PREREG_M1.md`, the code and tests for 2 and 3 (with planted faults), then
the lock (action 17).
