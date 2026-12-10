# Data-use ledger

Append-only. One row per read of a data window by a hypothesis or a family. Before any locked read, its row is added
with the lock file. After the read, the result's path is added to that row. The purpose:

* to know, for any window, how many hypotheses have looked at it;
* to keep a "fresh" window fresh.

The ledger was started on 2026-10-30 with Family E (PREREG_family_E.md), backfilled from the records below. Counts
are hypotheses whose statistic was computed. Tests that could not be built (p = 1 by rule) are not counted.

## Reads to date

| # | window | universe | family / hypotheses | n read | kind | date | record |
|---|---|---|---|---|---|---|---|
| 1 | 2012–2021 | S&P 500 point in time; S&P 400 current | Family H fit (H1, H3a, H3b, H4, H5) | 5 | fit, open | 2026-10-2x | `p8/fit_results.md`, `p8/DRY_FIT.lock` |
| 2 | 2012–2021 | S&P 500 point in time; S&P 400 current | earnings decay (SUE and CAR, h = 1…120), descriptive | 2 | fit, open | 2026-10-2x | `p8/decay_earnings.md` |
| 3 | 2012–2021 | S&P 500 members (survivors, yfinance) | technicals: gap levels, follow-through settings (27 tried) | — | fit, open | 2026-10-07/08 | `technicals_backtest.md` |
| 4 | 2022–2025 | S&P 500 members (survivors) | technicals pre-registration 1 (levels) and 2 (5 follow-through variables) | 6 | holdout, once | 2026-10-07/08 | `technicals_backtest.md` |
| 5 | 2022–2025 | 31-name panel | quant trials (news embeddings), 3 candidates | 3 | holdout, once | 2026-10-16 | `quant_trials/CONFIRM.md`, `DECISION.md` |
| 6 | 2013–2025 (incl. 2022–25) | S&P 500 | refit five-factor model | 1 | one read | 2026-10-2x | `quant_trials/SP500.md` |
| 7 | 2013–2025 (incl. 2022–25) | S&P 500 | transformers: 4 models × 3 horizons | 12 | one read | 2026-10-2x | `quant_trials/SP500_TRANSFORMERS.md` |
| 8 | 2013–2025 (incl. 2022–25) | S&P 500 | Timestral, zero-shot, 3 horizons | 3 | one read | 2026-10-2x | `quant_trials/SP500_TIMESTRAL.md` |
| 9 | 2022–2025 | S&P 500 point in time + S&P 400 current | Family H validation (H1, H3a, H3b, H4, H5 per universe; H4 shared) | 9 | locked | 2026-10-27 | `p8/VALIDATION_READ.lock` |
| 10 | 2026-01 – 2026-09 | S&P 400 current | Family H sealed: H1 | 1 | locked | 2026-10-27 | `p8/SEALED_READ.lock` |
| 11 | 2026-10-07 → | live | Protocols 6, 7 and 7B forward records | — | live | ongoing | `fund-data` |
| 12 | 2026 Q3 season → | S&P 500 + 400 | R5 forward predictions (read after ≥ 2 seasons) | — | forward | ongoing | `research-data`, PREREG_thesis_tree §5 |

**Running count of hypotheses read on 2022–2025: 34, then 36 after Family E's validation read.** That is rows 4–9, counting the overlapping 2013–2025 reads.
Family E reports the Bonferroni p over this count plus its own reads as a diagnostic.

## Data defect affecting rows 1, 2, 9 and 10 (found 2026-10-31)

SEC acceptance times in the P8 cache were read as Eastern time, but SEC's bulk file mixes UTC encodings. 21.5% of
earnings events (2016–2025) had their report session recorded one trading day late. Family H's reads are spent and
not re-run. See `p8/DATA_DEFECT_2026-10-31.md`. Family E uses SEC's live-API times (PREREG_family_E.md Amendment 1).

## Family E (pending; PREREG_family_E.md)

