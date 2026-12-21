# ETF overlap study (action 9)

2026-12-14. Data preparation for the multi-asset read (M-1). No signal is tested, no window is read for returns,
and N is unchanged (97). In-project work by an AI session; it is not an outside review.

**Question.** Before 2007 the read must use long-history proxies (DATA_SOURCES.md) in place of the ETFs it would
trade. Over the years where both exist, how closely does each proxy follow its ETF?

**Answer.**

* **Equities, Treasuries, gold and currencies: close.** Correlation 0.94–1.00, tracking error 0.2–5.4% a year,
  tracking difference within ±1.8% a year. These proxies can stand in for the ETF before 2007.
* **Commodities: poor.** Spot series miss the futures ETFs by 3–8% a year (GSG), with tracking error 8–27%.
  A pre-2007 commodity leg built from spot data would not be the asset that is traded. This bears on D7: buy
  futures history, or drop commodities from the long read.
* **Shiller's bond series is usable only after relabelling.** As first declared it correlates 0.28 with IEF.
  Shiller's row for month t holds the return from t to t+1. Relabelled to the month it ends in, the correlation is
  0.98 and the tracking error 1.5%. The relabelled row was added after the first run; both rows are in the table.

## Method

* **ETFs:** daily close and adjusted close from Yahoo Finance via yfinance 1.8.0, 2006 to 2026-12-11 (`repository`,
  `data/overlap_20261214/etf/`). Contract per file: prices positive and finite; last day 2026-12-11; at most 0.1% of
  SPY's trading days missing. SPY itself must have 248–253 days in each year 2006–2025.
* **Window:** 2007-04 (first full month in which every ETF trades; UUP began 2007-03-01, FXY 2007-02-13) to the
  last month both series have. The French country files end 2025-12, so the country rows end there. The US French
  file ends 2026-10.
* **Sampling:** each proxy is compared on its own sampling. Month-end proxies (French, FRED daily series) against
  month-end ETF prices. Monthly-average proxies (Shiller, World Bank, WTISPLC) against monthly-average ETF prices.
  The last column shows the correlation under both. For every row except the Shiller bond row as first declared, the declared sampling gives the
  higher one.
* **Proxies:**
  * French: country "Mkt" from the first (USD, value-weighted) block; US = Mkt-RF + RF.
  * Shiller (ie_data.xls): nominal total return = real total-return price (column 9) × CPI (column 4). Bonds =
    column 17 minus 1.
  * Par bonds: monthly return of a par bond priced from month-end DGS10, DGS20 or DGS30 yields, plus one month of
    coupon.
  * World Bank Pink Sheet (CMO-Historical-Data-Monthly.xlsx): "Gold" price; "Energy" and "Total Index" indices.
  * FRED: WTISPLC; DTWEXM to 2019-12 then DTWEXAFEGS (chained); DEXJPUS, DEXSZUS and DEXCAUS inverted;
    DEXUSUK and DEXUSAL as quoted.
* **Measures:** correlation, beta of the ETF on the proxy, tracking error = SD of monthly differences × √12,
  tracking difference = mean monthly difference × 12 (ETF minus proxy; negative = ETF below).
* **Checks:** `overlap.py --selftest` plants 7 faults (bond pricing without coupon, yields swapped, a one-month
  lag, a missing proxy month, 10 ETF days removed, the last day removed, one changed report cell). All 7 are caught and the
  clean inputs pass. `overlap.py --check` re-renders the table and fails if it differs from this file.
* **Run:** `python3 -I -W ignore research/multiasset/overlap.py --french <dir>`, exit 0, no input defects. Numbers
  below are copied from `overlap_result.json`.

## Results

