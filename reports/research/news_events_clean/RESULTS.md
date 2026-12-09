# ne-2 results: minute-scale reaction to informative headlines only (2020-04 – 2021-12)

* **Records:** `EVENTS.json` and `EVENTS.md`, written by `research/news_events_clean/run_ne2.py` under lock `4dfa1cd5`.
* **Gate:** passes.
  * Minute coverage is 99.81% for both coins.
  * The pseudo-event check gives −0.025 [−0.086, +0.042].
  * 306 of 319 primary events are scored.
* **Status:** descriptive, on an open window that ne-1 had already read. N is unchanged.

## Answer

**No reaction.** BTC informative headlines, minutes 0–14: **+0.011 σ [−0.054, +0.082]** (306 events).

* **Informative − removed:** +0.004 [−0.068, +0.078]. Removing price reports, analysis, roundups and promotion
  does not reveal a reaction that the noisy headlines were hiding.
* **ETH informative:** +0.008 [−0.056, +0.076] (422 events).
* **Nothing before publication:** BTC pre [−15, 0) is +0.012 [−0.059, +0.093].
* **No continuation:** tradable [30, 90) is −0.71 [−1.91, +0.46].

| | ne-1 (all *other* titles) | ne-2 (informative only) |
|---|---|---|
| BTC events scored | 1,259 | 306 |
| BTC Q15 | −0.007 [−0.038, +0.026] | +0.011 [−0.054, +0.082] |

## Robustness (descriptive; about 15 groups, so one interval excluding 0 is expected by chance)

* **The minute-0 bin.** It is positive in the full set (+0.094) but **negative** for off-hour events: −0.064 in
  bin [0, 1), and Q15 −0.062 [−0.114, −0.010]. Seconds-stamped events give Q15 −0.067 [−0.159, +0.036].
  * This is the top-of-hour timestamp effect already seen post hoc in ne-1. :00-stamped headlines coincide with
    hourly market activity, not with the news.
  * Once those events are removed, activity after informative news is, if anything, slightly *below* that of quiet
    minutes. This is the one robustness interval that excludes 0, and it is read as chance, not as a quieting
    effect.
* **Year 2020** +0.068 [−0.045, +0.198]; **year 2021** −0.037 [−0.103, +0.036].
* **Isolation:** iso15 +0.022 [−0.027, +0.073]; iso60 +0.001 [−0.084, +0.094].
* **Archives:** cryptovision +0.058 [−0.023, +0.146]; cryptocompare −0.072 [−0.173, +0.051].

## What this means

The headline-quality filter works as a filter: held-out precision 0.90, and an inspection of 100 titles agreed.
But on BTC and ETH at the minute scale, informative headlines from these four archives move price no more than
price-report headlines do, and no more than quiet minutes. Together with ne-1 this is two reads of 2020–21 with
the same answer.

### Not claimed

* That informative news never moves crypto prices. Large surprises (an ETF approval, an exchange collapse) are rare
  and drowned in about 300 ordinary events. This design averages over all events.
* That the result holds after 2021 or at daily or weekly horizons.
* That the labels are right beyond one AI reader. They have not been checked by a second reader.
