# Headline-text sentiment as crypto volatility features — out-of-sample result (2026-11-29)

* Record: `RESULT_TEXT.json`. Plan: `PREREG_TEXT.md`. Dry run and development notes: `DEV_TEXT_NOTES.md`.
* Lock `READ_TEXT.lock`: commit 6b9d009, pushed before any out-of-sample number existed.
* Window: 2022-01-01 – 2024-12-31, 8 coins. Archive A is the CryptoCompare feed (~60 outlets); archive B is Yahoo
  Finance bitcoin news.
* Every number is copied from `RESULT_TEXT.json`, rounded to the digits shown.

## Primary (registered; precision estimate)

The test: CryptoBERT (Y1) against the base B, H = 1 day, realised-variance target, same-day headlines, archive A.

**Verdict: rejected.**

| Measure | Value |
|---|---|
| QLIKE ratio Y1 / B | **1.0015**: CryptoBERT sentiment makes the next-day forecast 0.15% worse |
| Gain | −0.00051 (t −1.82, one-sided p 0.97; 8,760 coin-days) |
| 90% upper bound of the gain | −0.00005, below the 1% bar (0.0035) |

## Secondary (measurement; Holm within each archive × timing × horizon × target)

QLIKE ratio against B, archive A, same-day timing (t in brackets; below 1 = better):

| Horizon, target | CryptoBERT | FinBERT-tone | FinLang probe | News volume | All seven |
|---|---|---|---|---|---|
| 1 day, rv | 1.0015 (−1.82) | 1.0029 (−0.96) | 0.9991 (+0.23) | 0.9940 (+1.68) | 0.9949 (+0.89) |
| 1 day, cc | 1.0007 (−1.58) | 1.0003 (−0.42) | 0.9995 (+0.33) | 0.9977 (+2.03) | 0.9972 (+1.18) |
| 7 days, rv | 1.0039 (−0.96) | 1.0012 (−0.14) | 1.0027 (−0.33) | 0.9999 (+0.03) | 1.0095 (−0.84) |
| 7 days, cc | 1.0020 (−0.76) | 0.9999 (+0.02) | 1.0005 (−0.13) | 0.9984 (+0.62) | 1.0029 (−0.49) |
| 31 days, rv | 0.9910 (+2.02) | 0.9787 (+1.36) | 0.9804 (+1.31) | 1.0016 (−0.29) | 0.9814 (+0.96) |
| 31 days, cc | 0.9913 (+2.49) | 0.9848 (+1.75) | 0.9864 (+1.49) | 0.9956 (+1.67) | 0.9784 (+1.98) |

**No comparison survives Holm in favour of text, in any archive, timing, horizon or target.**
* The smallest adjusted p in favour is 0.06: CryptoBERT at 31 days, cc, archive A. Its gain is 0.9%.
* The only adjusted p ≤ 0.05 is **against** text: FinBERT-tone at 31 days, cc, archive B, one-day timing (1.0029,
  t −2.73, Holm 0.03).

Other observations:
* **At 1 and 7 days, text adds nothing.** Every ratio is within ±0.6% of 1 on archive A, at both timings.
* **At 31 days, a small and unstable gain.**
  * CryptoBERT gains about 1% on archive A, at both timings (t +2.0 to +2.5).
  * Archive B replicates only weakly: 0.997–0.998, t +1.5 to +2.0.
  * By year (archive A, rv), the gain comes from 2024 (0.978, t +3.49). 2022 is 0.992 (t +1.14), and 2023 is
    1.005 (t −1.01).
  * 2024 is also the year archive A's volume and outlet mix changed most (§2 of the plan). One regime is not a stable
    effect.
* **Same-day and one-day timing give the same picture.** Using headlines from day t rather than day t − 1 does not
  reveal a hidden same-day effect.
* **Archive B (Yahoo) replicates the null.** Every ratio is within 0.985–1.006, with no Holm-significant gain.

## Descriptive (end-of-window coefficients; iid t, overstated for overlapping pooled targets)

* **Bullish news, not bearish, carries the weight.** Abnormal bullishness (CryptoBERT, FinLang) has a positive
  coefficient on future log variance at 7 and 31 days (iid t +5 to +10).
  * Crypto volatility rises in rallies as well as in crashes. The "negative news → volatility" asymmetry of
    equities is not what the fit finds here.
* **Abnormal headline volume has a negative coefficient** (iid t −4 to −9): busier news days precede slightly lower
  variance, given the HAR terms.
  * This is in-sample. Out of sample, news volume gains 0.6% at most (1 day, rv, t +1.68, not significant).
* **Training on all history (B_full) is 1% worse than the text-period base at 1 day** (rv, t −3.93). Recent training
  data forecast better. This is incidental to the question.

## What this means

Daily headline sentiment from three free local models does not improve crypto volatility forecasts beyond the coins'
own realised variance (2022–2024).
* This holds at 1–7 days, at same-day or one-day timing, and in two independent headline archives.
* The best case is about 1% at 31 days. It rests on one year and on one archive.

This agrees with the proxy study (`RESULT_SENT.md`). For crypto, at daily frequency and free data, the HAR on
realised variance holds the forecastable information.

## Not claimed

* **Crypto only;** not traded (rule 17). Stocks are untested: the fund's own stock-headline archive starts 2026-07.
* **Headlines only;** article bodies, intraday timing and embedding geometry are untested.
* **The scorers are untuned.** CryptoBERT misreads news headlines (domain mismatch, `DEV_TEXT_NOTES.md`). A model
  fine-tuned on news-to-volatility labels might do better; that would be a new, pre-registered study.
* **The window was read before** for other hypotheses (DATA_USE vol-1, sent-1).
* **Survivorship and timestamps** are the scrapers' (plan §2).
* **Not reviewed outside the project.** This is an in-project reading only.
