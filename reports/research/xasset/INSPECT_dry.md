# xa-1 dry run: content inspection

Written by `research/xasset/inspect_dry.py` from the dry run's cached refits (2021, open window). Each section opens outputs next to their source.

## 1. Hourly bars against the raw 1-minute files

| coin | hour (UTC) | minutes file / raw | close file / raw | rv file / raw | n_ret file / raw | quote vol file / raw |
|---|---|---|---|---|---|---|
| ETHUSDT | 2021-06-06 02:00 | 60 / 60 | 2681.25 / 2681.25 | 6.553e-05 / 6.553e-05 | 60 / 60 | 8.69346e+07 / 8.69346e+07 |
| BCHUSDT | 2021-01-19 06:00 | 60 / 60 | 519.19 / 519.19 | 0.0001073 / 0.0001073 | 60 / 60 | 7.91089e+06 / 7.91089e+06 |
| BTTUSDT | 2021-09-22 04:00 | 60 / 60 | 0.003214 / 0.003214 | 7.893e-05 / 7.893e-05 | 60 / 60 | 624583 / 624583 |
| NEOUSDT | 2021-12-03 00:00 | 60 / 60 | 36.56 / 36.56 | 4.738e-05 / 4.738e-05 | 60 / 60 | 363265 / 363265 |
| BNBUSDT | 2021-11-18 05:00 | 60 / 60 | 575 / 575 | 2.977e-05 / 2.977e-05 | 60 / 60 | 2.07892e+07 / 2.07892e+07 |
| XLMUSDT | 2021-03-05 00:00 | 60 / 60 | 0.39502 / 0.39502 | 0.0006103 / 0.0006103 | 60 / 60 | 8.43471e+06 / 8.43471e+06 |
| AXSUSDT | 2021-11-20 07:00 | 60 / 60 | 128.42 / 128.42 | 2.588e-05 / 2.588e-05 | 60 / 60 | 3.63089e+06 / 3.63089e+06 |
| CHZUSDT | 2021-02-19 12:00 | 60 / 60 | 0.05409 / 0.05409 | 0.0007286 / 0.0007286 | 60 / 60 | 4.08186e+06 / 4.08186e+06 |
| BTCUSDT | 2021-04-25 04:00 | 1 / 1 | 49683.9 / 49683.9 | 1.898e-06 / 1.898e-06 | 1 / 1 | 292226 / 292226 |

Rows that differ: 0 of 9. The last row is inside the 2021-04-25 exchange outage (A1).

## 2. Universe (point in time)

* 2021-01 (30): AAVE, ADA, ALGO, ATOM, AXS, BCH, BNB, BTC, CHZ, DASH, DOT, EGLD, ETC, ETH, FIL, INJ, LINK, LTC, NEAR, NEO, RUNE, THETA, TRX, UNI, VET, XLM, XMR, XRP, XTZ, ZIL
* 2021-06 (30): AAVE, ADA, ATOM, AVAX, BCH, BNB, BTC, BTT, CAKE, CHZ, DASH, DOGE, DOT, ETC, ETH, FIL, FTM, LINK, LTC, LUNA, MATIC, NEO, RUNE, SOL, THETA, TRX, UNI, VET, XLM, XRP
* 2021-12 (30): ADA, ALGO, ATOM, AVAX, AXS, BNB, BTC, CHZ, DOGE, DOT, DYDX, EGLD, ETH, FIL, FTM, GALA, ICP, LINK, LTC, LUNA, MANA, MATIC, NEAR, SAND, SHIB, SOL, THETA, TRX, VET, XRP

## 3. Variance forecasts at 24 h against the realised variance from raw minutes

