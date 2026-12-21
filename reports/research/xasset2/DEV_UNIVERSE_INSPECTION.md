Read on 2026-12-10, under the rules of amendment A4, before any model was fitted. I read the tables above against the
symbols' names and the registry. Names were used for this reading only; no rule reads a name.

* **Rule 1'.** 40 USDT pairs are typed LEVERAGED, all of them UP/DOWN tokens. None of them is ever eligible.
  * Coins whose names end in UP or DOWN but are not typed LEVERAGED stay eligible. The contract test plants such a name
    (JUPUSDT).
* **Rule 3 (the 60-day test).** It excluded 17 symbols: stablecoins (TUSD, USDC, BUSD, PAX, USDP, FDUSD, USDS, SUSD, UST,
  USDSB), fiat pairs (EUR, GBP, AUD, AEUR, EURI), tokenised gold (PAXG), and GHST in three months of its bonding-curve
  pricing.
* **Rule 3' (the memory).** It excluded 6 symbols: PAXG, GHST, GBP, AUD, TUSD and EUR. It removed a symbol from a top 30
  twice, and both are the leaks that A4 was written for: TUSD in 2018-11 and EUR in 2023-09.
  * GHST is a coin. The memory held it out for 13 months, but it never ranked in a top 30.
* **Rule 4'.** It excluded exactly the wrapped, staked and redeemable claims and the two untyped FTX tokens:
  * claims: WBTC on BTC (18 months), WBETH on ETH (15), BETH on ETH (5), and ANT on ETH (2: 2024-01 and 2024-02, during
    Aragon's redemption);
  * the inverse token BEAR (2020-04);
  * the leveraged token BULL (2020-04).
  * No distinct coin is excluded. The A3 rule excluded 31 symbols for correlation alone, in 43 symbol-months. Under
    A4 all of them are eligible in every one of those months.
* **Kept.** 182 distinct symbols. Every name is a crypto asset: layer-1 coins, tokens, memecoins, one fan token (OG) and
  two gas tokens (GAS, ONG).
  * Renamed or migrated tickers fall in separate months: LEND then AAVE, ERD then EGLD, BCC then BCHABC, LUNA then LUNC.
  * The new LUNA restarts on 2022-05-31 (rule 5).
  * POL, the successor of MATIC, is not in any top 30 through 2024-12.
* **BTC and ETH** are in every one of the 77 decision months (2018-08 – 2024-12).
* **Independent recomputation.** `research/xasset2/check_universe_sample.py` recomputes part of the record from the raw
  1d zip files with its own reader (the csv module; no code from `universe.py`). It found 0 mismatches in 266 checks:
  * 168 median quote volumes, for every member of 6 sample months (2018-11, 2020-04, 2021-05, 2022-06, 2023-09,
    2024-12);
  * the 42 recorded statistics of the rule-4' exclusions;
  * the 56 sd ratios of the rule-3' exclusions;
  * zero-trade days inside a member's 30-day coverage window, of which there are none.
  * Failure controls: three planted faults each made the check fail. They were one median volume raised by 1%, one
    exclusion statistic raised by 0.001, and one memory ratio raised by 0.001. The clean record passed.
* **Not checked here.** The test window (2025-01 – 2026-11) is not computed before the lock. A claim whose ratio drifts by
  more than 3% in 60 days, or an inverse or leveraged product outside A4's bounds, would enter the test universe.

**Addendum, A6 (2026-12-10).** Comparing the minute download with the universe found BCHABCUSDT in the 2019-12
universe, although its daily bars end on 2019-11-28 (Binance's rename to BCH) and it has no minute file for December.
* `DEV_UNIVERSE_LASTDAY.md` lists every member-month of the A4 universe whose bars stop before or during its month. Of
  2,194, BCHABC 2019-12 is the only one without a bar on the day before m. Six members stop trading during their month
  (BCC, BCHSV, LEND, LUNA, RNDR, MATIC). Those stops are delistings and swaps after the decision, so they are data.
* Rule 2' (a bar on the day before m) removes BCHABC from 2019-12, and ICX enters. No other universe changes.
* `check_universe_sample.py` now also checks every member's bar on the day before its month (check 4).
  * On the A4 universe it fails on exactly 2019-12 BCHABCUSDT.
  * On the A6 universe it passes: 2,459 checks, 0 mismatches. The total differs from 2,460 by one rule-3' ratio,
    because GBP's 2024-01 exclusion is now recorded under rule 2'.
