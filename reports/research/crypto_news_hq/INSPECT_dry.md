# cn-1h dry run: content inspection (CLAUDE.md rule 11; PLAN_H1 §6)

Dry run `READ_dry.json` (development window, 2021 scored, training from 2020; code 2e14e57e). Quality gate passed.

**Counts against what was expected.**
* Kept informative headlines in 2021: 10,153. `APPLY.json`, via `HQ.json`, expects 10,150. The 80% bar is 8,120.
* Scored rows at 1 h:
  * 34,618 at t, of 34,674 candles with target and M;
  * 33,816 with every placebo image defined.
  * The second count equals `EXPECTED_ROWS_hq.json`'s dry count exactly.
* Rows lost to undefined placebo images: 2.3–2.4% at every horizon (C4, C5).

**The first kept informative headlines of 2021** (stream, L = 30 min, θ = 0.94; the clean root):

| available (UTC) | title |
|---|---|
| 2021-01-01 12:34 | Chainlink User Receives $11,000 in Donations After Losing $45,000 in Smart Contract Error |
| 2021-01-01 18:26 | Monero, Zcash, Dash to Be Removed from Bittrex. Will Regulators Crack Down on Privacy Coins? |
| 2021-01-01 18:49 | Bittrex To Delist Privacy Coins Monero, ZCash and Dash in Two Weeks |
| 2021-01-01 19:01 | Bittrex to Delist 'Privacy Coins' Monero, Dash and Zcash |
| 2021-01-02 05:07 | 2017 Parity wallet hacker begins moving ETH |
| 2021-01-02 10:30 | Celsius Network confirms ADA will be added in Q2 2021 |
| 2021-01-02 12:09 | XRP Community Launches Petition to The White House to Deem XRP a Currency |
| 2021-01-02 14:00 | Ripple receives first XRP installment of 2021 |
| 2021-01-02 16:35 | XRP enthusiasts seek to force White House's hand on SEC suit |
| 2021-01-02 19:30 | IOTA Co-founder Schiener Considers Partnership and Bridge to Cardano |

* All ten are events: a loss, delistings, a hack follow-up, a listing, legal and policy actions, a partnership.
* None is a price report. A regular expression for "price/drops/surges/… N%" matches none of them.
* Only 10 informative headlines survive in the first two days of 2021. All headlines gave several times that.

**Not opened:** the feature rows at these candles. The dry run built them in memory and does not save them. This note
checks the input stream and the counts, not individual feature values.
