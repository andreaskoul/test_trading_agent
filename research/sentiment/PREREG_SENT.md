# Do sentiment, attention, implied-volatility and positioning proxies improve crypto volatility forecasts? — pre-registration (2026-11-28)

Committed before any proxy is joined to a target. Owner, 2026-11-28: "Go" (after the volatility read; the study of
sentiment proxies as features). Research only: crypto is not traded (rule 17); nothing under `fund/` changes.

## 1. Question, and what it is not

**Question.** For the eight coins of the volatility study, does adding each proxy family to a coin's own realised
variance lower the out-of-sample QLIKE of its variance forecast? The proxy families are attention, sentiment and
news, implied volatility, and futures positioning.

**Not tested here:**
* The text proxies (FinLang probe, CryptoBERT, FinBERT-tone on headlines). No free historical crypto headline
  archive exists (`BENCH_EMBED.md`). Their record starts with the collector (`research-news-data`, from 2026-11-28)
  and gets its own pre-registration when about a year has accrued.
* Returns or any trading rule.

## 2. Data (free, frozen at first use; `sent_data.py`, `SENT_MANIFEST.json`)

| Family | Proxy | Source | From |
|---|---|---|---|
| F1 attention | daily page views of the coin's Wikipedia article and of "Cryptocurrency" | Wikimedia (canonical titles via the MediaWiki redirect field) | 2015-07 |
| F2 sentiment and news | Crypto Fear & Greed index; GDELT news tone and raw volume for (bitcoin OR ethereum OR cryptocurrency) | alternative.me; GDELT DOC timelines | 2018-02; 2017-01 |
| F3 implied volatility | Deribit DVOL, 30-day implied vol (BTC; ETH for ETH) | Deribit public API | 2021-03-24 |
| F4 positioning | funding rate; open interest; top-trader and taker long/short ratios | Binance USD-M bulk files, sha256 checked | funding 2020-01; metrics BTC 2020-09, others 2021-12 |

* Targets, the coins' own realised measures and κ come from the frozen crypto panel of the volatility study
  (`research/volforecast`, `panel_crypto.parquet`, sha256 in its manifest).
* Horizons are **1, 7 and 31 days**. The 77-day horizon is dropped: positioning for seven of the eight coins starts
  in 2021-12, too late to train 77-day targets before the window.

## 3. Features (each proxy LAGGED one UTC day: known before the origin's day closes)

The lag is a uniform point-in-time rule. GDELT, Wikimedia and Fear & Greed publish after the day they describe.

* **F1:** a_coin = log(1 + 7-day mean views) − log(1 + 90-day mean views) of the coin's article; a_mkt, the same for
  "Cryptocurrency".
* **F2:**
  * s_lvl = (7-day mean Fear & Greed − 50) / 50;
  * s_chg = 7-day change of Fear & Greed / 50;
  * g_tone = 7-day mean GDELT tone;
  * g_vol = log 7-day mean volume − log 90-day mean volume.
* **F3:**
  * iv = log(DVOL² / 365 / 10⁴), the daily implied variance;
  * vrp = iv − log(rv_m), implied minus realised.
* **F4:**
  * fr = 7-day mean funding rate × 1,000, and |fr|;
  * doi = log open interest(t) − log open interest(t − 7);
  * ls = log 7-day mean top-trader long/short ratio;
  * tk = log 7-day mean taker buy/sell volume ratio.
* **F5:** all of the above.

A row with a missing proxy of a family is not scored for that family's model. The base model is scored on the same
rows (common sample, §5).

## 4. Models (comparisons isolate the proxies: same machinery with and without them)

* **Base B: pooled log-HAR across the eight coins.**
  * Target: log(y_H / H) − m_i(t), with m_i(t) the coin's expanding mean of log realised variance.
  * Regressors: log rv_d, log rv_w (7 days) and log rv_m (30 days), each minus m_i(t), plus a constant.
  * Pooled OLS, expanding window, refit daily from sums accumulated by the date each target closes. Training uses
    targets closed strictly before the origin (the S6 machinery of `models.py`; at least 500 rows).
  * Forecast: H · exp(m + fit + s²/2) · κ_i, with s² the residual variance and κ_i the coin's close-to-close ÷
    realised ratio (`models.kappa`).
* **X_k:** B plus family F_k's features, for k = 1..5.
* **Trees T and T5:** the volatility study's S8 recipe, pooled `HistGradientBoostingRegressor` with gamma loss,
  library defaults, retrained each January. T uses B's inputs; T5 adds every proxy. Missing values are handled
  natively.
* No parameter is tuned. The insanity filter is one-sided (volatility study Amendment 1).

## 5. Samples, tests and verdicts

| | Window |
|---|---|
| Development (open; implementation checks only) | 2021-03-24 – 2021-12-31 |
| **Out of sample (one locked read)** | **2022-01-01 – 2026-11-27** |

* **Earlier reads of the window.** It was read for volatility-forecast hypotheses (DATA_USE row vol-1). These
  hypotheses, the proxies' incremental information, have not been read on it. The entire window is fresh for them;
  2026 is reported as a sub-window too.
* **Loss:** QLIKE on the close-to-close target (`cc`, primary) and on realised variance (`rv`).
* **Panel Diebold–Mariano:** the daily cross-sectional mean loss differential, Newey–West lag max(2H, n^{1/3}).
* **Primary (one test):** X5 against B at H = 7 days, `cc` target, one-sided. **α = 0.10/45**: the programme count
  44, plus this one.
* **Power:** history before the window is too short to estimate the noise of the loss differential with the
  proxies present (positioning exists for BTC only before 2021-12). So the primary is registered **from the outset
  as a precision estimate** (DESIGN_RULES rule 6). Verdicts:
  * **supported** if p ≤ α and the gain is > 0;
  * **rejected** if the 90% upper bound of the gain is below 1% of B's mean QLIKE;
  * **inconclusive** otherwise.
* **Secondary (measurement):**
  * every X_k against B, and T5 against T, for each horizon and target, with Holm within each horizon × target
    family;
  * the 2026 sub-window;
  * the coefficients of X5 at the end of the window (signs, descriptive);
  * a 90% Model Confidence Set over {B, X1..X5, T, T5}.

## 6. Guard and lock

`sent_eval.py read` refuses unless all of these hold:
* this file, the code and `DEV_SENT.json` are committed and unchanged since the development stamp;
* the proxy files match `SENT_MANIFEST.json`;
* the crypto panel matches the volatility study's manifest;
* the tests pass;
* no `READ_SENT.lock` exists locally, in HEAD or on the remote.

It commits and pushes the lock and a DATA_USE row before computing.

## 7. Not claimed

* Crypto only; no trading.
* Proxies are public and widely watched; no novelty is claimed.
* The uniform one-day lag may understate what a same-day proxy could add; it is chosen for point-in-time safety.
* In-project work only; not an outside review.
