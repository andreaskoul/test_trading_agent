# Sparse ETF basis per stock, re-selected over time (AMF / NEUSS, adapted) — study plan (draft, 2026-12-01)

Owner, 2026-12-01: "add in the research exploration the NEUSS + AMF, with dynamic selection of features per time
per ticker. Also incorporate our already taken knowledge from prior research and not strictly implement the paper."

**Status: draft. No data have been downloaded or joined.** It becomes a pre-registration once the owner settles
§7. Research only; nothing under `fund/` changes.

## 1. Sources: what was read, and how far

* **Zhu, Wu, Wells, "A News-based Machine Learning Model for Adaptive Asset Pricing", arXiv 2106.07103 (2021).**
  **Read in full.** It is the preprint of the published NEUSS paper ("News-Based Sparse Machine Learning Models for
  Adaptive Asset Pricing", *Data Science in Science*, 2023, doi 10.1080/26941899.2023.2187895). The published
  version could not be opened: the publisher answered HTTP 403. What it adds over the preprint (the "Sparse" in
  NEUSS, the INSER model) is known only from press coverage.
* **Zhu, Basu, Jarrow, Wells, "High-dimensional estimation, basis assets, and the adaptive multi-factor model",
  arXiv 1804.08472** (*Quarterly Journal of Finance*, 2020). These parts were read: introduction, §4 (the GIBS
  algorithm), §5.2 (goodness of fit) and §6 (comparisons). §2–3 theory, §7 risk premia and the appendices were not.

### What the papers do

**AMF/GIBS** (one 3-year window, 2014–16, weekly):
1. Take about 1,000 ETFs plus FF5, and orthogonalise every ETF to the market.
2. Cluster within ten financial categories by minimax-linkage prototype clustering (on correlation), then cluster
   across categories. This leaves 186 low-correlated prototypes.
3. Per stock, run LASSO with λ = max(λ_1se, the smallest λ keeping ≤ 20 assets), then OLS on the selected ETFs.
4. Results: 3.4 ETFs selected per stock on average. In-sample adjusted R² 0.348 vs 0.234 for FF5. "Out-of-sample
   R²" 0.331 vs 0.209.

**NEUS:**
1. Embed each ETF with doc2vec on 5 random news articles (Dow Jones DNA, 2013–18), giving 603 ETFs.
2. Apply UMAP to 5 dimensions and minimax prototype clustering, giving 147 prototypes.
3. Per stock, run MCP on market-residualised returns, with λ by rolling forward validation (2018), the 1se rule and
   a cap of 20.
4. Test on 2019, 3,692 stocks, weekly:
   * contemporaneous out-of-sample adjusted R² 0.308 vs 0.199 (FF5);
   * **one-week-ahead prediction R² 0.018 vs −0.027**.

## 2. What our record says about this idea (`reports/research/RESEARCH_STATE.md` §3)

1. **The papers' big numbers are contemporaneous explanation, not forecasts.** The 0.31–0.33 R² uses the same
   week's ETF returns. That makes AMF a **risk model**: per-name hedges, factor exposure and covariance. Our record
   says this is exactly where gains are robust (second moments, fact 1; the intraday-bar beta, −33% error). The
   paper's true forecast (one week ahead) is small, from one year (2019) and a mostly small-cap universe.
   * **Consequence:** the primary question here is hedging and risk. Prediction is a secondary precision estimate.
2. **News text adds little beyond prices** (fact 6). So NEUSS's news-built basis is tested as one way to choose
   prototypes, against correlation-built and holdings-built ones. It is not assumed to be better.
   * Our text tools replace the paper's: the FinLang embedder (`BENCH_RESULT.md`) replaces doc2vec, and Leiden on a
     k-NN graph replaces UMAP plus minimax/HDBSCAN-style clustering (`CLUSTER2_RESULT.md`).
3. **High-frequency data estimate loadings far better** (the intraday-bar beta). This is what makes **dynamic
   selection** feasible. The paper's 5-year weekly window gives about 260 points per stock. Three months of
   30-minute bars gives about 800, so a ticker's basis can be re-selected every few weeks without the selection
   being noise.
4. **Earnings days are 15–18× variance outliers** (event-risk study). Loadings estimated through report weeks are
   distorted, so report windows are excluded from estimation by default.
5. **Development gains vanish out of sample; 2020–21 is a regime** (facts 3–4). Development uses 2016–19 only.
6. **Costs bind** (fact 2). A hedge built from up to 20 ETFs per name must be scored net of the hedge's own turnover
   at the measured cost, with a selection-persistence rule.
7. **Survivorship and timestamps** (facts 16–17):
   * stocks are taken from the point-in-time Alpaca S&P 500 panel;
   * an ETF enters the candidate set only from the date it has the full estimation window;
   * ETF survivorship (closed funds missing from today's lists) is a disclosed limitation.
8. **Spent windows** (§4 of the state file):
   * **2020–25 is spent for hedging/beta hypotheses** (risk-field beta and hedge reads), and a sparse ETF hedge is a
     near variant;
   * the 2009–25 S&P 500 panel is spent for stock selection.

   So the confirmatory reads need a window that is fresh for these families (§5).

## 3. Data (all free; typed fields only, rule 1)

| Item | Source | Note |
|---|---|---|
| ETF universe and type | Nasdaq Trader symbol directories (`nasdaqlisted.txt`, `otherlisted.txt`, the **ETF = Y** column) | Today's list only (ETF survivorship, disclosed) |
| ETF and stock daily and 30-minute bars | Alpaca SIP (the fund's keys via the redacting wrapper); the existing 30-minute S&P cache | Dividend-adjusted daily returns; 30-minute bars for the dynamic arm |
| ETF holdings (structural similarity) | SEC **N-PORT** filings (EDGAR, quarterly, public 60 days after quarter end) | Point-in-time: a holdings vector is used only from its public date |
| ETF text | FinLang embedding of the fund name and N-PORT series name / objective | Thin text, disclosed. No free historical ETF news exists (Alpaca news reaches back only to 2026) |
| Stocks | Point-in-time S&P 500 membership and closes (the P8 Alpaca panel); report dates from the EDGAR live API | — |

Liquidity floor for a candidate ETF: median dollar volume ≥ $20M/day over the estimation window, the floor already
used in the ETF studies.

## 4. Models (the paper's structure, our components)

**Basis construction** (step 1), one arm per source of similarity. Each yields about 100–200 prototypes, re-built
quarterly from information available at the time:
* **B-corr (AMF):** correlation of market-orthogonalised ETF returns.
* **B-hold:** cosine similarity of N-PORT holdings vectors (a structural basis that uses no returns).
* **B-text (NEUSS-style):** cosine similarity of FinLang ETF text embeddings.

In every arm, prototypes come from Leiden communities on a 15-NN graph, taking each community's medoid. Minimax
prototype clustering, the paper's method, is run as the reference for B-corr.

**Per-ticker selection** (step 2), re-selected every 4 weeks for every ticker. This is the "dynamic selection per
time per ticker":
* **S-paper:** weekly returns, 5-year window, MCP, λ by the 1se rule with forward validation, cap 20. The paper,
  rolled forward.
* **S-dyn:** 30-minute returns over the last 63 sessions, with report windows (−1..+2 sessions) excluded,
  market-orthogonalised. MCP with λ by the 1se rule on blocked CV, cap 20. Plus a **persistence rule:** an ETF
  already selected for the ticker stays unless its penalised loss gain falls below a threshold fixed in
  development. This damps hedge turnover.
* **S-dyn-daily:** the same with daily returns over 252 sessions, to separate "dynamic" from "intraday".

**Loadings:** OLS on the selected set (as in the papers), then shrunk toward the previous period's loadings at a
rate fixed in development.

**Incumbents and controls:**
* **H0:** the fund's hedge, SPY only, with the intraday-bar beta (B1).
* **H1:** SPY plus the stock's GICS sector SPDR.
* **H2:** PCA statistical factors (K by the Bai–Ng criterion) estimated on the same window.

## 5. Questions, samples and tests

**Primary (risk).** Out of sample, does the per-ticker sparse ETF hedge (best development arm) reduce the variance
of weekly hedged returns, **net of hedge-rebalancing cost at the measured 1–2 bp per side**, compared with H0?

* **Measure:** the ratio of mean squared hedged return (candidate ÷ H0), per name-week, aggregated by week.
* **Test:** panel Diebold–Mariano with Newey–West, as in the volatility studies.
* **Book level:** the same on the live book's historical weights (the trade record) as a second measure.

**Secondary (prediction; precision estimate).** Does last week's return of a ticker's selected ETFs predict its
next-week residual return?
* **Measure:** cross-sectional rank IC; net long-short at realistic cost.
* **Read as a precision estimate.** Our prior is an IC of at most about 0.02 at S&P 500 scale, and §5's holdout
  gives a standard error of about 0.03 on 46 weeks.

**Measurement (no verdict):**
* how dynamic the basis really is: selection persistence per ticker, number selected, share of the categories;
* B-corr vs B-hold vs B-text (does text, or holdings, choose a better basis than returns do?);
* paper vs our components (MCP + minimax prototypes vs Leiden + persistence).

**Samples:**

| Use | Window | Note |
|---|---|---|
| Development (open) | 2016-01 → 2019-12, S&P 500 point in time | Pre-COVID. All design choices (prototype count, persistence threshold, shrinkage, which S-arm) are fixed here |
| **Confirmatory (one locked read)** | **2026-01-02 → 2026-11-27, S&P 500 point in time** | Fresh for hedging and selection by ETF basis. **Needs the owner's ruling (§7.1)** |
| Replication (secondary) | 2020-01 → 2025-12, S&P 400 | Not read by the hedge family. Current members only (survivorship, disclosed) |
| Forward | weekly from registration | Shadow hedge record beside the fund's |

**Admission.** DESIGN_RULES §2: α = 0.10/N, with N counted from `DATA_USE.md` at registration. A power estimate from
development is required before the lock (rule 3). Variance comparisons are powerful (the beta read had t 7.6);
prediction is not.

## 6. Checks before any read (each must be able to fail)

* **Point-in-time:** an ETF used before its launch plus the window, a holdings vector before its public date, or a
  stock outside the index on a date must each make a test fail.
* **Report-window exclusion:** a planted report-day shock must not move the loadings.
* **MCP:** on a sparse synthetic panel with known support, MCP recovers it, and LASSO's known bias shows.
* **Hedge cost:** rebalancing cost equals the hand-computed value on a fixture.
* **Mutation run:** a clean copy passes and planted faults fail.

## 7. Owner decisions needed before registration

1. **May 2026-01 → 2026-11 serve as the confirmatory window?** It is P8's sealed window, already spent for P8
   hypotheses, and its reuse for new research is an open question in the state file. The alternative is forward
   only: about 26+ weeks before a read, adequate for the variance question, weak for prediction.
2. **Data:** the Alpaca bar downloads for about 300–600 ETFs (several hours of throttled requests on the runner Mac)
   and N-PORT holdings from EDGAR (free).
3. **Scope:** risk primary, prediction secondary as above, or the reverse.

## 8. Not claimed

* The published NEUSS paper was not read (403). The AMF paper was read in part (§1).
* This is a plan; no result exists.
* In-project work only; not an outside review.

## Amendment 1 (2026-12-01): owner decisions on §7, before any data were downloaded

Owner: "keep a longer confirmatory window", "try to download the data, we are gonna use them for testing one way or
the other", and on hedging vs prediction, "up to you, depending which will extract most value".

1. **Confirmatory window: 2020-01-02 → 2026-11-27** (about 7 years), S&P 500 point in time. Development stays
   2016–19.
   * **Disclosed reuse.** 2020–25 was read by the risk-field beta and hedge reads (`riskfield/REPORT.md`; the
     intraday-bar beta and its hedge test).
   * **Why it is still a new question.** This study tests a different hedging instrument set: a per-ticker sparse
     ETF basis, not a better SPY beta.
   * **The reuse runs against us.** The incumbent H0 (SPY with the intraday-bar beta) was itself selected on that
     window, so the comparison is conservative toward the candidate.
   * **Reported separately:** 2026 (never read by the hedge family) and the forward record.
   * For prediction, 2020–25 was read by stock-selection searches on prices. ETF-basis lead-lag is new data on a
     reused window, so it is disclosed and read as a precision estimate.
2. **Data download approved:** the ETF universe from the Nasdaq Trader directories (ETF = Y), Alpaca daily and
   15-minute bars, and N-PORT holdings.
3. **Hedging stays primary; prediction secondary.** Reasons:
   * the variance test has high power: about 500 names a week over 7 years, and the beta read reached t 7.6;
   * the programme's robust out-of-sample gains are all on the risk side;
   * a cut in residual variance passes straight into the stock book's Sharpe at no cost to alpha.

   Prediction has the larger upside if real, but our prior IC is ≤ 0.02 and cost binds. It is read on the same data
   anyway.
4. **Data-driven adjustments to §4:**
   * **Bars.** The stock cache already holds 15-minute bars (`research/volforecast`), so S-dyn uses 15-minute
     returns, not 30-minute.
   * **S-paper window.** Alpaca history starts in 2016, so S-paper uses the AMF paper's own 3-year weekly window
     (not NEUS's 5 years). It first estimates in 2019 and is a reference arm.
