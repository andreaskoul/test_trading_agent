# M-1 data: downloads, content contracts and the gold source (action 7)

Written 2026-12-15 by Claude. Data preparation for the pre-registered M-1 read (`PREREG_M1.md`, a draft, not locked).
No signal was computed and no strategy return was looked at. N stays at 97.

## What was downloaded

`python3 -I -W ignore research/multiasset/data_m1.py --download` wrote `research/multiasset/data/m1_20261215/` on
2026-12-15 (09:00–09:22 UTC), 36 files. `manifest.json` gives each file's source, time, size and sha256. The folder
is frozen at first use (CLAUDE.md rule 4). The script refuses to fetch again a file it already saved; a new
download is a new folder and needs a dated amendment.

| group | files | source | committed |
|---|---|---|---|
| Ken French | US 3-factor monthly (US Mkt-RF and RF), US 3-factor daily, international country returns | Dartmouth data library, "202610 CRSP" vintage | **no**: the terms bar redistribution. `french/` is ignored by git; the sha256 is in the manifest |
| FRED | DGS10; DEXJPUS, DEXUSUK, DEXSZUS, DEXCAUS, DEXUSAL; DTB4WK; IR3TIB01 for JP, GB, CH, CA, AU; SPASTT01 share-price indices for US, JP, DE, GB, FR, AU, CA | fredgraph.csv | yes |
| ETFs | SPY, EWJ, EWG, EWU, EWQ, EWA, EWC, IEF, FXY, FXB, FXF, FXC, FXA, IAU: date, close, adjusted close, dividends, from inception to 2026-11-30 | yfinance 1.8.0, `Ticker.history(auto_adjust=False)` | yes |

* The French daily file is byte-identical to the one the book check used (CSV sha256 `f163a4c7…96dab1`, BOOK.md).
* Transport, as it happened:
  * The first run saved the French files and the ETFs. All 12 FRED series then failed, through `requests` (a proxy
    error) and then through curl (HTTP/2 stream errors).
  * Two causes were found: FRED gives an empty reply to a custom user agent, and HTTP/2 streams broke. The script
    now uses curl with its default user agent over HTTP/1.1.
  * A resume run fetched only the missing files. Files already saved were not fetched again.
  * The OECD share-price series were added in a later resume run, for the confirmation rule below.

## Content contracts (PREREG section 3; `data_m1.py --build`)

`--build` writes `research/multiasset/data_m1.json` first and exits 1 if any contract fails. Result: **status ok, no
defects**.

* Every file's sha256 matches the manifest.
* The checks per series:
  * **Typed content:** no HTML page; FRED's header must name the series asked for; the French files must carry
    "CRSP" or "Dollar"/"Mkt", and their missing-value code −99.99 is a defect.
  * **Month-ends:** a month's value is the last one in the calendar month. It must be dated within 7 days of the
    month-end, and no month may be missing between a series' first and last month. Values after 2026-11-30 are
    never read.
  * **ETFs:** positive, finite adjusted closes. The last session must be 2026-11-30.
  * **|monthly return| > 50%** is a defect unless confirmed (next section).
* **Coverage against what was expected:** 8,337 market-months of 8,337. That is 14 markets, each from its registered
  first month to 2026-11: 1975-01 for 12 markets, 1977-01 for Canada, 2005-02 for gold.
* **Bills:** French RF to 2026-10 (its last month), then the mean of DTB4WK's 19 November sessions ÷ 1200. Every
  month lies within [−0.1%, 2%].
* **Splice check:** each proxy must match its ETF in the same month at correlation ≥ 0.90. Lag 0 must also beat the
  proxy shifted a month either way, so a splice that is a month off fails.

