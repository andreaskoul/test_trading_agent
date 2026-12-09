# Minute-scale price reaction to crypto headlines (BTC, ETH, 2020–21): pre-registration — DRAFT (2026-12-09)

**Status: locked 2026-12-09 (LOCK.json), with amendment E1.** It is locked after the implementation, the contract tests, the classifier reading
(§4) and a dry run on 2020-Q1 (§9), before any price of the 2020-04 – 2021-12 events is joined.
* What has been read so far: headline counts, tags, isolation and timestamp rounding for 2020–21 (§3). **No price,
  return or volatility has been joined to any headline for this study.**
* Research only: nothing under `fund/` changes, and no desk reads this.
* Window: 2020-01-01 – 2021-12-31 only, the open development window of `crypto_news` and `news_buckets`. The crypto
  guard (`research/crypto_news/guard.py`) refuses any later price.

## 0. Why this study (owner, 2026-12-09)

The owner, after the news-buckets read: "Sentiment memory is very short for crypto, maybe giving it too long memory
might conflict with the natural mechanism of belief propagation". The owner approved this plan ("yes", 2026-12-09)
and put the altcoin pooled study on hold until it reports.

What earlier reads could not see:
* `news_buckets` (nb-1) used news memory with 24 h and 7 d half-lives.
* `crypto_news` (cn-1) used 1 h, 6 h and 24 h half-lives and a 1 h − 24 h shock term, with forecasts from 15 minutes.
* **Both made a headline usable only 30 minutes after publication** (`PREREG_crypto_news.md` §2: the measured lag of
  the one feed that records arrival is 3.4 / 11.8 / 15.3 / 27.4 minutes at the 10th / 50th / 90th / 99th
  percentiles). If prices absorb a headline within minutes, both reads asked only whether news still predicts after
  the market has absorbed it. Neither result says whether news moves prices at all.

**Question.** Around the publication time of a crypto headline, do BTC and ETH prices move more than at comparable
quiet moments? If they do, how fast, and does any directional move continue past the time a trader using these
feeds could have acted (publication + 30 minutes)?

This is a **descriptive** study. It decides only what is built next (§8). It makes no trading claim, and any trading
test it leads to is a separate pre-registration on data no read has used.

## 1. Data

* **Headlines:** the `crypto_news` point-in-time stream (`stream.stream(L_min=0)`): the union of CryptoCompare,
  CryptoVision (cryptopanic.com rows excluded) and CryptoPanic (social posts excluded), exact duplicates once, at
  the earliest **publication** time (L = 0: this study is about the market, not the trader). katelabs has no row in
  2020–21.
* **Kept headlines:** near duplicates removed with the frozen rule (dup_sim ≥ θ = 0.94, amendment A1 of
  `PREREG_crypto_news.md`). A follow-up story is a near duplicate and is not an event; it can still fall inside an
  event's after-window, where it is part of the reaction.
* **Tags:** the frozen title rules `\b(bitcoin|btc)\b` and `\b(ethereum|ether|eth)\b`.
* **Prices:** Binance spot 1-minute klines, BTCUSDT and ETHUSDT (`binance_load.klines`), sha256-checked
  (`BINANCE_CHECK.md`). Returns are minute log returns of the close.
* **Timestamp precision (read, §3):** 82% (BTC) of CryptoVision publication times are whole minutes (CoinDesk and
  Cointelegraph rounding); 17% of CryptoCompare and CryptoPanic times are. Minute 0 (§2) is the minute that contains
  the publication time, so rounding moves a headline by less than one minute.

## 2. Events, controls, measures

**Event.** A kept headline tagged with the coin, with **no other kept headline (any tag) published in the 30
minutes before it** (isolation). Minute 0 is the minute that contains its publication time, m₀ = floor(p).

**Headline class (§4).** *Price report*: the title matches the frozen regular expression P below; these headlines
mostly describe a move that has happened. *Other*: everything else. The primary analysis uses *other* headlines.

```
P = (\$\s?\d|\d+(\.\d+)?\s?%|\bprice\b|\b(surges?|soars?|jumps?|rall(y|ies)|plunges?|drops?|falls?|dips?|slides?|
     tumbles?|crash(es)?|spikes?|climbs?|rebounds?|breaks? (above|below))\b)          (case-insensitive)
```

**Controls.** For each event, the seven minutes c = m₀ − k·1440 (k = 1 … 7: the same minute of day on the seven
previous days) that meet the event's own condition: no kept headline published in [c − 30, c], so c is a quiet minute
that no headline starts. Kept headlines after c are allowed, as they are after an event. An event with fewer than
three admissible controls is dropped and counted.

