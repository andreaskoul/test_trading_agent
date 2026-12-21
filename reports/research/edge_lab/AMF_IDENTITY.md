# AMF stock identity review

15 December 2026 · Metadata only · [Testing status](STATUS.md#stock-identity-review) · [Unsigned design](AMF_DRAFT.md)

**Do not queue seven full histories.** The pinned inventory already lists ILMN and SKYD. Verify both locally and keep any unresolved period missing. Another collision affects 2026, when EchoStar used SATS. Its literal file begins after EchoStar changed symbols. No stock, ETF or hedge returns were examined in this review. A file hash proves which bytes were copied. It cannot prove the identity of the security.

## Mac handoff

1. Finish [the existing ETF job and independent private restore](AMF_NEXT.md#mac-interpreter-correction) first. The last owner report was 341 of 757 at 13:27 UTC. This was an intermediate count. Retain the seed, original files and completed receipt. No second downloader.
2. Use a fresh detached EDGE at the commit containing this note. The older 05f7bab0 copy lacks this audit. VOL is an unchanged metadata copy of [c409464c](https://github.com/andreaskoul/test_trading_agent/tree/c409464c3b79c22c35857252a0e4d71f5634e150). Use the pinned inventory for this comparison even if the acquisition checkout has a newer manifest.
3. For the existing private stock archive use a verified copy of volforecast revision `6a033f0836631464cf9e4c66281a46083a2fbad7`, manifest SHA-256 `52e921a70e2397ddb171f293d074bbb08adf5dd84a43ecc24b5d7a0114dfc008`. Set ALPACA_DIR to its restored `daily/alpaca` directory. Compare bytes locally. This command hashes the 16 **review candidates** in the [checklist](../../../research/amf_identity/candidate.sha256). It does not parse market rows or cover all 758 stocks. A mismatch or absence requires investigation of the revision or restore first.
4. Save the private evidence for each name and date. Include source revision, hash, query parameters, vendor instrument ID, issuer and class, exchange, effective boundaries, when the mapping became public, original adjustment policy, corporate actions and the expected and actual session/slot masks. Reconcile the report calendar against the same issuer. Checks against filenames, dates or CIK alone cannot approve a join. Use a new snapshot for any repaired inputs. Keep confidential files and local paths out of Git.

```sh
# Absolute paths on the Mac. Use a new local CSV path each time.
set -eu
: "${EDGE:?}" "${VOL:?}" "${ALPACA_DIR:?}" "${SPELLS_CSV:?}"
cd "$EDGE/research/amf_identity"
shasum -a 256 -c SHA256SUMS
python3 -I -B test_identity.py --metadata "$VOL"
python3 -I -B audit.py "$VOL" --check --export "$SPELLS_CSV"
(cd "$ALPACA_DIR" && shasum -a 256 -c "$EDGE/research/amf_identity/candidate.sha256")
```

The first three checks were run here against code and metadata. The fourth requires the Mac archive. The audit reads the pinned [membership](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/data/raw/stocks/sp500_membership.csv), [coverage](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/COVERAGE.json) and [manifest](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/DATA_MANIFEST.json), using the existing [Git blob pins](../../../research/power_review/stock_inventory.py). It rejects a mutated source, repeated membership, invalid transition or mismatched count. The CSV export is exclusive-create. [Machine summary](../../../research/amf_identity/inventory.json) · [Audit](../../../research/amf_identity/audit.py) · [Tests](../../../research/amf_identity/test_identity.py).

## Effective dates

The Mac operator compared the 23 Wikipedia revisions between 18 August and 27 November. Here the changes were checked against issuer filings and the S&P tables. The [event overlay](../../../research/amf_identity/events.json) is separate from the archived [upstream series](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/data/raw/stocks/sp500_membership.SOURCE). The count is securities. Only the changes shown below have been added to the 18 August snapshot of 503.

| Effective before open in 2026 | Add | Remove | Continuing line | Count | Evidence |
|---|---|---|---|---:|---|
| Sep 21 | BE, ILMN, P | TAP, BLDR, TTD | | 503 | [S&P, Sep 4](https://press.spglobal.com/2026-09-04-Bloom-Energy,-Illumina,-and-Everpure-Set-to-Join-S-P-500-Others-to-Join-S-P-100,-S-P-MidCap-400,-and-S-P-SmallCap-600) |
| Oct 1 | VYLR | — | CTVA remains | 504 | [S&P, Oct 1](https://press.spglobal.com/2026-10-01-Vylor-Added-to-the-S-P-500-Twilio-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) |
| Oct 6 | TWLO | CTVA, WBD | PSKY → SKYD | 503 | [S&P](https://press.spglobal.com/2026-10-01-Vylor-Added-to-the-S-P-500-Twilio-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) and [closing filing](https://www.sec.gov/Archives/edgar/data/2041610/000110465926113913/tm2626659d7_8k.htm) |
| Nov 4 | OKTA | KVUE | | 503 | [S&P, Oct 30](https://press.spglobal.com/2026-10-30-Okta-Set-to-Join-S-P-500-Others-to-Join-S-P-MidCap-400-and-S-P-SmallCap-600) |

* **VYLR replaces CTVA with a three-session overlap.** Preserve both on Oct 1, 2 and 5. TWLO replaces WBD on Oct 6. PSKY and SKYD identify the continuing Class B shares of the same registrant, moving from Nasdaq to NYSE. Preserve WBD merger proceeds separately. Do not copy WBD history into SKYD. Check the Corteva distribution once against the adjustment basis.
* **Membership, tradability and announcement time differ.** The Oct 1 index notice alone cannot prove membership was known on Sep 30. The overlay supplies effective dates only. Recover time-stamped evidence before using a change at the previous-close decision cutoff. Use later filings only to reconcile identity. Never move an announcement back in time.
* **Kenvue stopped trading at the Nov 2 open.** Its archive ends Oct 30. The index removal is Nov 4. [Closing terms](https://www.sec.gov/Archives/edgar/data/55785/000110465926120990/tm2628636d1_ex99-1.htm) were $3.50 plus 0.14625 KMB shares per KVUE share. Preserve consideration once on any outstanding position. Neither an invented zero return nor silently deleting the exposure is admissible.

## Stock acquisition queue

[Priority cases](../../../research/amf_identity/priority.csv) cover 25 targeted intervals. Each row has a raw roster label, exclusive endpoint, historically traded symbol, issuer CIK, class, action and source. The 10 `hold` intervals remain quarantined. The 10 `check` intervals require provenance and coverage. The 5 `missing` files are absent by name from this manifest. A candidate column points to a file to investigate. No automatic substitution, download, eligibility or machine approval follows. The list is deliberately partial. A lookup outside it raises an error. Historical labels may differ from literal tickers. Verify any requested warm-up period separately.

| Member | File action | First check |
|---|---|---|
| ILMN | Verify existing 2016-01-04 to 2026-11-27 | [Illumina](https://www.sec.gov/Archives/edgar/data/1110803/000111080326000207/R1.htm). Two separate membership periods. The second begins Sep 21, 2026. Preserve the intervening nonmember interval. |
| SKYD | Verify existing 2025-08-07 to 2026-11-27 | Both PSKY and SKYD files cover earlier dates. Reconcile overlap, then count one Class B position across Oct 6. |
| BE, TWLO, OKTA | Missing in pinned files | [Bloom Energy](https://www.sec.gov/Archives/edgar/data/1664703/000162828026066931/R1.htm), [Twilio](https://www.sec.gov/Archives/edgar/data/1447669/000144766926000110/R1.htm) and [Okta](https://www.sec.gov/Archives/edgar/data/1660134/000166013426000087/R1.htm). Check local inventory and get sufficient same-security history for both arms if acquisition is authorized. |
| P | Missing | [Everpure switched from PSTG on Apr 17](https://www.everpuredata.com/uk/company/newsroom/press-releases/everpure-to-change-ticker-symbol.html). For warm-up investigate PSTG through Apr 16 separately. Never issue an unrestricted historical request for P and assume one issuer. |
| VYLR | Missing | [Vylor regular trading from Oct 1](https://www.sec.gov/Archives/edgar/data/2128626/000119312526409909/d115079d8k.htm). Short history is structural. No pre-spin CTVA proxy. See the baseline constraint below. |

The [downloader](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/data.py) omits `asof` and uses `adjustment=all` for SIP. [Alpaca documents](https://docs.alpaca.markets/us/reference/stockbars) that the entity lookup defaults to the current day and may return earlier symbols under the queried one. An unknown mapping on that date or `asof=-` gives a literal-symbol lookup. Both routes can mislead across reuse. For any approved repair, restrict start and end to one verified issuer, listed class and ticker era. Set a specific `asof` inside that era consistently across all pages, daily and intraday. Record returned IDs or separate point-in-time mapping evidence. Do not treat successful HTTP responses as proof of identity.

## All membership intervals

The old 606/611 count required some overlap for each distinct development label. This pass tests each uninterrupted interval [start, end) independently and clips the development inventory at 2020-01-01. It carries the roster in force on 2016-01-04. It compares only the first and last file dates to the raw label interval, allowing for weekends at the right boundary. Re-entry creates a new interval. A continuous label can still conceal an issuer change.

| Inventory through | Labels | Intervals | No file | No overlap | Starts late | Ends early | Encloses endpoints |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dec 31, 2019 | 611 | 613 | 0 | 5 | 8 | 3 | 597 |
| Nov 27, 2026 | 751 | 760 | 5 | 6 | 8 | 28 | 713 |

**These counts screen for follow-up.** Weekdays include holidays. File spans hide interior gaps, aliases, suspensions, invalid slots and class switches. The three early ends in development are RHT, SCG and TSS. For example, the SCG check spans New Year's Day. Establish the official exchange calendar and actual treatment of acquisitions before counting defective sessions. The full-period row includes the development period. Neither row counts independent observations.

### No overlapping file dates

| Raw label | Member window ending before | Required identity and action |
|---|---|---|
| AABA | 2017-06-19 | [Yahoo traded as YHOO](https://www.sec.gov/Archives/edgar/data/1011006/000119312517206955/d389206d8k.htm). The first AABA date is the exclusive endpoint. |
| WYND | 2018-05-31 | [Wyndham Worldwide was WYN](https://www.sec.gov/Archives/edgar/data/1361658/000110465918032536/a18-13272_2ex99d1.htm). [WYND and TNL](https://investor.travelandleisureco.com/company-info/faq) came later. TNL spans the dates and needs verification. |
| STI | 2019-12-09 | [SunTrust](https://www.sec.gov/Archives/edgar/data/750556/000119312519308629/d808889d8k.htm) ceased at the merger. [Solidion](https://www.sec.gov/Archives/edgar/data/1881551/000121390024010119/ea192840ex99-1_solidiontech.htm) later used STI. Never use TFC or the later STI for the acquired stock. |
| TE | 2016-07-01 | [TECO Energy](https://www.sec.gov/Archives/edgar/data/350563/000087666116001067/ruleprovisionnotice.htm), distinct from [T1 Energy](https://www.sec.gov/Archives/edgar/data/1992243/000121390025015030/ea0231365-8k_freyrbat.htm). Check terminal cash consideration separately. |
| SNDK | 2016-05-12 | [Old SanDisk](https://www.sec.gov/Archives/edgar/data/1000180/000119312516588394/d194408d8k.htm) and the [2025 separation](https://investor.sandisk.com/news-releases/news-release-details/sandisk-celebrates-nasdaq-listing-after-completing-separation) have distinct issuers. Treat the second interval starting 2025-11-28 independently. The newer file begins before regular listing. |
| SATS | 2026-06-24 | [EchoStar entered Mar 23](https://press.spglobal.com/2026-03-06-Vertiv-Holdings,-Lumentum-Holdings,-Coherent,-and-EchoStar-Set-to-Join-S-P-500-Others-to-Join-S-P-100,-S-P-MidCap-400,-and-S-P-SmallCap-600) and [changed to ECHO Jun 24](https://ir.echostar.com/news-releases/news-release-details/echostar-changing-stocker-ticker-sats-echo-marking-companys-next). The SATS file starts Oct 20, coinciding with [Strive preferred stock](https://www.sec.gov/Archives/edgar/data/1920406/000095010326015849/dp255260_ex9901.htm). Reject that file for EchoStar. Check ECHO against CIK 0001415404, Class A, for the earlier interval. |

### Overlap can hide a different issuer

* **BBT and TFC.** [BB&T survived as Truist](https://www.sec.gov/Archives/edgar/data/92230/000119312519308844/d841243d8k.htm) on Dec 6, 2019, CIK 0000092230. The source first lists TFC on Dec 9. [Beacon Financial changed BHLB to BBT](https://www.sec.gov/Archives/edgar/data/1108134/000110465925086043/tm2524397d1_8k.htm) effective Sep 1, 2025, CIK 0001108134. Both files reach back to 2016. Flag the entire old BBT interval even though it passes both endpoint checks. Investigate TFC as a possible source for BB&T only. A 2016 start cannot rule out Berkshire Hills history.
* **IR.** The source label runs across March 2020. [The old parent became TT](https://www.sec.gov/Archives/edgar/data/1466258/000114036120004470/nc10009348x1_ex99-1.htm) and [Gardner Denver became the new IR](https://www.sec.gov/Archives/edgar/data/1699150/000114036120004816/form8k.htm) on Mar 2. [The new issuer joined the index Mar 3](https://press.spglobal.com/2020-02-27-Gardner-Denver-Holdings-Set-to-Join-S-P-500-Cimarex-Energy-to-Join-S-P-MidCap-400). The raw series adds TT on Mar 3. Hold the disputed Mar 2 label for an explicit correction before any join. Keep both post-event lines separate.
* **UA and UAA.** [One CIK, two classes](https://www.sec.gov/Archives/edgar/data/1336917/000133691719000011/ua-20181231.htm). Before Dec 7, 2016 the literal Class A ticker was UA and Class C was UA.C. From Dec 7 they were UAA and UA respectively. The file start dates alone cannot resolve the classes. The class review also applies to the held-out period.

### All eight late starts require a dated check

IR and UAA are above. The other six are as follows.

| Label | First file date | Historical check |
|---|---|---|
| AMCR | 2019-06-11 | [Bemis (BMS) entered Jun 7](https://press.spglobal.com/2019-06-03-Bemis-Set-to-Join-S-P-500-Mattel-to-Join-S-P-MidCap-400), ahead of [the Amcor merger](https://www.sec.gov/Archives/edgar/data/1748790/000174879019000003/amcor-2019form10xkxjune302.htm). |
| ANDV | 2017-08-01 | [Tesoro used TSO before ANDV](https://www.sec.gov/Archives/edgar/data/1507615/000150761517000053/exhibit991tsoandtllpnamech.htm). |
| APTV | 2017-11-17 | [Delphi parent became APTV on Dec 5](https://www.sec.gov/Archives/edgar/data/1521332/000119312517363912/d453817d8k.htm). The spin took DLPH. Audit the pre-switch rows independently. |
| ARNC | 2016-11-01 | [Old Alcoa traded as AA](https://www.sec.gov/Archives/edgar/data/4281/000119312517062657/d293282d10k.htm). On Apr 1, 2020 [Howmet continued as HWM and spun off a new ARNC](https://press.spglobal.com/2020-04-01-Arconic-Set-to-Join-S-P-SmallCap-600). Reconcile Apr 1–3 against the source transition on Apr 6. |
| BHGE | 2017-07-05 | [BHI and the GE combination](https://investors.bakerhughes.com/news/press-releases/news-details/2017/Baker-Hughes-and-GE-Oil-Gas-Complete-Combination-Creating-the-Worlds-First-and-Only-Fullstream-Oil-and-Gas-Company-07-03-2017/default.aspx). Confirm predecessor rights and payouts. |
| FTI | 2017-01-17 | [TechnipFMC combination](https://www.sec.gov/Archives/edgar/data/1681459/000168145921000043/fti-20201231.htm). Reconstruct prior FMC Technologies separately even though the ticker string persisted. |

## Baseline constraint before estimating power

The [native forward B1](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/riskfield/forward.py) computes 21- and 63-session intraday betas with minima of 17 and 50 complete paired days. OLS needs at least 200 finite pairs in its 252-session lookback. Missing inputs propagate to a null forecast. The 90% aggregate coverage check does not supply a per-stock replacement. The forward code requests split-adjusted 30-minute bars and uses the prior regular close for the overnight return. The volforecast stock cache uses all-adjusted 15-minute bars. Re-aggregating intraday slots alone cannot prove parity. Check the original [historical panel source](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/riskfield/panel.py), the native 30-minute archive, daily inputs and 2026 coverage separately. Its historical loader stops before 2026.

**VYLR has at most 42 weekdays from Oct 1 through Nov 27 inclusive**, before holidays and decision lag. It cannot reach either 50 or 200. This is a feasibility bound, independent of the realized returns. The candidate's sparse-history fallback presupposes a valid H0. The [current unsigned draft](AMF_DRAFT.md) stops when H0 is unavailable without an agreed fallback.

**Proposal for the next design revision, still unsigned.** Restrict the paired estimand to members with an independently verified listing history sufficient for H0 at the previous-close cutoff. Count all scheduled members first. Flag structural short history from dated listing evidence before measuring returns. Exclude such rows symmetrically and report the fraction of names and any recorded exposure without baseline coverage. For a finite H0 and genuinely sparse candidate history keep the existing H0 fallback, including unwind costs. A broken feed, unresolved identity, unavailable outcome or unexpected missing H0 blocks the comparison. Never enter paired zeroes for an absent benchmark. This changes the population, so document and agree it before development. No retroactive application or implicit approval.

The next empirical work is limited to 2016–19 after verified recovery, calendar, issuer, comparator, eligibility and cost checks. Use weekly paired losses and account for dependence. Leave 2020–26 outcomes closed. This exercise cannot establish excess return over the S&P 500 or support leverage.
