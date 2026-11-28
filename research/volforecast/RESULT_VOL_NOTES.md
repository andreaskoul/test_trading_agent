# Out-of-sample read: what it shows (2026-11-28)

The record is `RESULT_VOL.json` / `RESULT_VOL.md`.
* Lock `READ_VOL.lock` was pushed at 2026-11-28T20:24:32Z (commit 6180400), bound to code commit 220965f, before any
  out-of-sample number existed.
* Window: 2022-01-03 – 2026-11-27.
* Primary target: close-to-close (`cc`) residual variance.
* Every number below is copied from `RESULT_VOL.json`, except the section marked post-read diagnostic.

## Primary (registered): stocks, H = 22, equal-weight combination C1 against the fund rule S0

**Verdict: inconclusive — a precision estimate, because the registered power was 0.008, not a test.**

| Measure | Value |
|---|---|
| QLIKE gain | −0.0009 (t −0.12, one-sided p 0.55) |
| 90% upper bound of the gain | 0.011, above the 1% bar of 0.0024, so not rejected |
| Realised ÷ forecast | 0.997 |
| Stop-hit rate | 3.60% against a theory of 3.37% (S0: 4.14%) |

* C1 is as good as the fund rule out of sample, and better calibrated for stops.
* The development gain (C1/S0 = 0.753) came mostly from the 2020 crisis and did not carry over.

## Secondary families (measurement; Holm within each family)

| Class | Short horizons (1–5 sessions; crypto 1–7 days) | Long horizons (22–55; crypto 31–77) |
|---|---|---|
| Stocks | C1 ≈ S0 on `cc` (0.99–1.00). On the RV target, C1 is 4–7% better | C1 ≈ S0 (1.00–1.05) |
| US index ETFs | C1 better: 0.94 / 0.83 on `cc` (t 2.7), 0.71 / 0.69 on RV (t 3.3–4.0) | C1 loses at 55 (1.27; it under-forecasts, realised/forecast 0.74). GJR-GARCH is best (0.78–0.87) |
| Global indices | C1 better: 0.96 / 0.85 (t 2.9–3.3) | No gain. The pooled S6 is best at 55 (0.81) |
| Crypto | C1 better: 0.96 / 0.90 on `cc` (t 2.4–3.1), 0.77 / 0.84 on RV (t 2.8–4.9) | C1 under-forecasts (realised/forecast 0.66–0.74). Log-HAR S5 is best (0.82–0.83) |

* **The dynamically re-weighted combination C3 (fixed share) is the best stock model at every horizon:**
  * H = 1: 0.984, t 4.45, Holm p < 0.001;
  * H = 5: 0.969, t 2.44, Holm p 0.088;
  * H = 22: 0.952, t 1.93, Holm p 0.37.

  At H = 1 and H = 5 it is the only member of the 90% Model Confidence Set. **In the fresh 2026 window it does not
  beat S0** at any horizon (t −0.02 to −2.84). By the end its weights had moved to the boosted trees S8 (55%).
* **On 2026 alone, C1 is worse than S0 for stocks** at every horizon (t −2.1 to −3.3). For ETFs, indices and crypto
  it is better or equal at short horizons.
* **The pooled stock model S6 collapsed out of sample:** 1.69 × S0's QLIKE at H = 22 (t −3.84), against 0.706 in
  development (see the diagnostic below).

**Reading (reasoning).** Dynamic, intraday-based models add value at **short horizons** in every class, as the
literature says. At the **horizons the fund's stops use (median 22 sessions)**, the fund's slow rule is as good as
anything registered, and better calibrated than most. The rule's 252-session floor acts as the mean reversion the
dynamic models lack after a calm stretch.

## Noise (Amendment 2), out of sample

| | Stocks H22 | ETFs H5 | Crypto H7 | Indices H5 |
|---|---|---|---|---|
| Measurement noise, share of the target's variance (median asset) | 5.3% | 1.6% | 10.1% | > 100% (squared returns) |
| C1 Mincer–Zarnowitz R² (median asset) | 6.5% | 21.4% | 8.1% | 17.3% |
| Microstructure share of the fast RV | 5.6% (15 min) | 7.0% (5 min) | 10.7% (5 min) | — |
| Measurement noise predictable (out-of-sample R² vs no change) | 0.39 | 0.27 | 0.31 | — |
| Forecast-noise predictor: rank correlation with \|error\| (90% CI) | **0.18 (0.16–0.21)** | 0.06 (0.02–0.10) | **0.18 (0.14–0.22)** | 0.10 (0.06–0.13) |
| 80% interval score, predicted ÷ constant width | **0.988 (t 2.50)** | 1.006 | **0.968 (t 2.11)** | 1.015 |

* **Predicting forecast noise works modestly for stocks and crypto.** Intervals with a predicted width beat
  constant-width intervals out of sample.
* For stocks the measurement noise of the target (5%) is close to the R² the forecasts reach (6.5%). That is the
  honest ceiling of a single stock's variance forecast.
* Stop-hit rate by predicted-noise quintile (stocks, C1): 4.0%, 3.9%, 3.6%, 3.2%, 3.2%. Stops fire more often when
  predicted noise is *low*, i.e. when the forecast is most confident (reasoning: overconfidence is the risk).

## Post-read diagnostic (descriptive; changes no recorded result): why S6 collapsed

Computed by `diag_s6_postread.py` after the read, on stocks at H = 22:
* Mean QLIKE 0.409 against S0's 0.244.
* S6 ÷ S0 forecast quantiles: 1% 0.18, 10% 0.46, 50% 1.00, 90% 1.98, 99% 5.14.
* The top 5% of rows carry 83% of its excess.
* Rows with S6 above 3 × S0 are 3.05%. Without them S6 is still 0.395 against 0.244.

So the failure is excessive **cross-sectional dispersion** of its forecasts, under- and over-forecasting alike, not
a few outliers. The code is the code that ran in development, where S6 was the best single model (reasoning: its
common slopes on centred EWMAs, fitted mostly through 2020, do not transfer). Recorded as a model finding, not a
defect.

## What this implies for the fund (proposal only; nothing changes)

* **No case for replacing the stop and size volatility σ_d** with any registered model at the fund's horizon. The
  primary is inconclusive, and C1 is no worse while better calibrated for stops (3.6% against S0's 4.1%).
* The two candidates worth a forward shadow, if the owner wants one:
  * **C3** at short horizons, for any intraday or 1–5-day use;
  * the **noise-scaled interval** (predicted forecast uncertainty), as an input to stop widths.

  Either would need its own pre-registration on forward data; both reads here are spent.

## Not claimed

* Indices and crypto are research only (rule 17).
* The stop-hit theory assumes normal increments.
* Out of sample, 2022–2025 had been read before for other hypotheses; 2026 is the only fresh sub-window.
* An in-project reading only; not an outside review.