<!-- overlap:begin -->
| ETF | proxy | sampling | months | ETF vol | proxy vol | corr | beta | tracking error | tracking difference /yr | corr month-end / avg |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | Ken French US market (Mkt-RF + RF) | end | 2007-04 – 2026-10 (235) | 15.4% | 15.9% | 1.00 | 0.96 | 1.6% | -0.2% | 1.00 / 0.68 |
| SPY | Shiller S&P composite total return (real TR price x CPI) | avg | 2007-04 – 2026-11 (236) | 13.0% | 13.0% | 1.00 | 1.00 | 0.2% | -0.0% | 0.68 / 1.00 |
| EWJ | Ken French Japan, USD | end | 2007-04 – 2025-12 (225) | 15.3% | 14.2% | 0.94 | 1.01 | 5.4% | -0.9% | 0.94 / 0.72 |
| EWG | Ken French Germany, USD | end | 2007-04 – 2025-12 (225) | 22.9% | 20.9% | 0.99 | 1.08 | 3.5% | -0.4% | 0.99 / 0.70 |
| EWU | Ken French UK, USD | end | 2007-04 – 2025-12 (225) | 17.8% | 18.0% | 0.98 | 0.97 | 3.4% | -0.6% | 0.98 / 0.75 |
| EWQ | Ken French France, USD | end | 2007-04 – 2025-12 (225) | 21.5% | 20.7% | 0.99 | 1.02 | 3.3% | -0.9% | 0.99 / 0.72 |
| EWA | Ken French Australia, USD | end | 2007-04 – 2025-12 (225) | 22.8% | 23.0% | 0.98 | 0.97 | 4.8% | -0.8% | 0.98 / 0.73 |
| EWC | Ken French Canada, USD | end | 2007-04 – 2025-12 (225) | 20.3% | 19.9% | 0.99 | 1.01 | 2.2% | -0.7% | 0.99 / 0.71 |
| IEF | 10-year par bond from DGS10 | end | 2007-04 – 2026-11 (236) | 6.7% | 7.5% | 0.99 | 0.88 | 1.2% | +0.4% | 0.99 / 0.73 |
| IEF | Shiller Monthly Total Bond Returns | avg | 2007-04 – 2026-11 (236) | 5.6% | 6.3% | 0.28 | 0.25 | 7.2% | +0.3% | 0.55 / 0.28 |
| IEF | Shiller Monthly Total Bond Returns, relabelled to the month it ends | avg | 2007-04 – 2026-11 (236) | 5.6% | 6.3% | 0.98 | 0.86 | 1.5% | +0.4% | 0.70 / 0.98 |
| TLT | 20-year par bond from DGS20 | end | 2007-04 – 2026-11 (236) | 14.1% | 12.2% | 0.99 | 1.14 | 2.8% | +0.2% | 0.99 / 0.71 |
| TLT | 30-year par bond from DGS30 | end | 2007-04 – 2026-11 (236) | 14.1% | 15.3% | 0.99 | 0.91 | 2.1% | -0.2% | 0.99 / 0.73 |
| IAU | World Bank gold | avg | 2007-04 – 2026-11 (236) | 13.3% | 13.3% | 1.00 | 1.00 | 0.9% | -0.3% | 0.64 / 1.00 |
| GLD | World Bank gold | avg | 2007-04 – 2026-11 (236) | 13.3% | 13.3% | 1.00 | 1.00 | 1.0% | -0.4% | 0.64 / 1.00 |
| GSG | World Bank energy index | avg | 2007-04 – 2026-11 (236) | 20.5% | 30.6% | 0.91 | 0.61 | 14.8% | -5.7% | 0.72 / 0.91 |
| GSG | World Bank total commodity index | avg | 2007-04 – 2026-11 (236) | 20.5% | 21.8% | 0.93 | 0.88 | 7.8% | -3.3% | 0.73 / 0.93 |
| GSG | FRED WTISPLC, WTI spot | avg | 2007-04 – 2026-11 (236) | 20.5% | 37.9% | 0.84 | 0.46 | 23.3% | -7.8% | 0.69 / 0.84 |
| DBC | World Bank total commodity index | avg | 2007-04 – 2026-11 (236) | 16.8% | 21.8% | 0.92 | 0.71 | 9.3% | -1.0% | 0.69 / 0.92 |
| DBC | FRED WTISPLC, WTI spot | avg | 2007-04 – 2026-11 (236) | 16.8% | 37.9% | 0.78 | 0.35 | 26.9% | -5.5% | 0.60 / 0.78 |
| UUP | FRED DTWEXM to 2019, DTWEXAFEGS after | end | 2007-04 – 2026-11 (236) | 7.7% | 7.2% | 0.97 | 1.04 | 2.0% | +1.0% | 0.97 / 0.70 |
| FXY | FRED DEXJPUS, inverted | end | 2007-04 – 2026-11 (236) | 9.6% | 9.6% | 1.00 | 1.00 | 1.0% | -0.4% | 1.00 / 0.71 |
| FXB | FRED DEXUSUK | end | 2007-04 – 2026-11 (236) | 8.7% | 8.8% | 0.99 | 0.98 | 1.2% | +0.7% | 0.99 / 0.66 |
| FXF | FRED DEXSZUS, inverted | end | 2007-04 – 2026-11 (236) | 9.9% | 9.7% | 1.00 | 1.01 | 1.0% | -0.5% | 1.00 / 0.67 |
| FXC | FRED DEXCAUS, inverted | end | 2007-04 – 2026-11 (236) | 8.8% | 8.8% | 0.99 | 1.00 | 1.2% | +0.5% | 0.99 / 0.66 |
| FXA | FRED DEXUSAL | end | 2007-04 – 2026-11 (236) | 12.5% | 12.3% | 0.99 | 1.01 | 1.5% | +1.8% | 0.99 / 0.73 |
<!-- overlap:end -->