| market | proxy until | ETF from | proxy months | splice overlap (months) | corr, same month | proxy a month earlier | a month later |
|---|---|---|---|---|---|---|---|
| US | French US | SPY 1993-02 | 217 | 405 | 0.9873 | 0.0107 | 0.0089 |
| Japan | French country | EWJ 1996-04 | 255 | 357 | 0.9483 | 0.0698 | 0.1516 |
| Germany | French country | EWG 1996-04 | 255 | 357 | 0.9862 | 0.0297 | 0.0340 |
| UK | French country | EWU 1996-04 | 255 | 357 | 0.9728 | 0.0955 | 0.0826 |
| France | French country | EWQ 1996-04 | 255 | 357 | 0.9809 | 0.0206 | 0.0502 |
| Australia | French country | EWA 1996-04 | 255 | 357 | 0.9717 | 0.0125 | 0.0046 |
| Canada | French country (from 1977-01) | EWC 1996-04 | 231 | 357 | 0.9851 | 0.0461 | 0.0481 |
| US 10-year | par bond from DGS10 | IEF 2002-08 | 331 | 292 | 0.9897 | 0.0417 | 0.0321 |
| JPY | spot | FXY 2007-03 | 386 | 237 | 0.9951 | 0.0595 | 0.0741 |
| GBP | spot + carry | FXB 2006-07 | 378 | 235 | 0.9920 | 0.0658 | 0.0672 |
| CHF | spot | FXF 2006-07 | 378 | 245 | 0.9950 | −0.1253 | −0.1188 |
| CAD | spot + carry | FXC 2006-07 | 378 | 244 | 0.9908 | −0.0885 | −0.0879 |
| AUD | spot + carry | FXA 2006-07 | 378 | 244 | 0.9932 | 0.0112 | 0.0158 |
| Gold | none | IAU 2005-02 | 0 | — | — | — | — |

The figures are from `data_m1.json`, `panel.markets.<market>.splice`, as recorded (4 decimals). The "ETF from" month is
the month after the ETF's first price (SPY 1993-01-29, EWJ 1996-03-18, IEF 2002-07-30, FXY 2007-02-13, FXB
2006-06-26, IAU 2005-01-28). Proxy months have the ETF's expense ratio ÷ 12 subtracted (OVERLAP.md fees).

### One month over 50%: UK, January 1975

* French's UK file gives **+54.9%** in dollars for 1975-01. That is the rebound after the December 1974 low.
* As registered, the 50% contract made this a defect, and the read could not have run.
* No outcome had been computed. A rule was added (PREREG change log, 2026-12-15):
  * A month over 50% stands only if the market's OECD share-price index on FRED (SPASTT01…M661N) moves the same way
    by more than half as much, from the month before to the month after.
  * The index is a monthly average. It serves only this check, never a signal or a return.
  * Bonds, currencies and gold have no confirming source, so a month over 50% there stays a defect.
* UK 1975-01: SPASTT01GBM661N rose **+69.9%** from 1974-12 to 1975-02. Confirmed.
* No other month in any market exceeds 50%. The largest is Australia's 1987-10 at −45.2%.

### Hand check of the panel (CLAUDE.md rule 11)

Six panel values were recomputed by hand from raw file lines and match to 1e-12 (`test_data.py`, `t_hand_values`):
* EWJ 2008-10 (−15.57%), from the adjusted closes of 2008-09-30 and 2008-10-31;
* JPY 1985-09 (+10.36%), from DEXJPUS 239.00 → 216.50, inverted, less the fee;
* GBP 1990-05 (+3.53%), from DEXUSUK 1.6389 → 1.6765, plus IR3TIB01GB 15.19% ÷ 1200, less the fee;
* Japan 1990-01 (−5.91%), from the French line `199001  -5.87`, less the fee;
* the US 10-year in 1994-02 (−2.84%), from DGS10 5.70 → 6.15;
* bills 2026-11 (0.331%), from DTB4WK.

## Currencies: carry or spot only (PREREG section 3, third bullet)

The rule: a proxy adds its foreign 3-month rate only if FRED's IR3TIB01 series covers every month from 1975-01 to the
month before the trust's first full month. Applied:

| currency | IR3TIB01 series starts | covers 1975-01 to the trust? | proxy |
|---|---|---|---|
| JPY | 2002-04 | no (327 months missing) | spot only, whole proxy history |
| GBP | 1957-01 | yes | spot + rate |
| CHF | 1999-07 | no (294 months missing) | spot only, whole proxy history |
| CAD | 1956-01 | yes | spot + rate |
| AUD | 1968-01 | yes | spot + rate |

* **Convention, fixed here:** the month's foreign rate ÷ 1200 is added to that month's spot return. That is the same
  convention as the DTB4WK bills.
* **Gap:** JPY and CHF proxies (1975–2006/07) lack the deposit interest the trusts earn, which was mostly below the
  US rate. Their proxy excess returns are therefore biased up by the rate gap, which was largest in the 1980s. The
  trend signal uses excess returns, so this bias reaches the signal.

