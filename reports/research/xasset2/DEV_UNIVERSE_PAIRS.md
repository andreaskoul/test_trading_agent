# xa-2 universe pairs (§6.1): the basis of amendment A4

Development months 2018-08 – 2024-12; daily 1d files of `daily_manifest_2024-12.json`. Pairs (s, o) of symbols meeting rule 1 (typed LEVERAGED removed), rules 2 and 5 and the 60-day peg test, o of higher median quote volume, on at least 40 common days. No model, no target. Written by `research/xasset2/universe_pairs.py`.

* Pair-months: 2,334,433.
* Pair-months with correlation ≥ 0.95: 867; with ≥ 0.97 (the A3 rule's ρ*): 122, of which 81 are unlabelled (neither a claim nor two claims on one underlying).

Labels are the inspection's reading of names (claims on another symbol: WBTC on BTC; BETH and WBETH on ETH; ANT on ETH from 2024-01, Aragon's redemption). No rule reads them.

## Log price ratio range (rule 4a)

* Claims on their underlying: 40 pair-months; largest range 0.0242; largest volume ratio 0.0057.
* Two claims on one underlying: 3 pair-months; largest range 0.0267 (each is also compared with the underlying itself).
* All other pairs: smallest range 0.0370.

Smallest 15 ranges among all pairs:

| month | s | o | corr | range | volume ratio | label |
|---|---|---|---:|---:|---:|---|
| 2023-10 | BETHUSDT | ETHUSDT | 0.9993 | 0.0021 | 0.0025 | claim |
| 2024-11 | WBTCUSDT | BTCUSDT | 0.9996 | 0.0023 | 0.0025 | claim |
| 2023-09 | BETHUSDT | ETHUSDT | 0.9993 | 0.0025 | 0.0018 | claim |
| 2024-12 | WBTCUSDT | BTCUSDT | 0.9995 | 0.0028 | 0.0057 | claim |
| 2024-08 | WBTCUSDT | BTCUSDT | 0.9986 | 0.0039 | 0.0015 | claim |
| 2023-11 | WBTCUSDT | BTCUSDT | 0.9963 | 0.0044 | 0.0004 | claim |
| 2024-10 | WBTCUSDT | BTCUSDT | 0.9997 | 0.0044 | 0.0014 | claim |
| 2023-10 | WBTCUSDT | BTCUSDT | 0.9974 | 0.0045 | 0.0003 | claim |
| 2024-09 | WBTCUSDT | BTCUSDT | 0.9994 | 0.0050 | 0.0013 | claim |
| 2024-07 | WBTCUSDT | BTCUSDT | 0.9988 | 0.0052 | 0.0014 | claim |
| 2023-09 | WBTCUSDT | BTCUSDT | 0.9982 | 0.0052 | 0.0005 | claim |
| 2024-07 | WBETHUSDT | ETHUSDT | 0.9995 | 0.0054 | 0.0012 | claim |
| 2024-12 | WBETHUSDT | ETHUSDT | 0.9996 | 0.0059 | 0.0019 | claim |
| 2023-07 | BETHUSDT | ETHUSDT | 0.9992 | 0.0059 | 0.0022 | claim |
| 2023-08 | BETHUSDT | ETHUSDT | 0.9991 | 0.0060 | 0.0016 | claim |

Smallest 10 ranges among unlabelled pairs:

| month | s | o | corr | range | volume ratio |
|---|---|---|---:|---:|---:|
| 2024-07 | OCEANUSDT | AGIXUSDT | 0.9969 | 0.0370 | 0.3282 |
| 2023-12 | CITYUSDT | BARUSDT | 0.8716 | 0.0431 | 0.7636 |
| 2023-01 | GBPUSDT | AUDUSDT | 0.8089 | 0.0438 | 0.5946 |
| 2023-11 | CITYUSDT | LAZIOUSDT | 0.7069 | 0.0438 | 0.8020 |
| 2023-09 | WBTCUSDT | BETHUSDT | 0.9198 | 0.0440 | 0.6687 |
| 2023-09 | WBTCUSDT | ETHUSDT | 0.9223 | 0.0441 | 0.0012 |
| 2022-12 | GBPUSDT | AUDUSDT | 0.8091 | 0.0448 | 0.5051 |
| 2022-12 | PAXGUSDT | AUDUSDT | 0.7376 | 0.0448 | 0.1994 |
| 2023-09 | BETHUSDT | BTCUSDT | 0.9133 | 0.0478 | 0.0008 |
| 2023-09 | ETHUSDT | BTCUSDT | 0.9156 | 0.0479 | 0.4487 |

