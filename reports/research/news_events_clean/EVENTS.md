# ne-2: minute-scale reaction to informative headlines only: locked run (2020-04-01 – 2021-12-31)

Lock: 4dfa1cd5. Minute coverage: btc 99.8140%, eth 99.8139%. Gate failures: none.

Events: kept, coin-tagged headlines that hq-1 marks informative, with no kept headline of any kind in the 30 minutes before. Units and intervals as ne-1 (σ units; 95%, 10,000 day-clustered bootstrap draws).

* **Primary, BTC informative, minutes 0–14: +0.011 [-0.054, +0.082]** (scored 306 of 319). Reaction present: **no**.
* Pipeline check (pseudo-events 8 days earlier): -0.025 [-0.086, +0.042] (n 258).
* Informative − removed (BTC Q15): +0.004 [-0.068, +0.078].

| group | scored / events | Q15 | pre [−15, 0) | share by 1 / 5 / 15 / 30 min | continuation [5, 30) | [30, 90) | tradable [30, 90) |
|---|---|---|---|---|---|---|---|
| btc|informative|iso30 | 306 / 319 | +0.011 [-0.054, +0.082] | +0.012 [-0.059, +0.093] | -0.24 / -0.69 / -0.42 / -1.56 | +0.542 [-0.445, +1.604] | -1.068 [-2.407, +0.292] | -0.712 [-1.905, +0.460] |
| btc|removed|iso30 | 1963 / 2042 | +0.007 [-0.019, +0.034] | +0.011 [-0.016, +0.038] | 0.12 / 0.19 / 0.15 / 0.17 | +0.207 [-0.131, +0.555] | -0.125 [-0.606, +0.365] | -0.052 [-0.552, +0.454] |
| eth|informative|iso30 | 422 / 438 | +0.008 [-0.056, +0.076] | -0.021 [-0.086, +0.054] | -0.10 / -0.01 / -0.35 / -0.22 | +0.331 [-0.392, +1.082] | -0.112 [-1.218, +0.990] | +0.156 [-0.947, +1.323] |
| eth|removed|iso30 | 2785 / 2889 | -0.021 [-0.044, +0.002] | -0.026 [-0.050, -0.003] | 0.05 / 0.05 / 0.46 / 0.95 | -0.100 [-0.357, +0.155] | -0.346 [-0.768, +0.082] | -0.167 [-0.601, +0.270] |
| btc|informative|iso15 | 707 / 760 | +0.022 [-0.027, +0.073] | +0.035 [-0.018, +0.092] | 0.46 / 1.35 / 1.48 / 3.52 | +0.061 [-0.547, +0.674] | -0.369 [-1.175, +0.429] | -0.531 [-1.256, +0.190] |
| btc|informative|iso60 | 105 / 106 | +0.001 [-0.084, +0.094] | +0.000 [-0.098, +0.110] | -0.22 / -0.55 / -0.03 / -0.46 | -0.486 [-2.076, +1.143] | -0.631 [-2.351, +1.146] | -0.999 [-2.647, +0.693] |
| btc|informative|seconds_only | 126 / 132 | -0.067 [-0.159, +0.036] | -0.090 [-0.170, -0.005] | 0.05 / 0.14 / 0.33 / 0.21 | +0.133 [-1.555, +1.880] | -1.767 [-3.692, +0.033] | -0.676 [-2.470, +1.080] |
| btc|informative|squared | 306 / 319 | -0.129 [-0.415, +0.177] | +0.009 [-0.350, +0.495] | -0.00 / -0.01 / 0.26 / 0.05 | +0.542 [-0.445, +1.604] | -1.068 [-2.407, +0.292] | -0.712 [-1.905, +0.460] |
| btc|informative|off_hour | 255 / 267 | -0.062 [-0.114, -0.010] | +0.003 [-0.074, +0.095] | 0.03 / 0.13 / 0.47 / 0.39 | +0.568 [-0.482, +1.661] | -1.028 [-2.545, +0.486] | -0.290 [-1.660, +1.105] |
| btc|informative|archive_cryptocompare | 90 / 94 | -0.072 [-0.173, +0.051] | -0.097 [-0.192, +0.005] | 0.05 / 0.16 / 0.34 / 0.33 | -0.083 [-2.124, +2.022] | -1.791 [-3.901, +0.232] | -0.432 [-2.436, +1.461] |
| btc|informative|archive_cryptovision | 188 / 196 | +0.058 [-0.023, +0.146] | +0.048 [-0.051, +0.169] | 0.30 / 0.89 / 0.98 / 1.52 | +0.638 [-0.494, +1.853] | -0.754 [-2.611, +1.039] | -0.859 [-2.434, +0.679] |
| btc|informative|archive_cryptopanic | 28 / 29 | -0.036 [-0.200, +0.142] | +0.115 [-0.069, +0.300] | -3.85 / -12.07 / -10.08 / 22.02 | +1.909 [-1.960, +6.115] | -0.855 [-6.009, +3.893] | -0.630 [-4.724, +4.226] |
| btc|informative|year2020 | 141 / 144 | +0.068 [-0.045, +0.198] | +0.039 [-0.081, +0.187] | 0.14 / 0.61 / 0.63 / 0.91 | +0.097 [-1.442, +1.779] | -0.851 [-2.693, +0.977] | -0.628 [-2.397, +1.048] |
| btc|informative|year2021 | 165 / 175 | -0.037 [-0.103, +0.036] | -0.011 [-0.084, +0.069] | 0.01 / 0.16 / 0.26 / 0.04 | +0.922 [-0.334, +2.242] | -1.253 [-3.213, +0.678] | -0.784 [-2.383, +0.840] |

