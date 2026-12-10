# cn-1h validation read: content inspection (CLAUDE.md rule 11)

Read `READ_validation.json` (2022–24 scored; lock `LOCK_hq.json`, code 5e44f0abefca). Quality gate passed.

**Counts against what was expected.**
* Kept informative headlines after the stream (L = 30 min, θ = 0.94), with the hq-1 `APPLY.json` count in brackets:
  * 2022: 13,875 (13,861);
  * 2023: 17,921 (17,914);
  * 2024: 33,322 (33,263).
* All three are within 0.2% of the expected count. The 2021 dry run showed the same small excess (10,153 against 10,150).
* Scored rows at 1h:
  * 105,187 at t, equal to cn-1;
  * 103,900 with every placebo image defined.
  * Both match `EXPECTED_ROWS_hq.json` (C5 gate).

**Informative headlines in 2022–24**, from `research/headline_quality/inspect_read_h1.py 2022 2024` on the clean root.
The table counts every coin, not only the BTC/ETH sets the read uses.

| year | informative headline rows | unique titles | price-report matches |
|---|---:|---:|---:|
| 2022 | 19,257 | 14,216 | 75 |
| 2023 | 24,393 | 18,302 | 80 |
| 2024 | 43,595 | 34,722 | 191 |

**2022, 8 drawn with seed 20261210**

| time (UTC) | archive | title |
|---|---|---|
| 2022-03-09 12:56 | cryptovision | Chad DePue, Former Snapchat Director of Engineering, Moves to Uniswap Labs |
| 2022-04-24 21:25 | cryptocompare | U.S. Treasury Sanctions Three Ethereum (ETH) Wallets With Ties to North Korean Hacker Group |
| 2022-05-18 13:00 | cryptovision | FTX, Liberty City Lead $20M Raise for Dev Platform DoraHacks |
| 2022-06-29 10:50 | cryptovision | Crypto Fund Three Arrows Capital Ordered to Liquidate: Report |
| 2022-08-02 01:35 | cryptocompare | Prominent Chinese Ethereum Miner Wants to Resist Merge, Create Fork |
| 2022-11-22 21:13 | cryptovision | Mango Exploiter's Funds Get Liquidated After Roiling Aave Using $20M of Borrowed Curve Tokens |
| 2022-12-01 22:46 | cryptocompare | Iris Energy Faces Miner Loss As Economics Worsen |
| 2022-12-15 02:44 | cryptocompare | BitGo refused to unwind $50 million in wrapped bitcoin for Alameda |

**2023, 8 drawn with seed 20261210**

| time (UTC) | archive | title |
|---|---|---|
| 2023-03-01 14:54 | cryptopanic | RT @despace_berlin: despace berlin, @brtmoments , and @fx_hash_ are excited to announce a partnership program showcasing the intersection… |
| 2023-05-03 20:15 | cryptocompare | Solana’s Phantom Wallet Goes Multichain, Overhauls NFTs |
| 2023-05-18 08:44 | cryptovision | Montenegro prosecutors appeal against Do Kwon’s bail terms |
| 2023-05-31 22:11 | cryptocompare | T-Mobile’s Parent Company Becomes Validator on Polygon (MATIC) Network |
| 2023-06-22 18:37 | cryptopanic | Tron Founder Justin Sun Unstakes $30M of Ether from Lido, Sends Tokens to Huobi |
| 2023-07-03 17:35 | cryptovision | DeGods NFT Project Ditches ‘Stupid’ Roadmaps, Embraces ‘Early Facebook’ Vibes for Next Moves |
| 2023-09-18 21:40 | cryptocompare | Canto to migrate into a ZK-powered Layer 2 on Ethereum |
| 2023-12-07 14:38 | cryptocompare | Bitcoin Price Exceeds $44,000 After Theft from Bitfinex Exchange |

**2024, 8 drawn with seed 20261210**

| time (UTC) | archive | title |
|---|---|---|
| 2024-02-22 15:00 | cryptovision | Ondo Finance Integrates Tokenized Treasuries Onto Aptos |
| 2024-03-11 21:30 | cryptopanic | $2 Million Hacked From This DeFi Protocol |
| 2024-04-13 21:18 | cryptocompare | Coinbase appeals key point in SEC lawsuit |
| 2024-06-06 13:11 | cryptovision | Fleek and Polygon Labs Join Hands on Highly Performant, Permissionless Cloud Services |
| 2024-07-11 08:09 | cryptovision | Texas Jury Acquits Crypto Miner Marathon of Noise Violations Following Local Residents’ Complaints |
| 2024-07-24 15:19 | cryptovision | Protocol Village: Hemi Labs Announces 'Hemi' as Modular L2 Focused on Interoperability Between Bitcoin, Ethereum |
| 2024-12-04 19:04 | cryptocompare | Botanix Labs Final Testnet Launches for Bitcoin Layer 2 |
| 2024-12-17 13:00 | cryptovision | Tether backs European stablecoin firm StablR amid USDT uncertainty |

**What the price-report matches are.**
* 273 unique 2022–24 titles match the pattern; 181 of them carry a BTC or ETH tag, out of 49,986 tagged titles (0.4%).
* I read 25 of the matches, drawn with seed 1 in a one-off command; the script does not print them. Nearly all name
  an event and the move it caused. Examples:
  * "DeFi Protocol Convergence Hacked, CVG Token Plunges 99% on Curve";
  * "Tesla Launches Dogecoin Payments in Online Shop, Price Jumps 17%".
* hq-1 keeps such titles by design: class B, "a price or market move attributed to a named, specific, new event"
  (`PREREG_headline_quality.md`, line 18).
* Some matches are macro releases or rates, not prices, for example "US CPI Falls to 2.9%". These are class E.
* No bare "BTC drops 5%" title appears in the samples above.

**Not opened:** the feature rows. The read does not save them.
