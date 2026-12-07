# Pre-registration: two exit rules, read once from a forward shadow record

Registered 2026-12-07, before any case of the forward sample exists and before any outcome of these rules was computed
on the fund's records. Research only. Nothing here changes the fund (CLAUDE.md rules 13–14). A supported rule goes to
the owner as a protocol proposal.

Owner's questions (2026-12-07):
* When a position moves 3 deviations of its 21-day volatility in our favour mid-thesis, the news may be priced in.
  Should we take the profit then, instead of holding to the end of the period and sometimes giving it back?
* When a position reaches the end of its period at a loss, should we hold it and extend the horizon if the thesis
  has not been reversed?

## What exists today

* The horizon-end review (`fund/review_rules.py`) already holds a loser to its next earnings report (rules E1 and E2).
  It exits a loser with no contradicting news, no kill condition and no catalyst by **rule 2**.
  * HOLD2 below asks whether those rule-2 exits should have been held.
* The fund already takes profit at a target of +3 W, and at the horizon on a big move without confirming news
  (rule 3).
  * TP3 below is a new, earlier trigger on a single day's move.
* The post-mortem read (`research/postmortem/PREREG.md`) already tests "close at session 5" and "hold past session 3
  only on new news". This family is separate and has its own multiplicity correction. If a rule here and one there
  are both supported, the owner sees both, with their overlap.

## Priors, stated before any data

* **A take-profit adds return only if prices reverse after large favourable moves.** If residual returns after the
  trigger are a martingale, it changes nothing in expectation and only lowers variance (Kaminski and Lo, 2014, for
  stops). Evidence on both sides:
  * against: earnings drift lasts about 10–40 sessions (RESEARCH_STATE §3, fact 7);
  * for: large moves without hard news tend to reverse (Chan, 2003).
* **Holding losers whose thesis is "not reversed" is the disposition effect** (Shefrin and Statman, 1985; Odean,
  1998), which costs returns on average. The prior is that HOLD2 loses.

## The rules (shadow only; computed by `research/exits/shadow.py`)

Residual return: e_t = r_t − β · r_SPY,t, with the lot's beta frozen at entry. Returns come from
`fund_state/live/lifecycle/returns.csv`, the fund's own frozen daily records.

**TP3: take profit on a 3σ day.**
* σ21,t = sample standard deviation of the ticker's e over the 21 sessions ending at t − 1.
* Trigger: the first held session t (session k ≥ 1 of the lot) with side · e_t ≥ 3 · σ21,t.
* Shadow: the whole lot exits at t's close.
* Δ$ = −(the lot's residual $ P&L over every session after t), from the post-mortem ledger (`paths.csv`, `pnl_e`).
  This counts what was actually held later, increases and reductions included.

**TP3c: take profit on a 3σ cumulative move.** As TP3, but the trigger is side · Σ_{j≤t} e_j ≥ 3 · σ21,t · √k.

**HOLD2: hold the intact loser.**
* Case: every horizon review with decision "exit" and rule 2.
* Shadow: hold for h = max(1, round((W_new / σ)²)) more sessions. That is exactly the extension the review computed
  (W_new = σ √h_ext).
* The extension's stop and target apply: exit early if R falls to R0 − 2 · W_new or reaches R0 + 3 · W_new (R
  accumulates side · e).
* Δ$ = n · Σ side · e_t over the shadow sessions, where n is the lot's notional at the review.

**Units and costs.**
* Δ is also reported in units of the lot's width (W for TP3 and TP3c, W_new for HOLD2).
* Cost is zero in every rule: each shadow moves an exit that happens anyway, so no trade is added.

## Sample

* **Forward sample.** TP3 and TP3c: trigger day ≥ **2026-12-08**. HOLD2: review day ≥ **2026-12-08**. Live model
  lifecycle book only.
* **In-sample cases** (before 2026-12-08) are recorded and labelled `in_sample`. They are reported as description,
  never pooled into the read.
* **When a case is final.**
  * TP3 and TP3c: when the lot has closed.
  * HOLD2: when the h sessions have passed, or the stop or target hit.
  * Cases that are not final are `provisional` and excluded from the read.
* **Typed defects** are counted as missing and never guessed (CLAUDE.md rule 1):
  * `no_sigma21`: fewer than 21 prior sessions in the records;
  * `missing_return`: a session without a return;
  * `no_lot`: a review whose lot the ledger did not rebuild.

  If more than 20% of forward cases of a rule are defects, that rule's read refuses.
* **First-seen values.** The weekly snapshot (`fund_state/live/research/postmortem/exits/<date>.json` on
  `research-data`) is append-only. The read uses each case's values from the first snapshot in which it was final, and
  flags any later revision.

## Read

* **Date.** Once, on the first weekend on or after **2027-04-17**, if every rule has ≥ 30 final forward cases.
  * Otherwise each short rule's read moves, once, to the first weekend at which it has 30, and no later than
    **2027-06-26**.
  * At that point the read happens with whatever there is.
* **Δ.** Summed by cohort, where the cohort is the ISO week of the trigger or review day.
* **Test.** A one-sided t over cohort sums, df = cohorts − 1:
  * H1: TP3 Δ > 0;
  * H2: TP3c Δ > 0;
  * H3: HOLD2 Δ > 0.
* **Multiplicity.** Holm across H1–H3 at α = 0.05.
* **Exposure-matched null, for TP3 and TP3c.** A take-profit "wins" in a losing book merely by removing exposure.
  * Each case gets a null exit on a random held session of the same lot, seeded by the lot id
    (`random.Random(id + "|null")`), excluding the lot's last session.
  * Δ − Δnull is reported beside Δ.
* **HOLD2's null is zero.** It is measured on beta-hedged residuals, so market direction is removed.

## Verdicts

| verdict | condition |
|---|---|
| **supported** | Holm-significant, *and* (TP3 and TP3c) mean Δ − Δnull > 0 |
| **rejected** | mean Δ ≤ 0 |
| **inconclusive** | anything else, reported with the number of cohorts the observed effect would need |

If TP3 and TP3c are both supported, the one with the larger Δ − Δnull is proposed.

## Power, stated beforehand

The effect size d is the mean over the standard deviation of weekly cohort sums. One-sided noncentral t:

| cohorts | d = 0.3 | d = 0.5 | d = 0.8 |
|---|---|---|---|
| 12 (α = 0.05 / Holm first step α/3) | 25% / 12% | 49% / 28% | 83% / 64% |
| 19 (α = 0.05 / α/3) | 35% / 18% | 67% / 47% | 96% / 87% |

* "Rejected" is informative.
* "Inconclusive" is expected for small effects and is not evidence against a rule.
* Weekly residual effects of d ≥ 0.5 would be large for an exit rule. The read is built to catch a large effect or
  a clearly wrong sign, not a small edge.

## Frozen code

`research/exits/shadow.py` at the commit that adds this file. A change to it before the read is a dated amendment
here, written before any forward outcome is examined.
