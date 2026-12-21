# Minute-scale price reaction to crypto headlines: locked run (2020-04-01 – 2021-12-31)

Lock: 6bb4a26c. Minute coverage: btc 99.8140%, eth 99.8139%. Gate failures: none.

Activity is mean |r| per minute divided by the event's own σ (mean |r| over the 24 h ending 31 minutes before), minus the same for its quiet controls; intervals are 95%, from 10,000 day-clustered bootstrap draws.

## Q1 and the pipeline check (BTC, *other* headlines, isolated 30 min)

* **Q1, abnormal activity over minutes 0–14: -0.007 [-0.038, +0.026]** (events scored 1259 of 1308; their raw activity 1.005 σ). Reaction present: **no**.
* Pipeline check, pseudo-events (8 days earlier, ±60 min): +0.021 [-0.026, +0.071] (n 1032); contains 0: **yes**.

## Every group

| group | scored / events | Q15 | pre [−15, 0) | share by 1 / 5 / 15 / 30 min | continuation [5, 30) | [30, 90) | tradable [30, 90) |
|---|---|---|---|---|---|---|---|
| btc|other|iso30 | 1259 / 1308 | -0.007 [-0.038, +0.026] | -0.004 [-0.037, +0.032] | -2.40 / -2.88 / 2.74 / 3.74 | +0.164 [-0.287, +0.613] | -0.072 [-0.708, +0.572] | -0.358 [-0.959, +0.262] |
| btc|price|iso30 | 1010 / 1053 | +0.025 [-0.013, +0.066] | +0.028 [-0.010, +0.067] | 0.07 / 0.17 / 0.30 / 0.46 | +0.363 [-0.078, +0.822] | -0.477 [-1.210, +0.253] | +0.129 [-0.612, +0.848] |
| eth|other|iso30 | 1708 / 1778 | -0.022 [-0.049, +0.007] | -0.029 [-0.059, +0.005] | 0.03 / 0.07 / 0.52 / 1.01 | -0.226 [-0.578, +0.117] | -0.188 [-0.716, +0.339] | +0.067 [-0.490, +0.640] |
| eth|price|iso30 | 1499 / 1549 | -0.012 [-0.043, +0.019] | -0.022 [-0.050, +0.007] | 0.05 / 0.03 / 0.28 / 0.71 | +0.166 [-0.184, +0.516] | -0.460 [-1.037, +0.103] | -0.343 [-0.936, +0.257] |
| btc|other|iso15 | 2673 / 2832 | -0.003 [-0.027, +0.022] | -0.007 [-0.031, +0.018] | -0.10 / -0.09 / 0.08 / 0.34 | -0.004 [-0.298, +0.292] | -0.272 [-0.698, +0.166] | -0.390 [-0.815, +0.034] |
| btc|other|iso60 | 466 / 477 | -0.018 [-0.063, +0.029] | -0.011 [-0.066, +0.050] | -0.38 / -0.20 / 0.69 / 1.23 | -0.012 [-0.766, +0.727] | -0.096 [-1.108, +0.895] | -0.404 [-1.383, +0.550] |
| btc|other|seconds_only | 670 / 692 | -0.044 [-0.080, -0.006] | -0.049 [-0.088, -0.008] | 0.03 / 0.24 / 0.73 / 1.01 | +0.093 [-0.516, +0.699] | -0.199 [-1.116, +0.685] | +0.096 [-0.784, +0.984] |
| btc|other|squared | 1259 / 1308 | -0.128 [-0.246, -0.005] | -0.020 [-0.185, +0.164] | -0.00 / 0.12 / 0.39 / 0.50 | +0.164 [-0.287, +0.613] | -0.072 [-0.708, +0.572] | -0.358 [-0.959, +0.262] |
| btc|other|archive_cryptocompare | 602 / 625 | -0.036 [-0.076, +0.005] | -0.057 [-0.095, -0.016] | -0.00 / 0.24 / 0.86 / 1.30 | +0.084 [-0.614, +0.829] | +0.225 [-0.717, +1.156] | +0.417 [-0.520, +1.368] |
| btc|other|archive_cryptovision | 532 / 554 | +0.038 [-0.017, +0.092] | +0.053 [-0.012, +0.123] | 0.39 / 0.90 / 1.05 / 1.29 | +0.119 [-0.492, +0.725] | +0.138 [-0.812, +1.100] | -1.197 [-2.073, -0.289] |
| btc|other|archive_cryptopanic | 125 / 129 | -0.053 [-0.117, +0.017] | +0.013 [-0.067, +0.098] | -0.10 / -0.81 / -2.10 / -1.03 | +0.739 [-0.671, +2.158] | -2.396 [-4.492, -0.362] | -0.522 [-2.135, +1.186] |
| btc|other|year2020 | 624 / 633 | -0.006 [-0.053, +0.044] | -0.015 [-0.066, +0.041] | -0.31 / -0.52 / 0.20 / 0.98 | -0.078 [-0.719, +0.558] | +0.224 [-0.637, +1.086] | +0.023 [-0.840, +0.890] |
| btc|other|year2021 | 635 / 675 | -0.007 [-0.048, +0.037] | +0.007 [-0.036, +0.054] | 0.11 / -0.05 / -0.31 / 0.42 | +0.401 [-0.214, +1.051] | -0.363 [-1.276, +0.549] | -0.733 [-1.640, +0.153] |

