# AMF data receipt · 15 December 2026 (Mac)

Acquisition and private-store records for the sparse ETF hedge study (Amendment 1 data approval, 2026-12-01). No
model, loss or evaluation-window outcome was computed. Bars stay in the private store; this file holds identifiers only.

## ETF 15-minute bars: complete

| Item | Value |
|---|---|
| Shortlist | 757 symbols, `etf_selected.json` sha256 `4138166d…0328` (pinned) |
| Recovered seed (2026-12-01 files) | snapshot `389ccb88…1474`: 266 files, 85,919,860 bytes, unchanged |
| Download resumed | 2026-12-15, same code (`amf_data.py bars15` at `c409464c`), two runs, `bars15_failed = []` |
| Finish check (`amf_check.py --finish`, edge-lab `05f7bab0`) | found 757, missing 0, changed seed 0, new verified 491, blockers none |
| Coverage | selected 757, have 757, mean regular 15-minute bars per day 24.10 (of 26) |
| Final snapshot | `a46d8c14b02d05b9b287794b53aee2152f4e644d07896b59c9d2ae237d7bf5c5` (760 files incl. receipt, shortlist, missing list) |
| Private store | dataset `amf-etf15-a46d8c14b02d05b9`, revision `457e7d62c6e60d5bf666f27b9d6a9bc851342f3e`, manifest sha256 `c48448f2…1e34`, 760 files, 276,630,031 bytes |
| Independent readback (`amf_check.py --readback`) | 760 files restored into a fresh folder from the pinned private revision, every hash matched |

`AMF_MANIFEST.json` in this commit now lists all 757 `etf15/*.parquet` hashes and the coverage block.

The mean of 24.1 bars per day is a data-quality item for the audit: short sessions and thin trading in small ETFs
leave slots empty. The draft rejects incomplete stock-sessions; apply the same completeness rule to ETF regressors
and report exclusions.

## S&P 500 membership after the frozen file's last change (2026-08-18)

`data/raw/stocks/sp500_membership.csv` (fja05680/sp500 `a2430f2a`, 2026-09-07) ends at the 2026-08-18 change and
upstream has not been updated. Diffing every revision of Wikipedia's *List of S&P 500 companies* from 1369954750
(2026-08-18) to 1384572480 (in force on 2026-11-27):

| Effective date | Added | Removed |
|---|---|---|
| 2026-09-21 | BE, ILMN, P | BLDR, TAP, TTD |
| 2026-10-01 / 2026-10-06 | VYLR (10-01), TWLO (10-06) | CTVA, WBD (pairing to confirm) |
| 2026-11-04 | OKTA | KVUE |
| October | ticker change PSKY → SKYD (same issuer) | — |

Bars for the seven symbols: private dataset `sp500-added-20261127`, revision
`6ebaf05cb874b4387711532a6394cf50a2d10e7f`, manifest sha256 `d59b55d5…a296`, 8 files (7 bars + receipt), restored
into an empty cache and hash-checked. Spans: BE 2018-07-25, ILMN 2016-01-04, OKTA 2017-04-07, P 2016-01-04,
SKYD 2025-08-07, TWLO 2016-06-23, VYLR 2026-10-01, all to 2026-11-27. **P spans the whole period although Pandora
used that ticker until 2019: confirm the issuer for the estimation window before 2026-09-21.** VYLR has fewer than 63
sessions before the cutoff and takes the draft's sparse-history fallback.

## Stock identity defects (date spans only)

| Ticker | Membership in file | Store file (`volforecast` `daily/alpaca/`) | Defect |
|---|---|---|---|
| AABA | to 2017-06-16 | 2017-06-19 → 2019-10-02 | Yahoo history before the rename sits under YHOO, not in the store |
| WYND | to 2018-05-24 | 2018-06-01 → 2021-02-16 | Wyndham Worldwide traded as WYN while a member |
| STI | to 2019-12-05 | 2022-05-02 → | later different issuer; SunTrust has no bars |
| TE | to 2016-06-27 | 2020-01-10 → | later different issuer; TECO Energy has no bars |
| SNDK | 2006 → 2016-05 and 2025 → | 2025-02-13 → | file is the 2025 spin-off; old SanDisk has no bars |

Renames are back-filled inconsistently (TFC from 2016; BBT runs to 2026, probable ticker reuse after 2019). Treat the
listed name-periods as typed missing data, never substitute a later issuer, and run a per-name identity check
(continuity of price level across the membership boundary) before the lock. All five defects fall in 2016–19.
