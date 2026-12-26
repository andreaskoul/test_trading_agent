# Pre-registration: two ideas from the price-factor book, recorded forward on paper

Registered 2026-12-26, before the first cohort (as-of 2026-12-30) exists. Research only. Nothing here changes the fund
or places an order (CLAUDE.md rules 13–14).

**What this can and cannot decide.** Neither arm reaches the power that `DESIGN_RULES.md` §3 asks of a pass/fail read.
Both are therefore **precision estimates (§6)**. They can stop an idea or propose a powered read on new data. They
cannot admit one. They do not count in N (97).

## Where the ideas come from (seen data, not evidence)

* The weekly price-factor book (`quant`) made +17.8% net over 11 weeks to 2026-12-17. Two weeks carry all of it.
* **Arm A.** Of 107 live lots, the 50 that strongly opposed the price-factor rank lost $2,209 and the other 57 made
  $1,034. On this arm's own statistic (below) the 11 seen cohorts give **+3.6 bp a lot, t 0.16**: once lots are
  weighted equally and halving at random is subtracted, almost nothing is left. **The prior is no effect.**
* **Arm B.** Of the five price factors, one-week reversal had the strongest link to the next week's returns, mostly
  among volatile names. It was chosen after seeing that. On 12 seen weeks the sleeve as specified made +0.87% a week
  net (sd 2.10%, t 1.44), and +0.30% without its best two weeks.
* **Against both.** The refit five-factor model had IC −0.006 on the S&P 500 over 2013–25
  (`reports/research/quant_trials/SP500.md`). That price panel is spent, so only forward weeks can inform.

## Arm A: half size when the price factor strongly opposes

* **Sample.** Live lifecycle lots of cohorts 2026-12-30 onward.
* **Opposed.** side × (percentile of `ridge_bp` in the cohort's own frozen `screen.json` − 0.5) ≤ −0.20.
* **Statistic.** Per cohort with both kinds of lot: the gain from halving the opposed lots, minus the expected gain from
  halving as many lots at random in the same cohort. In bp of entry notional, per lot, on the hedged residual net of
  cost (`research/postmortem/ledger.py`). Open lots are marked at the read.
* **Overlap.** These lots also belong to the post-mortem forward sample (read 2027-03-06). This arm is a different
  hypothesis; its record holds only the flags, and no outcome is computed before the read.

## Arm B: weekly reversal in volatile names

* **Universe.** The most volatile fifth of the screen (`vol60_ann_pct`).
* **Signal.** Long the 10 largest one-week losers, short the 10 largest one-week winners, at most 3 names a side per
  sector, equal weights.
* **Risk.** Sector net ≤ 30% and dollar net ≤ 10% of the unscaled book, then SPY to zero beta (`beta_hedge`).
* **Size.** Weights × **0.30**, fixed now. It brings the weekly sd (7.0% unscaled on the seen weeks) to about the
  model fund's 2.2%.
* **Holding.** The close of the first session after the as-of Wednesday to the first close on or after the next
  Thursday, as `fund/score.py`.
* **Statistic.** Weekly return net of 5 bp a side on turnover. Also reported: SPY beta and alpha, and the mean without
  the best two weeks.
* **Not modelled.** Borrow fees on volatile shorts, and margin.

## Records

* The Saturday post-mortem job writes one file per cohort and arm to `research-data`
  (`fund_state/live/research/pricefactor`). Files are never overwritten.
* Weights and flags come only from inputs committed to `fund-data` before the entry close.
* Weekly closes are frozen at first use in `marks.json`. A missing price waits 14 days, then counts as flat and is listed.
* A week with no valid screen is a recorded gap (flat). Gaps are never back-filled.

## The single read

* **When.** Once, on or after **2028-01-08**, over 52 weekly cohorts. `read.py` refuses earlier, refuses twice, and
  refuses below 90% of weeks marked. There is no interim test. The running sleeve marks are visible and decide nothing.
* **Rule, for each arm, on the 95% t interval:**

  | interval | outcome |
  |---|---|
  | upper bound < 0 | stop the idea |
  | lower bound > 0 | propose a powered read on new data to the owner |
  | otherwise | measurement only |

## Power at 52 weeks

| arm | expected half-width | if the true effect equals the seen one | if it is half of it |
|---|---|---|---|
| A | ± 21 bp a lot | t 0.35 | t 0.17 |
| B | ± 0.58% a week | t 3.0; 84% chance the lower bound is above 0 | t 1.5; 31% |

At the programme's admission bar (z ≥ 3.09 for N = 98), arm B's power is 46% at the full seen effect and 6% at half.

## Frozen code

sha256 over `shadow.py` then `read.py`: `7c25a3f90019ac2f3be1f1345549dae38b6f2c60368d7a1c6e47e417a94585b4`

A change to either file is a dated amendment here with a new hash, written before the read. Contract tests:
`python research/pricefactor/test_shadow.py` (real screen of 2026-12-16; seven planted faults were each caught).
