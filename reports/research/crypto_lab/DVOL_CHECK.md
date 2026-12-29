# Crypto lab, step 1: D-vol-1 model file check (2026-12-27)

Script: `research/crypto_lab/dvol_check.py`; record: `DVOL_CHECK.json`. No sizing result and no strategy return was computed.
Every statistic below is one xa-1 already published.

## Findings

1. **No model weights exist.** xa-1 never saved D-vol-1's network: `models.fit_d` keeps the best state in memory only, and the
   read refitted the model each quarter on an expanding window. What survives is each refit's forecasts, cached by the read in
   12 files (`read_validation_ae08d780797a/refit_<quarter>.pkl`, 198 MB, in this container's data folder only).
2. **The cache is what the read scored.** The xa-1 code hash is unchanged (ae08d780797a). Rebuilding the read's panel and
   re-scoring the 12 cached refits with the read's own `evaluate()` reproduces the recorded statistics exactly:

   | Cell | Statistic (recorded = rebuilt) | QLIKE ratio against V0 |
   |---|---|---|
   | D-vol-1 | 0.011573784848971105 | 0.9575559325964395 |
   | D-vol-4 | 0.00895224861169186 | 0.9624582617873824 |
   | D-vol-24 | 0.010303832481644125 | 0.9469391931336189 |

   Failure control: scaling one quarter's D-vol-1 forecasts by 1.05 gives 0.011329627998535454, which does not match, so the
   comparison can fail.
3. **BTC and ETH are covered every hour.** BTCUSDT and ETHUSDT each have 8,760 (2022), 8,759 (2023) and 8,784 (2024) hourly
   forecast rows for both the 1-hour and the 24-hour horizon, all finite and positive.
4. **Saved.** Because the cache exists only in a container that is deleted when the session ends, the BTC/ETH forecasts (decision
   hour, symbol, D vol1 and vol24, V0 F1 and F24; no realized values) are saved in the repository as
   `dvol_forecasts_btc_eth_2022_2024.npz`, written only after the checks above pass.

## What this means for L1

* **2022–24 can be measured now** from the saved forecasts: 3 years per coin.
* **Forecasts after 2024 need refits**, since no weights exist: xa-1's code run again on 2025–26, which needs hourly bars and
  news features built in xa-1's format for those years (neither exists yet; xa-2's data use another universe and other news
  features). Each refit took about 17 minutes in the read, so 8 quarters is about 2.5 hours plus the data build. Whether a refit
  repeats the cached forecasts exactly (training on the CPU with fixed seeds) is untested; refitting 2024-10-01 and comparing
  it with the cache would test it first.
* **A horizon point for you.** L1 rebalances daily. D-vol-24 forecasts the next 24 hours, which matches a daily rebalance;
  D-vol-1 forecasts one hour. Only D-vol-1 was confirmatory and passed in xa-1; D-vol-24 had a lower QLIKE ratio (0.947) but was
  not confirmatory. The draft names D-vol-1; using D-vol-24 for daily sizing would be a change to record before the lock.
  *Answered 2026-12-28:* the owner chose D-vol-24, on 2022–24 only (PLAN_LAB.md, section 7).