## Abnormal activity by bin (σ units)

| group | [-30, -15) | [-15, -5) | [-5, 0) | [0, 1) | [1, 5) | [5, 15) | [15, 30) | [30, 60) | [60, 120) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| btc|informative|iso30 | +0.007 | +0.020 | -0.004 | +0.094 | +0.045 | -0.011 | +0.030 | -0.034 | +0.001 |
| btc|removed|iso30 | +0.008 | +0.016 | +0.000 | +0.083 | +0.012 | -0.003 | +0.001 | +0.019 | +0.002 |
| eth|informative|iso30 | -0.003 | -0.029 | -0.004 | +0.037 | -0.009 | +0.012 | -0.003 | -0.014 | +0.006 |
| eth|removed|iso30 | +0.019 | -0.028 | -0.022 | -0.033 | -0.001 | -0.028 | -0.022 | -0.001 | -0.009 |
| btc|informative|iso15 | +0.027 | +0.032 | +0.039 | +0.103 | +0.050 | +0.003 | +0.030 | -0.019 | -0.009 |
| btc|informative|iso60 | +0.054 | +0.006 | -0.012 | +0.136 | +0.050 | -0.032 | +0.017 | -0.030 | +0.013 |
| btc|informative|seconds_only | -0.026 | -0.092 | -0.086 | -0.157 | -0.065 | -0.059 | +0.024 | -0.080 | -0.045 |
| btc|informative|squared | -0.117 | +0.092 | -0.158 | +0.024 | +0.020 | -0.205 | +0.106 | -0.242 | -0.094 |
| btc|informative|off_hour | +0.002 | +0.025 | -0.041 | -0.064 | -0.048 | -0.068 | +0.010 | -0.040 | +0.008 |
| btc|informative|archive_cryptocompare | -0.015 | -0.117 | -0.057 | -0.171 | -0.086 | -0.056 | +0.002 | -0.072 | -0.047 |
| btc|informative|archive_cryptovision | +0.029 | +0.071 | +0.003 | +0.266 | +0.131 | +0.008 | +0.032 | -0.015 | +0.027 |
| btc|informative|archive_cryptopanic | -0.064 | +0.112 | +0.122 | -0.207 | -0.110 | +0.011 | +0.115 | -0.038 | -0.023 |
| btc|informative|year2020 | +0.026 | +0.031 | +0.054 | +0.222 | +0.191 | +0.003 | +0.030 | +0.005 | +0.032 |
| btc|informative|year2021 | -0.009 | +0.010 | -0.053 | -0.014 | -0.080 | -0.023 | +0.031 | -0.067 | -0.026 |