## Reading the rows

* **SPY.** French US: corr 1.00, tracking error 1.6%. Shiller: corr 1.00, tracking error 0.2%. Either can stand
  in for SPY.
* **Country ETFs vs French.** Corr 0.94 (EWJ) to 0.99. Tracking error 2.2% (EWC) to 5.4% (EWJ). The ETFs trail by
  0.4–0.9% a year, close to their 0.49–0.50% fees plus withholding tax (`reasoning`, not measured).
* **IEF and TLT.** Par bonds from FRED yields: corr 0.99, tracking error 1.2% (IEF), 2.1–2.8% (TLT). The par bond
  is the better proxy for IEF before 2007; Shiller's series agrees once relabelled.
* **Gold.** World Bank gold vs IAU and GLD: corr 1.00, tracking error 0.9–1.0%, the ETFs 0.3–0.4% a year below,
  near their fees (0.25% and 0.40%).
* **Commodities.** GSG trails the World Bank total index by 3.3% a year and the energy index by 5.7%, and has
  only 0.61 of the energy index's beta. DBC trails the total index by 1.0% a year. Spot indices do not carry the
  roll cost and collateral yield that futures ETFs carry (`reasoning`).
* **Dollar.** UUP vs the FRED dollar splice: corr 0.97, tracking error 2.0%, UUP 1.0% a year above. UUP holds
  dollar-index futures; the gap is consistent with the interest gap those futures carry (`reasoning`).
* **Currency trusts.** Corr 0.99–1.00, tracking error 1.0–1.5%. FXA is 1.8% a year above spot and FXB 0.7%
  above; FXY and FXF are 0.4–0.5% below. The trusts earn the foreign deposit rate less a 0.40% fee, which spot
  rates do not (`reasoning`). Deposit rates at 2025-12-31: FXY 0.00%, FXB 2.46%, FXF −0.15%, FXC 0.51%, FXA 1.32%
  (`read-directly`, FY2025 10-Ks).

## Fees and spreads

Issuer pages and SEC filings read 2026-12-14 (`read-directly`). Spreads are 30-day medians as of 2026-12-11.

| ETF | expense ratio | spread |
|---|---|---|
| SPY | 0.0945% | 0.00% |
| EWJ, EWG | 0.49% | 0.01% (EWJ), 0.02% (EWG) |
| EWU, EWQ, EWC | 0.50% | 0.02% |
| EWA | 0.50% | 0.04% |
| IEF, TLT | 0.15% | 0.01% |
| IAU | 0.25% | 0.01% |
| GLD | 0.40% | not found |
| GSG | 0.75% | 0.03% |
| DBC | 0.85% management fee | blocked |
| FXY, FXB, FXF, FXC, FXA | 0.40% sponsor fee | blocked |
| UUP | blocked | blocked |

## Not done

* **EFA.** No free, monthly, cap-weighted EAFE proxy was found. Country ETFs and French country files are the
  route; an EAFE composite from them was not built.
* **Spreads** for the Invesco funds (DBC, UUP, the currency trusts): the pages returned HTTP 406.
* **Alpaca:** which of these ETFs can be traded, shorted or borrowed was not checked (no keys in this container).
* **Futures history** for commodities (Norgate, about USD 270 a year, from about 1980) was not bought (D7).
* **Before 2007** nothing here is tested: tracking was measured over 2007–2026 only.
* **The relabelled Shiller row** was added after the declared row returned 0.28. It is a data-alignment fix, not a
  tested hypothesis.

## Files

* `research/multiasset/overlap.py` (with `--selftest` and `--check`) and `overlap_result.json` (input sha256s).
* `research/multiasset/data/overlap_20261214/`: ETF CSVs, FRED series, Pink Sheet workbook.
* Not committed: the Ken French files (their terms bar redistribution) and Shiller's ie_data.xls. Their sha256s are in
  `overlap_result.json`.
