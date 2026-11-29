# Pre-registration: management rules from the trade post-mortem (forward read, once)

Registered 2026-11-29, before any lot of the forward sample exists. Research only. No result changes the fund. A
supported rule goes to the owner as a protocol proposal (CLAUDE.md rule 13).

## Sample

* **Sample.** Lots of the live model lifecycle book (`fund_state/live/lifecycle/state.json`) with an entry day on or
  after **2026-11-30**.
* **The model book runs during the risk halt.** It keeps deciding and recording while the account is flat, so the
  sample grows either way.
* **Read date.** Once, on the first weekend on or after **2027-03-06**, using lots closed by then. Open lots are
  marked to the last close.
* **If the sample is short.** With fewer than 10 entry cohorts, the read moves once to the first weekend with 10
  cohorts, and no later than 2027-04-30. At that point the read happens with whatever there is.

## Hypotheses

There are five rules and one learner. The code is frozen at this commit (`research/postmortem/adapt.py`, the
detector thresholds in `diagnose.py`).

| # | rule | what it does |
|---|---|---|
| H1 | `cap5` | close every lot at its 5th session |
| H2 | `cap3_unless_news` | from session 3, hold only while each day's check finds new hard news in the lot's direction |
| H3 | `skip_disagreed` | no entry when side × residual move from the signal close to the entry close ≤ −0.5 σ √k |
| H4 | `skip_crowded` | at most two lots a side per GICS sector per cohort (largest desk weights) |
| H5 | `no_recycled_inc` | no news increase on news that is not new firm-specific information (detector: see "H5 detector") |
| H6 | adaptive manager | the walk-forward manager with its bar fixed (Δ > 0, t ≥ 1.5, ≥ 3 cohorts, ≥ 6 lots changed); its evidence set includes the in-sample lots |

## Frozen code

* **Hash.** The rules, detectors and ledger are frozen as sha256 over `ledger.py`, `diagnose.py` and `adapt.py`, in
  that order (`frozen.py`):

  `f61466ed89f884384bfdada8bf6130e7ad706ca6936c22ecf29d4df8770ab224`

* **Enforcement.** `forward.py` and `read.py` refuse to run on any other hash.
* **Changes.** A change to those files is a dated amendment in this file, with its new hash, written before the read.

## H5 detector (registered now; decided by a one-time validation)

* **Test set.** The validation runs before 2027-03-06 on the 28 hand-labelled increases (`increase_labels.json`), and
  is never repeated. No forward outcome is looked at for it.
* **Pass mark.** The grounded LLM classifier (`novelty.py`) must find **≥ 15 of 18** non-novel increases (recycled,
  other firm, irrelevant) with **≤ 2 of 10** false alarms on novel ones.
* **If it passes**, H5 uses its labels for every increase it labels. The detector's input files are data, so the
  code hash is unchanged.
* **Otherwise**, and for any increase without a label, H5 uses the lexical detector frozen above.

## Statistics

* **Δ.** For each hypothesis, Δ = the change in residual $ net of cost, summed by entry cohort.
* **Test.** A one-sided t over cohort sums, df = cohorts − 1.
* **Multiplicity.** Holm across the six hypotheses at α = 0.05.

## Verdicts

| verdict | condition |
|---|---|
| **supported** | Holm-significant, *and* Δ − exposure-matched null > 0, *and* losers helped > winners hurt |
| **rejected** | Δ ≤ 0 |
| **inconclusive** | anything else |

* H1 and H2 are alternatives. If both are supported, the one with the larger `vs null` is proposed.
* "Inconclusive" is reported with the sample size it would take, using the observed effect.

## Power, stated beforehand

* **In sample.** `cap3_unless_news` gave t ≈ 2.0 over 8 cohorts.
* **Power at 14 cohorts** (noncentral t, one-sided):

  | true effect | α = 0.05 | Holm's first step, α/6 |
  |---|---:|---:|
  | as large as in sample | 80% | 48% |
  | half of that (winner's curse) | 35% | 11% |

* **At 32 cohorts**, the half-size effect has 62% power at α = 0.05 and 31% at α/6.
* **Reading.** A "rejected" verdict is informative. An "inconclusive" one is expected and is not evidence against
  a rule.

## Known in-sample results these rules came from (2026-10-08 to 2026-11-27, 89 lots)

See `REPORT_2026-11-29.md`. Those 89 lots are not part of the forward sample.
