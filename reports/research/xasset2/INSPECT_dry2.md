# xa-2 dry run: content inspection

Written by `research/xasset2/inspect_dry2.py` from the dry run's record and cached refits (2024, open window). Each section opens outputs next to their source.

## 1. Hourly bars against the raw 1-minute files

| coin | hour (UTC) | minutes file / raw | close file / raw | rv file / raw | n_ret file / raw | quote vol file / raw |
|---|---|---|---|---|---|---|
| DOTUSDT | 2024-12-18 03:00 | 60 / 60 | 8.364 / 8.364 | 0.0001008 / 0.0001008 | 60 / 60 | 2.31731e+06 / 2.31731e+06 |
| 1000SATSUSDT | 2024-08-21 11:00 | 60 / 60 | 0.0003017 / 0.0003017 | 6.913e-05 / 6.913e-05 | 60 / 60 | 1.0602e+06 / 1.0602e+06 |
| FETUSDT | 2024-03-05 05:00 | 60 / 60 | 1.7844 / 1.7844 | 0.0009447 / 0.0009447 | 60 / 60 | 6.63662e+06 / 6.63662e+06 |
| SUIUSDT | 2024-12-14 13:00 | 60 / 60 | 4.5347 / 4.5347 | 0.0001141 / 0.0001141 | 60 / 60 | 1.67142e+07 / 1.67142e+07 |
| RUNEUSDT | 2024-06-28 17:00 | 60 / 60 | 3.992 / 3.992 | 6.212e-05 / 6.212e-05 | 60 / 60 | 1.5617e+06 / 1.5617e+06 |
| FLOKIUSDT | 2024-04-16 10:00 | 60 / 60 | 0.00014017 / 0.00014017 | 0.0005628 / 0.0005628 | 60 / 60 | 4.20314e+06 / 4.20314e+06 |
| BNBUSDT | 2019-10-14 09:00 | 60 / 60 | 18.1097 / 18.1097 | 6.804e-05 / 6.804e-05 | 60 / 60 | 857063 / 857063 |
| ETHUSDT | 2018-10-19 19:00 | 60 / 60 | 205.38 / 205.38 | 1.646e-05 / 1.646e-05 | 60 / 60 | 1.91181e+06 / 1.91181e+06 |
| ICXUSDT | 2019-03-16 00:00 | 60 / 60 | 0.3429 / 0.3429 | 0.0003204 / 0.0003204 | 60 / 60 | 140020 / 140020 |
| BTCUSDT | 2019-11-13 02:00 | 0 / 0 | nan / nan | 0 / 0 | 0 / 0 | 0 / 0 |

Rows that differ: 0 of 10. The last row is inside the 2019-11-13 exchange outage (no bars: minutes 0).

## 2. Universe (point in time)

* 2018-08 (12): BTC, EOS, ETH, BCC, ADA, NEO, BNB, XRP, LTC, IOTA, XLM, QTUM
* 2020-03 (30): BTC, ETH, BCH, BNB, XRP, LTC, EOS, ETC, LINK, TRX, XTZ, ADA, XLM, DASH, ZEC, NEO, ATOM, MATIC, VET, ICX, ONT, XMR, QTUM, ALGO, IOTA, IOST, BAT, BTT, RVN, HBAR
* 2022-05 (30): BTC, ETH, LUNA, BNB, NEAR, SOL, DOGE, XRP, SHIB, AVAX, ZIL, ADA, DOT, FTM, JASMY, GALA, TRX, FIL, WAVES, SAND, RUNE, MATIC, SLP, ATOM, ETC, EOS, VET, AXS, KNC, MANA
* 2024-01 (30): BTC, ETH, SOL, XRP, AVAX, BNB, ADA, DOGE, OP, TIA, MATIC, ARB, LINK, INJ, DOT, NEAR, RUNE, SEI, LUNC, DYDX, SHIB, FIL, FTT, ATOM, BAKE, SUI, FTM, RNDR, ICP, LTC
* 2024-12 (30): BTC, ETH, DOGE, SOL, XRP, PEPE, BNB, ADA, SUI, NEIRO, SHIB, WIF, BONK, AVAX, WLD, NEAR, ARB, XLM, ENA, FLOKI, DOT, FET, TRX, APT, BOME, LTC, LINK, HBAR, RUNE, FTM

## 3. News inputs in the panel against the news run's files

* FTMUSDT at 2023-08-05 16:00: flag 1; coin m24h_0 panel 10.957 / file 10.957; market m24h_0 9.9002 / 9.9002; all 65 + 94 values equal
* SHIBUSDT at 2022-01-02 16:00: flag 1; coin m24h_0 panel 8.9942 / file 8.9942; market m24h_0 9.786 / 9.786; all 65 + 94 values equal
* XTZUSDT at 2020-09-10 13:00: flag 1; coin m24h_0 panel 9.8951 / file 9.8951; market m24h_0 9.9499 / 9.9499; all 65 + 94 values equal
* ENJUSDT at 2021-04-11 23:00: flag 1; coin m24h_0 panel 9.5194 / file 9.5194; market m24h_0 9.7186 / 9.7186; all 65 + 94 values equal
* XRPUSDT at 2024-11-10 00:00: flag 1; coin m24h_0 panel 9.5419 / file 9.5419; market m24h_0 10.09 / 10.09; all 65 + 94 values equal
* ETHUSDT at 2022-03-07 20:00: flag 1; coin m24h_0 panel 9.9758 / file 9.9758; market m24h_0 9.9546 / 9.9546; all 65 + 94 values equal

