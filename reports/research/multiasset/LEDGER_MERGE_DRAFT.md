# Ledger audit: DATA_USE.md copy A against copy B (drafted 2026-12-14; nothing applied)

> **Applied 2026-12-14** on the owner's decision (clust-2 counted with 2, E-soft = 1): the block in section 4 was appended to `reports/research/DATA_USE.md`. The text below is the audit as drafted.
>
> **Draft for the owner's review (committed 2026-12-14).** Written by a separate AI session in this project and checked by the coordinating session: the five rows of the append block match copy B verbatim, and the count sums to 97. Nothing is applied to `reports/research/DATA_USE.md` yet. Two readings need the owner: clust-2 counted (N = 97) or excluded (N = 95), and E-soft counted as 1. It is not an outside review.

Sources. Copy A = `reports/research/DATA_USE.md` on branch local/elegant-thompson-cqowrb (69 lines). Copy B = the same path on
`research/volforecast-20261128` (FETCH_HEAD c409464c3b79c22c35857252a0e4d71f5634e150), saved in this session's scratchpad
(53 lines; read with `git show c409464c:reports/research/DATA_USE.md`). Rules read: `reports/research/DESIGN_RULES.md` rules 2 and 6.
Nothing outside the ledger is used for the count. Where I looked outside the ledger (PREREG files on B) it is labelled "outside ledger".

## 1. The ledger's own words on N

Neither copy has a column for N. N is written only in prose inside rows. Words that define or update it:

* Header (both copies, lines 3-10): "Append-only. One row per read of a data window by a hypothesis or a family." and "Counts
  are hypotheses whose statistic was computed. Tests that could not be built (p = 1 by rule) are not counted."
* A and B, line 14 header of table 1: columns `| # | window | universe | family / hypotheses | n read | kind | date | record |`. "n read" is the only count column.
  The Family E table has no count column: `| # | window | universe | hypotheses | kind | lock | result |`.
* A and B line 29: "**Running count of hypotheses read on 2022–2025: 34, then 36 after Family E's validation read.** That is rows 4–9, counting the overlapping 2013–2025 reads." This is a per-window count, not N.
* DESIGN_RULES rule 2: "Admit only if the one-sided p is at most α = 0.10 / N, where N counts every locked read to date, this one included." and "With N = 38, the bar is **p ≤ 0.0026 (z ≥ 2.79)**." (signed 2026-11-02).
* DESIGN_RULES rule 6: "The estimate counts in N (rule 2) only if it can admit something." Rule 7: "`DATA_USE.md` records N after each read."
* hard-news precision (A and B): "precision estimate, DESIGN_RULES rule 6; N unchanged".
* A only, cn-1: "counts in N (28, its primary cells)". cn-2: "measurement only: no sealed read; N unchanged, as for the hard-news row".
* A only, nb-1: "counts in N (24, its primary cells; N = 95)".
* A only, ne-1: "**N unchanged** (no hypothesis admitted for trading)". hq-1: "data preparation; **N unchanged**, no window read". ne-2: "**N unchanged**". hq-coins: "identification; **N unchanged**, no window read". nb-1h: "N unchanged".
* A only, cn-1h: "**N unchanged (95)**: no primary cell has rule-3 power ≥ 0.5 at N* = 147 ... so every cell is measurement only (C2)". cn-2h: "**measurement only, N unchanged (95)**, as cn-2".
* A only, xa-1: "counts in N: its 2 confirmatory cells (D-vol-1, B-vol-24; power ≥ 0.5), so N = 97; the other 8 are precision estimates (DESIGN_RULES §6)"; also "Holm over the ten; bar 0.10/105".
* A only, xa-2: "**no confirmatory cell** (largest power 0.100, P-vol-24; `DEV2.md`), so N unchanged (97) and every cell is a precision estimate"; "Holm over the fifteen; bar 0.10/112"; "Proposals are not admitted; N unchanged (97)".
* A only, section note (line 52): "Added late: neither row was written with its lock, as this ledger requires. The ledger copy on branch `research/volforecast-20261128` also holds rows vol-1, sent-1, text-1, bench-text and clust-2, which are not on this branch. The two copies are to be combined when they are merged."