## Inspection: 20 seeded BTC informative events, raw closes from the kline files

* 2020-04-02 21:30:39+00:00 · cryptocompare · price · "Bitcoin to Ethereum bridge raises $7.7 million in token sale"  
  close vs minute −1 (bp): -30: -73.8, -5: -6.2, +0: +41.6, +1: +60.4, +5: +64.0, +15: +68.1, +30: +67.3, +60: +50.3
* 2020-04-07 13:31:00+00:00 · cryptovision · other · "Peer-to-Peer Crypto Exchange Paxful Now Lets You Trade Bitcoin for Gold"  
  close vs minute −1 (bp): -30: -40.7, -5: -7.9, +0: +20.1, +1: +22.3, +5: +11.6, +15: -4.9, +30: -53.0, +60: -70.3
* 2020-04-07 18:04:00+00:00 · cryptocompare · other · "Weeks After Bitcoin’s Record Deleveraging, Bithumb Launches 5x Margin Trading"  
  close vs minute −1 (bp): -30: -22.0, -5: +16.3, +0: -5.2, +1: -13.4, +5: -25.3, +15: -42.0, +30: -28.6, +60: -7.3
* 2020-06-04 15:55:00+00:00 · cryptovision · other · "Bittrex, Poloniex Added to Lawsuit Claiming Tether Manipulated Bitcoin Market"  
  close vs minute −1 (bp): -30: -28.0, -5: -23.7, +0: +1.2, +1: +2.5, +5: +25.0, +15: +14.4, +30: +24.1, +60: +2.5
* 2020-07-21 21:19:00+00:00 · cryptovision · other · "Grayscale Moves to List Bitcoin Cash and Litecoin Trusts for OTC Traders"  
  close vs minute −1 (bp): -30: -10.9, -5: +0.0, +0: -0.8, +1: -4.3, +5: -15.2, +15: -29.8, +30: -17.2, +60: -16.3
* 2020-09-02 04:00:11+00:00 · cryptocompare · other · "Major European Stock Exchange Lists First Bitcoin Product"  
  close vs minute −1 (bp): -30: +18.7, -5: +14.2, +0: +7.2, +1: +12.2, +5: +22.8, +15: +27.2, +30: +40.9, +60: +34.8
* 2020-09-03 10:46:00+00:00 · cryptovision · other · "Swiss Canton Zug to Accept Taxes in Bitcoin, Ether From Next Year"  
  close vs minute −1 (bp): -30: +27.6, -5: -3.7, +0: -9.1, +1: -14.8, +5: -19.1, +15: -9.4, +30: -33.3, +60: -29.0
* 2020-09-12 05:18:05+00:00 · cryptocompare · price · "Crypto exchange firm hacked, loses $5.4 in Bitcoin"  
  close vs minute −1 (bp): -30: -10.6, -5: +4.0, +0: +1.8, +1: +1.3, +5: +4.5, +15: +0.0, +30: -1.1, +60: -20.5
* 2020-10-15 18:30:41+00:00 · cryptocompare · other · "‘PolkaBTC’, a tokenized bitcoin on Polkadot, to be launched"  
  close vs minute −1 (bp): -30: +10.5, -5: -5.6, +0: +0.4, +1: +6.3, +5: +8.8, +15: +19.6, +30: +17.4, +60: +63.4
* 2020-10-19 08:26:00+00:00 · cryptovision · other · "Bitcoin Critic Peter Schiff's Bank Under Spotlight in Global Tax Probe"  
  close vs minute −1 (bp): -30: -4.1, -5: +0.9, +0: +3.5, +1: +4.1, +5: +2.0, +15: -2.2, +30: -5.3, +60: -6.8