## Abnormal activity by bin (σ units)

| group | [-30, -15) | [-15, -5) | [-5, 0) | [0, 1) | [1, 5) | [5, 15) | [15, 30) | [30, 60) | [60, 120) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| btc|other|iso30 | -0.001 | +0.002 | -0.014 | +0.086 | +0.004 | -0.020 | -0.002 | +0.003 | -0.009 |
| btc|price|iso30 | +0.018 | +0.034 | +0.018 | +0.083 | +0.032 | +0.017 | +0.014 | +0.023 | +0.015 |
| eth|other|iso30 | +0.019 | -0.029 | -0.027 | -0.019 | -0.005 | -0.028 | -0.021 | +0.000 | -0.006 |
| eth|price|iso30 | +0.013 | -0.026 | -0.012 | -0.030 | +0.003 | -0.016 | -0.019 | -0.006 | -0.009 |
| btc|other|iso15 | +0.004 | -0.012 | +0.004 | +0.059 | -0.002 | -0.010 | -0.010 | -0.013 | -0.015 |
| btc|other|iso60 | -0.011 | +0.007 | -0.046 | +0.145 | -0.017 | -0.035 | -0.014 | +0.003 | +0.014 |
| btc|other|seconds_only | -0.026 | -0.043 | -0.062 | -0.027 | -0.048 | -0.044 | -0.017 | +0.000 | -0.018 |
| btc|other|squared | -0.036 | +0.049 | -0.158 | +0.015 | -0.157 | -0.130 | -0.036 | -0.083 | -0.201 |
| btc|other|archive_cryptocompare | -0.037 | -0.057 | -0.057 | +0.002 | -0.038 | -0.039 | -0.019 | +0.006 | -0.005 |
| btc|other|archive_cryptovision | +0.043 | +0.065 | +0.029 | +0.211 | +0.069 | +0.008 | +0.009 | -0.005 | -0.012 |
| btc|other|archive_cryptopanic | -0.013 | +0.017 | +0.005 | -0.038 | -0.067 | -0.049 | +0.027 | +0.026 | -0.014 |
| btc|other|year2020 | -0.015 | -0.010 | -0.023 | +0.136 | +0.023 | -0.031 | -0.022 | -0.000 | +0.007 |
| btc|other|year2021 | +0.013 | +0.014 | -0.005 | +0.038 | -0.013 | -0.009 | +0.017 | +0.007 | -0.025 |

## Inspection: 20 seeded BTC *other* events, raw closes from the kline files

* 2020-04-08 12:00:00+00:00 · cryptovision · other · "Wrapped Bitcoin Aims to Kick-Start DeFi on Tezos Blockchain"  
  close vs minute −1 (bp): -30: -53.1, -5: -31.3, +0: +27.3, +1: +37.5, +5: +31.3, +15: +28.0, +30: -58.9, +60: -8.3
* 2020-04-10 00:00:26+00:00 · cryptocompare · other · "Bitcoin tokenized on Ethereum for liquidity may drive Ether's value"  
  close vs minute −1 (bp): -30: +12.6, -5: +11.9, +0: +2.8, +1: +5.7, +5: -10.6, +15: -35.6, +30: -12.8, +60: +10.0
* 2020-04-10 10:41:45+00:00 · cryptocompare · other · "Bitcoin and Ethereum On-Chain Analysis: Consistency Persists with Short-Term Bear Threat"  
  close vs minute −1 (bp): -30: -17.0, -5: -8.2, +0: +2.7, +1: +1.2, +5: +7.1, +15: +2.6, +30: -2.4, +60: -26.0
* 2020-04-13 16:15:00+00:00 · cryptovision · other · "Bitcoin Vaults: Developer Bryan Bishop Releases Prototype for Secure On-Chain Storage"  
  close vs minute −1 (bp): -30: -34.6, -5: +13.3, +0: +3.6, +1: +13.7, +5: +24.1, +15: -41.7, +30: -18.9, +60: -24.1
* 2020-06-01 03:59:00+00:00 · cryptovision · other · "FXCoin Strategist: Weaker Yuan Could Lead to a Stronger Bitcoin"  
  close vs minute −1 (bp): -30: -10.4, -5: -1.0, +0: -0.7, +1: +6.6, +5: +5.5, +15: +24.4, +30: +11.8, +60: -7.8
* 2020-07-02 07:30:00+00:00 · cryptovision · other · "Why Bitcoin Bulls Are Betting on Explosive Growth in India"  
  close vs minute −1 (bp): -30: -10.9, -5: -4.5, +0: -3.7, +1: -4.2, +5: +3.2, +15: +2.3, +30: -5.3, +60: -18.5