N values written anywhere: 38 (DESIGN_RULES rule 2), 95 (nb-1, cn-1h, cn-2h), 97 (xa-1, xa-2). Copy B writes no N value at all.

## 2. Row table, both copies

Method: `diff` of the two files. Lines 1-48 of A and B are byte-identical; A has lines 49-69 that B lacks; B has lines 49-53 that A lacks. So every row in A lines 1-48 is "identical". Quotes below are from the ledger.

### 2a. Rows identical in A and B (A lines 16-48)

| row id | A | B | identical | window read | asset / universe | counted in N? (ledger words) | N recorded in row |
|---|---|---|---|---|---|---|---|
| 1 | yes | yes | yes | 2012–2021 | S&P 500 point in time; S&P 400 current | no words; kind "fit, open"; n read 5 | none |
| 2 | yes | yes | yes | 2012–2021 | same as 1 | no words; "descriptive", kind "fit, open"; n read 2 | none |
| 3 | yes | yes | yes | 2012–2021 | S&P 500 members (survivors, yfinance) | no words; n read "—"; "fit, open" | none |
| 4 | yes | yes | yes | 2022–2025 | S&P 500 members (survivors) | no words; kind "holdout, once"; n read 6 | none |
| 5 | yes | yes | yes | 2022–2025 | 31-name panel | no words; "holdout, once"; n read 3 | none |
| 6 | yes | yes | yes | 2013–2025 (incl. 2022–25) | S&P 500 | no words; "one read"; n read 1 | none |
| 7 | yes | yes | yes | 2013–2025 (incl. 2022–25) | S&P 500 | no words; "one read"; n read 12 | none |
| 8 | yes | yes | yes | 2013–2025 (incl. 2022–25) | S&P 500 | no words; "one read"; n read 3 | none |
| 9 | yes | yes | yes | 2022–2025 | S&P 500 point in time + S&P 400 current | no words; kind "locked"; n read 9 | none |
| 10 | yes | yes | yes | 2026-01 – 2026-09 | S&P 400 current | no words; "locked"; n read 1 | none |
| 11 | yes | yes | yes | 2026-10-07 → | live | not a read ("live", n read "—") | none |
| 12 | yes | yes | yes | 2026 Q3 season → | S&P 500 + 400 | not a read ("forward", n read "—") | none |
| E-fit | yes | yes | yes | 2016–2021 | S&P 500 point in time | "fit, open (2026-10-31)"; lock "—" | none |
| E-val | yes | yes | yes | 2022–2025 | S&P 500 point in time | "E1, E2 (m = 2)"; "locked (2026-10-31, commit 8409c3b)" | none |
| E-soft (first entry) | yes | yes | yes | 8-K 2022–2025 + Finnhub 2026-05 – 2026-10 | S&P 500 | "locked"; result "pending" | none |
| E-sealed | yes | yes | yes | 2026-01 – 2026-09 | S&P 500 point in time | "locked"; "**not run: no survivor**" | none |
| E-soft-fit | yes | yes | yes | Finnhub 2025-11 – 2026-04 | S&P 500 (today's list) | "fit, open (2026-11-01)"; "(descriptive)" | none |
| E-soft (result) | yes | yes | yes | 8-K 2022–2025 + Finnhub 2026-05 – 2026-10 | S&P 500 | "locked (2026-11-01T18:42:56Z, commit d6a4059)"; same lock file `p8/E_SOFT_READ.lock` as the first E-soft entry | none |
| hard-news precision | yes | yes | yes | 8-K 2.02 and hard items 2016–2025; Finnhub hard 2025-11 – 2026-10 | S&P 500 | "precision estimate, DESIGN_RULES rule 6; N unchanged" | "N unchanged" (no number) |

### 2b. Rows in A only (A lines 58-69; absent from B)

| row id | A | B | identical | window read | asset / universe | counted in N? (ledger words) | N recorded in row |
|---|---|---|---|---|---|---|---|
| cn-1 | yes | no | n/a | 2022-01-01 – 2024-12-31 | BTCUSDT, ETHUSDT (Binance spot, 1 min); CryptoCompare, CryptoVision, CryptoPanic headlines | "counts in N (28, its primary cells)" | none (28 added) |
| cn-2 | yes | no | n/a | 2022-01-01 – 2024-12-31 | as cn-1; M+ adds Binance USD-M futures metrics and funding | "measurement only: no sealed read; N unchanged, as for the hard-news row" | "N unchanged" |
| nb-1 | yes | no | n/a | 2022-01-01 – 2024-12-31 | BTCUSDT, ETHUSDT; the cn-1 headline sets | "counts in N (24, its primary cells; N = 95)" | 95 |
| ne-1 | yes | no | n/a | 2020-04-01 – 2021-12-31 (open development window; 2020-Q1 dry run) | BTCUSDT, ETHUSDT; cn-1 headline sets | "descriptive, open window (lock 2026-12-09); **N unchanged**" | "N unchanged" |
| hq-1 | yes | no | n/a | 2020-01-01 – 2024-12-31 headline **titles only** (no prices) | the four archives' kept headlines | "data preparation; **N unchanged**, no window read (2026-12-09)" | "N unchanged" |
| ne-2 | yes | no | n/a | 2020-04-01 – 2021-12-31 (open window, already read by ne-1; 2020-Q1 dry run) | BTCUSDT, ETHUSDT; hq-1 informative headlines | "descriptive, open window (lock 2026-12-09); **N unchanged**" | "N unchanged" |
| hq-coins | yes | no | n/a | 2020-01-01 – 2024-12-31 headline **titles and archive coin tags only** (no prices) | four archives' kept headlines | "identification; **N unchanged**, no window read (2026-12-09)" | "N unchanged" |
| nb-1h | yes | no | n/a | "none (development window 2020-04 – 2021-12 only)" | BTCUSDT, ETHUSDT; hq-1 informative headlines | "**not locked, not read** ... N unchanged" | "N unchanged" |
| cn-1h | yes | no | n/a | 2022-01-01 – 2024-12-31 ("the fourth read of this window for these targets") | BTCUSDT, ETHUSDT; hq-1 informative headlines | "locked ...; **N unchanged (95)** ... every cell is measurement only (C2)" | 95 |
| cn-2h | yes | no | n/a | 2022-01-01 – 2024-12-31 ("the fifth read of this window for these targets") | as cn-2 on hq-1 informative headlines | "**measurement only, N unchanged (95)**, as cn-2" | 95 |
| xa-1 | yes | no | n/a | 2022-01-01 – 2024-12-31 ("first read of the altcoin panel") | Binance spot 1 min, 91 symbols; top 30 by median daily quote volume each month | "counts in N: its 2 confirmatory cells (D-vol-1, B-vol-24; power ≥ 0.5), so N = 97; the other 8 are precision estimates" | 97 |
| xa-2 | yes | no | n/a | 2025-01-01 – 2026-11-30 | Binance spot 1 min; top 30 monthly, point in time from 2018-08; training from 2018-08 | "**no confirmatory cell** ... so N unchanged (97)" | 97 |

### 2c. Rows in B only (B lines 49-53; absent from A)

| row id | A | B | identical | window read | asset / universe | counted in N? (ledger words) | N recorded in row |
|---|---|---|---|---|---|---|---|
| vol-1 | no | yes | n/a | 2022-01-03 – 2026-11-27 | S&P 500 point in time; US index ETFs; 9 indices; 8 coins | no words on N. n read cell "1"; kind "locked"; hypotheses "primary C1 vs fund rule, stocks H 22 (1); secondary families and the noise family (measurement)" | none |
| sent-1 | no | yes | n/a | 2022-01-01 – 2026-11-27 | 8 coins (Binance spot) | no words on N. n read "1"; "locked"; "primary X5 vs B, H 7 (1); secondary families (measurement)" | none |
| text-1 | no | yes | n/a | 2022-01-01 – 2024-12-31 | 8 coins (Binance spot); CryptoCompare and Yahoo crypto headlines | no words on N. n read "1"; "locked"; "primary Y1 vs B, H 1, rv, lag 0 (1); secondary (measurement)" | none |
| bench-text | no | yes | n/a | no market window; "twitter-financial-news topic (6,000 sampled) and sentiment; StockTwits-crypto (6,000)" | "public labelled text, no market data" | no words on N. n read "3 benchmarks"; kind "open, repeated (seen)" | none |
| clust-2 | no | yes | n/a | no market window; "MTEB 20NG subsets 0/3/6/9, Reddit 0–3, StackExchange 0–3 (≤ 6,000 each)" | "public labelled text, no market data" | no words on N. n read "2"; kind "locked, once (c44aa92)" | none |

Structural defect in B (not a content difference): B's five rows carry the column layout of table 1 (`# | window | universe | hypotheses | n read | kind | date | record`, 8 cells) but sit directly under the 7-column Family E table (`# | window | universe | hypotheses | kind | lock | result`). Their "n read" cells therefore sit in the "kind" column when rendered.

## 3. Count of N

Unit: the ledger's own unit, hypotheses whose statistic was computed ("n read", or the primary/confirmatory cells the row says count). Each read once. A row that appears twice (E-soft: pending entry and result entry, same lock `p8/E_SOFT_READ.lock`) is counted once.

| counted row | hypotheses | basis (quote) |
|---|---|---|
| 4 | 6 | n read 6, "holdout, once" |
| 5 | 3 | n read 3, "holdout, once" |
| 6 | 1 | n read 1, "one read" |
| 7 | 12 | n read 12, "one read" |
| 8 | 3 | n read 3, "one read" |
| 9 | 9 | n read 9, "locked" |
| 10 | 1 | n read 1, "locked" |
| E-val | 2 | "E1, E2 (m = 2)", "locked" |
| E-soft (one read; two entries) | 1 | "E3 / rule A", "locked"; no number written: 1 is inferred (see below) |
| vol-1 (B) | 1 | n read "1", "locked" |
| sent-1 (B) | 1 | n read "1", "locked" |
| text-1 (B) | 1 | n read "1", "locked" |
| clust-2 (B) | 2 | n read "2", "locked, once (c44aa92)"; AMBIGUOUS, see below |
| cn-1 (A) | 28 | "counts in N (28, its primary cells)" |
| nb-1 (A) | 24 | "counts in N (24, its primary cells; N = 95)" |
| xa-1 (A) | 2 | "counts in N: its 2 confirmatory cells (D-vol-1, B-vol-24; power ≥ 0.5)" |

Sum: 6+3+1+12+3+9+1 = 35; +2 (E-val) = 37; +1 (E-soft) = 38; +1+1+1 (vol-1, sent-1, text-1) = 41; +2 (clust-2) = 43; +28 (cn-1) = 71; +24 (nb-1) = 95; +2 (xa-1) = 97. Sixteen distinct rows, **N = 97**.

Not counted, with the ledger's reason: rows 1, 2, 3 ("fit, open"); rows 11, 12 (live, forward; no statistic); E-fit and E-soft-fit ("fit, open"); E-sealed ("not run: no survivor"); hard-news precision ("N unchanged"); cn-2 ("measurement only ... N unchanged"); ne-1, ne-2 ("N unchanged"); hq-1, hq-coins ("N unchanged, no window read"); nb-1h ("not locked, not read"); cn-1h, cn-2h ("N unchanged (95)"); xa-2 ("N unchanged (97)"); bench-text ("open, repeated (seen)", not locked).

Inferences you should check (the ledger does not state them):
1. The first 38. DESIGN_RULES says "With N = 38". Rows 4-9 sum to 34 (the ledger says so: "34 ... rows 4–9"), E-val adds 2 ("then 36"). Reaching 38 needs row 10 (1) and E-soft (1). Row 10 has n read 1. E-soft has no n read; 1 is the only value that closes to 38. Rows 1-3 are not in it. Rows 4-8 are not marked "locked" yet must be in it ("34" includes them).
2. The five B-only rows are inside the recorded 95. cn-1 (28) + nb-1 (24) = 52; 95 − 52 = 43 = 38 + 5. The only natural 5 from the B rows is vol-1 + sent-1 + text-1 (1 each) + clust-2 (2). B's bench-text (3, open) would give 3, not 5. So the recorded 95 and 97 already include clust-2 and the three B volatility/text reads, although no row in either copy says so and A says the rows "are not on this branch" (line 52).
3. cn-1's row records no N; the 71 after cn-1 is my arithmetic.

Ambiguity (G6): clust-2.
* Reading 1: rule 2 "N counts every locked read"; clust-2 is "locked, once", n read 2. Count it: **N = 97**. This matches the 95 and 97 written in A.
* Reading 2: clust-2 is "public labelled text, no market data" and cannot admit a trading hypothesis; rule 6 says an estimate counts "only if it can admit something". Rule 6 is written for precision estimates; clust-2 is not described as one. Exclude it: **N = 95**, and the 95 and 97 written in A would each be 2 too high.
* Effect: bar 0.10/97 = 0.001031 (stricter) against 0.10/95 = 0.001053. Reading 1 is the conservative one and agrees with the recorded values.

Ambiguity: vol-1 date is "2026-11" only (no day); none of B's rows carries a lock commit except clust-2 (c44aa92).

### Where the written N values disagree with the count

* A writes 95 (nb-1, cn-1h, cn-2h) and 97 (xa-1, xa-2). Reading 1 reproduces both exactly (95 after nb-1, 97 after xa-1). No disagreement in value. The disagreement is in provenance: A's note (line 52) says the five B rows "are not on this branch", yet the 95 is only reachable if they are counted. Copy A on its own rows gives 38 + 28 + 24 + 2 = 92; it never shows the extra 5.
* B writes no N at all. Counting B alone (A's rows 1-12 and Family E part plus its five rows) gives 38 + 5 = 43.
* DESIGN_RULES rule 2 still says "With N = 38, the bar is p ≤ 0.0026". Superseded by the above; the rules file was not edited.
* xa-1 states "bar 0.10/105" (95 + its 10 primary cells) while its own N is 97 (95 + 2). 0.10/105 = 0.000952; 0.10/97 = 0.001031. xa-1 D-vol-1 is recorded as "Holm p 0.000775", below both. xa-2 states "bar 0.10/112" (97 + 15 cells) and N unchanged at 97. Both bars were set before the read as if all primary cells counted; N afterwards counts only confirmatory cells. This is a consistent practice, not a count error, but the two numbers differ.
* A line 29 "Running count of hypotheses read on 2022–2025: 34, then 36" is per window. It is not updated for cn-1, nb-1, xa-1 (crypto; different universe) or vol-1/text-1 (2022–2025 overlap on equities for vol-1). Not N.
* cn-1 records no N; xa-2 and xa-1 rows are the only rows with N after 95.

### N the next locked read would carry

Rule 2: N counts "every locked read to date, this one included". So the next read carries **N = 97 + k**, k being the number of its own counted hypotheses (confirmatory cells; precision-only cells excluded by rule 6). One hypothesis: N = 98, bar 0.10/98 = 0.001020. If the owner takes Reading 2 (clust-2 excluded): 95 + k.

## 4. Draft append-only block (to be appended to the end of copy A; no existing row is changed)

Everything between the two lines `<<< BEGIN` and `<<< END` is the text to append. The header line is my addition so the rows render as a table; the five rows are copied verbatim from B (lines 49-53).

<<< BEGIN
## Rows from branch `research/volforecast-20261128` (appended 2026-12-14; copied verbatim, same cell layout as table "Reads to date")

| # | window | universe | family / hypotheses | n read | kind | date | record |
|---|---|---|---|---|---|---|---|
| vol-1 | 2022-01-03 – 2026-11-27 | S&P 500 point in time; US index ETFs; 9 indices; 8 coins | volatility forecasts (PREREG_VOL.md): primary C1 vs fund rule, stocks H 22 (1); secondary families and the noise family (measurement) | 1 | locked | 2026-11 | `research/volforecast/READ_VOL.lock` |
| sent-1 | 2022-01-01 – 2026-11-27 | 8 coins (Binance spot) | crypto sentiment/attention/implied-vol/positioning proxies as volatility features (PREREG_SENT.md): primary X5 vs B, H 7 (1); secondary families (measurement) | 1 | locked | 2026-11 | `research/sentiment/READ_SENT.lock` |
| text-1 | 2022-01-01 – 2024-12-31 | 8 coins (Binance spot); CryptoCompare and Yahoo crypto headlines | headline-text sentiment (CryptoBERT, FinBERT-tone, FinLang probe) and news volume as volatility features (PREREG_TEXT.md): primary Y1 vs B, H 1, rv, lag 0 (1); secondary (measurement) | 1 | locked | 2026-11 | `research/sentiment/READ_TEXT.lock` |
| bench-text | twitter-financial-news topic (6,000 sampled) and sentiment; StockTwits-crypto (6,000) | public labelled text, no market data | embedder/scorer choice (BENCH_EMBED.md); t-SNE vs UMAP, k-means/EM/e-means (BENCH_TSNE.md); HDBSCAN alternatives (BENCH_CLUSTER.md) | 3 benchmarks | open, repeated (seen) | 2026-11-28/29 | `research/sentiment/BENCH_RESULT.md`, `BENCH_TSNE_RESULT.md`, `BENCH_CLUSTER_RESULT.md` |
| clust-2 | MTEB 20NG subsets 0/3/6/9, Reddit 0–3, StackExchange 0–3 (≤ 6,000 each) | public labelled text, no market data | Leiden-kNN and HDBSCAN-noise-to-nearest vs HDBSCAN (PREREG_CLUSTER2.md) | 2 | locked, once (c44aa92) | 2026-11-29 | `research/sentiment/CLUSTER2_RESULT.md`: Leiden kNN adopted |

**N restated (2026-12-14): N = 97.** Counted rows, once each (hypotheses): 4 (6), 5 (3), 6 (1), 7 (12), 8 (3), 9 (9), 10 (1), E-val (2), E-soft (1), vol-1 (1), sent-1 (1), text-1 (1), clust-2 (2), cn-1 (28), nb-1 (24), xa-1 (2). Sum 38 + 5 + 28 + 24 + 2 = 97. Not counted: rows 1-3, 11, 12, E-fit, E-soft-fit, E-sealed, hard-news precision, cn-2, ne-1, hq-1, ne-2, hq-coins, nb-1h, cn-1h, cn-2h, xa-2, bench-text. The N = 95 written in nb-1, cn-1h and cn-2h and the N = 97 written in xa-1 and xa-2 stand; they already include the five rows above. Owner to confirm: clust-2 (2, text only, no market data) is counted under rule 2 "every locked read"; if excluded, N = 95. The next locked read carries N = 97 + its own counted hypotheses.
<<< END

(Draft only. Nothing was applied to the repository. A rule-2 reading for clust-2 and the E-soft "1" need the owner's confirmation before this note is appended.)

## 5. Unfinished / not checked

* No lock files, PREREG files or result files were opened for the count; the count rests on ledger text only. B's `research/volforecast/READ_VOL.lock`, `research/sentiment/READ_SENT.lock`, `READ_TEXT.lock`, `READ_CLUSTER2.lock` exist on B but were not opened.
* The E-soft hypothesis count (1) and the composition of the 95 are inferences from arithmetic, stated above.
* Windows register: see `WINDOWS_DRAFT.md`.