**Scale.** σ_i: the mean |r| of the coin's minutes in the 24 hours ending at m₀ − 31 (before the pre-window). Each
control is scaled by its own σ, computed the same way.

**Bins (minutes relative to m₀).** pre: [−30, −15), [−15, −5), [−5, 0); post: [0, 1), [1, 5), [5, 15), [15, 30),
[30, 60), [60, 120).

**Measures, per event i and bin b.**
* Activity: a_i(b) = mean over the bin's minutes of |r| / σ_i. Abnormal activity: â_i(b) = a_i(b) − the mean of
  a(b) over its controls.
* Direction: s_i = sign of the return over [0, 5). Continuation over a later window w:
  ĉ_i(w) = s_i · r(w) / σ_i − the mean over its controls of the same quantity (each control with its own s).
  Windows: w₁ = [5, 30) (inside the 30-minute lag) and w₂ = [30, 90) (after it).
* Tradable direction: s′_i = sign of the return over [0, 30); ĉ′_i = s′_i · r([30, 90)) / σ_i − controls.

**Missing minutes.** An event or control with any missing minute in [−30, 120) or in its σ window is dropped and
counted. Coverage is checked against the expected count of minutes, not against zero (CLAUDE.md rule 3).

**Uncertainty.** Means over events, with 95% intervals from a bootstrap that resamples **calendar days** (all events
of a day together), 10,000 draws, seed 20261209.

### Amendment E1 (2026-12-09, after the 2020-Q1 dry run, before the lock; no 2020-04 – 2021-12 price joined)

**Defect.** In the dry run, 83 of 201 primary events (41%) had fewer than three admissible controls, because few
same-minute-of-day minutes on the seven previous days have no headline in the 30 minutes before them. Counted from
headlines alone, the share of *other* BTC events with at least three such controls is 47% in 2020 and 31% in 2021:
the rule would drop most events, and mostly those in busy periods.

**Fix (mechanical).**
* **Controls:** every minute c = m₀ − k·1440 + δ, with k = 1 … 7 and δ ∈ {−60, −45, …, +60} (63 candidates), that
  meets the same quiet and missing-minute conditions. Their mean is the baseline, and at least three are required.
  From headlines alone, at least three controls exist for 100% of 2020 events and 97% of 2021 events (median 22 and
  16).
* **Pseudo-events (§5):** the first admissible minute of m₀ − 8·1440 + δ, with δ tried in the order 0, +15, −15, +30,
  −30, +45, −45, +60, −60. Their controls follow the same rule, from the pseudo minute.
* Nothing else changes. The dry run's 2020-Q1 numbers stay excluded from the results.

**Dry-run pipeline check (record; no change).** With E1, the 2020-Q1 dry run scored 192 of 201 primary events (9
dropped for missing minutes), but its pipeline check failed: pseudo-events −0.104 [−0.194, −0.011]. A diagnostic on
the same 2020-Q1 window only:
* pseudo-events at day shifts 8 … 21 average +0.028 (sd 0.069 across shifts), and 1 of the 14 intervals excludes 0;
* 1,332 random quiet minutes give +0.026 [−0.051, +0.110];
* the day bootstrap's implied standard error, averaged over the shifts, is 0.064, against 0.059 with week clusters.

So the failure is read as chance, and the day bootstrap is kept. **The locked run keeps the rule of §5 unchanged:**
if its pipeline check fails, Q1 is not decided.

**Reading the speed shares (§6.1).** A share is the fraction of the cumulative abnormal activity over [0, 60)
reached by a given minute. It means something only if that total is above 0 with its interval above 0. Otherwise it
is reported, but it is not read.

## 3. Facts read before this plan (headlines only, 2020-01-01 – 2021-12-31)

| | kept, tagged | isolated 15 min | isolated 30 min | isolated 60 min | price-report share |
|---|---:|---:|---:|---:|---:|
| BTC | 14,089 | 5,582 | **2,728** (other: **1,509**) | 998 (other 558) | 0.433 |
| ETH | 16,447 | 7,249 | 3,954 (other 2,123) | 1,604 (other 841) | 0.446 |

Kept headlines in 2020–21: 50,411 (CryptoCompare 21,241; CryptoVision 20,574; CryptoPanic 8,596). Counts are before
the missing-minute and control rules.

## 4. Before any price is joined: the classifier reading