## Gold (PREREG section 3, gold rule)

The rule names two candidates. A candidate qualifies only if it tracks IAU, or, with no overlap, the other candidate.

| candidate | what it is | qualifies? |
|---|---|---|
| Bundesbank daily fixing, BBEX3.D.XAU.DEM.EA.AC.C01, × the daily DEM/USD rate BBEX3.D.USD.DEM.AA.AC.000 | Frankfurt fixing in DM per kg, 1968-06-18 to 1998-12 | no: ends 1998, no overlap with IAU (2005-02). The other candidate is excluded, so it has nothing to be checked against |
| datahub monthly gold | World Bank monthly average | no: a monthly average, excluded by section 3 |

**Outcome, by the rule as written: gold joins in 2005-02 from IAU** (it enters the book in 2006-02, after 12
months of history). The registered consequence is that power follows the "without gold" row: **0.48** at the paper's
ratio. That is below 0.5. The table is recomputed before the lock with the Alpaca status and the currency trusts'
spreads (PREREG section 13, items 4 and 5). If it is still below 0.5 then, M-1 becomes the precision estimate of
section 10, by the 2026-12-15 change-log rule and without a new decision.

Search for a 1999–2004 month-end gold series, 2026-12-15:

```
Query: Bundesbank BBEX3 keys D.XAU.., M.XAU.., D.XAU.USD.., D.XAU.EUR.., M.XAU.USD..   Date: 2026-12-15
Opened: D.XAU.. (one series, the DM fixing to 1998); M.XAU.. (monthly average only)
Blocked: D.XAU.USD, D.XAU.EUR, M.XAU.USD: HTTP 404 (no such series)
Stopped: no
Conclusion: the Bundesbank's exchange-rate database has no gold price after 1998.

Query: SNB data portal cubes devkum, zimoma, devkua; snbgoldm   Date: 2026-12-14/15
Opened: devkum, zimoma, devkua (no gold series in them)
Blocked: snbgoldm: HTTP 404
Stopped: no
Conclusion: no SNB gold price found in the cubes opened.

Query: FRED GOLDPMGBD228NLBM, GOLDAMGBD228NLBM (London fixes)   Date: 2026-12-15
Opened: none
Blocked: both HTTP 404 (FRED removed them)
Stopped: no

Query: Stooq xauusd daily   Date: 2026-12-15
Opened: none
Blocked: a JavaScript bot check (and once a connection reset). Not circumvented.
Stopped: no

Query: yfinance GC=F, XAUUSD=X   Date: 2026-12-15
Opened: GC=F, daily from 2000-08-30 (a front-month futures series, not spot; not a registered candidate)
Blocked: XAUUSD=X: no data
Conclusion: GC=F would still leave 1999-01 to 2000-07 uncovered, and it is not a registered candidate.
```

Not tried: the LBMA's own price files (their licence for this use was not read) and the IMF's IFS end-of-period
series. Adding a source now would be an amendment. It belongs to the owner, because it changes whether M-1 is a
pass/fail read.

## Other findings for the lock

* **A4 (alpha against the core):** the core is rebuilt from French's daily file, which ends 2026-10-30. The frozen
  data cannot give the core's 2026-11 return. The PREREG change log fixes A4's window at 1976-01 – 2026-10. A4 is a
  point estimate, not a test.
* French's country files end 2025-12. They are only needed to 1996-03, the month before the country ETFs take over.
* French's US monthly file ends 2026-10. US equity uses SPY from 1993-02, and bills use DTB4WK in 2026-11.

## Tests

`python3 -I -W ignore research/multiasset/test_data.py <scratch folder>`. Last run (2026-12-15, with the S12 rates):
"18 tests on the real files, 23 planted code faults: all tests pass and every fault is caught".
* Data faults are planted in a scratch copy of the real files. Each must raise its own defect:
  * a missing month (DGS10 1990-06) and a stale month-end (DEXJPUS 1999-03);
  * SPY's last session dropped, and a zero price;
  * a doubled IEF price level (+100%, no confirming source);
  * the UK confirmation index flattened;
  * French's −99.99 code, and Japan's returns written one row late (a splice a month off);
  * an HTML page, and another series' file under DEXCAUS's name;
  * five years of the US file removed (coverage);
  * an impossible bill rate;
  * a missing AUD rate month, which must switch AUD to spot only.
