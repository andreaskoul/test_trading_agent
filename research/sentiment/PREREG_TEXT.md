# Does headline-text sentiment improve crypto volatility forecasts? — pre-registration (2026-11-29)

Committed before any text feature is joined to a target. Owner, 2026-11-29: "Test the text based sentiment
scores" (after the proxy read, `RESULT_SENT.md`). Research only: crypto is not traded (rule 17); nothing under
`fund/` changes.

## 1. Question, and what it is not

**Question.** For the eight coins of the volatility study, does the sentiment of the day's crypto headlines, scored
by the three free local models chosen in `BENCH_RESULT.md`, lower the out-of-sample loss of a variance forecast built
on the coins' own realised variance?

**Not tested here:**
* **Stocks.** The fund's own headline archive (`apollonas/fund-news-archive`, Finnhub) starts 2026-07-30. Four months
  of the live window cannot carry a historical test. A stock text study waits for that record.
* Returns, direction, or any trading rule.
* Embedding geometry (clusters, dispersion). That is a separate, later family; this study scores sentiment only.

## 2. Data (free, frozen at first use; `text_score.py`, `TEXT_MANIFEST.json`)

| Archive | Content | Rows | Use |
|---|---|---|---|
| A: CryptoCompare news feed (published as `maryamfakhari/crypto-news-coindesk-2020-2025`, CC-BY-NC-4.0) | ~60 crypto outlets aggregated by CryptoCompare; title, `published_on` (UTC), source | 229,172; 2019-10-29 – 2025-02-01 | primary |
| B: Yahoo Finance bitcoin news (`edaschau/bitcoin_news`, `BTC_match_title.csv`, openrail) | Yahoo Finance articles whose title matches BTC/bitcoin/crypto; `time_unix` (UTC) | 30,626; 2011 – 2025-06 | replication |

Facts checked before this plan (inspection only, no target touched):
* **Archive A, despite its name, is a multi-source feed.** It has 31–62 outlets a year; CoinDesk itself is 5,906
  rows. Every UTC day of 2020–2024 has at least 6 headlines (median 56).
* **Archive A's volume rises about tenfold** (~900 a month in 2020, ~11,000 in 2024), and its outlet mix changes:
  coinotag appears in 2023 and is the largest source in 2024. Raw counts and raw score levels therefore drift
  mechanically, so §3 uses only abnormal values (relative to the trailing 90 days).
* **Timestamps.** A's `published_on` and B's `time_unix` are UTC publication times. Neither archive records when a
  headline first became visible to a reader. A's `last_update` (2024-12 – 2025-02) is the scrape date and is unused.
* **Selection.** Both archives were scraped in 2024–2025. Articles deleted before the scrape are missing
  (survivorship). This cannot be repaired here and is disclosed.

Hashes (sha256 of the files as downloaded 2026-11-29):
* A `cryptocompare.csv`: d17b24d672c6e343ce43e267c2ab5c37438edbb88004d8548e626ba28bd2339c
* B `yahoo_btc_title.csv`: 1a44a24fcec107b2601ed226ca6053ed9e9ca8cba101418e24ba7e5c3457ff49

## 3. Scores and features

**Text unit:** the headline (title) only. That is the short-text form the scorers were benchmarked on. Within each
archive, a title repeated on the same UTC day (syndication) counts once. Empty titles are dropped.

**Scorers** (registered in `BENCH_RESULT.md`, no tuning; each gives P(bearish), P(neutral), P(bullish)):
* **CB:** ElKulako/cryptobert, the crypto pick.
* **FT:** yiyanghkust/finbert-tone, the second scalar proxy.
* **FL:** the FinLang/finance-embeddings-investopedia embedding plus the standardised logistic probe of the
  benchmark, refitted with the benchmark's recipe on twitter-financial-news-sentiment train (C = 1, seed 20261128).

All three run locally (Apple MPS, `requirements-nlp4.txt`, transformers 4.46), truncation 128 tokens.

**Daily series**, per archive, per UTC day d, over the headlines published in [d 00:00, d + 1 00:00):
* bear_s(d) = the mean P(bearish) under scorer s;
* bull_s(d) = the mean P(bullish);
* n(d) = the number of headlines.

**Features (abnormal values; the 90-day reference uses days d − 90 .. d − 1 only, at least 60 of them):**
* bear1_s = bear_s(d) − mean(bear_s over d − 90 .. d − 1)
* bull1_s = bull_s(d) − mean(bull_s over d − 90 .. d − 1)
* vol1 = log(1 + n(d)) − mean(log(1 + n) over d − 90 .. d − 1)