| coin | decision (UTC) | 24·σ30 (naive) | V0 | D | ridge | realised (file) | realised (raw) |
|---|---|---:|---:|---:|---:|---:|---:|
| SOLUSDT | 2021-09-07 01:00 | 0.00807 | 0.00782 | 0.0181 | 0.0119 | 0.0682 | 0.0682 |
| RUNEUSDT | 2021-07-09 06:00 | 0.0128 | 0.00893 | 0.00893 | 0.00752 | 0.00786 | 0.00786 |
| FTMUSDT | 2021-09-15 20:00 | 0.0205 | 0.0192 | 0.0242 | 0.0179 | 0.00922 | 0.00922 |
| MATICUSDT | 2021-12-29 22:00 | 0.00845 | 0.0069 | 0.00711 | 0.00633 | 0.00385 | 0.00385 |
| ATOMUSDT | 2021-08-01 20:00 | 0.00492 | 0.0068 | 0.00779 | 0.00669 | 0.00434 | 0.00434 |
| THETAUSDT | 2021-12-06 11:00 | 0.00517 | 0.0112 | 0.0171 | 0.00836 | 0.00491 | 0.00491 |
| XMRUSDT | 2021-07-05 14:00 | 0.00459 | 0.00503 | 0.00322 | 0.00315 | 0.00243 | 0.00243 |
| LUNAUSDT | 2021-10-07 07:00 | 0.0108 | 0.00744 | 0.00665 | 0.00759 | 0.0101 | 0.0101 |

QLIKE means over all scored 24 h rows of 2021 (lower is better):

* V0: 0.2151; forecast/realised median 1.305
* B-vol: 0.2067; forecast/realised median 1.285
* ridge: 0.2028; forecast/realised median 1.248
* gbm: 0.2207; forecast/realised median 1.326
* D: 0.2091; forecast/realised median 1.316
* D-noNews: 0.2095; forecast/realised median 1.325
* D-noX: 0.2134; forecast/realised median 1.343

## 4. The D-ret-24 book: first three rebalances

* 2021-01-01 00:00: 30 coins; predicted top 6: BTC +1.4%, ETH -1.0%, THETA +5.6%, DOT -10.6%, UNI -8.1%, NEAR -2.4%; bottom 6: NEO +1.4%, INJ +0.8%, XLM +3.5%, EGLD +5.4%, AXS +10.3%, XRP +8.1%; book: 6 long, 6 short, gross -744.1 bp, turnover 2.00
* 2021-01-02 00:00: 30 coins; predicted top 6: BTC +9.7%, DOT +11.2%, THETA +22.1%, ETH +6.3%, ALGO +2.4%, UNI +2.6%; bottom 6: LTC +8.5%, TRX +1.3%, XRP -7.1%, XLM -3.5%, CHZ -7.2%, INJ -11.6%; book: 7 long, 8 short, gross +1083.6 bp, turnover 1.04
* 2021-01-03 00:00: 30 coins; predicted top 6: BTC +2.6%, ETH +26.3%, DOT +10.1%, UNI +13.6%, RUNE +14.9%, THETA -11.4%; bottom 6: EGLD +5.6%, ZIL -6.3%, INJ +22.8%, XLM +7.1%, CHZ +1.4%, XRP +2.2%; book: 8 long, 9 short, gross +29.8 bp, turnover 0.47

Over 2021: 359 rebalances; longs 9.3 and shorts 9.6 on average; turnover 0.78 per rebalance.

Realised 24 h returns at 2021-01-01 00:00, panel against raw minutes (last close before the decision and before decision + 24 h):

| coin | panel | raw |
|---|---:|---:|
| BTCUSDT | +1.411% | +1.411% |
| ETHUSDT | -1.020% | -1.020% |
| THETAUSDT | +5.583% | +5.583% |
| EGLDUSDT | +5.407% | +5.407% |
| AXSUSDT | +10.272% | +10.272% |
| XRPUSDT | +8.138% | +8.138% |

Rows that differ: 0 of 6.

D-ret-24 book by quarter of 2021 (mean net at 7 bp per day, refit at the quarter's start): Q1: +68.7 bp, Q2: +112.3 bp, Q3: -5.8 bp, Q4: +36.9 bp

Mean rank correlation of D's 24 h forecast with the coin's past 24 h return: +0.276; of the past 24 h return with the next 24 h return (2021 momentum if > 0): -0.020.

## 5. Buckets and S4

Bucket shares of 2021 decision hours: 0: 0.179, 1: 0.157, 2: 0.212, 3: 0.240, 4: 0.035, 5: 0.177

* S4 vol-target D: mean leverage 0.56; annualised volatility scaled 0.55, unscaled 1.10 (target 0.60)
* S4 vol-target V0: mean leverage 0.57; annualised volatility scaled 0.55, unscaled 1.10 (target 0.60)