A seeded sample of 100 isolated BTC events (50 *price report*, 50 *other*; seed 20261209) is read, title only, and
each title is marked "reports a price move that has happened: yes / no". The marks and the titles are saved in
`CLASSIFIER_CHECK.md`.
* If more than 10 of the 50 *other* titles report a price move, P is extended **once**, by a dated amendment written
  here before any price is joined, from the words in those titles, and a fresh sample of 50 *other* titles is read.
  The second reading is recorded, whatever it shows.
* The error rates are reported with the results. The rule is not tuned on prices.

## 5. Primary quantity and decision

**Q1 (decides).** Abnormal activity over the first 15 minutes for BTC *other* events:
Â₁₅ = mean over events of [ (1·â(0,1) + 4·â(1,5) + 10·â(5,15)) / 15 ].
**Reaction present** if the 95% interval's lower bound is above 0.

**Pipeline check (must pass first).** Pseudo-events: quiet minutes chosen exactly as controls are, one per event
(the same minute of day on day d − 8), scored against their own controls. Their Â₁₅ must have a 95% interval that
contains 0. If it does not, the pipeline is wrong: the decision is not taken, and the fault is found and fixed by a
dated amendment.

## 6. Reported, not deciding

1. **Speed:** the share of the cumulative abnormal activity over [0, 60) reached by minutes 1, 5, 15 and 30.
2. **Before publication:** abnormal activity in [−15, 0): news that follows price, or a stated time later than the
   real one.
3. **Continuation:** ĉ(w₁), ĉ(w₂) and the tradable ĉ′, means with intervals. A positive value is a move that
   continues; a negative value, one that reverses.
4. **The same for ETH *other* events, and for BTC and ETH *price report* events.**
5. **Robustness:** isolation 15 and 60 minutes; each archive alone; 2020 and 2021 separately; only headlines whose
   time has seconds (not whole minutes); squared returns in place of |r|.
6. **Dry-run inspection (CLAUDE.md rule 11):** 20 seeded events printed with title, archive, publication time and the
   minute closes from −30 to +60, checked against the source rows.

## 7. Contract tests (each with a planted fault that must fail)

1. **Alignment:** a synthetic jump planted at the publication minute appears in bin [0, 1) and not before.
   Fault: m₀ = ceil(p).
2. **Controls:** a control minute with a kept headline in [c − 30, c] is rejected. Fault: the window check skipped.
3. **Scale:** σ uses only minutes before m₀ − 30. Fault: a 24-hour window ending at m₀.
4. **Sign:** a planted continuation gives ĉ > 0, and a planted reversal gives ĉ < 0. Fault: s taken from the later
   window.
5. **Day bootstrap:** on synthetic events with a common day effect, the day bootstrap's interval is wider than an
   event-level bootstrap's. Fault: events resampled one by one.
6. **Guard:** a request for a minute after 2021-12-31 is refused. Fault: the guard bypassed.
7. **Missing minutes:** an event whose window has a missing minute is dropped and counted.

The fixtures are real minutes and headlines of 2020-Q1 (§9).

## 8. What the result decides

| Result | Next step |
|---|---|
| Q1: no reaction (interval reaches 0 or below) | Headlines in these archives show no minute-scale price impact. The short-memory redesign and the altcoin study are dropped, unless the owner decides otherwise. |
| Q1: reaction present; ĉ′ interval contains 0 | The reaction is over before a trader on these feeds could act. Next: a feed-latency study on katelabs (2026-02 – 2026-04, published and ingested times), before any trading test. |
| Q1: reaction present; ĉ′ interval above 0 (continuation) or below 0 (reversal) | A directional move survives the 30-minute lag. Next: a pre-registered trading test on data no read has used (2025, only with the owner's sign-off, or data collected from now on). |

## 9. Procedure and records

1. Implement `research/news_events/` (events, controls, measures, bootstrap), using the frozen `crypto_news` loaders
   and guard.
2. Contract tests (§7) on 2020-Q1 fixtures.
3. Classifier reading (§4), saved before any price is joined.
4. Dry run on 2020-01-01 – 2020-03-31: the full pipeline and the 20-event inspection, checked for content, not
   status. 2020-Q1 events are then excluded from the results, so the reported events are 2020-04 – 2021-12.
5. Lock: `LOCK.json` with the code commit and hash, the plan's sha256 and the classifier record.
6. Run. Records (`EVENTS.json`, `EVENTS.md`) are committed and pushed, and then the run exits non-zero if its gate
   fails (expected rows, missing-minute share above 1%, or the pipeline check of §5).

**Ledger.** A row in `DATA_USE.md`: 2020–21, BTC and ETH, descriptive, open window; **N unchanged** (no hypothesis is
admitted for trading, as for the hard-news precision row).
