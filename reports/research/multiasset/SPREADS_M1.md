# M-1: the currency trusts' spreads (PREREG section 13, item 5)

Read on 2026-12-15. The source and rule were written in the PREREG change log first (5811b8d9, 3dbc33a2). The five
figures had been seen once while finding the source.

## Source

* **Invesco's data service** (`dng-api.invesco.com`): the `priceListing` record that the trusts' product pages render.
  The pages need a browser to run their script; a headless browser in this session loaded FXY's page and showed the
  same figure ("Median bid/ask spread 0.02%", fund prices as of 12/14/2026). The API answers the same record
  directly.
* **Field:** `medianBidAskSpread`, in percent with two decimals, dated by `effectiveDate`.
* **Not a stated 30-day median.** Invesco labels it "Median bid/ask spread" and gives no window. The trusts are
  grantor trusts, not 1940-Act funds, so the SEC's 30-day median rule does not bind them. It is used in L's formula
  with this gap disclosed (change log).
* **Earlier attempts** (2026-12-14 and today): Invesco's pages through a fetch tool without a browser showed only a
  role prompt (the 2026-12-14 attempt got HTTP 406); etf.com answered 403; stockanalysis.com shows no spread.
* **Network:** `www.invesco.com` and `dng-api.invesco.com` were added to this repository's cloud environment (owner
  approved) for this read.

## Contract and result

`research/multiasset/spreads_m1.py --download` froze the raw answers and Yahoo's closes in
`research/multiasset/data/spreads_20261215/` (10 files plus a sha256 manifest). `--build` checks each trust:
* a JSON object;
* `effectiveDate` within 7 days of the read;
* the spread a number in [0, 1] percent;
* `closingPrice` within 0.1% of Yahoo's unadjusted close for that ticker and day. This is the identity check: queried
  by ticker, the API puts the ticker in its `cusip` field, so only the price ties the answer to the fund.

**Result: status ok, 5 of 5** (`SPREADS_M1.json`).

| trust | median spread | as of | Invesco close | Yahoo close | L |
|---|---|---|---|---|---|
| FXY | 0.02% | 2026-12-14 | 56.645 | 56.65 | 2.0 bp |
| FXB | 0.10% | 2026-12-14 | 123.5105 | 123.51 | 6.0 bp |
| FXF | 0.04% | 2026-12-14 | 101.49 | 101.49 | 3.0 bp |
| FXC | 0.09% | 2026-12-14 | 67.72 | 67.72 | 5.5 bp |
| FXA | 0.11% | 2026-12-14 | 63.9292 | 63.93 | 6.5 bp |

* L = max(2 bp, spread ÷ 2 + 1 bp), as for the other ETFs. The two decimals bound each L to within ±0.25 bp.
* **The currency class's mean L is 4.6 bp, against the draft's 5 bp** for every trust. FXB, FXC and FXA cost more
  than the draft assumed; FXY and FXF cost less.
* L, h_L, h_R and the power table are recomputed before the lock, with the Alpaca status (item 4) still to come.

## Incident during the read

The first `--download` wrote Yahoo's closes as `np.float64(…)` text (a bug in the writer), and `--build` crashed on
it. Nothing had been committed or used. The writer was fixed, a malformed close was made a typed defect instead of a
crash, the folder was moved to the scratchpad, and the data were downloaded again. The second download's five
Invesco answers are byte-identical to the first.

## Tests

`python3 -I -W ignore research/multiasset/test_spreads.py`: "8 tests on the real files, 9 planted faults: all tests
pass and every fault is caught".
* Data faults, planted in a scratch copy:
  * FXB's answer filed as FXY's (the identity check);
  * a stale date;
  * a 4% spread;
  * the field missing;
  * an HTML page;
  * a file that no longer matches the manifest.
* Code mutations, each caught:
  * the identity, age, range, missing-field and hash checks switched off;
  * the spread not halved, or read as a fraction instead of a percent;
  * a failed trust given a measured cost instead of 5 bp;
  * the frozen folder overwritten.
