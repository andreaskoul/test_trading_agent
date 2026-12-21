# Pre-registration: headline-quality filter (hq-1)

Written 2026-12-09. The owner asked for this on 2026-12-09 (verbatim): "we should remove headlines that have this
kind of iformationn content completely i.e."BTC drops 5%", and run all analysis. our dataset should be inspected to
be clean and include informationally rich headlies".

This file fixes a taxonomy, a labelled sample, a classifier, how it is chosen, and the contract it must meet,
**before any model is fitted**. The labels were written before this file. No model output and no price data had been
looked at when this file was written.

## 1. What "informative" means

Each title gets exactly one label. It is assigned by reading the title alone.

| label | meaning | informative? |
|---|---|---|
| **E** event | A new, specific fact about an identifiable actor's action, decision or outcome, other than a price move. Actors include a regulator, court, company, exchange, project, government or person. Examples: rulings, enforcement, laws, listings and delistings, launches, upgrades, hacks, funding rounds, acquisitions, purchases, partnerships, filings, and macro data releases. | **yes** |
| **B** both | A price or market move attributed to a named, specific, new event ("X soars 70% after Coinbase listing"). | **yes** |
| D data | A non-price metric: on-chain, network or flow. Examples: fees, addresses, holders, TVL, staking totals, fund flows, whale moves. | no |
| M market | A report of price, market cap, volume, derivatives, liquidations or performance ("BTC drops 5%"). | no |
| A analysis | Analysis, opinion, prediction or commentary. This includes a named person's statement of view, and technical analysis. | no |
| L roundup | A listicle, roundup, newsletter, podcast, or weekly or daily report. | no |
| P promo | Promotional, how-to, explainer or evergreen content; job ads; marketing tweets; presale advertising. | no |
| X | Not a headline (a name, a fragment). | no |

**Informative = E or B.** D is excluded because the owner asked for information-rich news. Flows and on-chain counts
are measurements of the market, not news about it. This choice is fixed here; it was made before any model existed.

## 2. The labelled sample

* **Population:** every kept headline of the four archives (cryptocompare, cryptovision, cryptopanic, katelabs).
  * Kept means `dup_sim < 0.94`; the stream is taken at publication time (`L = 0`).
  * Window: 2020-01-01 to 2024-12-31.
  * Size: 343,114 headlines. By year: 2020 15,850; 2021 34,561; 2022 51,584; 2023 78,710; 2024 162,409.
* **Sample:** 800 titles, uniform without replacement, `numpy.random.default_rng(20261210)`. The draw is
  `research/headline_quality/sample.py`, which recomputes it and checks it against the labels file.
* **Labels:** `research/headline_quality/data/labels.csv` (sha256 `3ca1f11eba02…`; the full hash is in `FIT.json`).
  * Counts: E 207, B 21, D 78, M 99, A 267, L 40, P 86, X 2.
  * Informative: 228 of 800 (28.5%).
* **Who labelled.** This is disclosed as an AI reading. The labels were written by the AI session (Claude) that
  wrote this plan: one reader, title only, no prices, no second reader. Borderline cases were decided by the rules in
  §1. A second reader is not used. Agreement between readers is therefore unknown, and the classifier's measured
  precision is precision against this reader.

## 3. Split

* Held-out set: 200 titles. Train set: the other 600.
* The held-out set is chosen with `default_rng(20261211)`, stratified by year (proportional, largest remainder).
* The held-out set is scored exactly once, by the final model (§5). It is never used to choose anything.

## 4. Candidates and the choice (train set only)

Features: the title only.

| id | model |
|---|---|
| `emb` | L2 logistic regression on the frozen FinLang 768-d vectors (`$CRYPTO_DATA/emb/finlang`). C ∈ {0.03, 0.1, 0.3, 1, 3, 10}. |
| `tfidf` | L2 logistic regression on TF-IDF of the lower-cased title: word 1–2-grams plus char_wb 3–5-grams, `min_df = 2`, sublinear tf. C ∈ {0.3, 1, 3, 10, 30}. |
| `avg` | The mean of the `emb` and `tfidf` probabilities, each at its own best C. |

* **Cross-validation.** 5-fold stratified cross-validation on the 600 training titles (`random_state = 20261212`).
  For each candidate and each C, compute the out-of-fold (OOF) probabilities.
* **Choice.** Each model's C is the C with the lowest OOF log-loss. Then the candidate with the lowest OOF log-loss
  is chosen. Ties are broken in the order `emb`, `tfidf`, `avg`.
* **Threshold t.** On a grid of 0.01, t is the smallest threshold at which the chosen candidate's OOF precision is
  ≥ 0.85 with at least 30 OOF positives. If no grid point qualifies, the filter **fails before the held-out set is
  scored**.
* **Final model.** The chosen candidate is refit on all 600 training titles, with its C and t fixed.

## 5. Contract on the held-out set (scored once)

All three must hold:

1. Precision of "informative" ≥ **0.80**.
2. Recall of "informative" ≥ **0.50**.
3. Of the held-out titles the filter keeps, at most **5%** are labelled M. This is the owner's example: price
   reports must be gone.

The report gives 90% Wilson intervals for precision and recall. At n = 200 these intervals are wide. The contract
is on the point values, as written above.

* **If the contract fails:**
  * the filter is not adopted;
  * this is reported to the owner;
  * nothing is tuned on the held-out set.
* **Any second attempt** is a dated amendment here. It needs a new held-out sample, drawn with a new seed and labelled
  before any refit.

## 6. Application and freezing (only if §5 passes)

* **Scoring.** Every unique key in `$CRYPTO_DATA/emb/finlang/all_keys.parquet` is scored (all archives, all dates).
  The result is written once to `$CRYPTO_DATA/hq/scores.parquet`, with columns `key`, `p` and `informative`.
* **Frozen at first use (rule 4).** The file's sha256 and the model's sha256 go into `APPLY.json`. Scores are never
  recomputed. Downstream code checks the sha.
* **Coverage is checked against what was expected.** Every kept headline of 2020–2024 must have a score: the count
  scored must equal the count of kept keys. Any missing key is an `input_defect`. The run then exits non-zero after
  writing its record.
* **Report.** Share informative by year and by archive.

## 7. Inspection (rule 11)

From kept 2020–2021 headlines outside the labelled sample (`default_rng(20261213)`), draw 60 the filter keeps and 40
it removes. They are printed into `INSPECT.md` and read. The number of keeps that the reader would label non-informative,
and the number of removals the reader would label informative, are reported. This is descriptive only and changes
nothing in the filter.

## 8. What this does and does not do

* It uses titles only. **No price data and no read window are touched.**
* It adds no hypothesis, and N is unchanged. It gets a ledger row in `DATA_USE.md` as data preparation.
* Downstream work on the clean set needs its own pre-registration:
  * the event-study rerun on 2020–21 (open window, descriptive), and
  * any rerun of cn-1, cn-2 or nb-1 on 2022–24. Each such rerun is a further read of 2022–24: it must pass
    DESIGN_RULES rule 3 power (P ≥ 0.5) on the development window, with the clean set, or be run as a precision
    estimate only.
* "Informative" is defined against this one reader's taxonomy. It is not a claim that the removed headlines carry no
  price-relevant content.