| # | window | universe | hypotheses | kind | lock | result |
|---|---|---|---|---|---|---|
| E-fit | 2016–2021 | S&P 500 point in time | E1 and E2 cell selection; E3 pipeline check on 8-K soft events | fit, open (2026-10-31) | — | `p8/E_DRY_FIT.json`, `.md`: E1 chosen t0+1, h 10; E2 chosen h 10. The Finnhub fit window is still pending |
| E-val | 2022–2025 | S&P 500 point in time | E1, E2 (m = 2) | locked (2026-10-31, commit 8409c3b) | `p8/E_VALIDATION.lock` | `p8/E_VALIDATION.md`: **neither passes**. E1: IC 0.025, p 0.24, net −19 bp at the stress cost. E2: p 0.18, n 221. No sealed read follows |
| E-soft | 8-K 2022–2025 + Finnhub 2026-05 – 2026-10 | S&P 500 | E3 / rule A | locked | `p8/E_SOFT_READ.lock` | pending |
| E-sealed | 2026-01 – 2026-09 | S&P 500 point in time | E1 and E2 survivors | locked | `p8/E_SEALED.lock` | **not run: no survivor** |
| E-soft-fit | Finnhub 2025-11 – 2026-04 | S&P 500 (today's list) | E3 pipeline check | fit, open (2026-11-01) | — | `p8/E_SOFT_CHECK.md`: 444 soft shocks, mean −29.5 bp, t −1.06 (descriptive). Holdout labels exist; no holdout return joined |
| E-soft (result) | 8-K 2022–2025 + Finnhub 2026-05 – 2026-10 | S&P 500 | E3 / rule A | locked (2026-11-01T18:42:56Z, commit d6a4059) | `p8/E_SOFT_READ.lock` | `p8/E_SOFT_READ.md`: **STOP**. Pooled +11.4 bp, p 0.0895 against 4 bp (return leg passes); desk agreement 7/12 = 58% < 60%. Post-read diagnostics in `p8/E_SOFT_DIAG.md`: all E3 rows +3.7 ± 4.1 bp gross, about zero net |
| hard-news precision | 8-K 2.02 and hard items 2016–2025; Finnhub hard 2025-11 – 2026-10 | S&P 500 | hard news at the fund's entry (precision estimate, DESIGN_RULES rule 6; N unchanged) | locked (2026-11-02T13:36:51Z, commit b4ff0dc) | `p8/HARD_NEWS.lock` | `p8/HARD_NEWS.md`: **MEASURE**. Pooled H 10 +3.8 bp [−8.0, +15.5]; earnings +5.1 [−4.0, +14.1], n 15,438; tail 16–20 −4.5 [−11.4, +2.5] |

## Crypto news (`crypto_news/PREREG_crypto_news.md`; rows added 2026-12-08, after both reads)

Added late: neither row was written with its lock, as this ledger requires. The ledger copy on branch
`research/volforecast-20261128` also holds rows vol-1, sent-1, text-1, bench-text and clust-2, which are not on this
branch. The two copies are to be combined when they are merged.

| # | window | universe | hypotheses | kind | lock | result |
|---|---|---|---|---|---|---|
| cn-1 | 2022-01-01 – 2024-12-31 | BTCUSDT, ETHUSDT (Binance spot, 1 min); CryptoCompare, CryptoVision and CryptoPanic headlines | primary A4 family, 28 cells (decides; survivors to a sealed 2025 read); registered table, 16 cells (record); 8 secondary families, 144 tests (measurement) | locked (lock commit a0b45dd9, 2026-12-06; code 8501731c); counts in N (28, its primary cells) | `crypto_news/LOCK.json` | `crypto_news/READ_validation.md`, `RESULTS_lock1.md`: **no primary cell passes** (smallest Holm p 0.117); no secondary cell meets all its conditions. No sealed read follows |
| cn-2 | 2022-01-01 – 2024-12-31 | as cn-1; M+ adds Binance USD-M futures metrics and funding | lock 2 (PREREG A6 §4): 7 secondary families, 124 tests (measurement only: no sealed read; N unchanged, as for the hard-news row) | locked (lock commit b4fb6957, 2026-12-07; code 4f319393) | `crypto_news/LOCK2_A10.json` | `crypto_news/READ2_validation.md`, `RESULTS_lock2.md`: **news: 0 of 116 cells with Holm p ≤ 0.05**. M+ against M: 8 of 8 with Holm p ≤ 0.05, 4 meet every condition; on the same rows, always long earns most of their trading result |
| nb-1 | 2022-01-01 – 2024-12-31 | BTCUSDT, ETHUSDT (Binance spot, 1 min); the cn-1 headline sets | news-state buckets, R3 (BTC+ETH pooled, annual expanding refit): primary BTC arm C, 4 algorithms × 3 windows × {return, volatility} (24, decide; survivors to a 2025 read only with the owner's sign-off); 6 secondary families (measurement) | locked (2026-12-08; code cd7e7396; lock commit: the one adding LOCK.json); counts in N (24, its primary cells; N = 95) | `news_buckets/LOCK.json` | `news_buckets/READ_BUCKETS.md`: **no primary cell passes**; read commit de274217. Gate failed on the pre-registered integrity rule: the last development row of each window gained its targets in the build through 2024 (missing in the 2020–21 build; every other development row equal to ≤ 5e-15). Closest: PLS 1h volatility, Holm p 0.0001 ≤ α, but the market-only arm is higher (+0.0027 vs +0.0026) and power 0.13. The only powered cell (SupCon 1h volatility, P 0.78) has μ −0.0014, p 0.74. The 52-week placebo matches or beats the real news in the volatility cells. No 2025 read follows |
| ne-1 | 2020-04-01 – 2021-12-31 (open development window; 2020-Q1 dry run) | BTCUSDT, ETHUSDT (Binance spot, 1 min); the cn-1 headline sets at publication time | minute-scale price reaction around isolated headlines: one deciding quantity (BTC *other* headlines, abnormal activity in minutes 0–14), descriptive families | descriptive, open window (lock 2026-12-09); **N unchanged** (no hypothesis admitted for trading) | `news_events/LOCK.json` | `news_events/EVENTS.md`, `RESULTS.md`: **no reaction**. BTC *other*, minutes 0–14: −0.007 σ [−0.038, +0.026] (1,259 events); pipeline check passes. Nothing before publication, no continuation, no tradable direction; ETH and price reports the same. Post-hoc: a minute-0 blip comes from top-of-hour timestamps. Short-memory redesign and altcoin study dropped (plan §8) |
| hq-1 | 2020-01-01 – 2024-12-31 headline **titles only** (no prices) | the four archives' kept headlines | headline-quality filter: informative (event) vs price reports, analysis, roundups, promotion, data | data preparation; **N unchanged**, no window read (2026-12-09) | `headline_quality/PREREG_headline_quality.md` | `headline_quality/FIT.md`: held-out contract **PASS** (precision 0.897, recall 0.673, M share 0.026; 200 titles, AI-labelled). `APPLY.md`: 430,736 titles scored once and frozen; 20–29% of kept headlines per year are informative; coverage complete. `INSPECT.md`: 55/60 keeps and 32/40 removals agree with the reader |
| ne-2 | 2020-04-01 – 2021-12-31 (open window, already read by ne-1; 2020-Q1 dry run) | BTCUSDT, ETHUSDT (Binance spot, 1 min); hq-1 informative headlines | ne-1 design on informative headlines only (owner request 2026-12-09): BTC informative Q15, descriptive families | descriptive, open window (lock 2026-12-09); **N unchanged** | `news_events_clean/LOCK.json` | `news_events_clean/EVENTS.md`, `RESULTS.md`: **no reaction**. BTC informative, minutes 0–14: +0.011 σ [−0.054, +0.082] (306 events); informative − removed +0.004 [−0.068, +0.078]; pipeline check passes. The minute-0 blip is again top-of-hour stamps (off-hour Q15 −0.062 [−0.114, −0.010]) |
| hq-coins | 2020-01-01 – 2024-12-31 headline **titles and archive coin tags only** (no prices) | the four archives' kept headlines | H1 §1: informative headlines identified for every coin (BTC, ETH, the 90 Binance altcoins, other tickers ≥ 100 headlines) | identification; **N unchanged**, no window read (2026-12-09) | `headline_quality/PLAN_H1_reruns.md` | `headline_quality/COINS.md`: 343,114 kept headlines, 79,358 informative; 198 coins counted; BTC 41,722 informative of 212,129 tagged, ETH 30,274 of 133,402, SOL 6,862 of 28,692 |
| nb-1h | none (development window 2020-04 – 2021-12 only) | BTCUSDT, ETHUSDT; hq-1 informative headlines | nb-1's procedure on informative headlines (H1) | **not locked, not read**: both development passes failed the pre-registered gate (state defined at 91.5–93.4% of decision times, < 99%; C3); N unchanged | `news_buckets_hq/DEV_BUCKETS.json`, `DEV_POOLED.json` | stopped at the development gate; no 2022–24 data read |
| cn-1h | 2022-01-01 – 2024-12-31 (the fourth read of this window for these targets) | BTCUSDT, ETHUSDT (Binance spot, 1 min); hq-1 informative headlines of the cn-1 sets | cn-1's design rerun on informative headlines (H1, owner request 2026-12-09): primary A4 family 28 cells, registered table 16, 8 secondary families; all development choices frozen | locked (lock commit: the one adding LOCK_hq.json, 2026-12-09); **N unchanged (95)**: no primary cell has rule-3 power ≥ 0.5 at N* = 147 (largest 0.119; `headline_quality/POWER_H1.md`), so every cell is measurement only (C2) | `crypto_news_hq/LOCK_hq.json` | no primary cell passes (smallest Holm p 0.169; gain < 0 in 21 of 28); no secondary cell meets all conditions; S3 1h A1 ridge repeats cn-1 (Holm p 0.0000, fails sign after costs); `crypto_news_hq/RESULTS_cn1h.md` |
| cn-2h | 2022-01-01 – 2024-12-31 (the fifth read of this window for these targets) | as cn-2, on hq-1 informative headlines of the cn-2 sets (union L15/L60/W30, subsets noCC and CV); M+ unchanged | cn-2's lock-2 design rerun on informative headlines (H1): 7 families, 124 tests; all development choices frozen; gate per A9, A10 and C6 | locked (lock commit: the second one adding LOCK2_hq.json, 2026-12-10; code bc354de6. The first lock, code 3bd7eaba, was refused at its lock check before any data was read and is kept as `LOCK2_hq_1_refused.json`; C7); **measurement only, N unchanged (95)**, as cn-2 | `crypto_news_hq/LOCK2_hq.json` | Gate passed. No news cell at Holm p ≤ 0.05 (0 of 116; cn-2: 0 of 116). Gain negative in 104 of 116 news cells (cn-2: 91). Smallest Holm p 0.292 (MPplus 4h L30:A2:umap10 trees). MPvsM identical to cn-2 (8 of 8). `crypto_news_hq/RESULTS_cn2h.md` |
| xa-1 | 2022-01-01 – 2024-12-31 (first read of the altcoin panel; the BTC/ETH hours of this window were read by cn-1, cn-2, nb-1, cn-1h and cn-2h) | Binance spot 1 min, 91 symbols (BTC, ETH and 89 altcoins; WBTC excluded); top 30 by median daily quote volume each month, point in time; hq-1 informative headlines with archive coin tags | cross-asset state buckets (B) and a deep cross-asset network (D): 10 primary cells (D-vol-1/4/24, B-vol-1/4/24, D-ret-4/24, B-ret-4/24; Holm over the ten; bar 0.10/105); 7 secondary families (measurement only) | locked (2026-12-10; code ae08d780; lock commit: the one adding LOCK.json); counts in N: its 2 confirmatory cells (D-vol-1, B-vol-24; power ≥ 0.5), so N = 97; the other 8 are precision estimates (DESIGN_RULES §6) | `xasset/LOCK.json` | pending |
