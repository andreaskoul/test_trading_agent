# Regime-conditional leverage on the BTC 4-hour market forecast: pre-registration — SHELVED (2026-12-08)

**Status: shelved by the owner on 2026-12-08 ("d0 shelve"), as §8 recommended. Not locked, and never run on any data
after 2024-12-31. D1 and D2 lapse with it. The sealed 2025 window is not spent here.**

Earlier status (draft, 2026-12-07): the in-sample replay (§6) showed that the rule as drafted loses money after costs
on the window that suggested it, so the draft recommended *not* spending the sealed window on it (§8).

* Research only. Nothing under `fund/` changes and no desk reads this. If a rule of this kind were ever proposed for
  the traded fund, it would be a new protocol (CLAUDE.md rule 13). Leverage and net exposure are the owner's strategic
  policy (rule 17): tested once, pre-registered, on long history, never tuned on recent results.
* The owner, 2026-12-07: "see where and why calls could be incorrect and also plan a nice portfolio allocation with
  leverage on cases (i.e. regimes) that we know our algo will perform well"; then "yes draft the regime leverage rule
  for 2025".

## 1. Where the rule comes from (exploratory, not evidence)

`reports/research/crypto_news/POSTHOC_direction.md` and `POSTHOC_regimes.md` are written after the lock-1 read, from
its cached forecasts (2022–24). They are not registered. They show the following.
* The market-only benchmark M with ridge calls the sign of the 4-hour return right in 51.77% of 15-minute candles.
  Calls unrelated to the outcome would score 50.28% (Newey–West t +4.88).
* Its calls are better when the forecast is in the top third of its own 30-day range, and when the last day's
  realised variance is in the top third (cut points from 2020–21): 55.23% against 51.18%, gross +12.77 bp per
  candle.
* 192 regime cells were looked at, and the regimes and forecaster below were picked after seeing them. That
  selection is part of the rule, so 2022–24 cannot test it.

## 2. Data and window

* **Market.** BTCUSDT 15-minute candles from Binance spot 1-minute files (`research/crypto_news/market.py`), the
  project's frozen store. The P&L uses the spot price as a proxy for the USD-M perpetual. The basis between them is
  not modelled.
* **Funding.** BTCUSDT USD-M funding settlements from the monthly files (`futures_check.files`), charged to the
  position held over each settlement.
* **Test window (owner decision D1).** The plan's sealed window, 2025-01-01 – 2025-12-03 (`PREREG_crypto_news.md`
  §5), is unused, because no lock-1 primary cell passed. The rule uses no news, so the market and funding files from
  2025-12-04 to 2026-10-31 are also unread and could be used. The guard has never allowed a read after 2024-12-31,
  and the replay in §6 opens no funding file after 2024-12.

## 3. The rule (fixed here; any change is a dated amendment written before the read)

**Decision times.** The candle closes at 00:00, 04:00, 08:00, 12:00, 16:00 and 20:00 UTC. A position taken at t is
held over (t, t + 4 h], so the periods tile the window without overlap.

**Forecaster.** f_t is the 4-hour forecast of M with ridge:
* α is lock 1's A4 choice for M at 4 h (α = 1);
* the window expands from 2020-01-01, with a refit at each month start;
* it trains only on targets that have ended by the refit time;
* that is the lock-1 machinery (`read.Forecasts`), extended through the test window.

**Regimes, known at t.**
* conf_t is the rank of |f_t| among the same forecaster's |f| over the previous 2,880 15-minute candles (30 days;
  at least 1,000), in terciles: low below 1/3, mid, high at 2/3 and above.
* vol_t is M's `har_1d`, the log of the mean 15-minute realised variance over the last day. It is placed against
  the 2020–21 tercile cut points of `POSTHOC_regimes.json` (−11.727, −10.976): low, mid or high.

**Exposure.** e_t = sign(f_t) × L_t, with:
* L_t = 0 if conf_t is low (stand aside);
* L_t = 2 if conf_t is mid or high and vol_t is high;
* L_t = 1 otherwise.

Exposure is a multiple of equity. The cap is 2. A period with any input missing is flat, and the book is flat after
a missing period.

**P&L per period**, on equity:

   r_t = e_t·(exp(y_t) − 1) − c·|e_t − e_{t−1}| − e_t·F_t

* y_t is the BTC log return from entry at t to entry at t + 4 h (`market.targets`).
* c = 5 bp per side per unit of exposure traded, with 10 bp as a sensitivity. These are the costs of the
  crypto_news read.
* F_t is the sum of funding rates settled in (t, t + 4 h]. A long position pays a positive rate.

**Comparators, on the same periods, costs and funding.**
* B1, always long at 1×.
* B2, sign(f_t) at 1× in every period (the forecaster without regimes).
* B3, the rule capped at 1× (the regime filter without leverage).

## 4. Test and verdict (if the read is run)

* **Primary (one test).** H1: the rule's mean net return per period at c = 5 bp is above 0. Newey–West t with lag 6
  (one day), one-sided, α = 0.05.
* **Secondary (Holm over 2).** The rule minus B1 > 0, and the rule minus B2 > 0, on the per-period differences,
  each tested the same way.
* **Records (decide nothing).**
  * the same at c = 10 bp;
  * annualised Sharpe ratio, total log return, maximum drawdown and turnover;
  * share of periods invested and levered;
  * hit rate when invested;
  * every figure for B1, B2 and B3;
  * the share of periods in each regime, against 2022–24.