Labelled claims, per pair:

| s | o | months | largest range | largest volume ratio |
|---|---|---:|---:|---:|
| ANTUSDT | ETHUSDT | 2 | 0.0242 | 0.0011 |
| BETHUSDT | ETHUSDT | 5 | 0.0127 | 0.0025 |
| WBETHUSDT | ETHUSDT | 15 | 0.0165 | 0.0019 |
| WBTCUSDT | BTCUSDT | 18 | 0.0104 | 0.0057 |

ETH on BTC: smallest range 0.0479 (2023-09); 5% quantile 0.1184; smallest volume ratio 0.1050.

## Inverse and leveraged products (rules 4b and 4c)

Every pair with correlation ≤ −0.80:

| month | s | o | corr | beta |
|---|---|---|---:|---:|
| 2020-04 | BEARUSDT | BTCUSDT | -0.9205 | -2.153 |
| 2020-04 | BEARUSDT | LTCUSDT | -0.9098 | -1.917 |
| 2020-04 | ADAUSDT | BEARUSDT | -0.9045 | -0.446 |
| 2020-04 | BEARUSDT | BCHUSDT | -0.8887 | -1.595 |
| 2020-04 | XLMUSDT | BEARUSDT | -0.8882 | -0.400 |
| 2020-04 | XMRUSDT | BEARUSDT | -0.8867 | -0.430 |
| 2020-04 | BEARUSDT | ETHUSDT | -0.8774 | -1.641 |
| 2020-04 | BEARUSDT | EOSUSDT | -0.8757 | -1.744 |
| 2020-04 | TRXUSDT | BEARUSDT | -0.8747 | -0.458 |
| 2020-04 | MCOUSDT | BEARUSDT | -0.8731 | -0.431 |
| 2020-04 | BEARUSDT | BNBUSDT | -0.8729 | -1.670 |
| 2020-04 | OMGUSDT | BEARUSDT | -0.8709 | -0.483 |
| 2020-04 | IOTAUSDT | BEARUSDT | -0.8641 | -0.454 |
| 2020-04 | BATUSDT | BEARUSDT | -0.8633 | -0.467 |
| 2020-04 | DREPUSDT | BEARUSDT | -0.8595 | -0.625 |
| 2020-04 | BEARUSDT | XRPUSDT | -0.8592 | -2.059 |
| 2020-04 | QTUMUSDT | BEARUSDT | -0.8562 | -0.463 |
| 2020-04 | VETUSDT | BEARUSDT | -0.8546 | -0.511 |
| 2020-04 | NANOUSDT | BEARUSDT | -0.8543 | -0.488 |
| 2020-04 | DENTUSDT | BEARUSDT | -0.8511 | -0.517 |
| 2020-04 | RVNUSDT | BEARUSDT | -0.8502 | -0.515 |
| 2020-04 | XTZUSDT | BEARUSDT | -0.8485 | -0.535 |
| 2020-04 | ETCUSDT | BEARUSDT | -0.8461 | -0.457 |
| 2020-04 | NEOUSDT | BEARUSDT | -0.8451 | -0.396 |
| 2020-04 | BTTUSDT | BEARUSDT | -0.8431 | -0.432 |
| 2020-04 | ONTUSDT | BEARUSDT | -0.8361 | -0.449 |
| 2020-04 | BULLUSDT | BEARUSDT | -0.8344 | -1.206 |
| 2020-04 | ONEUSDT | BEARUSDT | -0.8304 | -0.537 |
| 2020-04 | BEAMUSDT | BEARUSDT | -0.8284 | -0.531 |
| 2020-04 | ATOMUSDT | BEARUSDT | -0.8271 | -0.449 |
| 2020-04 | DOCKUSDT | BEARUSDT | -0.8270 | -0.549 |
| 2020-04 | HCUSDT | BEARUSDT | -0.8260 | -0.509 |
| 2020-04 | DOGEUSDT | BEARUSDT | -0.8237 | -0.262 |
| 2020-04 | ZECUSDT | BEARUSDT | -0.8215 | -0.361 |
| 2020-04 | ZRXUSDT | BEARUSDT | -0.8197 | -0.363 |
| 2020-04 | ERDUSDT | BEARUSDT | -0.8156 | -0.484 |
| 2020-04 | FETUSDT | BEARUSDT | -0.8150 | -0.632 |
| 2020-04 | WINUSDT | BEARUSDT | -0.8111 | -0.467 |
| 2020-04 | ZILUSDT | BEARUSDT | -0.8105 | -0.454 |
| 2020-04 | MATICUSDT | BEARUSDT | -0.8093 | -0.542 |
| 2020-04 | KEYUSDT | BEARUSDT | -0.8093 | -0.498 |
| 2020-04 | HOTUSDT | BEARUSDT | -0.8091 | -0.412 |
| 2020-04 | BEARUSDT | LINKUSDT | -0.8081 | -1.353 |
| 2020-04 | FTMUSDT | BEARUSDT | -0.8068 | -0.565 |
| 2020-04 | RLCUSDT | BEARUSDT | -0.8065 | -0.559 |
| 2020-04 | IOSTUSDT | BEARUSDT | -0.8021 | -0.463 |
| 2020-04 | FUNUSDT | BEARUSDT | -0.8007 | -0.559 |

