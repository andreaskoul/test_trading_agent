# Classifier reading (PREREG_news_events.md §4), 2026-12-09

Read before any price was joined to these headlines. Reader: this Claude Code session (an AI reading, not a person's).
Question for each title: does it report a price move that has happened (yes / no)? Seeded sample (seed 20261209) of
the 2,728 isolated BTC events of 2020–21: 50 classed *price report* by P, 50 classed *other*. Borderline titles were
marked **yes** (the reading that counts against the *other* class).

## Result

* *other* titles that report a move: **10 of 50** (20%). The plan's threshold for extending P is more than 10;
  **P is not extended.** The primary *other* class therefore carries about one title in five that reports a move
  (95% interval for the share, Wilson: 11%–33%). This is reported with the results.
* *price report* titles that do not report a move: **16 of 50** (32%): forecasts, options and mining
  figures, and some substantive news with a dollar amount (a corporate purchase, a bond plan). These are lost from the
  primary class, not added to it.

## Marks

| id | class | published (UTC) | archive | reports a move? | note | title |
|---|---|---|---|---|---|---|
| p01 | price | 2020-01-11 09:41:04 | cryptocompare | yes |  | This Key Reason is Why Bitcoin Cash’s Sudden 14% Rally Won’t Last |
| p02 | price | 2020-01-13 00:00:57 | cryptocompare | yes |  | Grayscale Bitcoin Trust drops 0.26%; registers $2,062 million AUM |
| p03 | price | 2020-01-14 03:26:00 | cryptovision | yes |  | Bitcoin Price Rallies 3.7 Percent to Hit Two-Month High |
| p04 | price | 2020-01-15 01:59:03 | cryptocompare | yes |  | These 2 Factors Show Bitcoin Price Will Drop After Colossal Surge to $8,800 |
| p05 | price | 2020-01-16 06:55:30 | cryptocompare | yes |  | Bitcoin [BTC] Rejects 2nd Attempt at $9000 – Here are the R&S for Top 3 Crypto |
| p06 | price | 2020-02-06 13:30:52 | cryptocompare | no | forecast | How Ethereum Over $200 Will be Bigger Than Five Figure Bitcoin |
| p07 | price | 2020-02-15 21:52:00 | cryptocompare | yes |  | Uptrend Broken? Bitcoin Tumbles Below $10K as Greed Hits 6-Month High |
| p08 | price | 2020-02-16 04:33:28 | cryptocompare | yes |  | Crypto Tidbits: Bitcoin Slides Under $10,000, JP Morgan & Ethereum, and the US’ Cryptocurrency Crackdown |
| p09 | price | 2020-03-07 17:32:17 | cryptocompare | yes |  | Ethereum price rocks over 2 percent high while BTC is stale |
| p10 | price | 2020-03-26 03:26:00 | cryptovision | no | mining difficulty, not price | Bitcoin Mining Difficulty Posts Second-Biggest Percentage Drop in Its History |
| p11 | price | 2020-04-07 07:23:00 | cryptovision | yes |  | Bitcoin Has Gained $600 for 3 Consecutive Mondays — Price Hits $7,400 |
| p12 | price | 2020-04-24 23:02:00 | cryptocompare | no | analysis list | Price Analysis 4/24: BTC, ETH, XRP, BCH, BSV, LTC, EOS, BNB, XTZ, LINK |
| p13 | price | 2020-05-20 11:29:00 | cryptovision | no | open interest | Bitcoin Options: Deribit Exchange Sees Record Open Interest of $1B |
| p14 | price | 2020-06-02 12:39:00 | cryptovision | yes |  | BitMEX Sees Biggest Short Squeeze in 8 Months After Bitcoin Surge |
| p15 | price | 2020-06-13 08:30:08 | cryptocompare | yes |  | Crypto Tidbits: Bitcoin Fails at $10k, Ethereum Coins Explode, Coinbase Looks to Add 18 Altcoins |
| p16 | price | 2020-06-23 02:05:00 | cryptocompare | yes |  | 3 Reasons Why DeFi Tokens Are Outperforming Bitcoin Price |
| p17 | price | 2020-07-20 20:47:00 | cryptovision | yes |  | Market Wrap: Bitcoin Clings to $9,200 While Ethereum Transactions Soar |
| p18 | price | 2020-08-19 17:23:54 | cryptocompare | yes |  | Bitcoin Price Down 3% Today, Trading at $11,800 Now |
| p19 | price | 2020-08-20 10:49:00 | cryptovision | no | forecast | Bitcoin Risks Deeper Drop if Dollar Rebounds |
| p20 | price | 2020-08-30 13:00:00 | cryptovision | no | forecast | The Case for $500,000 Bitcoin |
| p21 | price | 2020-09-01 03:30:10 | cryptocompare | yes |  | Bitcoin Flashes Signs of Technical Strength as Traders Target $12k+ |
| p22 | price | 2020-11-13 04:30:11 | cryptocompare | no | forecast | Analyst: Ethereum And Litecoin Forecast One Last Crash Against Bitcoin |
| p23 | price | 2020-11-25 19:40:36 | cryptocompare | yes |  | Why Ethereum and Altcoins Faced Carnage As Bitcoin Hit $19,500 |
| p24 | price | 2020-12-06 11:28:56 | cryptocompare | yes |  | $20 Billion Added To The Crypto Market Cap As Bitcoin Reclaims $19K And ETH $600 (Weekend Watch) |
| p25 | price | 2020-12-28 09:32:39 | cryptocompare | yes |  | Ethereum Rallies Above USD 700 While Bitcoin Consolidates and XRP Drops |
| p26 | price | 2021-01-14 02:01:05 | cryptocompare | no | AUM | Grayscale’s Bitcoin, Ether and other assets under management at $25 billion ATH |
| p27 | price | 2021-02-15 04:55:33 | cryptocompare | yes |  | Why Ethereum is stagnating behind Bitcoin after its rally to new record-high |
| p28 | price | 2021-02-17 21:40:00 | cryptovision | yes |  | Market Wrap: Bitcoin Rallies On After Passing $50K Psychological Level to $52K |
| p29 | price | 2021-03-23 07:08:58 | cryptopanic | yes |  | Charted: Ripple (XRP) Rallies 10%, Why It Could Outperform BTC and ETH |
| p30 | price | 2021-04-21 00:14:00 | cryptovision | no | options positioning | Bitcoin bears have a $340M lead heading into Friday’s BTC options expiry |
| p31 | price | 2021-04-28 01:31:35 | cryptopanic | no | corporate purchase (substantive news) | Publicly listed game maker Nexon allocates $100 million into buying bitcoin |
| p32 | price | 2021-04-30 20:33:00 | cryptovision | yes |  | Market Wrap: Bitcoin Hits $57K After $4.2B Options Expirations; Ether Steadies at $2.7K |
| p33 | price | 2021-05-01 09:52:02 | cryptopanic | yes |  | Bitcoin Price Pumps, Ethereum Flippening, New Cardano Partnership, Food For BTC & XRP Whales Buying |
| p34 | price | 2021-05-11 02:30:47 | cryptocompare | no | forecast | Morgan Creek’s Mark Yusko Predicts Bitcoin Can Reach $250K in 5 Years |
| p35 | price | 2021-05-25 07:10:00 | cryptopanic | yes |  | Elon Musk Reveals Why He’s Backing Dogecoin Over Bitcoin, Ethereum And Others After His Surprise Call For Upgrade ‘Ideas’ Sends Its Price Sharply Higher |
| p36 | price | 2021-06-14 01:37:00 | cryptovision | yes |  | Bitcoin price moves toward $40K as on-chain and technical analysis favor bulls |
| p37 | price | 2021-06-28 22:05:07 | cryptopanic | yes |  | Crypto Newcomer Backed by Coinbase Soars 50% in One Week, Defying Bitcoin and Altcoin Markets |
| p38 | price | 2021-07-08 04:20:00 | cryptopanic | no | forecast | On-Chain Analyst Expects Bitcoin Price to Explode Due to Impending Supply Shock |
| p39 | price | 2021-07-08 11:10:00 | cryptovision | no | forecast | Bitcoin price will likely shrug off $530M GBTC unlock in July — Analysis |
| p40 | price | 2021-07-18 00:00:00 | cryptovision | yes |  | Here’s one way to trade Bitcoin even as BTC price teeters over an abyss |
| p41 | price | 2021-07-18 12:40:00 | cryptovision | yes |  | Bitcoin sees second-longest bull market drawdown with BTC price 'stuck' at $30K |
| p42 | price | 2021-07-29 02:20:00 | cryptovision | yes |  | Bears scattered as Bitcoin hit $40K, but pro traders remain cautious |
| p43 | price | 2021-08-01 11:20:00 | cryptopanic | yes |  | Panic Is Suddenly Spreading Among Bitcoin, Ethereum, BNB, XRP And Dogecoin Traders Even As The Market Soars Toward A $1.7 Trillion Price |
| p44 | price | 2021-08-03 15:44:04 | cryptocompare | no | forecast | What If Bears Take Control Over Bitcoin & Ethereum Price This Week! |
| p45 | price | 2021-08-05 11:12:00 | cryptovision | yes |  | Bitcoin Again Falters at $40K as Ether Retreats From Two-Month High |
| p46 | price | 2021-09-08 09:30:33 | cryptopanic | yes |  | Coinbase Reveals Serious Warning Amid Sudden $400 Billion Bitcoin And Crypto Price Crash |
| p47 | price | 2021-09-21 17:05:19 | cryptocompare | no | options expiry | Bitcoin & Ethereum Options Expiry on September 24th, What Does This Mean for the BTC and ETH Price? |
| p48 | price | 2021-11-01 08:35:00 | cryptovision | yes |  | Bitcoin Eyes Fed Meeting After Biggest Monthly Price Gain Since December 2020 |
| p49 | price | 2021-11-21 04:54:00 | cryptovision | no | El Salvador bond plan (substantive news) | El Salvador to Create ‘Bitcoin City,’ Use $500M of Planned $1B Bond Offering to Buy More Crypto |
| p50 | price | 2021-11-24 23:30:00 | cryptovision | yes |  | First Mover Asia: Bitcoin Falls in Pre-Holiday Trading; Ether Drops |
| o01 | other | 2020-01-24 00:45:00 | cryptovision | no |  | Bitcoin's Privacy and Scaling Tech Upgrade 'Taproot' Just Took a Big Step Forward |
| o02 | other | 2020-02-11 10:00:00 | cryptovision | no |  | Childhood Friends Battle Over Ownership of North America's Largest Bitcoin Mine |
| o03 | other | 2020-03-29 11:37:48 | cryptocompare | no |  | Crypto Billionaire Jihan Wu Issues Bitcoin (BTC) Halving Alert, Says Ethereum (ETH) Grabbing First-Mover DeFi Advantage |
| o04 | other | 2020-03-30 22:30:02 | cryptocompare | no |  | Bitcoin and DeFi could benefit from each other; can ETH maintain the balance? |
| o05 | other | 2020-04-06 15:10:44 | cryptocompare | yes | performance since a date | All major currencies are outperforming Bitcoin since the stock market peak |
| o06 | other | 2020-04-12 21:30:41 | cryptocompare | no |  | Is Bitcoin walking a tightrope between scalability and centralization? |
| o07 | other | 2020-04-23 23:04:49 | cryptocompare | no |  | Bitcoin money value allows domination of crypto-investment portfolios |
| o08 | other | 2020-06-01 20:29:40 | cryptocompare | yes | borderline: describes price behaviour (a channel) | Bitcoin moving in a weekly channel; a confirmation pattern likely for BTC soon |
| o09 | other | 2020-06-10 18:08:00 | cryptovision | no |  | Human Rights Foundation Funds Bitcoin Privacy Tools Despite 'Coin Mixing' Legal Stigma |
| o10 | other | 2020-06-16 12:00:00 | cryptovision | no |  | First Mover: Negative Rates or More Money Printing – Bitcoin May Benefit Either Way |
| o11 | other | 2020-07-06 21:30:24 | cryptocompare | yes | borderline: "loss"/"gain" read as price | XRP's loss is Bitcoin and Ethereum's gain |
| o12 | other | 2020-07-12 14:45:00 | cryptovision | no |  | Grayscale: 2019 Bitcoin Investor Study |
| o13 | other | 2020-08-09 05:30:00 | cryptocompare | no |  | South Korean Beachgoers Can Now Use Bitcoin to Pay for Services |
| o14 | other | 2020-08-28 12:16:00 | cryptovision | yes |  | Bitcoin, Gold Recover After Jerome Powell Speech Shakes Markets |
| o15 | other | 2020-09-10 03:16:11 | cryptocompare | no |  | DeFi, Stablecoins Push Ethereum Past Bitcoin in Economic Activity |
| o16 | other | 2020-09-14 21:42:00 | cryptovision | no |  | Paxful, Citing Regulations and Its Own 'Risk Tolerance,' Exits Venezuela's P2P Bitcoin Market |
| o17 | other | 2020-10-08 12:43:48 | cryptocompare | no |  | Bitcoin and Altcoins Vulnerable To More Downsides |
| o18 | other | 2020-10-25 22:30:15 | cryptocompare | yes |  | Ethereum Shows Continued Signs of Weakness Against BTC as Uptrend Stalls |
| o19 | other | 2020-11-14 08:53:19 | cryptocompare | no |  | Crypto Twitter Bullies PayPal for its Definitions of Bitcoin, Ethereum, Litecoin and BCH |
| o20 | other | 2020-11-17 12:35:00 | cryptovision | yes |  | Gold Lags Far Behind Bitcoin as Vaccine Optimism Buoys Markets |
| o21 | other | 2020-11-25 17:40:00 | cryptovision | no |  | Long in China’s Shadow, the US Is Becoming a Bitcoin Mining Power Again |
| o22 | other | 2020-12-06 21:40:44 | cryptocompare | no |  | German Bank Launches Bitcoin and Ethereum Fund |
| o23 | other | 2020-12-08 15:37:00 | cryptovision | no |  | RSK Is Changing How It 'Pegs' Bitcoin to Its Sidechain |
| o24 | other | 2020-12-18 21:00:00 | cryptocompare | no |  | How Ethereum may become more resistant to Bitcoin’s control? |
| o25 | other | 2020-12-26 20:00:55 | cryptocompare | no |  | Mike Novogratz Says New Regulations Targeting Crypto Companies, Not Bitcoin or Ethereum |
| o26 | other | 2021-01-01 03:30:00 | cryptocompare | no |  | Happy New Year Of Bitcoin, Ethereum, Alts, DeFi, CBDC & Other Trends! |
| o27 | other | 2021-01-25 23:30:55 | cryptocompare | yes | long-horizon performance | Ethereum Beats Bitcoin Performance Two Years Straight, What’s Next? |
| o28 | other | 2021-02-14 20:05:00 | cryptopanic | no |  | Top 5 cryptocurrencies to watch this week: BTC, BCH, EOS, XMR, XTZ |
| o29 | other | 2021-02-21 21:23:58 | cryptocompare | no |  | Top 5 Crypto Picks Besides Bitcoin to Look at in The Last Week of Feb |
| o30 | other | 2021-03-14 19:20:00 | cryptopanic | no |  | Top 5 cryptocurrencies to watch this week: BTC, ETH, VET, XMR, FTT |
| o31 | other | 2021-04-08 07:37:00 | cryptovision | no |  | Tesla’s landlord accepts crypto — Will Elon Musk pay rent in Bitcoin? |
| o32 | other | 2021-04-21 17:54:00 | cryptovision | no |  | Signature Bank Goes Head-to-Head With Silvergate in Bitcoin-Backed Lending |
| o33 | other | 2021-05-06 04:52:00 | cryptovision | no |  | Signs the Bitcoin hash rate is starting to move away from China |
| o34 | other | 2021-06-09 06:00:13 | cryptovision | no |  | El Salvador Passes Law to Make Bitcoin Legal Tender |
| o35 | other | 2021-06-25 20:30:24 | cryptocompare | no |  | University in Paraguay will take tuition payments in Bitcoin and Ethereum |
| o36 | other | 2021-07-05 16:58:35 | cryptovision | no |  | Bitcoin Mining Is Turning New York Lake Into a 'Hot Tub', Say Locals |
| o37 | other | 2021-07-10 11:50:30 | cryptovision | yes |  | Bitcoin Transaction Fees Sink to 2020 Prices As Bull Run Wanes |
| o38 | other | 2021-07-12 08:00:00 | cryptovision | no |  | Countdown to Grayscale’s big BTC unlock: 5 things to watch in Bitcoin this week |
| o39 | other | 2021-07-15 08:10:00 | cryptovision | yes |  | Bitcoin Trending Down After Earlier Gains |
| o40 | other | 2021-08-31 06:30:57 | cryptocompare | no |  | Venture Capitalist Bill Gurley Prefers Ethereum to Bitcoin, Takes Personal Position in ETH |
| o41 | other | 2021-09-04 20:05:58 | cryptocompare | no |  | Survey: Every Sixth Australian Owns Crypto as Bitcoin Maintains Popularity Crown |
| o42 | other | 2021-09-15 00:40:00 | cryptovision | no |  | Fidelity Prodded SEC to Approve Bitcoin ETF in Private Meeting |
| o43 | other | 2021-09-16 05:00:11 | cryptocompare | no |  | What are the chances of these entities attacking the Bitcoin network |
| o44 | other | 2021-09-20 05:00:31 | cryptocompare | no |  | Why it is ideal to accumulate Bitcoin, Ethereum, Cardano right now |
| o45 | other | 2021-09-26 03:08:26 | cryptocompare | no |  | Rich Dad Poor Dad’s Author Now Invests in ETH After BTC and Gold |
| o46 | other | 2021-10-03 01:30:11 | cryptopanic | no |  | Core Developer says Ethereum needs to ‘look at what Bitcoin is doing’ |
| o47 | other | 2021-10-14 05:39:00 | cryptovision | no |  | Billionaires are backing Bitcoin over gold... but some say Ethereum is even better |
| o48 | other | 2021-10-27 00:08:55 | cryptocompare | no |  | 'We Need to Allow Banks' to Hold Bitcoin: FDIC Chair |
| o49 | other | 2021-11-29 09:27:00 | cryptovision | no |  | India Has No Plans to Recognize Bitcoin as Currency; RBI Working on CBDC Rollout: Reports |
| o50 | other | 2021-12-28 01:00:22 | cryptocompare | yes | 12-month returns | This Year’s Top 10 Crypto Asset Gainers Outshined BTC’s and ETH’s 12-Month Returns |