* Code mutations of `data_m1.py` are each caught, by their named test where one is given. They include:
  * a proxy lagged a month, the fee added instead of subtracted, a currency quote not inverted;
  * carry dropped, or taken in percent per month;
  * the stale, gap, header, HTML, missing-code, coverage, last-day, large-month, confirmation and splice checks
    switched off;
  * bills not divided by 12, values after the window read, and the ETF taking over a month late.

`python3 -I -W ignore research/multiasset/data_m1.py --check` rebuilds `data_m1.json` from the frozen files and fails
if it differs.

## Freeze (action 8)

`manifest.json` (now 37 files, sha256 each, French files included) is committed; its own sha256 is in `data_m1.json`.
The 37th file, FRED `DTB3`, was added on 2026-12-15 for S12 (PREREG change log). `--download` fetched it in resume
mode at 13:09:33Z: 302,009 bytes, sha256 `5cadbc73…`. The other 36 files were not fetched again, and `--build` still
checks each against its recorded sha256. The panel record in `data_m1.json` is unchanged; only the manifest hash and
the new `rates` block differ.
The `DATA_USE.md` row is `data-m1` (data preparation, N unchanged).

## Not done

* Alpaca status of the 14 ETFs (no keys in this container), and the currency trusts' spreads: PREREG section 13,
  items 4 and 5. The Alpaca check is written (`alpaca_m1.py`; "12 tests, 9 planted faults: all tests pass
  and every fault is caught") but not run. To run it on the owner's machine:
  `python3 ~/.claude/hooks/with_secrets.py 'python3 -I research/multiasset/alpaca_m1.py --check'`.
  To run it in a cloud session: an Alpaca paper key saved as a network secret for `paper-api.alpaca.markets` (Basic:
  key ID as username, secret as password), then `--check --proxy-auth`. The test answers are shaped on Alpaca's
  documented asset schema; the first real answers become the fixture.
  **Run 2026-12-26** on the owner's machine (wrapper): `reports/research/multiasset/ALPACA_M1.json`, status ok,
  14 of 14, 7 long-flat (EWG, EWU, EWQ, FXY, FXB, FXC, FXA). Frozen; not to be read again without an amendment.

## S12 rates (added 2026-12-15; PREREG section 11)

`data_m1.load_rates()` reads the rates for S12. It applies no lag; `read_m1` does that.
* **US 3-month:** DTB3 (discount basis), converted day by day to a bond-equivalent yield, 365d/(360 − 91d). Two
  monthly series come from it: the value on the month's last session, and the mean of the month's sessions.
* **US 10-year:** DGS10 on the month's last session.
* **Foreign 3-month:** the five `IR3TIB01` series as published (monthly averages).

Contracts:
* every rate finite and in [−2%, 25%];
* a month-end within 7 days of the month's end;
* at least 15 sessions in every month from 1975-01 to 2026-11;
* values after 2026-11 never read.

Result: status ok. The US series have 623 of 623 months; the foreign coverage is recorded in `data_m1.json`
(`rates`):

| currency | series | first | last | gaps |
|---|---|---|---|---|
| JPY | IR3TIB01JPM156N | 2002-04 | 2026-09 | 0 |
| GBP | IR3TIB01GBM156N | 1957-01 | 2026-01 | 0 |
| CHF | IR3TIB01CHM156N | 1999-07 | 2026-10 | 0 |
| CAD | IR3TIB01CAM156N | 1956-01 | 2026-10 | 0 |
| AUD | IR3TIB01AUM156N | 1968-01 | 2026-10 | 0 |

**Hand values:**
* DTB3 at its bond-equivalent yield: month-end 16.38% at its peak (1981-08); −0.01% (2015-09), the lowest month-end;
  4.31% at 2026-11.
* The 3-month bill was above the 10-year at 2023-06 (5.31% against 3.81%).

**Tests** (in `test_data.py`):
* `t_rates_hand`: month-ends, month means, DGS10 and a GBP value, each against raw lines;
* `t_rates_thin`: a month cut to 10 sessions is a defect;
* `t_rates_range`: a 300% rate is a defect.

Planted faults, each caught:
* the bill discount rate not converted;
* the US mean taken from month-ends;
* the thin-month check switched off;
* the range check switched off.
