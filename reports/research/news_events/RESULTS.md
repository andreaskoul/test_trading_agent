# Minute-scale price reaction to crypto headlines: results (ne-1, 2026-12-09)

Locked run of `PREREG_news_events.md` (lock commit 6bb4a26c; records `EVENTS.json`, `EVENTS.md`, commit of the run).
Events 2020-04-01 – 2021-12-31; minute coverage 99.81%; gate passed. Every number below is copied from
`EVENTS.json` except the post-hoc section, which is labelled.

## Decision (§8): no reaction

* **Q1, BTC *other* headlines (isolated 30 min), abnormal activity over minutes 0–14: −0.007 σ [−0.038, +0.026]**
  (1,259 of 1,308 events scored, 539 days, about 20 controls each). The lower bound is not above 0, so
  **reaction present: no**.
* Pipeline check: pseudo-events +0.021 [−0.026, +0.071] (n 1,032). The interval contains 0, so the check passes.
* The interval rules out an average reaction larger than about +2.6% of normal minute activity over the first 15
  minutes.
* By the plan's table: **the short-memory redesign and the altcoin pooled study are dropped**, unless the owner
  decides otherwise.

## Reported, not deciding

* **Before publication** (BTC *other*, [−15, 0)): −0.004 [−0.037, +0.032]. Nothing moves before the stated time
  either, so a stated time later than the real one does not hide a reaction.
* **Continuation**, in σ-minutes: [5, 30) +0.16 [−0.29, +0.61]; [30, 90) −0.07 [−0.71, +0.57]; tradable
  (sign of [0, 30), then [30, 90)) −0.36 [−0.96, +0.26]. No direction continues or reverses.
* **ETH *other*:** Q15 −0.022 [−0.049, +0.007]. **Price reports:** BTC +0.025 [−0.013, +0.066]; ETH −0.012
  [−0.043, +0.019].
* **Robustness** (BTC *other*): isolation 15 min −0.003 [−0.027, +0.022]; isolation 60 min −0.018 [−0.063, +0.029];
  2020 −0.006; 2021 −0.007. Seconds-stamped headlines only: −0.044 [−0.080, −0.006]; squared returns: −0.128
  [−0.246, −0.005]. These last two are slightly **below** the controls, not above.
* **Speed shares** are not read: the total abnormal activity over [0, 60) is not above 0 (amendment E1).
* Classifier caveat (`CLASSIFIER_CHECK.md`): about one *other* title in five reports a move. The price-report
  events show no reaction either.

## Post-hoc (after the result; not pre-registered; decides nothing)

The by-bin table shows one positive bin for BTC *other*: minute 0, +0.086 [+0.007, +0.179], mostly from the
CryptoVision archive (+0.211). 16–20% of these events are stamped at minute :00 of an hour (CoinDesk-style scheduled
times, e.g. 12:00:00), against 1/60 by chance. The controls (δ in 15-minute steps) sit at :00 for only 3 of their 9
offsets. Split on that (run after the result, from the locked code):

| events | n | minute 0 | Q15 |
|---|---:|---:|---:|
| stamped at :00 | 227 | +0.565 [+0.266, +0.948] | +0.151 [+0.059, +0.252] |
| not at :00 | 1,032 | −0.019 [−0.080, +0.044] | −0.041 [−0.073, −0.009] |

Reading (`reasoning`, not tested further):
* The minute-0 blip comes from top-of-hour timestamps.
* Activity is higher at the turn of the hour whatever the news, and these events cannot separate a scheduled story
  from that clock effect.
* Away from :00 there is no reaction at all. The small negative there matches controls that include busier :00
  minutes.
* Either way, the decision does not change: no reaction that a 30-minute-late feed, or any feed, could use.

## What this does not show

* It covers isolated headlines in three scraped archives, at their stated publication times, in 2020–21. It does not
  cover social media, exchange announcements, or the first minutes of a story on faster channels.
* It is descriptive. It admits no hypothesis for trading, and N is unchanged.
