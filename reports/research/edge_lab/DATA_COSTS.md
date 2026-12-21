# Data feasibility and priorities · 15 December 2026

**Recommendation. Spend $0 now.** Prioritize checking the BTC/ETH feeds. Keep the opening breakout on hold for real testing. Leave passive crypto routing as a design until eligible orders exist. This note updates the testing queue on [723cf78c](https://github.com/andreaskoul/test_trading_agent/commit/723cf78ce76f37734b2fad0a6162ef2557158adf). It does not open a window or change a pre-registration, the frozen fund, the 1.9× cap, M-1 or N = 97.

No subscription, account, trial, broker access or market download was used. Prices below are public USD list prices checked on 15 December 2026. Individual plans are conditional on user and usage eligibility. Licensing for a fund, data retention, taxes, corporate actions, borrow records, delivery, storage and computation may cost extra. Prices alone cannot certify coverage or timestamp semantics.

## 1. BTC/ETH basis convergence · first for feasibility only

**What is already evidenced.** The [manifest generator](../../../research/crypto_news/fetch_binance.py), [spot check](../crypto_news/BINANCE_CHECK.md) and [futures check](../crypto_news/FUTURES_CHECK.md) document BTC/ETH one-minute spot candles, five-minute futures metrics and funding records. The memo also has daily spot bars. The microsecond unit on a candle timestamp says nothing about quotes between observations. These records do not demonstrate the four synchronized bid/ask streams needed for the [D6 proposal](../../../research/edge_lab/DRAFT.md). An off-repository cache may exist. Its coverage and provenance are unverified.

**What it would take.** Check BTCUSDT and ETHUSDT on both spot and USD-M, separately by instrument, feed and UTC date. Require native best bid and ask, sizes, receipt time, version and feed health. Document clock source, offsets, uncertainty, disconnects, sequence recovery and independently verifiable venue coverage. A common receipt clock across both legs matters for the 250 ms skew limit. Timestamp equality can be a vendor fallback. Collector timestamps are a proxy for our local timing unless validated. Check mark history, signed funding and settlement schedule, FX, margin tiers, lot and tick changes, actual venue eligibility and account fees independently. Public data access gives no right or ability to trade a product.

| Source | Published cost | What this can establish |
|---|---:|---|
| [Tardis spot](https://docs.tardis.dev/historical-data-details/binance) and [USD-M](https://docs.tardis.dev/historical-data-details/binance-futures), first UTC day of each month | $0, no key | Test schema and receipt coverage at fixed dates. [Native book_ticker](https://docs.tardis.dev/downloadable-csv-files/data-types#book_ticker) differs from reconstructed quotes. The [feed list](https://docs.tardis.dev/faq/data) dates the channels to 21 September and 17 November 2019 respectively. Verify each symbol and date. |
| [Tardis trial](https://docs.tardis.dev/faq/billing-and-subscriptions#how-do-free-trials-work) | $0 for eligible users, one trial with a 60 GB limit | Days 1–10 of the prior UTC month. This cannot supply three years of continuous history. Do not spend the one-time trial on a schema check. |
| [Tardis All Exchanges](https://tardis.dev/#pricing), including both legs | Solo $1,200/month. Academic $650/month equivalent, quarterly or yearly billing if eligible. | [History depends on billing](https://docs.tardis.dev/faq/billing-and-subscriptions#how-much-historical-data-does-my-subscription-include). Monthly Solo includes four months, quarterly includes 12 months and yearly includes four years for these tiers. These are broad bundles, not mandatory purchases. |
| Prospective collection on a common clock | No vendor purchase assumed. Infrastructure cost unpriced. | An engineering alternative subject to terms, continuity, funding, risk and independently checked logs. Prospective data must be collected after the applicable lock for a fresh observation window. |

The current draft proposes three full prospective calendar years. Full retrospective coverage cannot replace that window. The draft's illustrative 4% annual volatility and variance inflation of two imply a 95% half-width of about 6.4 percentage points over three years. It is a measurement proposal with open owner and venue decisions. Paying for a historical archive would not convert it into a powered admission read.

### A coverage issue found in the readiness review

The original [quote_check.py](../../../research/edge_lab/quote_check.py) checks age at 96 scheduled instants. An update exactly at t has age 250 ms at t+250 ms. It can pass the age test twice. The draft also calls for a fresh update within each simulated execution interval. These are different questions.

[receipts.py](../../../research/feed_checks/receipts.py) retains the original check and counts arrivals separately in (0,250], (250,500] and (500,750] ms after each hourly decision. In a synthetic day with one message exactly at each decision and one at +500 ms, all 96 age checks pass, but **48 of 72** intervals have no new message. A quiet book can explain an empty interval. The checker cannot infer an outage or loss from silence. An off-path interval may be irrelevant to the eventual execution. Keep the record for review and never delete a day or condition selection on its later coverage.

For already authorized native daily files, run the checker separately on each feed. Use a new output location for each source version. It prints JSON without quote values and returns code 2 for review or a defect. It does not join feeds, select opportunities, simulate transactions or certify synchronized coverage.

```bash
python3 -I -B research/feed_checks/receipts.py 2024-01-01 binance BTCUSDT path/to/authorized.csv.gz
```

## 2. US opening breakout · park the outcome study

**Evidence correction.** The 41.6% annualized return and 2.81 Sharpe in [Zarattini, Barbon and Aziz, sections 3–4 and Table 2](https://alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content#page=15) describe a filter selected using performance on the same 2016–23 sample, with up to 4× exposure. They are in-sample, omit our proposed flow gate and are unsuitable as its expected out-of-sample effect. Our separate [SPY arm D](../../../research/trendspider/results/D.json) lost 7.49% annualized on its confirmation period versus +16.04% buy-and-hold. This tempers expectations without testing the stock rule directly.

### Data budget

| Product | Published USD price | Access and limitations |
|---|---:|---|
| [Alpaca Basic](https://docs.alpaca.markets/us/docs/about-market-data-api) | $0 | Stock history since 2016 and 200 requests/minute. For historical [SIP requests](https://docs.alpaca.markets/us/docs/market-data-faq) set feed explicitly to sip and end at least 15 minutes in the past. Free live IEX has much narrower coverage. |
| [Alpaca Algo Trader Plus](https://docs.alpaca.markets/us/docs/about-market-data-api) | $99/month | 10,000 requests/minute and real-time SIP. No evidence that this upgrade alone recovers the historical local receipt clock. [Trade](https://docs.alpaca.markets/us/reference/stocktrades-1) and [quote](https://docs.alpaca.markets/us/reference/stockquotes-1) pages each have a 10,000-row cap across requested names. Follow every page. |
| [Massive Basic or Starter](https://massive.com/docs/rest/stocks/tickers/all-tickers) | $0 or $29/month | [Historical stock master](https://massive.com/knowledge-base/article/does-massive-have-a-downloadable-security-master) via dated requests. Basic covers two years of reference history, Starter all available reference history. Include later delistings and handle blank legacy fields. These plans do not supply historical NBBO quotes. |
| [Massive Stocks Advanced](https://massive.com/docs/flat-files/stocks/quotes) | $199/month | [Listed US trades and NBBO quotes](https://massive.com/knowledge-base/article/how-much-historical-stock-data-does-massive-have) back to 10 September 2003. [Quote](https://massive.com/docs/rest/stocks/trades-quotes/quotes) and [trade](https://massive.com/docs/rest/stocks/trades-quotes/trades) schemas distinguish participant and SIP receipt times. Neither gives this strategy's own receipt time. Per-symbol sequence gaps may be legitimate. |
| [Databento CTA and UTP packet captures](https://databento.com/blog/cta-utp-sip-pcaps) | From $1,400/month each, $2,800/month combined at the stated starting prices | Both plans cover the consolidated tapes together. Packet history from 24 April 2024, capture clock in NY4. This is a starting rate, not a quotation for an archive. NY4 reception is a distinct observation point and the history is short. |
| [NYSE TAQ through WRDS](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/nyse-trade-and-quote-taq/) | Existing institutional license if eligible, incremental price unknown | Academic alternative. Confirm entitlements, permitted research use, timestamp fields and the cost of permitted extracts. |

**Cheapest candidate for a multi-year metadata audit.** Combine delayed Alpaca SIP with dated Massive reference queries. At list rates this could be $29 for one month of access if Basic reference history is too short, transfer is feasible and both plans permit the use. At $0 the free tiers can already test a limited schema. None of these prices includes a verified historical short inventory or a point-in-time delivery clock. The full executable study has no verified all-in price. Defer purchase.

**Scale.** Summing the published [quote](https://massive.com/docs/flat-files/stocks/quotes) and [trade](https://massive.com/docs/flat-files/stocks/trades) directory sizes for 2021–25 yields approximately 7,120 GB + 1,982 GB = **9.10 TB** in decimal units. This is a whole-market storage illustration from vendor metadata. It is not a request for those years, a fresh sample or the required download volume. Streaming and filtering can reduce local storage.

### What the signal actually requires

A one-second **lookback** requires events within the second. In a synthetic example both paths start with bid 100 × 100 and finish at bid 100 × 120. The ask stays 102 × 80. The bid first changes size to either 160 or 40 at the same price, rises to 101 × 100, then returns to 100 × 120. The price paths and sampled endpoints are identical. The [existing flow code](../../../research/microstructure/flow.py) gives +60 versus −60, with final imbalance +0.20 in both. Only the former confirms a long. One-second snapshots therefore cannot identify this rule.

**Reduce full-day traffic without changing the research question.**

1. Resolve the entire eligible stock universe as of each date, including previous 14 sessions' ranges, volumes, corporate actions, status and borrow. For the opening five minutes use timestamped eligible sales and as-of corrections, or an independently certified as-of aggregate. Finalized bars can be revised after the 09:35:01 decision. [Alpaca documents delayed updates and corrections](https://docs.alpaca.markets/us/docs/real-time-stock-pricing-data). Do not reconstruct selection using information that arrived later.
2. Freeze the ranking and all 20 slots before checking subsequent availability. Generate a separate manifest for the design's same-symbol, same-month non-event controls. At 252 sessions per year for five years, the selected side alone needs up to 25,200 symbol-days. Matched controls add potentially many more. There is no need to download the whole market's full-day event stream merely to rank these names.
3. For selected and control names retain the events needed to anchor the rolling signal, find the first eligible print, model entry, stops, halts and forced exits, with independent coverage checks on untriggered sessions. No replacing missing names with the next best. Full-day coverage for the controls is essential. The current model needs a pre-cutoff quote and a pre-window anchor.
4. Verify quote sizes in shares versus round lots by source and date. Confirm exchange versus receipt clocks, feasible latency, corrections, order of trades versus book updates, session eligibility, actual accessible depth and fee schedules. A consolidated best quote need not be accessible at one venue. The current normalized tape requires contiguous event IDs and two monotone clocks. Massive documents nonconsecutive symbol sequences. Retain the source keys and certify completeness independently before normalizing. Do not make a faulty feed pass by sorting or renumbering.
5. Check stock loan charges before accepting net PnL. [Alpaca's locate rules](https://docs.alpaca.markets/us/docs/margin-and-short-selling) distinguish nonrefundable hard-to-borrow reservation charges from daily fees. A paid locate can cost money even when a breakout never arrives. [opening.py](../../../research/microstructure/opening.py) currently charges short costs only on fills. Require dated status, quantity, round-lot, reservations and unused-locate costs, including the cost on cancelled and vetoed orders where applicable. A present-day flag is inadequate. The [asset field changed](https://docs.alpaca.markets/us/changelog/2026-11-24-easy-to-borrow-90e8526).

**Decision.** Park the actual experiment until the time, coverage, permissions, loan and cost gaps are resolved and a conservative power or precision plan exists. No extra purchase or new pre-registration is recommended now. A long-only or bar-based version would change the hypothesis and must be considered separately.

## 3. Passive crypto routing · dormant

Its contribution is a sum over already-required eligible child orders. On the stated empty crypto order stream that sum is exactly zero. Savings per unit of volume are undefined with zero volume. No orders should be generated to make an execution study possible. The [archived fixed-book calculation](../../../research/microstructure/evidence.json) still yields −1.03634 bp/hour after a hypothetical uniform saving of 4 bp per unit. That model also has an unresolved eligibility issue. Do not delay paired D6 hedges or scheduled auctions.

## Offline verification

Run `python3 -I -B research/feed_checks/check.py` from the repository root. Eight tests cover identical sampled quotes with opposite decisions, interval boundaries, ties, gzip files, missing decision quotes, malformed books, CLI failure status and storage arithmetic. All records are generated in a temporary directory. The earlier 24 and 40 tests and their manifests stay separate.
