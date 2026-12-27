# Register of data windows already read (2026-12-14)

> **Applied 2026-12-14 with the ledger merge** (owner decision: clust-2 counted, E-soft = 1; N = 97). Written by a separate AI session in this project; the coordinating session checked that the five copy-B rows and the PREREG_VOL windows (indices: open development 1995-01-02 – 2021-12-31; crypto: 2019-07-01 – 2021-12-31) are quoted correctly. It is not an outside review. Where this file says "draft" or "nothing applied" below, the merge has since been applied.

Built from both ledger copies (A = `reports/research/DATA_USE.md` on local/elegant-thompson-cqowrb; B = same path on
`research/volforecast-20261128`). Row ids and dates are quoted as the ledger writes them. "Open" means the ledger kind says
"fit, open", "descriptive, open window" or "open development window"; "locked" means the kind or lock column says so. Anything the
ledger does not say is written "not stated". Items marked (outside ledger) come from B's PREREG files, which I read only for
the vol-1 universe; they are not ledger text and are not used in the N count.

Reading a window as "read": the ledger records reads by hypotheses or families. A data window used only as model training is
not a row of its own; where the ledger says "training from ...", that is quoted but is not a registered read.

## 1. US equity market index, S&P 500 constituents, S&P 400

The ledger names no read of a US equity index series before 2012. Its S&P windows are constituent-level (point in time or survivors).
The only row that names an index product is vol-1 ("US index ETFs; 9 indices").

