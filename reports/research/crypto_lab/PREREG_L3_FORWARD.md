# L3 forward record: the weekly BTC/ETH rule on new data, no capital

Registered 2027-01-02, before the first recorded Monday (2027-01-04). Owner, in chat: "start the forward record for L3 with no capital".
Not counted in N (97). It admits nothing and orders nothing.

## 1. Why

L3's locked read said "propose" (`RESULTS_L3.md`), on a span that was not fresh. Only weeks after the lock are new evidence. This records
them as they come, with the rule frozen.

## 2. The rule (as locked in `PREREG_L3.md`)

Every Monday 00:00 UTC, each coin has half of the capital. It is on if its price is above its price 28 days earlier. If on, it holds
min(100%, 20% / volatility) of its half; volatility is annualised from the last 720 hourly log returns. The rest is in 3-month bills. Costs at the
review: 31.32 bp per side live, 35 bp in stress (`L3_COSTS.json`).

**What differs from the locked read, because the source is now Alpaca in USD instead of Binance in USDT:**

* Alpaca has few trades, and its bars are built from quotes when none happens. Every bar counts here, not only bars with trades.
* The decision price is the close of the hourly bar that ends at 00:00. The fill is the close of the first minute bar after it.
* The bill rate is the last one published when the record is made, often Thursday's, because Friday's comes out on Monday.

Check on 194 past Mondays (2023-02-06 – 2026-10-19), positions only (`L3_FORWARD_CHECK.json`): the signal is the same on 194 for BTC and 193
for ETH (2023-06-05 differs). Volatility differs by 0.4% and 0.2% at the median, and by 18% and 14% at worst.

## 3. The record (`l3_forward.py --record`)

* One file per Monday in `l3_forward/`, written between 00:10 and 24:00 UTC that day: prices, signal, volatility, size, fill, bill rate and the
  measured half-spread. The downloaded data is saved next to it.
* A record is never rewritten. Each one names the sha256 of the one before, so a later change would show.
* **A missed Monday is never filled in.** The book keeps its coins until the next record, as a real account would.
* No price, or too few: no record, and the run fails. No bill rate or spread: the record is saved and pushed, then the run fails.
* The code refuses to run if it or this text changed since the registration (`L3_FORWARD_LOCK.json`). A change needs a dated amendment.
* The weekly report shows positions only, no return.
* The weeks from 2026-10-26 to 2027-01-04 are in neither record and are not added.

## 4. The yearly review (`l3_forward.py --review`), first in January 2028

Over all records so far: excess above cash, and timing against the always-long book with the same average position, both with 95% intervals
computed as in the locked read, at live and stress cost; worst drawdown; missed Mondays; measured half-spread. The always-long scale is
computed from the recorded positions. A row that spans a missed Monday earns cash for all its days.

**A review describes; it gives no verdict.** At the locked read's noise, one year gives about ±33 to ±40 points a year on the excess and
±19 on timing, so it will almost surely settle nothing. The locked read put a real answer at 6–7 years or more. The quality gate
fails if over 5% of the Mondays are missing or the book does not match a separate dollar ledger.

The owner may stop the record at any time. Trading this rule would need a separate pre-registration and the owner's signature (D4).

## Amendment 1 (2027-01-02, before any record existed)

Owner, in chat: "prepare the Mac runner job for the Monday record". It changes where records are kept and who writes them, not the rule, the
inputs or the review.

* The Mac runner writes at 00:20 UTC on Mondays and keeps the records on `research-data` (`fund_state/live/research/l3/`). Until its
  job is merged and installed, the cloud session writes alone.
* The cloud session still runs at 05:17 UTC. It first copies what the Mac recorded. If the Monday is there, it only mirrors it to
  this branch; if not, it records it. The Mac in turn copies what only the cloud recorded.
* If a place cannot be reached, nothing is written, because it may already hold that Monday. Two different versions of one record stop
  the run; the copy on `research-data` then counts, and the other is kept and named in a dated note.
* The recorder refuses to commit on `main`.