Rows that differ: 0 of 6. Rows with the union run's flag on: 1,307,784 of 1,589,140.

## 4. Variance forecasts at 24 h against the realised variance from raw minutes

| coin | decision (UTC) | 24·σ30 (naive) | V0 | D-P | D-PN | ridge | realised (file) | realised (raw) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| INJUSDT | 2024-03-08 23:00 | 0.00546 | 0.00468 | 0.00494 | 0.00483 | 0.00511 | 0.00216 | 0.00216 |
| SUIUSDT | 2024-12-08 15:00 | 0.00579 | 0.00341 | 0.00379 | 0.00304 | 0.00316 | 0.00409 | 0.00409 |
| BCHUSDT | 2024-04-27 22:00 | 0.00413 | 0.0016 | 0.00133 | 0.00177 | 0.00146 | 0.000565 | 0.000565 |
| ENAUSDT | 2024-07-11 06:00 | 0.00655 | 0.00854 | 0.00728 | 0.00701 | 0.00719 | 0.00695 | 0.00695 |
| WLDUSDT | 2024-10-04 14:00 | 0.00386 | 0.00504 | 0.00381 | 0.0039 | 0.00493 | 0.00365 | 0.00365 |
| FTTUSDT | 2024-01-05 02:00 | 0.0136 | 0.0092 | 0.00923 | 0.0126 | 0.01 | 0.0153 | 0.0153 |

Realised variances that differ from the raw files: 0 of 6.

QLIKE means over all scored 24 h rows of 2024 (lower is better):

* V0: 0.1938; forecast/realised median 1.315
* B-vol: 0.1919; forecast/realised median 1.295
* ridge: 0.1919; forecast/realised median 1.284
* gbm: 0.1832; forecast/realised median 1.301
* D-P: 0.1774; forecast/realised median 1.271
* D-PN: 0.1853; forecast/realised median 1.283
* D-PN-pca: 0.1843; forecast/realised median 1.259
* D-PN-noCC: 0.1934; forecast/realised median 1.284

## 5. The P-ret-24 book (D-P): first three rebalances

* 2024-01-01 00:00: 30 coins; predicted top 5: BNB +0.5%, ETH +3.1%, MATIC +4.6%, XRP +2.2%, BTC +4.5%; bottom 5: FTT +2.7%, TIA +17.8%, ICP -2.6%, RUNE +3.6%, BAKE +14.9%; book 6 long, 6 short, gross -459.8 bp, turnover 2.00
* 2024-01-02 00:00: 30 coins; predicted top 5: BNB -0.4%, ETH +0.1%, LTC -2.3%, DOGE -1.0%, BTC +1.7%; bottom 5: FIL -5.2%, NEAR +3.4%, ICP +8.0%, FTT -0.7%, BAKE -11.7%; book 7 long, 9 short, gross +54.3 bp, turnover 0.95
* 2024-01-03 00:00: 30 coins; predicted top 5: BTC -4.7%, ETH -6.2%, XRP -6.8%, BNB +1.2%, DOGE -10.0%; bottom 5: TIA -4.6%, OP -6.4%, FTT -12.0%, NEAR -3.9%, BAKE -19.0%; book 7 long, 8 short, gross +528.1 bp, turnover 0.73

Over 2024: 366 rebalances; net at 7 bp +10.48 bp per rebalance.

Realised 24 h returns at 2024-01-01 00:00, panel against raw minutes (last close before t and before t + 24 h):

| coin | panel | raw |
|---|---:|---:|
| BNBUSDT | +0.545% | +0.545% |
| ETHUSDT | +3.075% | +3.075% |
| MATICUSDT | +4.636% | +4.636% |
| ICPUSDT | -2.634% | -2.634% |
| RUNEUSDT | +3.603% | +3.603% |
| BAKEUSDT | +14.932% | +14.932% |

Rows that differ: 0 of 6.

## 6. Gate failure controls (read2.gate on the dry run's inputs)

* Clean: passes
* 1% of 2024's scored 24 h rows dropped: fails as it must (2024 H24: unexplained loss 2620 rows / not expected 0 (A7 1a))
* one non-finite D-P forecast: fails as it must (D-P vol24: non-finite forecasts on scored rows)
* ridge's 4 h forecasts constant in the second refit: fails as it must (ridge vol4: constant forecasts in a refit)
* 2024-03 with 20 eligible symbols: fails as it must (months with < 25 eligible symbols: {'2024-03': 20} (A7 1c))
* a frozen map's sha256 changed: fails as it must (frozen news maps or hq-1 scores differ from the files; news run 20200101_20241231: frozen model files differ from the lock's sha256; news run 20200101_20241231_nocc: frozen model files differ from the)
* one unplaced headline in the noCC run's manifest: fails as it must (news run 20200101_20241231_nocc: kept headlines without a coordinate or an A3 assignment {'A3_unassigned_with_state': 0, 'pca10': 0, 'umap10': 1} (A7 item 3))

RESULT PASS
