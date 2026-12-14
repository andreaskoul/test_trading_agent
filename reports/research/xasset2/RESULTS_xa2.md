# xa-2 results: the locked 2025–26 read

Read by `research/xasset2/read2.py test` under `LOCK.json` (code a196a52885f9); the read committed its own records (`READ2_test.json`, `READ2_test.md`, commit 7a919078). This note and the results page's data files (`page/*.json`) are written by `results2.py`: every number is formatted from a named field of the read record (development values from `DEV2.json`, power from `LOCK.json`), and the prose is checked against those fields before anything is written. Quality gate: **passed**.

## Run history

* The first attempt was killed (exit 137, SIGKILL; most likely out of memory: the container has about 16 GB and had no swap) before it logged its first refit. A 12 GB swap file was added (machine setup, not study code; removed after the read). The read was started again with the same locked code and fitted all 8 refits: the refit cache folder was created by the second attempt, so no refit came from the first, and nothing was chosen between the attempts.
* The record's run time, 20,429 s, is the second attempt's.

## Decisions (PREREG §7.2–7.3; Holm over the fifteen; bar p ≤ 0.000893, z 3.124)

**No cell passes, and none could:** no cell reached the power gate's P ≥ 0.5 (largest 0.100, P-vol-24), so all fifteen are precision estimates under xa-1's rules (its §7.3, A2 item 11 for B-ret, A7 item 4 for the N cells). N stays 97. The smallest Holm p is 0.2771 (P-vol-4).

| cell | statistic [95% interval] | t | Holm p | rule |
|---|---|---:|---:|---|
| P-vol-1 | 0.0553 [-0.0283, 0.139] | 1.30 | 1 | measurement only |
| P-vol-4 | 0.0169 [0.00102, 0.0327] | 2.09 | 0.277 | propose a powered read on new data |
| P-vol-24 | -0.0354 [-0.0766, 0.00591] | -1.68 | 1 | measurement only |
| B-vol-1 | 0.00511 [-0.00299, 0.0132] | 1.24 | 1 | measurement only |
| B-vol-4 | 0.000439 [-0.00278, 0.00366] | 0.27 | 1 | measurement only |
| B-vol-24 | -0.0103 [-0.0322, 0.0116] | -0.92 | 1 | measurement only |
| P-ret-4 | -0.000314 [-0.000599, -3.01e-05] | -2.17 | 1 | stop |
| P-ret-24 | 0.000707 [-0.000961, 0.00238] | 0.83 | 1 | measurement only |
| B-ret-4 | 2.27e-07 [-1.82e-07, 6.35e-07] | 1.09 | 1 | measurement only |
| B-ret-24 | 6.18e-06 [-4.55e-06, 1.69e-05] | 1.13 | 1 | measurement only |
| N-vol-1 | -0.0162 [-0.0342, 0.00175] | -1.77 | 1 | measurement only |
| N-vol-4 | -0.00815 [-0.0142, -0.00208] | -2.63 | 1 | stop |
| N-vol-24 | -0.0146 [-0.0331, 0.00379] | -1.56 | 1 | measurement only |
| N-ret-4 | 0.000285 [-4.33e-05, 0.000614] | 1.70 | 0.622 | propose a powered read on new data |
| N-ret-24 | -0.000458 [-0.00244, 0.00152] | -0.45 | 1 | measurement only |

Each rule was recomputed from the record's fields by this script, independently of `read2.decide`, and agrees.

### Volatility (QLIKE against V0, the pooled HAR-X; positive statistic: better than V0)

* **P-vol-4: propose a powered read.** statistic 0.01687 (t 2.09, one-sided p 0.0185, Holm p 0.277); 95% interval [0.001022, 0.03272]; ratio 0.9541. By year 2025 +0.02935, 2026 +0.00323: most of the gain is in 2025.
* **P-vol-1: measurement only.** statistic 0.05532 (t 1.30, one-sided p 0.0975, Holm p 1); 95% interval [-0.02835, 0.139]; ratio 0.8090. Its standard error is 10.7× the lock's projection (0.00398). The S6 bucket cells partition the hours, and bucket 5, 671 of 16,776 hours (4.0%), carries 82% of the statistic (bucket mean +1.1337). A few extreme hours decide this cell.
* **P-vol-24: measurement only, and reversed.** statistic -0.03536 (t -1.68, one-sided p 0.953, Holm p 1); 95% interval [-0.07663, 0.005914]; ratio 1.0746 (development 0.9318).
* B-vol: ratios 0.9824, 0.9988, 1.0218 at 1, 4 and 24 h; all measurement only.

