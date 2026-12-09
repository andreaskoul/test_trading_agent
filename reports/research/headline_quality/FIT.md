# hq-1 fit: headline-quality filter

Written by `research/headline_quality/fit.py` under `PREREG_headline_quality.md`. Labels are an AI reading (one reader, Claude, titles only); precision and recall are measured against that reader.

**Result: PASS**

Train 600 titles (176 informative); held-out 200 (52 informative).

## Choice on the training set (5-fold OOF log-loss)

| model | C | OOF log-loss |
|---|---|---|
| emb | 0.03 | 0.5642 |
| emb | 0.1 | 0.5035 |
| emb | 0.3 | 0.4261 |
| emb | 1 | 0.3524 |
| emb | 3 | 0.3110 |
| emb | 10 | 0.2991 |
| tfidf | 0.3 | 0.5145 |
| tfidf | 1 | 0.4508 |
| tfidf | 3 | 0.4107 |
| tfidf | 10 | 0.4010 |
| tfidf | 30 | 0.4169 |
| **best emb** | 10 | 0.2991 |
| **best tfidf** | 10 | 0.4010 |
| **best avg** | None | 0.3158 |

Chosen: **emb**. Threshold t = **0.61**.
OOF at t: kept 134, precision 0.858, recall 0.653.

## Held-out contract (scored once)

| quantity | value | 90% Wilson | bar |
|---|---|---|---|
| precision | 0.897 | [0.790, 0.953] | ≥ 0.80 |
| recall | 0.673 | [0.560, 0.769] | ≥ 0.50 |
| M share of kept | 0.026 | | ≤ 0.05 |

Kept 39 of 200; by label: E 34, B 1, D 1, M 1, A 2, L 0, P 0, X 0.

### Held-out errors (read)

| id | label | p | kept | title |
|---|---|---|---|---|
| h010 | E | 0.39 | no | Coinbase Co-Founder Backs Plan to Build Crypto Link Between Bitcoin and Ethereum |
| h072 | E | 0.55 | no | Blockchain Payments Platform Chia on an ‘Accelerated Timeline' to IPO |
| h078 | A | 0.70 | yes | How India’s Crypto Covid Relief Fund is cashing out amid the country’s legal roadblocks |
| h114 | B | 0.39 | no | Crypto.com on a price tear as Cardano, TRON plummet on eToro delist news |
| h249 | M | 0.72 | yes | Bitcoin (BTC) Short Trades Worth $82M Got Liquidated |
| h269 | E | 0.17 | no | Bitcoin Miner Marathon Says It Still Has Access to $142M at Signature Bank |
| h339 | E | 0.04 | no | Bored Ape Yacht Club (BAYC) NFT sells for over $1 Million – is the NFT frenzy back? |
| h349 | E | 0.35 | no | Grimace Forever: McDonald's Is Giving Away Free NFTs That You Can't Trade |
| h382 | E | 0.56 | no | Monero (XMR) Wallet Hacked: Is Coin No Longer Safe? |
| h384 | E | 0.30 | no | Bitcoin Network Fails to Produce Block for More Than an Hour |
| h403 | B | 0.33 | no | Solana-Based Altcoin Instantly Explodes Over 75% After Project Makes Big Announcement |
| h428 | E | 0.57 | no | Ethereum Spot ETF Approval: New Deadline Sparks Anticipation |
| h464 | E | 0.44 | no | VC firm Maven11 returns up 54% amid DeFi market recovery |
| h483 | A | 0.75 | yes | Ethereum Spot ETFs Will Be Approved In May? 6 Analysts Revealed Their Forecasts |
| h525 | E | 0.14 | no | Jack Dorsey's Block Will Reinvest 10% of Bitcoin Profits Into BTC |
| h533 | E | 0.54 | no | Vanguard Appoints Crypto-Friendly Salim Ramji as CEO, Sparks Speculation on Bitcoin ETFs |
| h556 | E | 0.27 | no | Franklin Templeton Explores New Crypto Fund With Altcoins: Is Altcoin Season Coming? |
| h616 | E | 0.30 | no | ‘Moon’ or ‘Doom’? OKX Launches Bitcoin Price Guessing Game on Telegram |
| h697 | E | 0.15 | no | Thailand’s SEC Proposes New Crypto Regulations: Potential Opportunities for High-Net-Worth Investors in Bitcoin and Beyond |
| h754 | B | 0.06 | no | Bitcoin (BTC) Nears $100K, and Altcoins Surge as SEC Confirms Gensler’s Exit |
| h776 | D | 0.96 | yes | Mt. Gox Makes New Transfers After Bitcoin Plunges to $92K |