* 2020-07-31 16:00:00+00:00 · cryptovision · other · "Bitcoin News Roundup for July 31, 2020"  
  close vs minute −1 (bp): -30: -53.7, -5: -20.7, +0: +28.3, +1: -27.6, +5: +46.8, +15: +68.8, +30: -63.7, +60: +3.5
* 2020-08-08 18:00:02+00:00 · cryptocompare · other · "Over 231,000 Bitcoin sold – Can the market absorb it all?"  
  close vs minute −1 (bp): -30: -35.1, -5: -6.3, +0: -9.9, +1: -9.2, +5: -19.8, +15: -23.1, +30: -17.9, +60: -18.3
* 2020-08-16 22:00:37+00:00 · cryptocompare · other · "BitPay and Coinbase Launch an Instant, Zero Fee Service for Bitcoin, Ethereum, XRP, Bitcoin Cash and USDC"  
  close vs minute −1 (bp): -30: +18.7, -5: +1.5, +0: +4.1, +1: -9.8, +5: -12.2, +15: -9.7, +30: +11.5, +60: +50.7
* 2020-10-02 18:15:00+00:00 · cryptovision · other · "Bulls Exit BitMEX Bitcoin Futures Market"  
  close vs minute −1 (bp): -30: -16.9, -5: -6.7, +0: +2.9, +1: -5.5, +5: -4.4, +15: -5.7, +30: -9.6, +60: -14.8
* 2020-10-02 23:27:48+00:00 · cryptocompare · other · "Romania to auction confiscated bitcoin and ether"  
  close vs minute −1 (bp): -30: -17.1, -5: -3.3, +0: -1.8, +1: -1.9, +5: -6.5, +15: -1.7, +30: -0.2, +60: -24.4
* 2021-04-11 21:00:00+00:00 · cryptovision · other · "Reddit reminisces defunct ‘Bitcoin faucet’ website that gave away 19,700 BTC for free"  
  close vs minute −1 (bp): -30: +10.1, -5: -21.7, +0: -19.3, +1: -13.4, +5: -18.3, +15: -21.1, +30: -34.3, +60: -30.2
* 2021-04-16 02:41:00+00:00 · cryptovision · other · "Jim Cramer cashes out half his 'phoney money' Bitcoin to pay off mortgage"  
  close vs minute −1 (bp): -30: +10.1, -5: +13.1, +0: -2.7, +1: -7.2, +5: -2.2, +15: -22.4, +30: -2.7, +60: +5.9
* 2021-06-01 22:53:13+00:00 · cryptovision · other · "Turkey's Central Bank Weighs In on Bitcoin Energy Concerns as Regulation Looms"  
  close vs minute −1 (bp): -30: +11.0, -5: -37.5, +0: +10.3, +1: -12.3, +5: -4.3, +15: +34.8, +30: +62.4, +60: +49.0
* 2021-06-16 22:06:00+00:00 · cryptovision · other · "SEC opens to comments on whether to approve VanEck Bitcoin ETF"  
  close vs minute −1 (bp): -30: -22.7, -5: -7.4, +0: +7.3, +1: +10.4, +5: -6.0, +15: -18.9, +30: -58.5, +60: -99.2
* 2021-06-18 05:01:00+00:00 · cryptovision · other · "Goldman Sachs analysts divided over whether Bitcoin is an 'investable asset class'"  
  close vs minute −1 (bp): -30: -12.5, -5: +11.4, +0: -8.4, +1: -19.7, +5: -30.2, +15: -12.9, +30: +10.6, +60: -103.8
* 2021-07-01 07:04:42+00:00 · cryptopanic · other · "Bitcoin, Ethereum, Cardano and One Explosive Altcoin Could See Huge Gains in July, According to Crypto Trader Lark Davis"  
  close vs minute −1 (bp): -30: +194.7, -5: -22.8, +0: -4.1, +1: -8.3, +5: -25.3, +15: -22.1, +30: -20.5, +60: -36.1
* 2021-07-27 08:22:00+00:00 · cryptocompare · other · "Bitcoin, Ethereum Correct Gains; Amazon Denies Rumor, Tesla Still Holds BTC"  
  close vs minute −1 (bp): -30: -70.2, -5: -17.5, +0: +1.0, +1: -0.0, +5: +10.0, +15: -6.9, +30: -0.4, +60: -24.2
* 2021-09-09 23:20:00+00:00 · cryptovision · other · "What Is a Bitcoin Futures ETF?"  
  close vs minute −1 (bp): -30: -24.6, -5: +2.3, +0: +1.9, +1: -4.6, +5: +20.0, +15: -10.8, +30: -40.0, +60: -22.6
* 2021-09-12 01:00:45+00:00 · cryptocompare · other · "Hip Hop Star Ja Rule Discusses the Growing NFT Space and Crypto — ‘I Like the Fact That Bitcoin Is Decentralized’"  
  close vs minute −1 (bp): -30: +6.7, -5: -4.9, +0: -7.0, +1: +7.1, +5: -0.4, +15: -28.3, +30: -26.6, +60: -8.4