Every pair with correlation ≥ 0.95 and beta ≥ 1.5:

| month | s | o | corr | beta |
|---|---|---|---:|---:|
| 2022-07 | CELRUSDT | DASHUSDT | 0.9550 | 1.501 |
| 2019-01 | ICXUSDT | BTCUSDT | 0.9623 | 1.519 |
| 2020-04 | FETUSDT | BTCUSDT | 0.9565 | 1.736 |
| 2020-04 | BULLUSDT | BTCUSDT | 0.9761 | 3.301 |

## Peg lapses (rule 3')

Months at which a symbol passes the 60-day peg test (sd ratio ≥ 0.25) although it failed the test at one of the 12 previous month starts after its current history began (rule 5):

| month | symbol | sd ratio | last failed | its ratio then |
|---|---|---:|---|---:|
| 2018-11 | TUSDUSDT | 0.286 | 2018-10 | 0.138 |
| 2021-09 | GBPUSDT | 0.375 | 2021-08 | 0.208 |
| 2021-10 | GBPUSDT | 0.266 | 2021-08 | 0.208 |
| 2022-04 | PAXGUSDT | 0.282 | 2022-03 | 0.234 |
| 2022-05 | PAXGUSDT | 0.294 | 2022-03 | 0.234 |
| 2022-09 | GHSTUSDT | 0.261 | 2022-08 | 0.240 |
| 2022-10 | AUDUSDT | 0.252 | 2022-09 | 0.216 |
| 2022-10 | GBPUSDT | 0.255 | 2022-09 | 0.158 |
| 2022-11 | AUDUSDT | 0.302 | 2022-09 | 0.216 |
| 2022-11 | GBPUSDT | 0.362 | 2022-09 | 0.158 |
| 2022-11 | PAXGUSDT | 0.301 | 2022-10 | 0.227 |
| 2022-12 | AUDUSDT | 0.281 | 2022-09 | 0.216 |
| 2022-12 | GBPUSDT | 0.295 | 2022-09 | 0.158 |
| 2022-12 | GHSTUSDT | 0.267 | 2022-11 | 0.233 |
| 2022-12 | PAXGUSDT | 0.305 | 2022-10 | 0.227 |
| 2023-01 | AUDUSDT | 0.270 | 2022-09 | 0.216 |
| 2023-01 | GBPUSDT | 0.268 | 2022-09 | 0.158 |
| 2023-01 | GHSTUSDT | 0.369 | 2022-11 | 0.233 |
| 2023-01 | PAXGUSDT | 0.282 | 2022-10 | 0.227 |
| 2023-02 | AUDUSDT | 0.316 | 2022-09 | 0.216 |
| 2023-02 | GBPUSDT | 0.263 | 2022-09 | 0.158 |
| 2023-02 | GHSTUSDT | 0.634 | 2022-11 | 0.233 |
| 2023-02 | PAXGUSDT | 0.283 | 2022-10 | 0.227 |
| 2023-03 | AUDUSDT | 0.266 | 2022-09 | 0.216 |
| 2023-03 | GHSTUSDT | 1.321 | 2022-11 | 0.233 |
| 2023-04 | GHSTUSDT | 1.665 | 2022-11 | 0.233 |
| 2023-04 | PAXGUSDT | 0.279 | 2023-03 | 0.247 |
| 2023-05 | GHSTUSDT | 1.600 | 2022-11 | 0.233 |
| 2023-05 | PAXGUSDT | 0.289 | 2023-03 | 0.247 |
| 2023-06 | AUDUSDT | 1.756 | 2023-05 | 0.220 |
| 2023-06 | GHSTUSDT | 1.454 | 2022-11 | 0.233 |
| 2023-06 | PAXGUSDT | 0.322 | 2023-03 | 0.247 |
| 2023-07 | GHSTUSDT | 1.213 | 2022-11 | 0.233 |
| 2023-07 | PAXGUSDT | 0.276 | 2023-03 | 0.247 |
| 2023-08 | GBPUSDT | 0.267 | 2023-07 | 0.245 |
| 2023-08 | GHSTUSDT | 1.182 | 2022-11 | 0.233 |
| 2023-08 | PAXGUSDT | 0.257 | 2023-03 | 0.247 |
| 2023-09 | EURUSDT | 0.258 | 2023-08 | 0.229 |
| 2023-09 | GBPUSDT | 0.393 | 2023-07 | 0.245 |
| 2023-09 | GHSTUSDT | 1.348 | 2022-11 | 0.233 |
| 2023-09 | PAXGUSDT | 0.261 | 2023-03 | 0.247 |
| 2023-10 | GBPUSDT | 0.378 | 2023-07 | 0.245 |
| 2023-10 | GHSTUSDT | 1.540 | 2022-11 | 0.233 |
| 2023-11 | GHSTUSDT | 1.125 | 2022-11 | 0.233 |
| 2023-11 | PAXGUSDT | 0.312 | 2023-10 | 0.247 |
| 2023-12 | GBPUSDT | 0.372 | 2023-11 | 0.202 |
| 2023-12 | PAXGUSDT | 0.273 | 2023-10 | 0.247 |
| 2024-01 | GBPUSDT | 0.445 | 2023-11 | 0.202 |
| 2024-01 | PAXGUSDT | 0.342 | 2023-10 | 0.247 |
| 2024-02 | PAXGUSDT | 0.279 | 2023-10 | 0.247 |
| 2024-05 | PAXGUSDT | 0.338 | 2024-04 | 0.218 |
| 2024-06 | PAXGUSDT | 0.405 | 2024-04 | 0.218 |
| 2024-07 | PAXGUSDT | 0.329 | 2024-04 | 0.218 |
| 2024-08 | PAXGUSDT | 0.327 | 2024-04 | 0.218 |
| 2024-11 | PAXGUSDT | 0.283 | 2024-10 | 0.228 |
| 2024-12 | PAXGUSDT | 0.380 | 2024-10 | 0.228 |

Lapses: 56.
