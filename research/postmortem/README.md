# Trade post-mortem framework

A loop that turns the fund's own trade logs into a list of issues, reduces the issues to a few general failure
classes, turns each class into a candidate management rule, and lets rules reach the fund only after they have
worked on trades they were not built from. It is research: it reads `fund-data` and writes nothing the fund reads
(CLAUDE.md rules 13–14).

```
 fund-data records (frozen at first use)
   lifecycle/state.json · returns.csv · entries.json · news/<day>.json · <asof>/lifecycle.json, screen.json, book.json
        │
 1  LEDGER     ledger.py      one row per lot: thesis, decisions, daily residual path, news checks, outcome
        │                     gate: rebuilt lot P&L = the book's daily lot P&L to $1, else exit non-zero
 2  ISSUES     diagnose.py    14 mechanical detectors per trade (thresholds in units of the lot's own sigma)
        │                     each marked ex ante (visible at the decision) or ex post (hindsight only)
 3  REDUCTION  diagnose.py    detectors → 4 layers (SIGNAL, SIZING, EXIT, RISK); ranked by $ in losers;
        │                     ex-ante issues tested flagged vs clear over ALL trades, winners included
        │                     (permutation within entry cohorts); where in the life the money went;
        │                     what the daily news verdict said about the next session
 4  RULES      adapt.py       one candidate rule per ex-ante issue, replayed on every recorded lot;
        │                     Δ $ net of cost, t over cohorts, losers helped vs winners hurt, and Δ vs an
        │                     exposure-matched null (a rule that just trades less "wins" when the base loses)
 5  ADAPT      adapt.py       walk-forward manager: before each cohort it switches on the rules whose evidence on
        │                     already-closed trades passes a fixed bar, applies them to that cohort only;
        │                     its out-of-sample result is recorded cohort by cohort
 6  GATE       PREREG.md      rules and the manager are read once on lots entered after the registration date;
                              only a "supported" verdict goes to the owner as a protocol proposal
```

## Run

```
python research/postmortem/run.py                   # tests, then ledger -> issues -> rules, from origin/fund-data
python research/postmortem/run.py --state DIR       # from an extracted fund_state/live
```

Outputs in `out/`: `trades.json` and `paths.csv` (the ledger), `flags.csv`, `issues.md/json`, `rules.md/json`.
Re-running weekly adds the newly closed lots; the detectors and the bar are fixed, so the issue counts, the rule
evidence and the manager's switch-on log update mechanically. That is the "dynamic" part. What it may not do is
re-tune thresholds on the results it reports: a changed detector or bar is a dated amendment in `PREREG.md`, written
before the forward read.

## Why the design has these checks

* **All trades, not losers only.** Every rule "fixes" the losers it was built from. A rule counts only through its
  effect on winners and losers together.
* **Exposure-matched null.** While the base book loses money, removing any exposure looks like a gain. `vs null` is
  the part of a rule's gain that comes from choosing *which* exposure to remove.
* **Ex ante only.** A hindsight issue (a gap, giving back a gain) describes a loss but cannot become a rule until it
  has a precursor visible at the decision.
* **Out of sample before belief.** The manager's out-of-sample column, and then the pre-registered forward read, are
  the evidence. In-sample tables are hypothesis generators.
* **Content, not status.** Text detectors are checked against hand labels (`increase_labels.json`), and their
  recall is printed. The first version found 10 of 18 non-novel increases.

## Limits

Lots are replayed one at a time: a skipped or shortened lot does not free a slot for another name, the SPY hedge is
not re-sized, and an exit fills at the close where the rule fires. The residual uses the beta frozen at entry
(`entries.json`). Raw lot P&L reconciles to the cent with the book. Per-lot hedged P&L is an attribution, because
the book hedges in aggregate.
