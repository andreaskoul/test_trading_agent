# Long-history data sources for read M-1 (action 5, first pass)

Surveyed 2026-12-14. For each of the six asset classes in D1, this note gives a source, its start date, licence and cost,
or a stated gap. Every first and last date below was copied from the downloaded file itself, not from a web page, unless
marked otherwise.

Who did what:

* Two separate AI sessions in this project (a cheaper model, briefed by this session) surveyed gold and commodities, and
  equity indices.
* This session downloaded the FRED series. It also re-opened four files to check the key dates:
  * the World Bank Pink Sheet (gold);
  * the French Japan file;
  * the datahub gold file;
  * Shiller's bond column.
* Nobody outside the project has reviewed it.

Nothing here computes a return or any statistic of one. The raw files are not committed: the Ken French library forbids
redistribution (see Licences). Action 7 downloads them under content contracts, and action 8 freezes them.

## Answer for D5 and D7: can 8 tradable markets reach 50 years on free data?

**Partly.**

Free monthly data from 1975 or earlier exist for:

* 7 equity markets: the US, Japan, Germany, the UK, France, Canada and Australia;
* US bonds, as returns;
* 5 non-US 10-year yields;
* 5 currency pairs and a dollar index;
* gold;
* crude oil.

That is more than 8 markets. Four limits stand between that data and a powered read:

1. **Same-class markets add little.**
   * P1's pairwise correlations within a class are 0.37 for equities and 0.38 for bonds. Across classes they are 0.05 to
     0.21.
   * Seven equity markets are therefore worth far fewer than seven classes.
   * The power table (action 14) must use a correlation block per class, not the memo's single ρ.
2. **Commodities have no free futures history.**
   * Free series are spot prices: WTI since 1946 and World Bank indices since 1960. They omit the roll return that GSG,
     the commodity ETF, earns. Under rule 5 they are a proxy, not the traded book.
   * Futures history costs about USD 270 a year (Norgate) but starts "around 1980", so about 46 years, not 50.
3. **Non-US bonds exist only as yields.**
   * A return has to be built from the yield by an assumed duration.
   * Liquid single-country government-bond ETFs to trade them were not established. This is from memory, not checked.
   * Under rule 5 they may not belong in the book.
4. **The free international equity returns end 2025-12.**
   * These are the Ken French country files.
   * 2026 needs a splice: the OECD price indices on FRED, which run to 2026-10 without dividends, or the country ETFs.

So a free-data book with roughly one market per class can reach 1975 for equities, US bonds, currencies and gold.
Commodities would be spot-only. More markets per class add less power than their count suggests.

Whether to buy futures history (D7) turns on two questions:

* Is spot commodity data acceptable as the read's proxy for GSG?
* Is about 46 years instead of 50 acceptable, for futures that match what trades?

## Sources by asset class

### US equity

| source | series | first | last | frequency | price / total return | licence, cost | access |
|---|---|---|---|---|---|---|---|
| Shiller, `ie_data.xls` | S&P composite P, D, E, CPI, GS10, "Total Return Price" | 1871.01 | 2026.12 (D and E to 2026.09) | monthly | both | disclaimer only, no licence stated; free | read-directly |
| Ken French, FF 3 factors | Mkt-RF, RF (CRSP) | 1926-07 | 2026-10 | monthly | excess return | "We do not allow redistribution of the data in any form"; free | read-directly |

### International equity

| source | series | first | last | frequency | price / total return | licence, cost | access |
|---|---|---|---|---|---|---|---|
| Ken French, `F-F_International_Countries.zip` | country "Mkt" (value-weighted), 21 countries, USD and local blocks | 1975-01 for about 14 countries, including Japan, Germany, UK, France, Italy, Australia, Switzerland; Canada 1977-01; others 1987–1994 | 2025-12 | monthly | with dividends; a "Wout_Div" file is price-only | as above; free | read-directly (Japan re-checked) |
| FRED, OECD share price indices `SPASTT01{DE,GB,JP,CA,AU,FR}M661N` | Germany, UK, Japan, Canada, Australia, France | 1955-01 (France) to 1960-01 (Germany) | 2026-10 | monthly | price index only | FRED terms page not opened; free | read-directly |
| Jordà–Schularick–Taylor R6 | equity and bond total return, 18 countries | 1870 (varies by country) | 2020 | annual | total return | CC BY-NC-SA 4.0 (non-commercial); free | read-directly |
| MSCI end-of-day, Stooq, Yahoo | country indices | — | — | — | — | — | blocked (script challenge, JavaScript check, HTTP 429) |

### Treasuries and government bonds

| source | series | first | last | frequency | measure | licence, cost | access |
|---|---|---|---|---|---|---|---|
| Shiller, `ie_data.xls` | "Monthly Total Bond Returns" (US) | 1871.01 | 2026.11 | monthly | return; the construction method is not stated in the columns read | disclaimer only; free | read-directly |
| FRED | GS10 / DGS10 / GS2 | 1953-04 / 1962-01-02 / 1976-06 | 2026-11 / 2026-12-11 / 2026-11 | monthly / daily / monthly | yield | free | read-directly |
| FRED (OECD) | 10-year yields `IRLTLT01{DE,GB,CA,AU,FR,JP}M156N` | 1955-01 (Canada), 1956-05 (Germany), 1960-01 (UK, France), 1969-07 (Australia), 1989-01 (Japan) | 2026-10 | monthly | yield | free | read-directly |
| FRED | cash rates: TB3MS; German and UK 3-month `IR3TIB01` | 1934-01; 1960-01 (Germany), 1957-01 (UK) | 2026-11; 2026-10 and 2026-01 | monthly | yield | free | read-directly |

