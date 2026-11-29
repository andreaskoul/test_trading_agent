# Headline-text study: dry-run content check (2026-11-29, before the development pass and the read)

Inspection of `scores_A.parquet` against its headlines (rule 11). No target was touched.

* **FinBERT-tone and the FinLang probe read headlines sensibly.**
  * Their most-bearish titles are drops and slumps ("Bitcoin Faces 3% Drop…", "Disappointing Launch Day for Hong
    Kong's Bitcoin, Ethereum ETFs as BTC Slumps…").
  * Their most-bullish titles are rises.
  * Their tones correlate 0.49.
* **CryptoBERT is weaker on news headlines.** This is a domain mismatch: it was trained on StockTwits posts.
  * It is biased bullish: mean P(bullish) 0.37 against P(bearish) 0.05.
  * Its tone correlates only 0.13–0.15 with the other two.
  * It misreads some titles, for example "Bitcoin (BTC) Price Pumps Towards $45,000 as Reporter Claims SEC to Approve…"
    among its most bearish.
  * Its daily bearish share still rises on crash days: 2022-06-13 0.079 against a 90-day mean of 0.039; 2022-11-09
    0.057 against 0.040.
* **No change follows.** The primary remains CryptoBERT, as registered. Changing it after seeing the scores would
  break the pre-registration. FinBERT-tone (Y2) and the FinLang probe (Y3) are the registered secondaries.
* **Coverage** of the panel, 2020-07 – 2024-12: archive A 100% of rows; archive B 95.8% (days without a Yahoo
  headline drop out).
* **Throughput** (Apple MPS):
  * CryptoBERT 348/s and FinBERT-tone 348/s on archive A;
  * FinLang probe 442/s on archive A and 318/s on archive B.
