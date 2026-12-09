# Pre-registration ne-2: the minute-scale event study on informative headlines only

Written 2026-12-09, before any ne-2 output.

* **Owner's request** (2026-12-09): remove price-report headlines such as "BTC drops 5%", keep information-rich
  headlines, and run all analysis again.
* **The filter** is hq-1 (`reports/research/headline_quality/`). It passed its held-out contract. Its scores are
  frozen (sha256 in `APPLY.json`).
* **The design** is ne-1 (`reports/research/news_events/PREREG_news_events.md`, amendment E1 included), unchanged
  except for which headlines count as events (§1).

## What has already been seen

ne-1 read this window: 2020-04 to 2021-12, BTC and ETH, 1-minute bars. ne-1's events overlap heavily with ne-2's:
ne-1's *other* class (titles without a price word) contains most informative headlines. So ne-2 is not independent of
ne-1, and its result will be read together with ne-1, not as a new confirmation.

Facts known before ne-2:

* ne-1 found no reaction;
* ne-1 found a post-hoc top-of-hour blip.

The one choice made with that knowledge is the *off_hour* robustness group in §3. It is declared here as robustness,
not as the primary quantity.

## 1. Events

* **Primary events.** Coin-tagged, kept headlines (`dup_sim < 0.94`, publication time) with hq-1
  `informative = True`. They must also be isolated: **no kept headline of any kind** was published in the 30 minutes
  before. That is ne-1's isolation, against all kept headlines, so that a price report just before an event cannot
  move the baseline. Window: 2020-04-01 to 2021-12-31.
* **The contrast class** *removed* is the same definition with `informative = False`.

Everything else is ne-1:

* σ: the mean |r| over the 1,440 minutes ending at m0 − 31;
* quiet controls: k = 1..7 days earlier, offsets −60..+60 by 15 minutes, at least 3 controls needed;
* bins;
* the 10,000-draw day-clustered bootstrap, with seed 20261209;
* the pseudo-event pipeline check: 8 days earlier.

## 2. Primary quantity

`btc|informative|iso30` Q15: abnormal activity over minutes 0–14, in σ units, with its 95% day-bootstrap interval.

**Reaction present** means the lower bound is > 0. The result is **descriptive**, on an open window that has already
been read: N is unchanged, and no trading hypothesis is admitted from it.

## 3. Other groups (all descriptive)

* **Classes and coins:** `btc|removed|iso30`, `eth|informative|iso30`, `eth|removed|iso30`.
* **BTC informative robustness:**
  * iso15 and iso60;
  * seconds_only (publication time has seconds);
  * squared returns;
  * by archive (cryptocompare, cryptovision, cryptopanic);
  * by year (2020, 2021);
  * **off_hour**: events whose publication minute is not :00.
* **The difference informative − removed** for BTC Q15. It uses the day-bootstrap on each group separately, and its
  interval is the difference of independent draws. It is reported, not tested.

## 4. Gate (as ne-1)

The gate fails if any of these holds:

* minute coverage < 0.99 for either coin;
* the pseudo-event interval for the primary group excludes 0;
* fewer than 90% of primary events are scored.

The records are written, committed and pushed first. Then the run exits non-zero.

## 5. Order

1. Code: `research/news_events_clean/run.py`. It reuses `research/news_events/ev.py`, `heads.py` and `run.py`
   unchanged. The ne-1 code hash is not changed.
2. A contract test:
   * every kept 2020–21 headline has an hq-1 flag;
   * the flags are read through the sha check;
   * the event set equals ne-1's events filtered by the flag.
   Each check is paired with a planted fault.
3. A dry run on 2020-Q1 (the ne-1 dry-run quarter). Its content is inspected, not just its status.
4. `LOCK.json` is committed (code hash, this plan's sha, hq-1 scores sha).
5. The run is made once, and a ledger row ne-2 is added.

## 6. What it cannot show

* Labels and filter are one AI reader's taxonomy. "Informative" is not a claim about the market.
* Minute-scale BTC and ETH only. Nothing here speaks to daily or weekly horizons. Those are cn-1, cn-2 and nb-1;
  re-running them on the clean set is a further read of 2022–24 and needs its own plan and power check first.

## Dry-run note (2020-Q1, written before the lock)

* **Gate:** passes.
  * Coverage is 99.58% for both coins.
  * The pseudo-event check gives −0.062 [−0.221, +0.110].
  * 46 of 49 primary events are scored.
* **Inspection:** 20 seeded BTC informative events, read next to raw closes.
  * 19 are news items: an exchange launch, a regulator decision, an ETF withdrawal, a hack, a court order.
  * One is commentary ("CT Shames Ripple CEO…"), consistent with hq-1 precision of about 0.9.
  * The closes in basis points agree with the kline files.
* **Event counts:** only 49 of 367 isolated BTC headlines in 2020-Q1 are informative, so the locked run will have
  roughly 300–400 primary events and intervals about twice ne-1's width.
* **One caution:** the "share by minute" columns divide by total abnormal activity. When that total is near zero
  they explode (seconds_only: −171 in the dry run). They are descriptive only and are not read where Q15's
  interval contains 0.

Nothing in the design is changed by the dry run.