| asset / universe | window (as written) | kind | ledger rows |
|---|---|---|---|
| S&P 500 point in time; S&P 400 current | 2012–2021 | fit, open | 1 (Family H fit), 2 (earnings decay) |
| S&P 500 members (survivors, yfinance) | 2012–2021 | fit, open | 3 (technicals, 27 tried) |
| S&P 500 point in time | 2016–2021 | fit, open (2026-10-31) | E-fit |
| S&P 500 members (survivors) | 2022–2025 | holdout, once | 4 |
| 31-name panel | 2022–2025 | holdout, once | 5 |
| S&P 500 | 2013–2025 (incl. 2022–25) | one read | 6, 7, 8 |
| S&P 500 point in time + S&P 400 current | 2022–2025 | locked | 9 |
| S&P 500 point in time | 2022–2025 | locked (2026-10-31, commit 8409c3b) | E-val |
| S&P 400 current | 2026-01 – 2026-09 | locked | 10 |
| S&P 500 point in time | 2026-01 – 2026-09 | locked, not run: no survivor | E-sealed |
| S&P 500 (today's list) | Finnhub 2025-11 – 2026-04 | fit, open (2026-11-01) | E-soft-fit |
| S&P 500 | 8-K 2022–2025 + Finnhub 2026-05 – 2026-10 | locked (2026-11-01T18:42:56Z, commit d6a4059) | E-soft |
| S&P 500 | 8-K 2.02 and hard items 2016–2025; Finnhub hard 2025-11 – 2026-10 | locked (2026-11-02T13:36:51Z, commit b4ff0dc); precision estimate | hard-news precision |
| S&P 500 point in time; US index ETFs; 9 indices; 8 coins (B) | 2022-01-03 – 2026-11-27 | locked, date "2026-11" | vol-1 |
| live | 2026-10-07 → | live | 11 (Protocols 6, 7 and 7B forward records) |
| S&P 500 + 400 | 2026 Q3 season → | forward | 12 (R5 forward predictions) |

Union of windows read for S&P constituents, from the rows above: 2012 through 2026-11-27 (rows 1-3 start at 2012; vol-1 ends 2026-11-27; E-sealed was not run; rows 11 and 12 are ongoing). Not stated: any S&P read before 2012.

## 2. International equity indices

| asset / universe | window | ledger rows |
|---|---|---|
| "9 indices" (which indices: not stated in the ledger) | 2022-01-03 – 2026-11-27 | vol-1 (B) |

(outside ledger, `research/volforecast/PREREG_VOL.md` on B, section 5 table "Samples": Indices: "Training starts 1985 – 2007", "Development evaluation (open) 1995-01-02 – 2021-12-31", "Out of sample (one locked read) 2022-01-03 – 2026-11-27"; the nine are listed there as S&P 500, Nasdaq-100, Russell 2000, Dow, FTSE 100, DAX, Nikkei 225, Euro Stoxx 50, Hang Seng. The ledger's vol-1 row does not carry the 1995–2021 development window; it is an unregistered open read in the ledger.)

## 3. BTC and ETH (Binance spot, BTCUSDT and ETHUSDT, 1 min)

| window (as written) | kind | ledger rows |
|---|---|---|
| 2020-04-01 – 2021-12-31 | open development window; descriptive, open (2020-Q1 dry run) | ne-1; ne-2 ("already read by ne-1") |
| 2020-04 – 2021-12 | development passes only; "not locked, not read"; "no 2022–24 data read" | nb-1h |
| 2022-01-01 – 2024-12-31 | locked, counts in N | cn-1, nb-1 |
| 2022-01-01 – 2024-12-31 | locked, measurement only | cn-2, cn-1h ("the fourth read of this window for these targets"), cn-2h ("the fifth read") |
| 2022-01-01 – 2024-12-31 | first read of the altcoin panel; "the BTC/ETH hours of this window were read by cn-1, cn-2, nb-1, cn-1h and cn-2h" | xa-1 |
| 2025-01-01 – 2026-11-30 | locked, no confirmatory cell; read 2026-12-12 | xa-2 ("training from 2018-08") |
| 2022-01-03 – 2026-11-27 ("8 coins"; whether BTC and ETH are among them: not stated in the ledger) | locked | vol-1 (B) |
| 2022-01-01 – 2026-11-27 ("8 coins (Binance spot)") | locked | sent-1 (B) |
| 2022-01-01 – 2024-12-31 ("8 coins (Binance spot)") | locked | text-1 (B) |
| 2020-01-01 – 2024-12-31, headline titles and coin tags only, no prices | data preparation; "no window read" | hq-1, hq-coins |

(outside ledger, PREREG_VOL.md on B: crypto "Training starts 2017-08", "Development evaluation (open) 2019-07-01 – 2021-12-31", out of sample "2022-01-01 – 2026-11-27"; the 8 coins are BTC, ETH, BNB, LTC, ADA, XRP, DOGE, SOL.)

Note on xa-2 as written: "vol-1 and sent-1, on branch `research/volforecast-20261128`, read 8 coins' volatility through 2026-11-27; neither ledger shows an earlier read of 2025+ crypto returns".

## 4. Altcoin panel

| asset / universe | window | ledger rows |
|---|---|---|
| Binance spot 1 min, 91 symbols (BTC, ETH and 89 altcoins; WBTC excluded); top 30 by median daily quote volume each month, point in time | 2022-01-01 – 2024-12-31 ("first read of the altcoin panel") | xa-1 |
| Binance spot 1 min; top 30 monthly, point in time from 2018-08, delisted coins included; "training from 2018-08" | 2025-01-01 – 2026-11-30 | xa-2 |
| the 90 Binance altcoins (titles and archive coin tags only, no prices) | 2020-01-01 – 2024-12-31 | hq-coins |
| "8 coins" (which: not stated) | see section 3 | vol-1, sent-1, text-1 |

## 5. News text streams and other text

| stream | window | ledger rows |
|---|---|---|
| CryptoCompare, CryptoVision, CryptoPanic headlines | 2022-01-01 – 2024-12-31 | cn-1, cn-2 (as cn-1), nb-1 ("the cn-1 headline sets"), cn-1h, cn-2h (hq-1 informative subsets) |
| cn-1 headline sets at publication time | 2020-04-01 – 2021-12-31 | ne-1; ne-2 (hq-1 informative) |
| "the four archives' kept headlines", titles only | 2020-01-01 – 2024-12-31 | hq-1 (430,736 titles scored), hq-coins |
| CryptoCompare and Yahoo crypto headlines | 2022-01-01 – 2024-12-31 | text-1 (B) |
| "news representations ... on hq-1 informative headlines" | "News coverage ends 2026-05" within 2025-01-01 – 2026-11-30 | xa-2 |
| 8-K filings; Finnhub news | 8-K 2022–2025; Finnhub 2026-05 – 2026-10 | E-soft |
| 8-K 2.02 and hard items; Finnhub hard | 2016–2025; 2025-11 – 2026-10 | hard-news precision |
| Finnhub | 2025-11 – 2026-04 | E-soft-fit |
| twitter-financial-news topic (6,000 sampled) and sentiment; StockTwits-crypto (6,000) | no dates; "public labelled text, no market data" | bench-text (B), "open, repeated (seen)", 2026-11-28/29 |
| MTEB 20NG subsets 0/3/6/9, Reddit 0–3, StackExchange 0–3 (≤ 6,000 each) | no dates; "no market data" | clust-2 (B), "locked, once (c44aa92)", 2026-11-29 |

## 6. Planned multi-asset read on long history: which read windows overlap

| planned series | already-read windows that overlap (ledger rows) | not stated / no overlap in the ledger |
|---|---|---|
| US equity index, 1927–2026 | S&P windows 2012–2021 (1, 2, 3), 2013–2025 (6, 7, 8), 2016–2021 (E-fit), 2022–2025 (4, 5, 9, E-val), 2026-01 – 2026-09 (10; E-sealed not run), 2022-01-03 – 2026-11-27 (vol-1: "US index ETFs; 9 indices"). So 2012–2026-11-27 is read at constituent level and, for vol-1, at index level from 2022. (outside ledger) The index volatility study also used an open development window 1995-01-02 – 2021-12-31 and training from 1985–2007. | 1927–2011: no ledger row (and 1927–1994 none outside the ledger either, from what I read). Whether the constituent-level S&P rows count as a read of "the index" is for the owner. |
| Government bonds | none | no ledger row names bonds: not stated |
| Commodities | none | not stated |
| Currencies | none | not stated |
| Gold | none | not stated |
| BTC and ETH, 2018–2026 | 2020-04-01 – 2021-12-31 (ne-1, ne-2, nb-1h development); 2022-01-01 – 2024-12-31 (cn-1, cn-2, nb-1, cn-1h, cn-2h, xa-1; also vol-1, sent-1, text-1 if BTC and ETH are among the "8 coins"); 2025-01-01 – 2026-11-30 (xa-2; plus vol-1 and sent-1 through 2026-11-27). Together these cover 2020-04-01 to 2026-11-30 with no gap. xa-2 states "training from 2018-08", so 2018-08 – 2020-03 was used as training, though no row registers it as a read. | 2018-01 – 2018-07: not stated (before xa-2 training start). 2018-08 – 2020-03: no registered read in the ledger; used as "training" per xa-2; (outside ledger) PREREG_VOL crypto training starts 2017-08 and development evaluation 2019-07-01 – 2021-12-31, so this stretch is not fresh either. |

Consequence stated plainly: for BTC/ETH nothing between 2020-04-01 and 2026-11-30 is a fresh window; only 2018-01 – 2020-03 has no registered read, and part of it was used for training.

## 7. Items needing the owner

* vol-1's 9 indices and 8 coins are not enumerated in the ledger; I checked B's PREREG_VOL only to label them above.
* The ledger records vol-1 with its out-of-sample window only; the open development windows (1995–2021 indices, 2016/2019–2021 stocks and ETFs, 2019-07-01 – 2021-12-31 crypto) are not in any ledger row (outside ledger).
* No ledger row reads government bonds, commodities, currencies or gold; I did not search other files for such reads (not stated, not checked).
* Part of the table is inherited from the ledger's own gaps: rows 1-3 date "2026-10-2x"; vol-1, sent-1, text-1 date "2026-11" only.

## 8. Cross-branch evidence · 2026-12-15 · outside the ledger

The ledger-only summary above is incomplete for independence. [PR 200, SCOPE §1](https://github.com/andreaskoul/test_trading_agent/blob/1773a60491c08b2940b88f9477252396af9f9d9b/research/xasset/SCOPE.md) identifies 13 prior uses. In particular S1 covers X1 trend on IEF, TLT, GLD, DBC and UUP in development 2003–19 and evaluation 2020–25. S6 covers FX including 1990–2003 confirmation and a 2016–26 holdout. S7 covers GC and GLD including trend from 2006 and a 2019–26 holdout. Different proxies or strategies can overlap in information. Reconcile these with PREREG_M1 §12 before claiming independent history. No inference about additional counted cells is made here. No new outcome window was opened. See [handoff](../edge_lab/STATUS.md).

## 9. M-1 read · 2026-12-27

M-1 (`RESULTS_M1.md`) read monthly returns of the 14 markets (US, JP, DE, UK, FR, AU, CA equity; UST10; JPY, GBP, CHF,
CAD, AUD; gold) over 1976-01 – 2026-11, and their ETFs on daily closes over 2007-04 – 2026-11 (S9). None of these
spans is a fresh window for a later trend, carry or cross-asset read on these markets.