* **Verdict.** *Supported* if H1 rejects and both secondary point estimates are positive. Otherwise *not
  supported*. A verdict on 11 months of one asset is a test of this rule there, not a general finding.

## 5. Order of work (after the owner approves a version of this draft)

1. Code (`research/regime_leverage/`), with contract tests on real fixtures. Each test must be shown to fail on a
   planted fault:
   * decision times;
   * regimes known at t (no centred or future window);
   * cost on exposure changes;
   * the funding sign and its settlement window;
   * flat after a gap.
2. A dry run on 2021 and a replay on 2022–24, both in-sample, inspected for content.
3. A dated amendment A10 in `PREREG_crypto_news.md` that reassigns the sealed window, then a committed lock naming the
   code, this plan and the store revisions.
4. One read. Records are committed first, then the verdict.

## 6. In-sample replay of the drafted rule (not evidence)

`research/regime_leverage/insample.py` → `INSAMPLE_draft_rule.json`. It reads only forecasts that already exist:
* the lock-1 read's cache for 2022–24;
* the development cache for 2021, the window where M's α and the volatility cut points were chosen.

Nothing is refitted. Figures are per 4-hour period, rounded.

The accounting was checked against an identity:
* always long at zero cost, plus funding, equals the mean of exp(y) − 1 exactly;
* all 3,256 funding settlements of 2022–24 are charged once;
* flipping the funding sign changes the result (failure control).

| window | strategy | net mean, 5 bp | t | total log return | max drawdown (log) | gross mean, 0 bp |
|---|---|---:|---:|---:|---:|---:|
| 2022–24 (6,511 periods) | **rule** | **−3.11 bp** | −1.92 | −2.58 | 3.05 | +1.51 bp |
| | B3, rule at 1× | −3.39 bp | −2.87 | −2.51 | 2.70 | +0.82 bp |
| | B2, sign of f at 1× | −3.54 bp | −2.59 | −2.72 | 2.98 | +1.26 bp |
| | B1, always long | +1.51 bp | +1.07 | +0.58 | 1.14 | +1.51 bp |
| 2021 (2,096 periods) | **rule** | +8.93 bp | +1.62 | +1.12 | 0.67 | +13.71 bp |
| | B1, always long | +0.97 bp | +0.26 | −0.15 | 0.91 | +0.99 bp |

**2022–24.** The window the regimes were picked on:
* The calls are right more often than chance: 52.10% of invested periods.
* Before costs, the rule earns exactly what always long earns (+1.51 bp a period).
* The forecast's sign flips almost every period (turnover 0.92 units a period), so 5 bp per side costs about 4.6 bp
  a period, three times the gross edge. Net of costs the rule loses 92% of equity over three years (log −2.58).
* Leverage in high volatility touched 7% of periods there. It barely changes the outcome.

**2021.** It looks good, but it is the window on which M's α and the cut points were chosen. Volatility was high in
45% of its periods, against 9% in 2022–24.

**Rule minus always long, 2022–24, 5 bp:** −4.62 bp a period (t −2.81).

## 7. Power of a one-time 2025 read

The window has 2,022 periods. With the 2022–24 sd of the rule's net P&L (130 bp a period):
* The smallest mean a one-sided 5% test detects with 80% power is 7.2 bp a period, about 157% a year before
  compounding.
* If the rule's true mean were its in-sample −3.11 bp, the chance of a (false) pass would be 0.3%.

Using the data through 2026-10-31 (D1) would cut the detectable mean by about √2, to about 5 bp. That is still far
above anything seen in-sample after costs.

## 8. Recommendation and the owner's decisions

**Recommendation: do not spend the sealed window on this rule.**
* It loses after costs on the data that suggested it.
* Its hit-rate edge is real but small, and it comes on small moves. Leverage adds cost and drawdown, not edge.
* A read of 2025 would almost certainly fail, and it would use up the only untouched data.

The finding that matters is that **hit rate did not turn into money at 4 hours, because of turnover.** Any rule worth
a sealed read must first beat always long after costs in-sample, under a design fixed in writing before that replay.

Decisions for the owner:
* **D0.** Shelve this rule, which is the recommendation; or ask for a low-turnover design. Such a design would hold
  positions longer, for example a daily decision or a no-trade band around zero. It would be fixed in writing first
  and replayed once in-sample, and it would come to the sealed window only if it beats always long after costs
  there. Each such design adds to the selection that the sealed read must then absorb.
* **D1.** If a rule is read: 2025-01-01 – 2025-12-03 only, as asked, which keeps 2025-12-04 – 2026-10-31 for a
  confirmation; or everything through 2026-10-31 at once, which gives more power and leaves nothing in reserve.
* **D2.** For rule 17's "long history": a second window, 2018–19, is in the spot files and has never been scored.
  The forecaster would be trained from 2017-09. There is no perpetual funding before 2020, so spot P&L only.

## 9. Not claimed

* No rule here is shown to make money, and the replay is in-sample by construction.
* Hit rates and regime effects are from `POSTHOC_*.md`, which are exploratory.
* The comparison of hit rates with "calls unrelated to the outcome" follows Pesaran and Timmermann (1992). It is
  cited from memory and was not re-read.
* No separate session has reviewed this draft.