A day with no headline has missing features; its rows are not scored (common sample, §5).

**Timing.** The volatility panel's origin is UTC day t: its regressors use day t's bars and its target covers days
t + 1 .. t + H (`features.forward_target`). Headlines published within day t are therefore known at the origin.
* **Registered timing (lag 0):** features of day d = t enter the origin t. This is point-in-time only if the
  archive timestamps are true publication times (§2).
* **Lag 1 (secondary):** features of day t − 1, the uniform rule of the proxy study. It is safe even if a
  timestamp is early by up to a day.

The features are market-wide: the same values enter all eight coins.

**Families:**
* Q1 = {bear1_CB, bull1_CB}
* Q2 = {bear1_FT, bull1_FT}
* Q3 = {bear1_FL, bull1_FL}
* Q4 = {vol1}
* Q5 = all seven.

## 4. Models (same machinery with and without text)

* **Base B:** the pooled log-HAR of `PREREG_SENT.md` §4 (`sent_models.pooled_loghar`), unchanged, with κ.
  * **Trained on the text rows only.** B gets an all-zero indicator column that is missing wherever Q5 is missing.
    Its training and forecast rows are then exactly those of the text models; the zero column has coefficient 0
    (the solver's 1e-9 ridge).
  * The only difference between B and Y_k is therefore the text features, not a longer training history.
* **Y_k:** B plus family Q_k, k = 1..5.
* **B_full:** the base trained on all history (as in the proxy study). Reported only.
* No tree models. The proxy study found trees with all proxies worse, and seven features do not need them.
* No parameter is tuned. The one-sided insanity filter applies.

## 5. Samples, tests and verdicts

| | Window |
|---|---|
| Development (open; implementation checks only) | 2020-07-01 – 2021-12-31 |
| **Out of sample (one locked read)** | **2022-01-01 – 2024-12-31** (target closed by 2024-12-31; archive A ends 2025-02) |

* **Earlier reads of the window.** It was read for volatility-forecast hypotheses (DATA_USE vol-1) and for proxy
  features (sent-1). These hypotheses, the incremental information of headline-text sentiment, have not been read
  on it.
* **Scorer hindsight.** CryptoBERT was trained on crypto social-media posts up to about 2022, and the FinLang probe
  on 2022-era financial tweets. They overlap the start of the window. Their labels are bullish/bearish sentiment,
  not volatility, so the leakage path is indirect. It is disclosed, not removed.
* **Loss:** QLIKE on realised variance (`rv`) and on the close-to-close target (`cc`).
* **Panel Diebold–Mariano:** the daily cross-sectional mean loss differential, Newey–West lag max(2H, n^{1/3})
  (`sent_eval.pair_stats`).
* **Horizons:** 1, 7 and 31 days.
* **Primary (one test): Y1 (CryptoBERT) against B at H = 1 day, `rv` target, lag 0, archive A; one-sided.**
  * The news effect on volatility is expected to be short-lived, so H = 1.
  * `rv` measures the next day's variance with far less noise than one squared close-to-close return.
  * **α = 0.10/46**: the programme count 45, plus this one.
* **Power:** the development window is short and the text features are new. So the primary is registered **as a
  precision estimate** (DESIGN_RULES rule 6). Verdicts:
  * **supported** if p ≤ α and the gain is > 0;
  * **rejected** if the 90% upper bound of the gain is below 1% of B's mean QLIKE;
  * **inconclusive** otherwise.
* **Secondary (measurement).** Holm applies within each horizon × target × timing × archive family.
  * Every Y_k against B, at each horizon, on both targets, at lag 0 and lag 1, on archive A.
  * The same on archive B (replication), where its daily coverage allows. Days without a headline drop out.
  * Y1 against B by year (2022, 2023, 2024), because archive A's composition changes.
  * The coefficients of Y1 and Y5 at the end of the window (signs, descriptive).
  * B_full against B: the cost of the shorter training history.

## 6. Guard and lock

`text_eval.py read` refuses unless all of these hold:
* this file, the code and `DEV_TEXT.json` are committed and unchanged since the development stamp;
* the raw archives, the score files and the panel match `TEXT_MANIFEST.json`;
* the crypto panel matches the volatility study's manifest;
* `test_text.py` passes;
* no `READ_TEXT.lock` exists locally, in HEAD or on the remote.

It commits and pushes the lock and a DATA_USE row before computing.

## 7. Not claimed

* Crypto only; no trading.
* Headline sentiment is a long-studied idea; no novelty is claimed.
* The timestamps and the archives' completeness are the publishers' and the scrapers'. They are not verified
  against a point-in-time feed.
* In-project work only; not an outside review.