* 2021-03-31 05:15:00+00:00 · cryptovision · other · "Adam Back unveils Blockstream’s new Bitcoin mining security token"  
  close vs minute −1 (bp): -30: +5.4, -5: +0.4, +0: -3.4, +1: -8.9, +5: -9.1, +15: -11.1, +30: -5.3, +60: +6.0
* 2021-04-07 03:55:00+00:00 · cryptovision · other · "Ripple Granted Access to SEC Documents on Bitcoin, Ether in Ongoing XRP Fight"  
  close vs minute −1 (bp): -30: +30.7, -5: +7.4, +0: +2.7, +1: +5.8, +5: +19.7, +15: -10.2, +30: -100.0, +60: -46.6
* 2021-05-25 02:29:00+00:00 · cryptovision · other · "'This Isn't the Start of OPEC': New Bitcoin Mining Council Just Wants to Promote Greener Practices, Member Says"  
  close vs minute −1 (bp): -30: +105.3, -5: -12.0, +0: -27.5, +1: +6.6, +5: +4.4, +15: +26.3, +30: -83.3, +60: -42.0
* 2021-06-05 16:25:38+00:00 · cryptovision · other · "Miami-Dade Commissioner Wants To Turn County Into Bitcoin Hub"  
  close vs minute −1 (bp): -30: +49.5, -5: +1.5, +0: +13.2, +1: +8.2, +5: +14.2, +15: +3.4, +30: -10.3, +60: +18.6
* 2021-06-07 18:11:30+00:00 · cryptopanic · other · "Bitcoin mining hardware maker Canaan opens new service center in Kazakhstan"  
  close vs minute −1 (bp): -30: +5.0, -5: +14.5, +0: -9.0, +1: -15.2, +5: -27.9, +15: +3.3, +30: -17.7, +60: -56.1
* 2021-07-08 07:21:00+00:00 · cryptovision · price · "Meitu loses $17.3M on Bitcoin, gains $14.7M on Ether"  
  close vs minute −1 (bp): -30: +12.3, -5: +16.3, +0: -4.9, +1: -3.0, +5: -6.5, +15: -87.8, +30: -198.4, +60: -200.3
* 2021-07-10 07:01:28+00:00 · cryptopanic · price · "Israel Seized $7.7M in Bitcoin and Dogecoin Believed to be Controlled by Hamas Terrorist Organization"  
  close vs minute −1 (bp): -30: -29.4, -5: +14.4, +0: -3.9, +1: -10.7, +5: -17.9, +15: -22.6, +30: -6.3, +60: -10.3
* 2021-08-15 17:00:00+00:00 · cryptovision · other · "GoSats launches Bitcoin cashback rewards card in India"  
  close vs minute −1 (bp): -30: +44.2, -5: +3.3, +0: +7.1, +1: -6.9, +5: -43.9, +15: -43.5, +30: -2.4, +60: +27.9
* 2021-09-05 01:00:13+00:00 · cryptocompare · other · "Nigeria plans CBDC rollout, Salvadoran retirees protest Bitcoin Law, Twitter to add BTC and ETH tipping feature: Hodler’s Digest, Aug. 29-Sept. 4"  
  close vs minute −1 (bp): -30: -10.3, -5: -5.5, +0: +2.0, +1: +2.2, +5: -5.3, +15: -22.7, +30: -30.1, +60: -14.2
* 2021-12-27 22:25:19+00:00 · cryptocompare · other · "Susan G. Komen Organization Now Accepts BTC, ETH, SHIB, and Other Cryptocurrencies for Donations"  
  close vs minute −1 (bp): -30: -52.6, -5: -14.7, +0: -8.8, +1: -18.1, +5: -16.3, +15: -35.5, +30: -50.4, +60: -66.6
