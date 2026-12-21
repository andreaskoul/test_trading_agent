# xa-1 results: the locked 2022–24 read

Read by `research/xasset/read.py validation` under `LOCK.json` (code ae08d780797a); the read committed its own records (`READ_validation.json`, `READ_validation.md`). The tables are `TABLES_validation.md` (`results.py`). This note is written by `results_note.py`: every number is formatted from a named field of the read record (power from `LOCK.json`), and the prose is checked against those fields before it is written. Quality gate: **passed**.

## Run history

* The container restarted during the read. The first attempt fitted refits 1–9 (2022-01-01 – 2024-01-01) and stopped at the start of refit 10 (2024-04-01); its log is kept on the data disk (`xasset/read_validation_attempt1_container_restart.log`).
* The read was started again with the same locked code. It loaded those nine refits from its cache (keyed by the code's sha256, `read_validation_ae08d780797a`) and fitted refits 10–12. No refit was fitted twice, and nothing was chosen between the attempts.
* The record's run time, 3,654 s, is the second attempt's only.

## Decisions (PREREG §7.2–7.3; Holm over the ten; bar p ≤ 0.000952)

**One cell passes: D-vol-1.** The deep cross-asset network forecasts the next hour's volatility better than V0, the HAR benchmark.
* D-vol-1 (confirmatory; power 0.62 in the lock): statistic 0.01157 (t 3.73, one-sided p 9.68e-05, Holm p 0.000775); 95% interval [0.00549, 0.01766]. QLIKE ratio 0.9576 against V0. By year: 2022 +0.00361, 2023 +0.01138, 2024 +0.01970.
* B-vol-24 (confirmatory; power 0.51) does not pass: statistic 0.00192 (t 1.58, one-sided p 0.0568, Holm p 0.252); 95% interval [-0.00046, 0.00431]; ratio 0.9901, above the 0.99 condition.

The other eight cells are precision estimates; they cannot pass, and xa-1 §7.3 and A2 item 11 assign each a rule:

| cell | statistic, 95% interval | rule |
|---|---|---|
| D-vol-4 | 0.00895 [0.00322, 0.0147] | propose a powered read on new data |
| D-vol-24 | 0.0103 [0.00418, 0.0164] | propose a powered read on new data |
| B-vol-1 | 0.00185 [0.000932, 0.00276] | propose a powered read on new data |
| B-vol-4 | 0.00222 [0.00108, 0.00336] | propose a powered read on new data |
| D-ret-4 | 7.42e-06 [-0.000218, 0.000233] | measurement only |
| D-ret-24 | 0.000897 [-0.000488, 0.00228] | measurement only |
| B-ret-4 | 3.08e-07 [-2.22e-07, 8.37e-07] | measurement only |
| B-ret-24 | 1.66e-05 [-3.22e-06, 3.64e-05] | measurement only |

* D-vol-4 and D-vol-24 have QLIKE ratios 0.9625 and 0.9469. B-vol-1 and B-vol-4 have ratios 0.9932 and 0.9907: their intervals exclude 0, but the gains are below 1%.
* D-ret-24 (E1 at 24 h): rank IC 0.0515; net +8.97 bp per period at 7 bp (gross +13.74 bp, turnover 0.68), +6.92 bp at 10 bp. By year at 7 bp: 2022 +23.15 bp, 2023 +0.73 bp, 2024 +3.04 bp. Its interval includes 0.
* D-ret-4: rank IC 0.0444; net +0.07 bp per period at 7 bp, -2.05 bp at 10 bp.

## Secondary families (measurement only)

QLIKE statistic of the first model against the second (positive: the first is better); `TABLES_validation.md` has every family with Holm p.

* **Depth (S1).** D against R-gbm (gradient-boosted trees): 1 h -0.00377 (t -2.52; ratio 1.0146); 4 h -0.00107 (t -0.57; ratio 1.0047); 24 h +0.00625 (t 2.39; ratio 0.9672). Trees match or beat the network at 1 h and 4 h. D beats R-lin at every horizon (1 h +0.01607 (t 6.67; ratio 0.9421)).
* **News (S2).** D against D-noNews: 1 h -0.00148 (t -1.73; ratio 1.0057); 4 h -0.00153 (t -1.24; ratio 1.0068); 24 h -0.00037 (t -0.20; ratio 1.0020). The E1 book with news minus without: 4 h -1.40 bp, 24 h -7.78 bp per period. The news inputs did not help anywhere.
* **Cross-coin attention (S3).** D against D-noX: 1 h +0.00496 (t 6.76; ratio 0.9814); 4 h +0.00232 (t 3.19; ratio 0.9900); 24 h +0.00266 (t 1.50; ratio 0.9859). The volatility gain over V0 comes partly from reading the other coins.
* **Does the better forecast pay? (S4).** An EW basket held long, sized to a 60% volatility target: with D's forecast Sharpe -0.06 (-3.4% a year); with V0's -0.04; unscaled 0.22 (+16.9%). Sizing by either forecast earned less than not sizing.
* **The 1 h book (S6).** Net at 7 bp: D -3.63 bp, R-gbm -6.03 bp per period, although D's rank IC is 0.0522: costs exceed the edge at 1 h.
* **Coin groups (S7).** Net -14.19 bp per period at 7 bp, -20.78 bp at 10 bp.

## What this read shows and does not show

* It shows a better 1-hour volatility forecast for the 30 Binance coins with the highest median daily quote volume each month (point in time) in 2022–24, at the programme's bar, in every year. A volatility forecast is a risk tool, not profit; S4 shows it did not pay as sizing of a long basket.
* It shows no return edge. No return cell was powered for confirmation; the 24 h book's interval includes 0, and its 2023–24 nets are small.
* xa-1's news inputs were per-coin headline counts and a market PCA-16 of the informative headlines' embeddings (`news.py`). They were not the programme's established representations (A2-umap10 per coin, A3-loose). S2 reads those counts only. xa-2 uses the established representations.
* 2022–24 is now read: by cn-1, cn-2, nb-1, cn-1h and cn-2h for BTC/ETH, and by xa-1 for the altcoin panel. A further test needs new data; xa-2's test window is 2025-01-01 – 2026-11-30.