### Returns (costs 7 bp per side at h_L, 10 bp at h_R; funding not modelled)

* **P-ret-4: stop.** Net -3.14 bp per 4 h period at 7 bp (gross +4.10 bp, turnover 1.04); 95% interval [-5.99, -0.30] bp, wholly below 0. Rank IC 0.0409 (t 12.88).
* **P-ret-24: measurement only.** Net +7.07 bp per day at 7 bp (t 0.83; gross +14.83 bp, turnover 1.11), +3.75 bp at 10 bp. By year at 7 bp: 2025 +13.20 bp, 2026 +0.38 bp. Development (inner 2022–24): +20.93 bp. Rank IC 0.0457 (t 6.25).
* B-ret-4 and B-ret-24: Clark–West t 1.09 and 1.13; R² gain +0.00030 and -0.00014. The timing book at 10 bp beat the EW basket held long (4 h +0.88 bp against -1.97 bp; 24 h +11.95 bp against -11.44 bp), in a window when the basket fell.

### News (D-PN against D-P at covered times)

* **N-vol: news made the volatility forecast worse at every horizon** (ratios 1.0707, 1.0190, 1.0211). N-vol-4: **stop** (statistic -0.008151 (t -2.63, one-sided p 0.996, Holm p 1); 95% interval [-0.01422, -0.002082]).
* **N-ret-4: propose a powered read, but the news book loses money.** The difference of nets is +2.85 bp per covered 4 h period at 7 bp (t 1.70; 2,526 periods) and +4.26 bp at 10 bp (t 2.54). The rule reads the 10 bp bound, which is above 0; the table's interval is at 7 bp and includes 0. D-PN's own net at 10 bp is -4.30 bp: news made a losing book lose less.
* N-ret-24: -4.58 bp per covered day (t -0.45; 421 periods).
* Coverage: 10,104 of 16,776 hours were covered by the news run; none after 2026-05 (the archives' coverage ends; `page/newscov.json` has the months).

### Power for a new read (arithmetic on this record, DESIGN_RULES §3)

A proposal is a read on data after 2026-11. With δ = ½ × this read's estimate and P = 0.5 at the next bar (N* = 98, z 3.084):
* P-vol-4 needs about 146,608 decision hours, **16.7 years**;
* N-ret-4 needs about 33,193 covered 4 h periods (6 a day at full coverage), **15.1 years**, and its news book would still lose money.
Neither proposal can be powered in a useful time.

## Development (inner 2022–24) against the test (2025–26)

| cell | measure | development | test |
|---|---|---:|---:|
| P-vol-1 | QLIKE ratio (below 1: better) | 0.9515 | 0.809 |
| P-vol-4 | QLIKE ratio (below 1: better) | 0.9502 | 0.9541 |
| P-vol-24 | QLIKE ratio (below 1: better) | 0.9318 | 1.0746 |
| B-vol-1 | QLIKE ratio (below 1: better) | 0.9947 | 0.9824 |
| B-vol-4 | QLIKE ratio (below 1: better) | 0.9923 | 0.9988 |
| B-vol-24 | QLIKE ratio (below 1: better) | 0.9956 | 1.0218 |
| P-ret-4 | bp per period, net at 7 bp per side | -0.23 | -3.14 |
| P-ret-24 | bp per period, net at 7 bp per side | 20.93 | 7.07 |
| B-ret-4 | Clark–West t | 0.26 | 1.09 |
| B-ret-24 | Clark–West t | 0.09 | 1.13 |
| N-vol-1 | QLIKE ratio (below 1: better) | 1.0222 | 1.0707 |
| N-vol-4 | QLIKE ratio (below 1: better) | 1.0332 | 1.019 |
| N-vol-24 | QLIKE ratio (below 1: better) | 1.0571 | 1.0211 |
| N-ret-4 | bp per covered period, difference at 7 bp per side | -0.61 | 2.85 |
| N-ret-24 | bp per covered period, difference at 7 bp per side | -10.9 | -4.58 |

## Secondary families (measurement only)

QLIKE statistic of the first model against the second (positive: the first is better).

* **Depth (S1).** D-P against R-gbm: 1 h +0.00078 (t 0.44; ratio 0.9966); 4 h +0.02303 (t 1.11; ratio 0.9385); 24 h +0.03194 (t 1.40; ratio 0.9409). Against R-lin: 1 h +0.05381 (t 1.57; ratio 0.8134); 4 h +0.03185 (t 2.71; ratio 0.9169); 24 h -0.01908 (t -1.78; ratio 1.0389).
* **Cross-coin attention (S2).** D-P against D-PnoX: 1 h +0.00508 (t 1.78; ratio 0.9788); 4 h -0.00027 (t -0.10; ratio 1.0007); 24 h +0.02096 (t 1.67; ratio 0.9604). Books: 4 h -0.00 bp, 24 h -7.90 bp (t -1.57). No |t| reaches 2.
* **Non-linear news map (S3).** D-PN against D-PN-pca: 1 h +0.00434 (t 1.88; ratio 0.9828); 4 h +0.00095 (t 0.94; ratio 0.9974); 24 h -0.05779 (t -1.25; ratio 1.1229).
* **Archive mix (S4, 2025-01-01 – 2025-08-27).** D-PN-noCC against D-P: 1 h -0.00585 (t -5.33; ratio 1.0342); 4 h -0.00880 (t -5.85; ratio 1.0593); 24 h -0.00820 (t -2.02; ratio 1.0629). News without CryptoCompare is also worse than no news.
* **Does volatility pay? (S5).** The EW basket sized by D-P: Sharpe -0.65 (-34.7% a year); by V0: -0.54; held unscaled: -0.59 (-41.8% a year). Sizing by either forecast left the Sharpe ratio negative.
* **Breakdowns (S6).** D-P against V0 for BTC/ETH: 1 h +0.01989 (t 4.24; ratio 0.9337); 4 h +0.02887 (t 7.19; ratio 0.8918); 24 h -0.00311 (t -0.42; ratio 1.0147). Alts: 1 h +0.05785 (t 1.27; ratio 0.7998). By bucket: `page/groups.json`.
* **The 1 h books (S7).** Every model's book loses at 7 bp (D-P -4.48 bp (t -13.00; IC 0.0375); R-lin -5.30 bp (t -14.50; IC 0.0443)), although every rank IC is positive: costs exceed the edge at 1 h.
* **Long history (S8).** D-P against D-P-2020: 1 h -0.00133 (t -0.48; ratio 1.0057); 4 h +0.00716 (t 1.98; ratio 0.9800); 24 h -0.02164 (t -0.88; ratio 1.0446). Books: 4 h -0.60 bp, 24 h -2.39 bp. No |t| reaches 2: training from 2018 rather than 2020 changed nothing measurable.
* **24 h books of every model (S1/S7).** All are positive at 7 bp and none has t ≥ 2: D-P +7.07 bp (t 0.83); D-PN +9.08 bp (t 1.07); ridge +8.43 bp (t 0.91); gbm +8.81 bp (t 0.96); D-PnoX +14.97 bp (t 1.80); D-PN-pca +14.14 bp (t 1.58); D-PN-noCC +15.03 bp (t 1.80); D-P-2020 +9.46 bp (t 1.11).

**Not run.** §7.4 registered an S6 breakdown by archive-mix period (2025-01; 2025-02 – 08-27; 08-28 – 12-03; katelabs 2026-02 – 04). The locked code (`study2.py`) does not compute it, so the record has no such cell. It was not run.

## What this read shows and does not show

* No return edge after costs in 2025–26, from the network or from simpler models. Every model ranks returns (rank IC t > 5 at every horizon), but the 1 h books lose, the 4 h books are near 0 or below, and the 24 h books are small and not significant. The 24 h effect is generic: ridge, trees and every network variant show it.
* The programme's news representations did not help the network: worse volatility forecasts at every horizon, and no profitable news book.
* The volatility gain over V0 at 4 h has a 95% interval above 0, but it is small, not confirmatory, and much smaller in 2026; at 24 h the development gain reversed. These volatility cells are not the first look at this window (vol-1 and sent-1, branch `research/volforecast-20261128`).
* No cell was confirmatory, so this read could not pass anything; it measured. The test months include the tokens of PREREG note N1 (gold tokens, apparent tokenized equities, 币安人生), as the locked rule admits them.
* Funding is not modelled; news coverage ends in 2026-05.
* 2025-01 – 2026-11 is now read for these coins' returns. A further test needs data after 2026-11.