### Gold

| source | series | first | last | frequency | licence, cost | access |
|---|---|---|---|---|---|---|
| World Bank Pink Sheet, `CMO-Historical-Data-Monthly.xlsx` | "Gold", USD per troy ounce | 1960M01 | 2026M11 (803 values) | monthly | CC BY 4.0 (per the World Bank catalogue page); free | read-directly (re-checked) |
| datahub.io `core/gold-prices` | monthly USD | 1833-01 | 2026-11 | monthly; before 1960 annual values repeated, per its own metadata | ODC-PDDL-1.0; free | read-directly |
| Bundesbank BBEX3.D.XAU.DEM.EA.AC.C01 | Frankfurt fixing, DM per kg | 1968-06-18 | 1998-12-31 | daily | free | read-directly |
| World Gold Council | price averages "since 1978" (page text) | — | — | — | — | blocked (HTTP 403) |

### Broad commodities

| source | series | first | last | frequency | measure | licence, cost | access |
|---|---|---|---|---|---|---|---|
| World Bank Pink Sheet | "Monthly Indices" (energy, agriculture, metals; 2010 = 100) and single-commodity prices | 1960M01 | 2026M11 | monthly | spot prices, not futures | CC BY 4.0; free | read-directly |
| FRED WTISPLC | WTI crude, spot | 1946-01 | 2026-11 | monthly | spot | free | read-directly |
| IMF Primary Commodity Prices | page says "starting from 1962" | — | — | — | — | — | blocked (HTTP 403) |
| S&P GSCI, Bloomberg Commodity Index | futures index history | — | — | — | — | — | blocked (HTTP 403) |
| Norgate Data (paid) | futures, continuous contracts, unadjusted and back-adjusted | "around 1980" (vendor page) | — | daily | futures | USD 270 for 12 months, USD 148.50 for 6 months | vendor page read through a fetch tool's summary |
| Pinnacle CLC (paid) | futures "start in 1969" | — | — | — | futures | price not read | a third-party page (pinnacledatacorp.yolasite.com), not confirmed as Pinnacle's own; its own site failed (certificate error, HTTP 503) |
| CSI Data (paid) | "most world markets back to the first day of trading" | not stated | — | — | futures | from USD 25 a month | home page read |

### The dollar and currencies

| source | series | first | last | frequency | licence, cost | access |
|---|---|---|---|---|---|---|
| FRED | DTWEXM, major-currencies dollar index (discontinued) | 1973-01-02 | 2019-12-31 | daily | free | read-directly |
| FRED | DTWEXAFEGS (advanced foreign economies) and DTWEXBGS (broad) | 2006-01-02 | 2026-12-11 | daily | free | read-directly |
| FRED | JPY, GBP, CHF, CAD, AUD against USD (`DEXJPUS`, `DEXUSUK`, `DEXSZUS`, `DEXCAUS`, `DEXUSAL`) | 1971-01-04 | 2026-12-11 | daily | free | read-directly |
| FRED | EUR (`DEXUSEU`) | 1999-01-04 | 2026-12-11 | daily | free | read-directly |
| FRED | DEM (`DEXGEUS`) | — | — | — | — | HTTP 404; the series id was not found |

* A 1973–2026 dollar index needs a splice. DTWEXM and DTWEXAFEGS overlap from 2006 to 2019, so the overlap can check the
  splice.
* None of these is UUP, which tracks dollar-index futures. The overlap study (action 9) compares them.

## Licences that constrain the work

* **Ken French library:** "We do not allow redistribution of the data in any form". Use it in the read, but commit only
  hashes and download dates, not the files.
* **Jordà–Schularick–Taylor:** CC BY-NC-SA 4.0, non-commercial. Using it for a fund that trades is the owner's call; the
  read does not need it, since it is annual.
* **World Bank:** CC BY 4.0, which allows reuse with attribution.
* **datahub gold:** ODC-PDDL, a public domain dedication.
* **Not read:** FRED's terms of use, and Shiller's page states no licence.

## Files read (sha256, first 16 hex characters)

The files are kept in the session scratchpad, not the repository. Action 7 downloads them again and checks them.

| file | sha256 (16) | bytes |
|---|---|---|
| Shiller `ie_data.xls` | fff204626299078f | 1666560 |
| French `F-F_International_Countries.zip` | 6041ff104726d6aa | 1281647 |
| French `F-F_Research_Data_Factors_CSV.zip` | f1a8f8fbe751f733 | 13094 |
| JST `JSTdatasetR6.xlsx` | c1bb91fe56ea50d4 | 1408158 |
| World Bank `CMO-Historical-Data-Monthly.xlsx` (updated 2026-12-02) | d7a0549513bec7dc | 588632 |
| datahub `gold.csv` (monthly) | f2a3b3655a7a9d80 | 35764 |
| FRED DTWEXM / DTWEXAFEGS / GS10 | e08d00d921ed0046 / f73ebdba87c49bda / 8c689104d326b3d2 | 233345 / 105438 / 14238 |

## Not done in this pass

* No central-bank or exchange sources for country equity indices: FTSE, Nikkei, Deutsche Börse.
* The French "International Indices" files.
* IMF, World Gold Council, S&P GSCI, Bloomberg and MSCI files (blocked).
* Paid vendors' sample files.
* Which country-equity, currency and foreign-bond ETFs Alpaca can trade, with their histories. That is needed for rule 5,
  in action 9.
* How Shiller builds the bond return series.
