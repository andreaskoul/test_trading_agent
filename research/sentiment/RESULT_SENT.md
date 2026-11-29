# Crypto sentiment, attention, implied-vol and positioning proxies as volatility features — out-of-sample result (2026-11-29)

* Record: `RESULT_SENT.json`. Plan: `PREREG_SENT.md`.
* Lock `READ_SENT.lock`: commit b2517c2, pushed before any out-of-sample number existed.
* Window: 2022-01-01 – 2026-11-27, 8 coins.
* Every number is copied from `RESULT_SENT.json`, except the section marked post-read.

## Primary (registered; precision estimate): all proxies X5 against the base B, H = 7 days, close-to-close

**Verdict: rejected.**

| Measure | Value |
|---|---|
| QLIKE ratio X5 / B | **1.053**: the proxies make the forecast 5% worse |
| Gain | −0.0249 (t −1.67, one-sided p 0.95; 10,208 coin-days) |
| 90% upper bound of the gain | −0.0004, below the 1% bar (0.0047) |

## Secondary (measurement; Holm within each horizon × target)

QLIKE ratio against the base, close-to-close target (t in brackets):

| Horizon | Attention | Sentiment + news | Implied vol | Positioning | All (X5) | Trees + all vs trees |
|---|---|---|---|---|---|---|
| 1 day | 1.002 (−2.33) | 0.999 (+0.43) | 1.005 (−1.63) | 1.003 (−0.90) | 1.009 (−2.27) | 0.979 (+1.44) |
| 7 days | 1.014 (−1.81) | 1.001 (−0.05) | 1.007 (−0.70) | 1.004 (−0.18) | 1.053 (−1.67) | 1.115 (−2.19) |
| 31 days | 1.015 (−1.01) | 1.027 (−0.60) | 1.025 (−0.74) | 0.995 (+0.09) | 1.101 (−1.22) | 1.048 (−0.75) |

* **No family improves the forecast** at any horizon, on either target. The nearest to a gain, trees + all at 1 day
  (0.979; 0.938 on realised variance), is not significant (Holm 0.45 and 0.68).
* **Combining all proxies is significantly worse** on the realised-variance target: X5/B 1.054 at 1 day (Holm
  0.00), 1.149 at 7 days (Holm 0.03), 1.257 at 31 days (Holm 0.05). Reading: thirteen noisy regressors overfit a
  pooled model.
* **The base B is in the 90% Model Confidence Set at every horizon and on both targets.**
* The 2026 sub-window agrees. No family has a positive t at 1 or 7 days, except positioning at 7 days (+0.2).

## Post-read diagnostic (descriptive; `diag_dvol_postread.py`)

Implied vol on the two coins whose **own** DVOL enters, out of sample, X3/B:

| | 1 day, close-to-close | 1 day, RV | 7 days, close-to-close | 7 days, RV |
|---|---|---|---|---|
| BTC | 1.000 (t −0.13) | 1.017 (−1.29) | 0.987 (+0.83) | 1.000 (−0.01) |
| ETH | 0.998 (+1.97) | 1.005 (−0.47) | 0.993 (+1.19) | 0.995 (+0.33) |

Even with its own implied volatility, the forecast gains at most about 1% (not corrected for multiplicity). Reading:
in crypto, DVOL largely restates recent realised variance, which the HAR already holds.

## What this means

The coins' own realised variance, the 1/7/30-day HAR, carries the forecastable information in these proxies. None
of the following adds measurable value beyond it, 2022–2026, at one-day lag:
* public attention (Wikipedia);
* market sentiment (Fear & Greed);
* news tone and volume (GDELT);
* implied volatility (DVOL);
* futures positioning (funding, open interest, long/short).

That is consistent with the volatility study: at these horizons the realised measures are close to the ceiling of
what free data gives.

## Not claimed

* **The one-day lag** (point-in-time safety) may hide a same-day effect, for example a news spike within the day.
* **The text proxies** (headline sentiment from FinLang, CryptoBERT, FinBERT-tone) are untested. Their record started
  on 2026-11-28 with the collector.
* **Crypto only;** not traded (rule 17).
* **The window was read before** for volatility-forecast hypotheses (DATA_USE vol-1); these hypotheses were new on it.
* **Not reviewed outside the project.** This is an in-project reading only.
