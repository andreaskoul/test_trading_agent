# Fund changelog

Operational changes during the protocol window that cannot change a decision
(crashes, retries, logging) are recorded here. Anything that could change a
decision restarts the clock under a new protocol number (PROTOCOL_fund.md).

- 2027-01-02: **Weekly BTC/ETH forward record, no capital** (`runner.py`: `l3`, Monday 00:20 UTC, research-data lock group; owner).
  * It records the positions of one frozen rule (`reports/research/crypto_lab/PREREG_L3_FORWARD.md`) from public prices, in
    `fund_state/live/research/l3/` on `research-data`. It needs no key and sends no order.
  * The restore is strict: if `research-data` cannot be fetched, the job stops, because a missing history would start a second
    chain of records.
  * *Could this change a decision?* No. No desk reads these records, and the job shares only the research-data lock.
  * Contract tests: `fund/tests/test_runner_status.py::test_l3_job_scheduled_and_saves_loudly`, `research/crypto_lab/test_l3_forward.py`.

- 2027-01-02: **Beta records (never traded): the ensemble book is scored when a few held names have no realised beta**
  (owner). One such name blanked the book in both weeks scored so far (AES and TECH stopped trading). The book is now
  scored over the names with all three betas, if they hold at least 95% of its gross weight; below that the figures stay
  blank and the job fails after saving. The two scored weeks are not recomputed. Details: Amendment 5b in
  `research/riskfield/PREREG.md`.
  * *Could this change a decision?* No. `fund/screen.py` uses the bar and beta functions of the same file; only the
    research ledger changes.
  * Contract tests: `research/riskfield/test_forward.py`.
- 2026-12-27: **S&P 500 forecast (never traded): ridge refit only at a retrain, and a staged January retrain** (owner).
  Ridge was refit weekly, against its registration; from the first 2027 model set its data stop at the training date.
  `research/quant_trials/spx_retrain.py` trains and checks a set apart before the Friday job can see it. Details: second
  note of 2026-12-27 in `reports/research/PREREG_quant_transformers.md`.
  * *Could this change a decision?* No. No traded desk reads these records.
  * Contract test: `research/quant_trials/test_spx_live.py`.
- 2026-12-27: **The never-traded S&P 500 forecast moves to the refreshed member list**, from the record of 2026-12-31
  (owner). The momentum panic-switch and intraday-beta records read the same panel and move with it. This supersedes the
  "keep their own lists" line of Protocol 13 for the forecast. Recorded weeks keep the August list. Details: note of
  2026-12-27 in `reports/research/PREREG_quant_transformers.md`.
  * *Could this change a decision?* No. No traded desk reads these records.
  * Contract test: `research/quant_trials/test_spx_live.py`.
- 2026-12-27: **Protocol 13: the weekly screen reads the current S&P 500 members** (owner; from the as-of 2026-12-30;
  PROTOCOL_fund.md). 11 names enter and 11 leave; the newest list on or before the as-of wins.
  * With it, the archive backfills a newly added name over its whole 91-day window (about 1,000 extra Finnhub calls, once).
    A new name's days were already marked complete, so its history would have stayed missing without notice.
  * *Could this change a decision?* Yes, by design; hence a protocol and not an operational fix.
  * Contract tests: `fund/tests/test_archive_recovery.py`.
- 2026-12-27: **The archive jobs' fallback member list is refreshed.** The upstream file is still gone and the checked-in
  copy is of 2026-08-18. New file `data/raw/stocks/sp500_archive_members.csv` (503 symbols on Wikipedia's list, all of
  them in the SPY holdings of 2026-12-23), read only by `membership.py`.
  * Added: BE, ILMN, LNG, OKTA, P, RKT, ROIV, SKYD, SN, TWLO, VYLR. Left the index: AES, ARE, BLDR, CTVA, KVUE, MOS,
    PSKY, TAP, TECH, TTD, WBD. The archives keep covering those 11, because the screen still reads the August list, can
    pick them, and the lifecycle desk sees only archived headlines.
  * Not changed: `sp500_membership.csv` and `sp500_current.csv`, read by the screen, the S&P forecast and research.
  * Not recovered: news on the 11 added names for days already marked complete.
  * *Could this change a decision?* No rule, price, order path or screened name changes, and no name loses coverage.
    The archive only gains rows for 11 names that the screen cannot pick from the August list.
  * Contract test: `fund/tests/test_archive_recovery.py`.
- 2026-12-24: **The archive survives a missing member list, and a job survives a network that is not up yet.**
  * Incident 1: from 2026-12-21 the upstream S&P 500 member file answered HTTP 404. The news archive stopped before its
    first query on 12-21, 12-23 and 12-24, and the context archive lost its 8-K and option sources (issues #228, #230,
    #231). The weekly research desk of 12-23 found the archive window incomplete and used its own backfill.
  * Incident 2: on 2026-12-22 the Mac came back at about 23:39 UTC. The archive and S&P mark jobs started at 23:41,
    could not reach GitHub, and exited without an alert. A slot gets one attempt, so neither ran again.
  * Fix 1, `membership.py`: both archives read the upstream list, check its content (480-520 tickers), and otherwise use
    the checked-in copy the screen desk already falls back to. The source is printed and kept in the news manifest.
  * Fix 2, `runner.py`: the clone is retried after 30, 60 and 120 s, and a final failure is texted to the owner.
  * Recovery: the archive's ordinary backfill fetches the missing news days on its next run. Option snapshots for the
    failed days are point in time and stay missing. So do the trade of 12-10 and the research records of that night.
  * Could this change a decision? No rule, price or order path changes. With the archive complete the research desk reads
    it instead of its own backfill, which is its normal path. A trade that would have been lost to a failed clone now runs.
  * Contract tests: `fund/tests/test_archive_recovery.py`.
- 2026-12-20: **External runner heartbeat monitoring.** A scheduled GitHub job checks the existing heartbeat, reports an
  unavailable or disabled runner in one issue that mentions the owner, and closes its own issue on recovery. Prompted
  by the 2026-12-10/11 outage (the Mac was off from after 19:45 UTC to 18:36 UTC; the S&P forecast and mark, archive,
  reconcile, R5 and report slots were skipped and nothing alerted, because the alerts run on the Mac). *Could this
  change a decision?* No: it does not invoke trading, rerun jobs, write fund records or change the Mac scheduler.
- 2026-12-20: **Research index on the dashboard site (`/research/`).** `research/index/branches.py` classifies every
  branch from git and GitHub (records, open pull request, merged, superseded, unmerged with no pull request) and the
  Pages build publishes it; the Pages workflow also runs daily at 06:17 UTC, checks out full history and may read
  pull requests. Read-only: it deletes, merges and trades nothing. *Could this change a decision?* No: it only
  publishes a page; no fund job, record or order path changes.
- 2026-12-16: **The lifecycle job stops at its start when the fund state was not restored (issue #216).**
  * Incident: the 12-16 lifecycle run had no `fund_state`. The restore step's `git fetch … || exit 0` ended "ok"
    without restoring anything. `lifecycle.py trade` found no weekly books but did not stop. It slept until the T-20 min
    news checks and crashed there. No decision was logged and no order was sent; EQIX, at its horizon, was not
    reviewed. The ledger step then published an empty dashboard and Excel ledger (fund-data `10ec04f`; the 20:51 page
    refresh restored them). The issue came at 20:45 UTC, too late to re-run.
  * Fix 1, `runner.py`: the lifecycle job restores with `RESTORE_REQUIRED`. A failed fetch is retried 3 times and then
    fails the step; the checkout must succeed; `fund/state_check.py` requires a weekly book and
    `lifecycle/state.json`. Without them the trade, ledger and commit steps do not run. The issue opens at once and
    says to re-run before the news checks.
  * Fix 2, `lifecycle.py trade`: the same check, and a stop when there is no ok cohort, run before the wait for the
    news checks instead of after it.
  * Could this change a decision? No. Both checks act only when the state is missing, where the run crashed anyway.
    With the state present nothing changes; the check passes on the live fund-data state of 12-16.
  * Contract tests: `fund/tests/test_restore_guard.py`. The restore scripts run against local git repositories. The
    fixture is the empty dashboard of 12-16.
  * Not changed: the other jobs (weekly, execute, prices) still use the silent `RESTORE`.
- 2026-12-09: **Visitor analytics on the dashboard pages.** GoatCounter and Umami scripts added before `</body>` on
  `fund/site/index.html`, `account/` and `ledger/`. Page-only: nothing reads them and no job, desk or record changes,
  so this cannot change a decision.
- 2026-12-07: **Broker equity history dated by New York session; the fidelity composite holds what was traded.**
  * Defect 1, `execute.py` → `nav.csv`: dates were the UTC date of Alpaca's stamps. Alpaca stamps a session at 20:00
    New York time, which is 01:00 UTC the next day, and at 17:00 on an early close. So most sessions were labelled
    one day late:
    * Saturdays and Thanksgiving appeared; Mondays and 11-30 were missing;
    * 89,911 was labelled 12-04 but is the 12-03 close (the 12-04 close is 88,245).

    The file now uses `core.history_dates`, the New York dating the halts already used since 2026-11-24. The whole
    file is rewritten from the broker at every reconcile, so the next reconcile re-dates it. Values do not change.
  * Defect 2, `score.py` and `ledger.py` (the Protocol 9 composite, yardsticks and core/overlay split):
    * the core weight decided on trade day D was applied to D's own return; it is traded at D's close and earns
      D + 1 (`core.in_force`);
    * the composite ignored the risk halt, which PROTOCOL_fund.md makes part of the rule.

    Both are fixed: shift by one session, and zero after a halted decision (`p9.halted` in the live record).
  * Effect on the real record:
    * November fidelity goes from +485 bp (a reported BREACH) to −27 bp, and December from −53 bp to −1 bp, inside
      the 30 bp bound;
    * the account since the core started (close of 11-16 to 12-04) is −8.2% against SPY −1.6%. The page showed about
      −6.1% against −6.6%.
  * Contract tests (`fund/tests/test_core.py`) use the real Alpaca payload of 2026-12-07 and the recorded SPY closes,
    core weights and halt flags (`fixtures/core/history_2026-12-07.json`):
    * re-dated account returns match the core in force × SPY within 0.5% a day and are exactly flat while halted;
    * the old dating misses by up to 3.3% a day;
    * two mutations (UTC dating, no shift) fail the tests.
  * Could this change a decision? **No.**
    * The halts already read New York dates through `hist`, which is unchanged except that it now calls the same
      helper.
    * `nav.csv` feeds only reporting: the scorer's Protocol 9 block, the site ledger, `perf_report` and
      `shadow_ledger`.
    * A fidelity breach opens an issue and is an operational matter (PROTOCOL_fund.md).
    * The 7B gate's STOP rules use the model NAV, not `nav.csv`.

    No runner change.
- 2026-11-29: **Protocol 12: the risk halt ends by the trend re-entry** (PROTOCOL_fund.md).
  * This is a protocol change, not an operational one: it decides when a halted account invests again.
  * Recorded here because `runner.py` changed too: the daily report's halt line now names the re-entry rule.
    **Reinstall the runner after merge.**
- 2026-11-29: **Weekly post-mortem snapshot job** (`runner.py`: `postmortem`, Saturday 03:00 UTC, research-data lock group).
  * The job restores the research records, fetches `fund-data`, and runs `research/postmortem/run.py --weekly`, which
    does three things:
    * rebuilds the lifecycle ledger;
    * labels new news increases (an LLM through `guards.guarded_llm`);
    * writes the forward snapshot of the registered management rules (`research/postmortem/PREREG.md`).
  * Records are committed to `research-data` with the loud push loop (`PM_COMMIT`). Any failure opens an issue. The
    job dispatch moved into a module-level `JOBS` table.
  * Contract test: `fund/tests/test_runner_status.py::test_postmortem_job_scheduled_and_saves_loudly`, plus the
    post-mortem tests in `research/postmortem/`.
  * Could this change a decision? **No.** Nothing in the trading path imports `research/postmortem`, and the job
    writes only `research-data`. `runner.py` changed: reinstall after merge.
- 2026-11-24: **The risk halts read the session just closed** (execution reconciliation, branch `research/exec-recon-20261124`, defect 1). The 01:10 UTC reconcile read only the broker's daily equity history, which at that hour ends a session earlier. The halt that tripped at the 11-20 close (drawdown 12.62%, week −8.37%) was written only on 11-24, and the account went flat at the 11-24 close instead of 11-23 (−$356.85 that time). The reconcile now appends the session just closed (Alpaca calendar, close + 45 min passed) when the history lacks it, valued at cash + shares × the session's SIP close (`execute.session_equity`, `halt_series`); history dates are read in New York time. If a held name has no close, the halt never falls back to the stale history: it uses the account's live equity less 1%, more than the largest overstatement of the close seen at the reconcile (+0.92% on 11-18). That is empirically conservative (below the close equity on every reconcile observed), not a guarantee, so it also writes `VALUATION_HOLD`: until a later reconcile values a session at its close again, the lifecycle trade path may shrink or close positions but never opens, enlarges or flips one (`lifecycle_rules.hold_qty`); nothing is liquidated for a missing price. The hold is enforced in `broker.send`, which every order path goes through (weekly execution and reviews, the lifecycle book, the SPY core and hedge, the fill test): orders are cut in send order (`lifecycle_rules.hold_filter`), and a cut-to-zero order ends "skipped: valuation hold", which reports a problem. The hold governs submissions only: an order already accepted at the broker can still fill. Fund orders are market/day and expire at the close, hours before the 01:10 UTC reconcile that sets the hold; that reconcile also lists any open order in the hold file and raises a problem if one exists (e.g. placed by hand). A problem is raised (issue). The HALT file also records the session and the source. Checks: `fund/tests/test_halt_session.py` on the real 10-01..11-23 equity (the old behaviour does not trip on 11-21; the new one trips at the recorded 12.62% / −8.37%); two mutations fail it; the suite passes; a read-only live run on 11-24 at 22:00 UTC appended 11-24 at $89,928.34 (the account's cash, flat). `nav.csv` is unchanged. Could this change a decision? **Yes, by design:** a halt now takes effect one session earlier, as the rule intends; and while a session cannot be valued, no order adds exposure. Needs PR #194 (the SIP close request); no runner change.
- 2026-11-24: **Second close source, actually restored** (follow-up to PR #187). The reconciles of 11-21 and 11-24 01:10 UTC (sessions 11-20 and 11-23, the only two since #187) still logged `Alpaca closes unavailable (HTTP 403)`. Alpaca reads a date-only `end` as the end of that day in New York, about four hours after the 01:10 UTC reconcile, and refuses SIP data newer than 15 minutes. The #187 check could not fail: it asked for a past date. The request now ends at 16:00 New York time of the session, in UTC (`execute.sip_close_query`); the daily bar's timestamp is the session's New York midnight, so it is included. Observed 2026-11-24 21:34-21:36 UTC: end `2026-11-24` and `2026-11-24T23:00:00Z` refused; `2026-11-24T21:00:00Z` answered with the session's bars (AAPL 354.07, SPY 718.78, equal to yfinance). Contract test `fund/tests/test_sip_close_query.py` models the observed answers at the reconcile's own time, for EST, EDT and an early close; the #187 and day + 1 windows fail it, and two mutations (end 23:00, UTC instead of New York) fail it. Recorded rows are not back-filled (rule 4). Could this change a decision? No: `close_alpaca` is compared only; slippage still uses the yfinance close.
- 2026-11-20: **Second close source restored** (execution audit EXE-01, PR #184). `close_alpaca` was empty on all 258 priced fills since 2026-10-01: the reconcile asked Alpaca for daily bars up to day + 1, which Alpaca reads as the whole next day, still in the future at 01:10 UTC, and answered 403 "subscription does not permit querying recent SIP data". The function treated the refusal as "no bars", silently. The request now ends on the session itself (`execute.sip_close_query`), and a non-200 answer is printed. Observed: end 2026-11-20 gives 403; end 2026-11-19 gives the 2026-11-19 bar. Recorded rows are not back-filled (rule 4). Contract test `fund/tests/test_sip_close_query.py`; the old window fails it. Could this change a decision? No: `close_alpaca` is compared only; slippage still uses the yfinance close.
- 2026-11-19: **Determinism check to half a cent** (issues #169, #170). The reconciles of 2026-11-18 and 2026-11-19 failed "rebuild from the logged inputs does not reproduce the NAV". `checks.json` (`rebuild_diff`, from #149) shows the same events in both runs and a NAV difference of 1.5e-11 dollars on 2026-11-18: float summation order, not a different book. The live and control checks now use `lifecycle_rules.navs_match`: same dates, NAVs within 0.005, which is the tolerance the "recorded days never change" check already uses. Contract test `fund/tests/test_rebuild_tolerance.py` covers the real values, plus a 1-cent and a missing-day failure. Could this change a decision? No: it only decides whether the job reports a failure; no weight, order or record changes.
- 2026-11-14: **Protocol 11, shadow only from session 2026-11-16** (PROTOCOL_fund.md; research/eventrisk/PLAN.md "The assembly"). Beside every live entry, `fund/p11.py` records an earnings-inclusive width W11 = √((H − n_E)·σ_d² + n_E·c*·σ_d²) and the size scalar √(H·σ_d²/W11²), frozen at first write. Adoption is decided on 2026-11-28.
  * Weekly screen (new shadow-stage step): each member's next reports (Finnhub calendar), past report sessions (EDGAR 8-K item 2.02), and its shrunk multiple c* and the pooled multiple, computed as `research/eventrisk/study.py`. Records go to `<week>/p11_screen.json` and the append-only `p11/ratios.csv`.
  * Reconcile (new step after the 7B control): the shadow entry records go to `lifecycle/p11/entries.json` and the report-window audit to `lifecycle/p11/audit.csv`. The monitor shows, per position, whether a report falls inside the horizon and both widths.
  * Typed defects (no calendar date, no report history, no pooled multiple, no screen, inputs that do not reproduce the recorded σ_e) keep shadow = live and are counted. A status other than "ok" opens an issue, as the Protocol 10 B1 step does; the steps are `allow_fail` and cannot fail a job.
  * Checks: `fund/tests/test_p11.py` (17, real fixtures) and the suite pass. They include an offline rebuild of the recorded book (27 days, NAV to the cent) that is identical with and without Protocol 11's files. Live dry runs on 2026-11-14: screens for as-of 11-04 and 11-11 (ok; pooled c 19.8, k 9.4); nightly stage on 16 real entries (ok; 3 no-date defects, 4 report windows).
  * Could this change a decision? **No: shadow only.** No module of the trading path imports `fund/p11.py` or reads its files; `lifecycle.py` and `screen.py` are unchanged. `runner.py` changed: reinstall after merge.

- 2026-11-12: **Protocol 10's B1 never reached the screen** (issue #165). The first B1 screen (weekly job, 2026-11-11 22:15 UTC) asked Alpaca for bars up to 04:00 UTC the next morning. Alpaca's plan refuses SIP data newer than 15 minutes ("subscription does not permit querying recent SIP data", HTTP 403), so all six attempts failed.
  * As designed, the screen and the desk ran on, the hedge fell back to the lot beta, and an issue was opened.
  * Every bar request now ends at the earlier of 04:00 UTC the next day and now − 16 minutes (`research/riskfield/forward.py: window_end`). This covers the weekly screen and the Friday beta records, which ask at 03:45 UTC for a window ending at 04:00.
  * Contract test: `research/riskfield/test_forward.py::test_requests_never_ask_for_sip_bars_newer_than_15_minutes`, with the 11-11 screen, the Friday job, and a past window unchanged. Checked live: the bars of 11-09..11-11 come back complete, 13 a day.
  * Cause of the miss: the dry runs used past dates.
  * Could this change a decision? Only as Protocol 10 already decided: B1 becomes available as designed. The 11-11 screen is a recorded day and stays without B1.
- 2026-11-10: the context archive gains a **Polymarket source** (`fund/context_archive.py: polymarket`, selection and content contract in `fund/polymarket.py`): markets of events with at least $1M of volume, open or resolved in the last 14 days, outside sport, entertainment and short-horizon crypto-price tags (public API, no key).
  * Selection is by the declared `volume` and tag slugs, never by title. A market without parsable prices in [0, 1] summing to 1 is an input defect, counted and not stored; more than 20% defects fails the source. Unlisted placeholder slots (`active` false, no prices, no volume) are skipped and counted.
  * Checks: `fund/tests/test_polymarket.py` (5, on a real saved response) and the suite pass. Live local-only run on 2026-11-10: 400 events read, 2,822 markets stored, 745 placeholders skipped, 0 defects; a sample of rows was read against the site's fields.
  * Why: the prediction-market exposure test of `research/eventrisk/PLAN.md` (Decision 6) needs resolved events with price history, which cannot be back-filled.
  * Could this change a decision? **No.** The context archive is a shadow input that no desk reads; the step is `allow_fail` in the runner.
- 2026-11-08: **Protocol 10** (PROTOCOL_fund.md), from session 2026-11-16 with Protocol 9: the SPY hedge of the lifecycle books (live and control) uses the intraday-calibrated beta B1 from the weekly screen (`fund/screen.py: beta_b1`, `fund/lifecycle_rules.py: hedge_beta`, `P10`).
  * Stops, targets, CAR, entry volatility and sizing keep the lot beta.
  * A non-blocking weekly runner step opens an issue when B1 is not ok; names without B1 fall back to the lot beta.
  * Checks: `fund/tests/test_p10.py` (5) and the suite pass; dry run on live bars for 2026-11-04 (99.4% coverage).
  * Could this change a decision? **Yes:** the hedge ratio, from 2026-11-16. The median B1 is 0.48 against 0.73. Recorded days are unchanged: gated by date, and the old expression is kept exactly before P10.
- 2026-11-07: forward S&P books on the assessment page: booked weeks are drawn at every close, not only at each week's end (owner: "Why is performance not visible for the intermediate days?"; display only). `spx_forward.daily_lines` keeps each booked weekly point exactly as in the ledger and fills the closes inside the week with the running-week arithmetic (`running()`) on that week's record, before the week's rebalancing costs, which stay charged at its last close. Contract test `test_daily_lines_keep_booked_weeks_and_mark_closes_inside`. Checked on a copy of research-data: the 30 Oct to 6 Nov week now has 6 points instead of 2, its end values are unchanged, and the SPY line matches the raw SPY closes. Could this change a decision? No: ledger and records are untouched; the page only.
- 2026-11-07: the Friday S&P research job also writes **forward beta records** (`research/riskfield/forward.py`; research/riskfield/PREREG.md Amendment 5; never traded). These are the fund's beta and an intraday-calibrated beta for every S&P 500 member each Thursday, scored against the realised beta 21 sessions later.
  * The job now needs the Alpaca keys, for 30-minute SIP bars. The bars are cached in `~/.fund-runner/cache/spx`; a split re-fetches the name's window.
  * Both new steps run even if an earlier research step failed, before the research-data commit. Below 90% intraday coverage the job fails loudly, after saving.
  * Section 6 of the assessment page shows them (`beta.json`).
  * Checks: contract test `research/riskfield/test_forward.py` (the research return definition, missing bars, a bad print, beta recovery, the fund's beta formula, split re-fetch); a dry run on live bars for 2026-11-05.
  * Could this change a decision? No: research records only; no traded or registered book reads them.
- 2026-11-07: the Friday S&P research job also writes the momentum panic-switch paper books (`research/regime/forward.py`; research/regime/PREREG.md Amendment 6; never traded), after the forward S&P books whose same-Thursday record they read. Records on research-data under `fund_state/live/research/regime/`, published as `regime.json`, shown in section 5 of the assessment page. The regime search behind it (17 ideas; one survived out of sample, replicated in Europe, Japan and Asia Pacific) is in `research/regime/REPORT.md`. Could this change a decision? No: research books only. `runner.py` changed: reinstall after merge.
- 2026-11-07: FRED downloads and the fund-data push are retried (alerts #102, #103, #116; operational).
  * **FRED.** `common.fred_series` checks that the response is the series' CSV (header names the series, dated rows) and retries twice (10 s, 20 s), then raises. It is used by `score.py` (whose DTB3 fetch failed the weekly scoring step on 2026-10-21 with a non-CSV response) and `qshadow.py`. `research/quant_trials/spx_forward.py` does the same inline. `lifecycle.py` uses it with one attempt: it is the live decision path, and its frozen `rf.csv` already covers a failure.
  * **The 31-name research books' fallback.** When FRED stayed down, `qshadow.dtb3()` returned an empty series with an integer index, and the exposure step crashed on its date filter (2026-10-22). It now returns an empty dated series, so the week's rate waits for a later run, as designed.
  * **`fund/commit_state.sh`** pushed once: on 2026-10-28 GitHub refused the push of the weekly decisions ("remote rejected"), and they reached fund-data only with the next commit step. It now retries 3 times, each on a fresh worktree of the latest fund-data, and exits 1 after the third (CLAUDE.md 10).
  * Checks: contract test `fund/tests/test_fred.py` (HTML page, empty body, reset connection, wrong series, always down, the fallback's filter) on the head of the real DTB3 file; the new fetch returns the same 18,203 values as the old code; `commit_state.sh` against a remote that refuses the first push saves the record on attempt 2, and against one that always refuses exits 1 after 3. All 12 fund test suites pass.
  * Could this change a decision? No: the same values when FRED answers; the live fund's timing is unchanged (one attempt).
- 2026-11-06: the gate's clock follows Protocol 7B (`fund/score.py`). Protocol 7B says "the evaluation clock restarts on 2026-10-28", and Protocol 9 says the 7B gate "keeps its 2026-10-28 clock", but `score.py` still counted weeks from the first Protocol 7 week (as-of 2026-10-14). Its looks at 13/26/39/52 weeks would have read two Protocol 7 weeks and fallen two weeks early (first look 2027-01-13 instead of 2027-01-27). Now done exactly as Protocol 7's restart was: the gate starts at the first week held entirely under 7B (as-of 2026-10-28, executed 10-29), and so do the weekly-fund paired test and the challenger differences. The Protocol 6 and 7 weeks stay in `weekly_books.csv`; the running fund − quant and analyst-slope rows are unchanged, as at Protocol 7. Checked on a copy of fund-data: only those lines of `gate.md` change (3 → 1 weeks scored), and every performance CSV is byte-identical. Could this change a decision? **Yes**: which weeks the looks, the STOP rules and the challenger promotion read, and when the looks fall. It implements the registered text; the owner decides by merging.
- 2026-11-06: website reorganised around the models under assessment (owner: "this is a research project and we care only for the models that are up for assessment"; display only).
  * `/` is now **Models under assessment**: a scorecard with one row per live test (evidence so far, a bar to the final decision with a tick at each registered check, the live result, and the rule), then one section per test, each opening with "What is tested / How it works / How it is judged". Tests: the live fund against cash, the price-factor book and random picks; the 28 Oct fixes against the control; the weekly fund (remaining challenger); the account under Protocol 9; the S&P 500 AI books; the two judged 31-name books.
  * Fund comparisons default to the evaluation clock that 7B restarted on 2026-10-28 (switchable to 14 Oct), on common start and end dates. The scorer's `gate.md` is published and shown word for word. Note: `score.py` still counts its weeks from 2026-10-14 (Protocol 7); the page follows the protocol's 28 Oct clock and says so.
  * Removed from the page: the books retired on 2026-11-05 (C2–C5, C8, C9, core20), the no-red-team book (in no current test), and the four unjudged 31-name books. Their records are untouched; a folded note lists them.
  * The trade monitor moved to `/account/` ("Paper account (Alpaca)"; plain-language lot clock). `/shadow/` redirects to `/`. Shared `site.css` / `site.js`; `fund_pages.yml` copies `fund/site/` whole and publishes `gate.md`.
  * Could this change a decision? No: display only; no data file or job changes.
- 2026-11-06: operations panel on the website, fed by the runner's heartbeat (operational; display only). The heartbeat (`runner-heartbeat`, every 5 min) now also carries the installed `runner.py`'s SHA-256 and each scheduled job's schedule, latest slot, latest log and verdict (`log_status`: ok, nothing to do, failed, running, or no result when a log has no end line within its time budget). The assessment and account pages read it live from GitHub with `main`'s `runner.py` and the open alert issues, and show one line: runner last heard, installed runner = main (or "re-run install.sh"), jobs that failed or did not run, open alerts; a problem opens the per-job table. Twice this month a merge reached `main` without a reinstall and a job silently never ran (`spxmark`, 2026-11-02/04). Contract test `fund/tests/test_runner_status.py` on real log ends. Could this change a decision? No: no job's behaviour changes. `runner.py` changed: reinstall after merge.
- 2026-11-06: forward S&P books on the shadow page: weeks are booked on the evening of their last close, and Friday mornings draw the previous week (owner: "Why can't I see the ai forecasting models plots in the shadow books?"). The Friday 03:45 job booked a week only a week after it ended, and the page suppressed the running week while booking lagged, so the latest week or two were never drawn. On 2026-11-06 the page had 0 booked weeks and no running week. The daily `spxmark` job now runs `spx_forward.py ledger` (book when observable, frozen at first computation; then mark). `current_week` falls back to the previous record before the newest one's entry close. Note in PREREG_quant_transformers.md; contract test `test_friday_morning_shows_the_previous_week`. Could this change a decision? No: research books, never traded; no row booked yet. `runner.py` changed: reinstall after merge.
- 2026-11-06: fixes from the first session under 7B Amendments 2 and 3 (inspected 2026-11-05).
  * **Decision ledger saved.** `fund/attribution.py` wrote `performance/attribution.*`, a folder neither the local runner nor the workflow commits after reconcile. So the ledger (since 2026-10-31) never reached fund-data. It now writes `lifecycle/attribution.*`, which both copy. Could this change a decision? No.
  * **A3 in the live record.** `run()` built 7B Amendment 3's log of stopped soft views, but the live record copied only `a2`; it now copies `a3` too. On 2026-11-05 nothing was stopped (the four soft views were stale). Could this change a decision? No.
  * **Determinism check, diagnosis.** When a second rebuild does not reproduce the NAV (once, reconcile of 2026-11-05, issue #140; it passed the next night), `checks.json` now records the first date that differs, both values and the events in one run only (`ops_stats.rebuild_diff`). Could this change a decision? No.
  * **B1 across weekends** (PROTOCOL_fund.md, second addendum to 7B Amendment 2; owner). From the as-of 2026-11-11 desk, B1 finds the release within one trading session of the first report, not one calendar day. XOM: released Fri 2026-10-30 before the open, first reported Mon 11-02, entered with no B1 check. Recorded cohorts are unchanged. Could this change a decision? **Yes**: horizons and entries of earnings and guidance views released before a weekend.
  * **Measured:** B1's `no_release` flag, and ledger entries by structural label × priced in at entry. Could this change a decision? No.
- 2026-11-06: Protocol 9 plan runs no longer freeze the core state (found in the end-to-end plan test of 2026-11-05). A plan run (`lifecycle.py trade --plan`) computed and **wrote** the day's core state. A plan made just after a close could therefore have frozen a preliminary closing price for good (CLAUDE.md 4), with SPY 0.8% from the 200-day flip point. Now only a real session freezes the state; a plan reads a frozen state if one exists, and otherwise computes without writing. Contract test `test_core.py::test_plan_run_freezes_nothing`. Could this change a decision? No: no state has been frozen yet, and the first real Protocol 9 session is 2026-11-09 (shadow).
- 2026-11-06: the trading path honours the risk halt and checks the account's margin before sending (found 2026-11-05 while planning Protocol 9).
  * Under Protocol 7, `execute.py reconcile` writes `fund_state/live/HALT` after a 10% drawdown or a 5% week, but `lifecycle.trade()` never read it. A halt would not have stopped trading. Now a HALT makes the account's target flat until it is removed by hand (`runner.py run execute --resume`), as Amendment 3 registered. The model book and its NAV are unchanged; plan runs still show the model's intent.
  * New pre-trade check (`ops_stats.margin_check`), logged as `margin` in each live record: projected gross against 1.95x equity (Reg T overnight is 2x), the account multiplier when the book is levered, and shorting enabled when the target has shorts. A failed check opens an issue after the orders are sent and the record is saved; it changes no order.
  * Contract test `fund/tests/test_halt_margin.py` on the 2026-11-04 record and the real account fields.
  * Could this change a decision? Only under a risk halt, which the registered rule already required to be flat. Otherwise no: today's projected gross is 0.97x and the check only logs.
- 2026-11-05: legacy removal (owner: "dead code + redundant books", with Protocol 9).
  * Unscheduled: the `trade` job (`execute.py trade`, a no-op since Protocol 7; kept as a manual fallback) and the past `filltest-*` dates. Removed: the `review` job, `review.py` and `fund_review.yml` (a no-op since Protocol 7).
  * Retired desks, deleted: `ic_memo.py`, `fx_desk.py`, `macro_desk.py`, `neighbours.py`, `shadow_info.py` (C8, C9) and `review_context.py`. `shadow.py` keeps only the model canary (C2 and C3 make no LLM calls). `pm_risk.py` no longer builds core20, C4 or C5, and its shadow pass exits.
  * Moved to `research/technicals/`: `levels.py`, `tech_policy.py`, `backtest_levels.py`, `backtest_intraday.py` and `test_levels.py`. CLAUDE.md rule 12 now lists `test_guards`, `test_core` and `test_halt_margin`.
  * Kept: screen, ideation, research, analysts, red team, PM + risk (fund, analyst, quant, random), the lifecycle stack, reconcile, score, ledger, attribution, news audit, the archives, the canary, R5, qshadow and the S&P forward books, plus the 7B control.
  * Retired books keep their records. The shadow page holds their final values ("no book" weeks), and the challenger boundaries stay at m = 11.
  * The runner must be reinstalled after merge (`bash fund/local/install.sh`): `runner.py` changed.
  * Could this change a decision? No. A replay of `pm_risk` for as-of 2026-11-04 gives a fund book byte-identical to the recorded one (and the same analyst, quant and random books). `lifecycle.py` reads none of the removed desks' outputs.

- 2026-11-05: Protocol 9 on the monitor and in the gate report (display and reporting only).
  * The trade monitor gains a section "Against the S&P": the core state (weight, SPY's distance from its 200-day average), the account and SPY since 1 Oct and since Protocol 9's start (% a year, with the cumulative beside it), the risk-matched SPY at the span's mean core weight, an approximate core/overlay split, and margin use against the 2x overnight limit. Built in `ledger.py` (`dashboard.json` -> `p9`) from the frozen records: broker NAV, lifecycle SPY returns, `lifecycle/core/state.json`.
  * `score.py` adds a Protocol 9 block to `gate.md` from 2026-11-16: account vs SPY vs risk-matched SPY, and the fidelity check (|account - model composite| <= 30 bp a month). Functions in `fund/core.py`, tested on the real NAV and SPY returns (`test_core.py`).
  * Could this change a decision? No: display and reporting only.

- 2026-11-05: Protocol 9 registered (PROTOCOL_fund.md; owner). From session 2026-11-16 the account holds an SPY trend core (1.3x above the 200-session average, 0.7x below) under the 7B book scaled to 1/3; shadow-logged from 2026-11-09. CLAUDE.md rule 17 now allows one pre-registered test on long history. Could this change a decision? **Yes:** a new protocol. The 7B model, its NAV and its clock are unchanged.

- 2026-11-02: forward S&P 500 books, running week on the shadow page (owner: "I still don't see any of the models' charts"; display only).
  * The chart showed booked weeks only, and the first is booked on 2026-11-06.
  * A new runner job, `spxmark` (Mon–Fri 21:45 UTC, R5 lock), downloads closes and runs `spx_forward.py mark`. It adds the newest record's running week to `page.json`: each book, SPY, the S&P holding alone and the risk-matched S&P, marked at the latest close, before the costs of the next rebalance. The weekly ledger does the same.
  * The page draws booked weeks solid and the running week dashed, labelled provisional, with a "Running week" column.
  * Records and `ledger.json` are never touched; the running week is replaced by the booked week at the Friday run.
  * Contract test: at the week's exit close, the mark equals the booked week plus exactly the rebalance and sleeve-change costs charged at booking.
  * Could this change a decision? No: display only.
- 2026-11-02: decision ledger (`fund/attribution.py`), two new tables, measurement only.
  * **Agreement:** for every entry and every name not entered, does the desk's side match the residual move on the news session? It reproduces rule A's 7/12 on the live soft entries since 10-15. To date, live hard entries agree 18/26 and soft 11/17.
  * **Holding-period segments:** residual return per session held (1-3, 4-15, 16+), by side and by earnings session, plus the move between the as-of close and the entry.
  * The fixtures' cohort labels gain the real first-report date, news session and earnings calendar.
  * Could this change a decision? No: nothing reads the ledger for a decision.
- 2026-11-02: Protocol 7B Amendment 3 (PROTOCOL_fund.md), from session 2026-11-05: soft views (rule A's definition) open, extend, enlarge and flip nothing in the live book; freed weight is not reallocated; the control acts on them as before. Stopped views are logged (`a3`) and kept as `a3_soft` counterfactual rows in the decision ledger. Could this change a decision? **Yes:** soft-news entries stop (rule A, read 2026-11-01: STOP). Recorded days are unchanged (rebuild to the cent, 17 days, 129 events); gated by date.
- 2026-11-02: Finnhub symbols for class shares (`fund/newsio.py: finnhub_symbol`, used by `fund/screen.py` and the kill checks). Both asked Finnhub for `BRK-B` and `BF-B` (Yahoo's form) and got no articles: on October 2026 news, BRK.B 249 vs BRK-B 0 and BF.B 21 vs BF-B 0. So the screen's attention count and every news check saw nothing for those two names; BRK.B was held 2026-10-08 to 10-15 with no news coverage. The earnings calendar accepts both forms and is unchanged. Contract test: `fund/tests/test_symbols.py`. R5's news fetch (`fund/r5.py`) had the same mapping. It is fixed under PREREG_thesis_tree.md Amendment 8; no R5 record exists for either name this season. Could this change a decision? **Yes**, for BRK.B and BF.B only: their screen attention, desk news, kill checks and B3 entry checks. Recorded days are unchanged, because rebuilds use the recorded news.
- 2026-10-31: Amendment 8's reference-move table (`m_table`) converts SEC acceptance times from UTC to Eastern, from the as-of 2026-11-04 desk (owner decision; PROTOCOL_fund.md, addendum to Amendment 2). Earlier tables stay as recorded (gated by as-of). Could this change a decision? Yes: M_type for the "hard" group, and hence "already priced in" and horizons, from the 2026-11-04 cohort.
- 2026-10-31: EDGAR acceptance times are UTC (`fund/edgar_time.py`).
  * **The finding.** The live SEC API writes acceptance times in UTC ("…Z"), verified on Apple's filing index pages. The code read them as Eastern clock time. SEC's bulk submissions.zip mixes encodings (mostly UTC plus the Eastern offset, some true UTC), so it is not used for times.
  * **Fixed for Amendment 2's B1** (release sessions from the as-of 2026-11-04 desk). Without the fix, an earnings release made during market hours would be dated a session late, the error B1 exists to remove. Contract tests: `fund/tests/test_edgar_time.py`.
  * **Not changed, flagged for the owner:** Amendment 8's reference-move table (`m_table`, the "news" vs "hard" median moves) reads the same times. Its intraday-release sessions are one session late. Changing it would change a frozen rule's input.
  * Could this change a decision? Yes, through B1 only, which the owner approved with "the release time" as its input.
- 2026-10-31: Protocol 7B Amendment 2 (PROTOCOL_fund.md), from session 2026-11-05 (desk as-of 2026-11-04):
  * **B1:** "already priced in" measured from the release (8-K 2.02 or calendar) to the entry decision;
  * **B2:** news checks look back 24 hours, reading late-served articles first, up to 60 (were the 25 newest);
  * **B3:** new names checked against news since the desk's cutoff before entry (live only).

  Could this change a decision? **Yes:**
  * horizons and entries of names whose news came after the signal close;
  * news exits from late-served or previously capped articles;
  * entries with contradicting news on entry day.

  Recorded days are unchanged (rebuild to the cent); gated by date.
- 2026-10-31: measurement and records (order-timing review, `reports/Order timing implementation plan.md`; plan approved 2026-10-30).
  * Go-live gate: under Protocol 7 "weeks fully executed" now reads the lifecycle live records (every session submitted, no unfilled order; `fund/ops_stats.py`). It read the retired weekly execution.json files and showed 0% while every order had filled. The gate also prints the signed, value-weighted cost against the official close with a day-block bootstrap bound (+0.92 bp, 95% upper 1.93 bp on 116 lifecycle fills). The registered rule (median |slippage| ≤ 10 bp) is unchanged until an amendment.
  * Decision prices keep their provenance: `broker.quotes()` logs the source (IEX latest trade, or a daily-bar fallback), trade time and IEX bid/ask with each phase of the live decision (`prices_meta`), and the quote each order met at the send (read in a background thread, so it cannot delay a send). `broker.prices()` returns the same values as before.
  * Each entering name logs its move from the signal date's close to the decision and Amendment 8's "already priced in" fraction recomputed with it (`entry_check`, `fund/entry_check.py`). The desk's own fraction stops at the as-of close, so an after-close release (GOOGL, 2026-10-28) is invisible to it.
  * Reconcile records the Alpaca SIP close beside the yfinance close used for slippage (`close_alpaca`).
  * New nightly reports: `fund/news_audit.py` (articles published before a live check's cutoff but served after it; no model calls) and `fund/attribution.py` (decision ledger: residual returns after every decision and the names not entered).
  * The Finnhub fetch and headline normaliser moved unchanged to `fund/newsio.py`.
  * The local runner opens an issue when its installed copy differs from main's: on 2026-10-30 the installed runner dated from 10-27 12:46 and had never run the Protocol 7B shadow control step (merged 10-27 14:06).
  * Contract tests: `fund/tests/test_timing_ops.py` (real fixtures from fund-data).
  * Could this change a decision? No. Nothing added is read by a decision; the live prices, orders and rules are unchanged.
- 2026-10-31: Protocol 7B shadow control: its own lots are checked for news at the fund's check time (T−20 min, in the trade run) instead of at the close in the nightly job, which saw about 15× more of the day's late-served articles. A lot without a live-time check is still checked at the close and listed as such. Dated note in PROTOCOL_fund.md. Could this change a decision? Not of the traded book; it changes the shadow control's news input from the first session with a live-time check, before any comparison was made.
- 2026-10-29: R5 LLM cost cap (PREREG_thesis_tree.md Amendment 7; research only).
  * R5's calls send `max_tokens` 24,000, and a call cut by the cap or the 240 s deadline is not retried inside `common.llm`. A call abandoned at the deadline was still billed to the end by the provider (≈ $0.045, about half the OpenRouter bill in the week of 10-26).
  * `common.llm(..., max_tokens=None)`: without a cap, the request and the retries are byte-for-byte as before. Contract test: `test_capped_call_is_bounded_and_not_retried`.
  * Could this change a decision? No. The traded and shadow desks send no cap. R5 is research, and the effect of the cap on R5 is stated in the amendment (0.12% of answers).
- 2026-10-29: shadow page: the S&P 500 research books (about 500 stocks) now come before the 31-name research books, which have far less statistical power and whose news idea already failed its 2022–25 test; scorecard rows 5 and 6 swap to match. Display only. Could this change a decision? No.
- 2026-10-29: shadow page in plain language (owner request: "remove abbreviations; these will not be understood in 3 months"; display only).
  * Books and tests are named by what they do. For example, "Live fund" and "Control: same fund without the 28 Oct fixes" replace Protocol 7B and its shadow control; "Original weekly news fund" replaces C0; "Ranking accuracy" replaces IC; "checked at 13, 26, 39 and 52 weeks, stricter early" replaces O'Brien–Fleming.
  * A folded glossary at the bottom maps every plain name to its record key and its name in PROTOCOL_fund.md and PREREG_quant_transformers.md.
  * Empty sections give dates. The research books' first live week (decided 2026-10-21) is expected on the 2026-11-05 run, computed from the record dates. The S&P books' first positions appear on 2026-10-30, and their first realised week on 2026-11-06.
  * Could this change a decision? No: display only.
- 2026-10-29: shadow page organised by question (owner request; display only).
  * A "What is being tested" scorecard opens the page, with one row per question: 7B vs its shadow control; the lifecycle fund vs C0 (the pre-registered paired test); C0 vs price factors and the S&P 500; the challengers vs C0; the research books; and the S&P transformer books. Each row shows the comparison, the live window, the result so far and when the verdict is due.
  * Sections follow the questions, and each says what is tested, how it works and how it performs:
    * the live fund (7B vs control, with C0 and the S&P 500 from the Protocol 7 start);
    * the weekly-book experiments ("vs C0" over each book's own dates, with price factors, random and the S&P 500 as references);
    * the research books;
    * the S&P books.
  * Every comparison uses one start and one end date for both sides: the last close every side has recorded.
  * Removed as headline views:
    * the 15-line chart of every book since 10-01;
    * the single ranked leaderboard, which mixed challengers, benchmarks and legacy books;
    * core20 (Protocol 5's arbitrary list, unhedged, in no test family), now under "Not part of any current test" and still selectable;
    * the research books' 2018–25 history as the default view: it is now behind "Backtest 2018–25 + live (not evidence)", and the four non-primary books sit behind "All six books".
  * No record, score or book changes. Could this change a decision? No: display only.
- 2026-10-29: trade monitor and shadow page, collapsible tables (owner request; display only). Long tables fold behind their heading and open with a click; the heading shows the table's row count, and each page remembers which you left open.
  * Open by default: open positions, the shadow leaderboards, a book's positions now, the lifecycle open lots, and the S&P books' board and IC table.
  * Folded by default: realized trades, filled orders, cash activity, shadow trades, weeks, lifecycle events, the research books' weekly positions, and the S&P books' positions and weeks.
  * Element ids and the rendering code are unchanged. Could this change a decision? No: display only.
- 2026-10-28: **Protocol 7B, Amendment 1** (owner decision; PROTOCOL_fund.md). From session 2026-10-30, a losing lot with earnings expected stays open past the report, and then closes only if the thesis is structurally changed (a kill condition or CONTRADICTING news).
  * New review rules E1/E2. The hold cap is 40 sessions (63 structural); there are two extensions at most, and the stop still applies.
  * A held lot keeps its slot, and the structural checkpoint waits for the report.
  * Both books now count a same-day after-close report as pending, correcting Amendment 8's calendar lookup.
  * Could this change a decision? Yes, by design. It was decided before any 7B cohort lot reached a review, so the 7B clock is kept. The shadow control keeps Amendments 8/9.
- 2026-10-28: Protocol 7B's **shadow control** (PROTOCOL_fund.md "Protocol 7B", "The shadow control"): `lifecycle.py control`, nightly in the reconcile job after the live rebuild (the job now also needs the OpenRouter and Finnhub keys).
  * It is the live engine without the 7B rules (the rule functions take `active=False`).
  * It decides from 2026-10-28 at each close and logs each day once; records are in `lifecycle/control/`.
  * The shadow page shows its NAV next to the live lifecycle fund.
  * Validated: forked at 10-22 under the live rules, it reproduced every live action and review, with the NAV within $0.93. With the real start date it equals the live book to the cent through 10-27. The live rebuild is unchanged.
  * Could this change a decision? No: never traded. The live book's code paths change only through the `variant` and `active` switches, both off for the live book.
- 2026-10-28: trade monitor, compact rows: thesis and red-team text show three lines per row, with the full text on hover and in a tooltip. With the lifecycle columns the table widened, and full-text cells made each row several hundred pixels tall. Could this change a decision? No: display only.
- 2026-10-28: dashboard gains a QuantStats performance report (`fund/perf_report.py`, built in the Pages job from `execution/nav.csv` vs SPY total return, rf = mean DTB3 over the period). Alpaca stamps each daily equity point with the next calendar day; the report moves labels back one business day before aligning with SPY. Reporting only: could this change a decision? No, nothing reads it.
- 2026-10-27: shadow page, S&P 500 forward books section (display only).
  * The `spx` job writes `page.json` next to the records; `fund_pages.yml` publishes it as `spx.json`, and the job asks for a Pages rebuild.
  * Every figure is computed once in `spx_forward.page()` with the backtest's formulas (strategies.stats; the NW t and Holm rules of Amendment 4); the page only formats it.
  * Contract tests in `research/quant_trials/test_spx_page.py`: each figure equals an independent computation to 1e-12; nothing is annualised before 26 weeks; the stop rule uses exactly the first 26 IC weeks and never changes later; Holm runs over the four non-control books on their first 52.
  * Could this change a decision? No: display only, for books no desk reads.
- 2026-10-27: forward S&P 500 paper books (PREREG_quant_transformers.md Amendment 4; PROTOCOL_fund.md "Forward S&P 500 paper books").
  * New runner job `spx` (Fri 03:45 UTC; shares R5's lock): `research/quant_trials/spx_forward.py` scores five books from live models trained on all data to 2026-10-26 (`~/.fund-runner/cache/spx_models`). Records and a frozen ledger go to `research-data`.
  * A separate research venv (`requirements-research.txt`, `~/.fund-runner/venv-research`) keeps torch and Chronos out of the fund's venv; `install.sh` builds it.
  * Fails loudly, after saving, when the expected Thursday's prices are missing or coverage is under 95%. A holiday Thursday is skipped.
  * Could this change a decision? No. No desk of the traded fund reads these books, and the fund's venv, jobs and files are unchanged.
  * Contract tests: `research/quant_trials/test_spx_forward.py` (holding period and book return equal the backtest's; an unobserved week is not booked).
- 2026-10-27: trade monitor, open positions: a lifecycle clock per lot (owner request).
  * Columns: horizon (sessions held / H, extensions), sessions left, the expected exit session (the review at the horizon decides), and the thesis type (Protocol 7B structural lots show their next 20-session checkpoint; earlier lots are not classified).
  * The data are `dashboard.json` → `lifecycle`, from `lifecycle/state.json`, with exit dates on Alpaca's calendar.
  * Could this change a decision? No: display only, and the ledger never fails on it.
- 2026-10-27: **Protocol 7B** (owner decision; PROTOCOL_fund.md "Protocol 7B"). From session 2026-10-28 the live book applies three rules:
  * R1: no news increase on a losing lot;
  * R2: structural theses are held to the next earnings report (≤ 63 sessions), with a z ≤ −1 checkpoint every 20 sessions;
  * R3: a carried lot that is working keeps its slot.
  * The desk adds a `structural` label from the as-of 2026-10-28 cohort. The rules are in `fund/lifecycle_rules.py`, with contract tests in `fund/tests/test_lifecycle_rules.py`. They are gated by date, and a rebuild of the recorded book is identical to the cent.
  * Could this change a decision? Yes, by design: a new protocol, and the evaluation clock restarts. Protocol 7 + Amendments 8/9 continue as the shadow control.
- 2026-10-26: Amendment 9 (owner; PROTOCOL_fund.md). The horizon-end review now extends a lot with z ≥ 1.5 when it has CONFIRMING news or a pending catalyst. Before, rule 5 exited it, contrary to rule 3's exemption (XOM in the 10-26 plan run). The rules move into `fund/review_rules.py`, with contract tests on the plan run's real reviews (`fund/tests/test_review_rules.py`). It takes effect with the review from 10-27, and no live review had been made. Could this change a decision? Yes, by design: it is a dated amendment of an untraded rule, made before any of its outcomes.
- 2026-10-26: Amendment 8 deployed late (PROTOCOL_fund.md, Amendment 8, deployment note). It was committed on branch `fund/amendment8` on 10-16/17 but never merged, so the 10-21 cohort used Amendment 7's horizon table, and eight lots were closed at their horizon on 10-20/21 without the review.
  * The branch is merged with `main`, and the rules and parameters are unchanged. `A8_ASOF` becomes 2026-10-28 and `A8_REVIEW` becomes 2026-10-27 (the first dates after the merge).
  * A rebuild of the recorded book with the merged code reproduces every recorded NAV to the cent (through 10-23: $97,579.04, 95 events, checks pass).
  * Could this change a decision? Yes: this is the pre-registered Amendment 8, decided by the owner on 10-13. By its own text it keeps Protocol 7's clock. This entry records only the late deployment; recorded days are not recomputed.
- 2026-10-20: shadow page, research books: the "Against the S&P 500" view says why it is empty instead of showing a blank chart and "None.". The published ledger (18 Oct) predates the S&P lines; they appear after the next weekly qshadow run. Display only. Could this change a decision? No.
- 2026-10-20: shadow page descriptions follow the standard strategy layout (owner request): Tests / Universe / Signal / Portfolio / Rebalancing, with the literature's terms (self-consistency, short-term reversal, inverse-volatility weighting, beta-neutral). The core20 book is described as a fixed, arbitrarily chosen list of 20 mostly blue-chip stocks, without the "Protocol 5" label, and several names are shortened. Page text only. Could this change a decision? No: display only.
- 2026-10-20: shadow page book descriptions rewritten as Tests / Reads / Decides / Book (owner request), and moved from `fund/shadow_ledger.py` to the page, so wording changes go live with a Pages deploy. `shadow.json` no longer carries a `desc` field; the list and order of books are unchanged. Could this change a decision? No: display only.
- 2026-10-19: shadow page shows readable book names (owner request): e.g. "News only, company hidden (C3)" for `c3_textonly`, "Price factors + news, 10-day (qn_h10)" for the research books, a legend for the C<n> (challenger) and Protocol <n> codes, and plain-English descriptions in `fund/shadow_ledger.py`. Record keys, URLs and every file the scorer reads are unchanged. Could this change a decision? No: display only.
- 2026-10-19: research shadow books, market exposure lines (owner policy; PROTOCOL_fund.md "Research shadow books", "Market exposure").
  * The ledger holds each primary on top of SPY, 1x and through the owner's dynamic sleeve (1.3x SPY above the 200-session average at the as-of close, 0.7x otherwise, the rest at DTB3), against SPY buy-and-hold, the sleeve alone and a risk-matched SPY. The page has an "Against the S&P 500" view.
  * Trend state and rate are frozen per week in `exposure.json` on `research-data`. A completed week still without a rate fails the `qshadow` job after the records are saved.
  * Could this change a decision? No. The books, their records and the traded fund are unchanged; these are extra ledger lines on research books.
  * Contract tests in `fund/tests/test_qshadow.py`: no future close in the trend state, frozen at first use, risk-matched and sleeve arithmetic.
  * Amended 2026-10-23 (owner: use the costs paper trading has shown): financing on the broker's terms. A debit balance pays Alpaca's margin rate, 6.50% today (DTB3 + 2.43%); idle cash earns nothing; easy-to-borrow shorts cost $0. Trades stay at 5 bp per side, against a measured 0.8 bp slippage and 0.08 bp fees (118 paper fills, 1–22 October).
- 2026-10-17: research shadow books (`fund/qshadow.py`, runner job `qshadow`, Thu 03:30 UTC; PROTOCOL_fund.md "Research shadow books").
  * Six weekly books from the quant trials on the 31-name news panel, never traded, records on `research-data`.
  * The job shares R5's lock, so `research-data` pushes never overlap.
  * Every OpenRouter call goes through `common._log_call` (spend: about $0.16 a week at the measured $0.000028 per article).
  * Could this change a decision? No. No desk of the traded fund reads its output, and `score.py`, the gates and the champion's files are untouched.
  * Contract tests: `fund/tests/test_qshadow.py` (session rule, risk caps, the m0 prompt verbatim, nothing from the sealed window).
- 2026-10-16: R5 forward predictions, r5-v2 (pre-registration Amendment 1).
  * v1 chose the press release by file name. For 7 of 20 firms it fed the card the 8-K cover page: CFG failed, six were recorded as `ok` with generic cards.
  * SCHW lost 2 of 3 passes to transport errors that nothing re-ran.
  * The new `fund/guards.py` chooses the exhibit by declared SEC type, checks press-release content before any LLM call, checks card grounding, logs rejected answers, and allows one repair turn. `r5` re-runs a failed pass once and has a run quality gate (records saved first).
  * Contract tests on real fixtures: `fund/tests/test_guards.py`.
  * `CLAUDE.md` states the guardrails for all future work.
  * Research only; no desk of the traded fund reads any of this.
- 2026-10-16: LLM call log. `common.llm` writes every attempt of every call to `~/.fund-runner/llm_calls/<day>.<caller>.<pid>.jsonl.gz`: caller, model, provider, tokens, the billed cost (it asks OpenRouter for `usage.include`), and the prompt. This gives exact spend per job against the owner's $13/week budget for all LLM calls. It also captures prompts for the desks that do not save them, so the GLM parity test can cover them. Logging only: a logging failure is swallowed, and no request parameter that affects the answer changes. Operational.
- 2026-10-15: the weekly run of 10-14 failed at Desk 9 (issue #88): the Protocol 7 paired test filtered an empty series (no c0_weekly week scored yet) by date, which pandas rejects on an integer index. It now skips the filter while the series is empty. Only gate.md/gate.json were not refreshed (verdict CONTINUE either way); the decisions, the lifecycle cohort and the champion hash check were unaffected. Operational only.
- 2026-10-14: Thesis Tree research. `reports/research/PREREG_thesis_tree.md` is pre-registered (owner sign-off), with the S&P 400 list (`data/raw/stocks/sp400_current.csv`) and every sub-industry in `fund/chains.json`. Research job `r5` (Mon–Fri 02:30 UTC, `fund/r5.py`) writes forward predictions for each day's earnings reports from information to 22:00 UTC of the previous session. They are committed to the orphan branch `research-data` (never `fund-data`), and the batch hashes are posted to issue #87 as server-side timestamps. Research only: no desk reads it; no decision input changes.
- 2026-10-14: C10's risk-free rate is frozen per session (`lifecycle/rf_used.csv`), like its returns. FRED publishes DTB3 a day late, so `rf.asof(day)` for a day already recorded picked up that day's own rate when it appeared, and the nightly rebuild moved recorded NAVs by cents (10-09 and 10-12, 3 to 13 ¢): the determinism gate failed on 10-14 (issue #83) and would have failed on most nights. A session now keeps the rate it was first recorded with; days recorded before the file existed keep the rate they earned in the record, so no recorded NAV changes. Also: the runner's fund-data commit loops fail the step after 3 rejected pushes (they ended silently), and the news archive retries Hugging Face server errors after 1 and 3 minutes (10-13's run failed on HF 500s). Operational; no decision input changes.
- 2026-10-13: shadow monitor adds an S&P 500 buy-and-hold benchmark (owner request): 100% SPY from the first execution day's close, never traded, held through flat weeks. Display only. Owner: the shadow books are assessed over a long window, first judgement about 6 months in (mid-April 2027), at least 3x the longest horizon; the page says so.
- 2026-10-13: shadow books monitor (owner request): a second Pages view, `shadow/`, with every weekly book that is scored but never traded (c0_weekly, analyst, quant, core20, random, C2–C5, C8, C9) on a notional $100,000 each, marked the way score.py scores them, with each book's positions, its weight changes as shadow trades, its weeks, and the C10 lifecycle lots and events. `fund/shadow_ledger.py`, built at the end of every ledger run (so the 30-minute price refresh updates it too); a failure there never stops the trade monitor. Display only; score.py stays the record.
- 2026-10-12: the page refreshes every 30 minutes in market hours and once after the close (runner job `prices`): open positions marked at Alpaca's latest trade, account value from Alpaca now, labelled "live HH:MM ET"; outside those hours it shows official closes. Display only: no records or decisions change.
- 2026-10-11: the Hugging Face token has been invalid since 10-08 (issues #68, #74, #75): the news and context archives stop at the login, after fetching. The context archive now keeps its fetched rows (real fetched_at) in `~/.fund-runner/pending_context/` when the login fails, for upload once a new token is set, and still fails the run so the alert fires. The 10-09 rows were recaptured after the close by hand; 10-08 and 10-10 context is lost. The alert step's body no longer runs part of its text as a command (`see: command not found`). Operational only.
- 2026-10-09: technicals research and option-positioning archive. `reports/research/technicals_backtest.md` records five pre-registered tests on S&P 500 news-gap events 2012–2025: support/resistance levels, a follow-through gate, intraday and options-implied measures, breakout entry. All fail on the 2022–2025 holdout, and the drift profiles show no slow post-news drift. The code (`fund/levels.py`, `fund/tech_policy.py`, `fund/backtest_*.py`) is research only; no desk reads it. The context archive gains an `options` source (Alpaca free indicative feed + contracts endpoint): daily option positioning per S&P 500 member, ~11 min, context step timeout 25 -> 40 min. Data plumbing only; no decision input changes.
- 2026-10-09: C10 prices now come from Alpaca's consolidated (SIP) daily bars, adjusted for splits and dividends, which carry the official close; yfinance only for a ticker Alpaca does not return. At 01:10 UTC yfinance had not yet served Thursday's daily bar, so the first cohort's day was processed at 07:01 UTC instead (14 lots, gates pass). Frozen returns and entry volatility already recorded are unchanged. Shadow only.
- 2026-10-09: the pre-close send is the order method for the live account too (owner): no closing-auction orders. The market-on-close option (`FUND_EXEC_STYLE=cls`) was removed, and go-live no longer depends on Alpaca's auction routing. Operational.
- 2026-10-09: Protocol 7 pre-registered (before its first decision on 2026-10-14): the C10 lifecycle book trades from the 2026-10-15 session. It is decided live (news at T−20 min, prices at T−3 min), logged in `lifecycle/live/<day>.json` and applied as logged in the nightly rebuild. The weekly execution and the daily review stop trading on that date. The fund is scored on the lifecycle NAV, the weekly book becomes challenger `c0_weekly` with the paired test, and the gate clock restarts. Challenger family m = 11 at α/11. Fallback workflow `fund_lifecycle.yml`; runner job `lifecycle` Mon–Fri.
- 2026-10-08: week 2026-10-07 re-decided on the full universe (owner's decision, 01:10 UTC): the first run (299 of 500 names) is kept unchanged under `fund_state/live/2026-10-07/_partial_run_20261007T2327Z/` with an incident note and is not scored. The rerun (06:32–07:59 UTC, before any trade and the Thursday 19:00 deadline) screened 498 members: 45/45 memos, book ok, 10 long / 10 short; shadow stage complete, champion hashes unchanged. Overriding the decided-once guard was for an input failure, before any outcome was known.
- 2026-10-08: the 10-07 weekly screen got prices for only 299 of 500 S&P names: launchd starts jobs with a 256 open-file limit, and the parallel price download (each ticker opening yfinance's cache database) failed for the rest with "unable to open database file" (GitHub runners allow 65536). Every runner job now raises its limit to 65536, and the launchd agent starts with 24576; under launchd the same download now prices 500 of 501. Operational.
- 2026-10-07: two daily reviews ran: the local runner's and a GitHub one started by the 17:03 UTC backstop, which found no record because the local review now writes it after the pre-close send. Shared client order ids kept STZ and SPY single; the GitHub run's MU reduce (1 share) also traded. The day's record is now that run (it matches every fill), with a note. Fix: the runner force-pushes a heartbeat every 5 minutes to branch `runner-heartbeat`, and the backstop stands down while it is fresh. Operational only.
- 2026-10-05: the 1-SPY pipeline test did not run: the local runner crashed in its workflow-drift check (no workflow for the local-only filltest job) before sending anything. Fixed; any crash of the runner now texts the owner. The buy test moves to Tue 10-06 and the sell test to Wed 10-07, both before the 10-08 trade. Operational only.
- 2026-10-03: execution note to Amendment 3. All 20 `cls` orders of week 2026-09-30 expired on the paper account: 6 filled in part, 14 names and the SPY hedge got nothing. Alpaca paper has no closing auction. Weekly and review orders now go out as market orders in the last minute before the close, with retries and the residual cancelled (`fund/broker.py`). Reconcile records filled quantity and fill ratio, and the ledger and dashboard use actual filled shares. The page lists filled orders only. Week 2026-09-30 is recorded as an execution failure and not topped up (owner). Scoring is unchanged. Operational only.
- 2026-10-03: mock mode removed (`FUND_MOCK`, mock outputs, the `mock_book` workflow input). Testing is on real data only: plan mode on the real account, real-call dry runs, and labelled pipeline tests. No decision input changes.
- 2026-10-03: Amendment 6 built. Shadow desks run after the decisions are committed: macro brief, neighbourhood (co-mention graph on Finnhub article ids), C8 informed analysts, C9 ranker, review-context logger. Each weekly run hashes the champion's files before the shadow stage and must find them identical after it. Real-data dry run (as-of 2026-09-30): champion hashes unchanged, C8 45/45 memos, C9 ok. Champion unchanged.
- 2026-10-03: Amendment 7 pre-registered and built as shadow book C10 (`fund/lifecycle.py`): per-position horizon from an event-type table, volatility-scaled stop and target on hedged residual returns, kill-condition news exits (3 passes), overlapping cohorts, NAV-based scoring, daily mechanical gates. Challenger boundaries are now computed by integration at α/10 for C1–C10. Real-data dry run: 19/19 names classified, cohort entered 10-01, gates pass. Never traded before Protocol 7.
- 2026-10-02: context archive (`fund/context_archive.py`), a step at the end of the daily news-archive job: FRED release calendar, Kalshi US macro markets, AI-GPR, GDELT theme volume and tone (best effort: GDELT rate-limits GitHub's runners), Finnhub general market news and S&P 500 8-K filings, stored point in time in a private Hugging Face dataset. Can't fail the news archive. No champion desk reads it; it is the input for the Amendment 6 shadow challengers (fund/AMENDMENT6_PLAN.md). Data plumbing only; no decision input changes.
- 2026-10-02: scheduled operations moved from cron-job.org + GitHub Actions to a local runner on the owner's Mac (`fund/local/runner.py`, launchd, every minute). Each job runs its workflow's steps in a fresh clone of `main`, with the same state restore, `fund-data` commits, failure issues and GitHub Pages deploy (`fund_pages.yml` dispatched after every weekly, trade, review and reconcile run). Native Python 3.11, as CI. Includes the Amendment 6 context archive step, and the Amendment 6 shadow-stage scripts once they are on `main`. The workflows stay as the manual fallback, and the 17:03 UTC backstop is unchanged. Operational only.
- 2026-10-01: GitHub started the first live week's scheduled runs 3-6 hours late (weekly desks 01:17 instead of 22:15 UTC, daily review 21:21 instead of 17:07, reconcile 07:07 instead of 01:07). A late Thursday run would miss the closing auction, so execution is now attempted hourly 14:13-19:13 UTC on Thursdays (and Fridays after a Thursday holiday) and the daily review hourly 14:23-19:23 UTC; both are idempotent, so only the first run in time acts. Fill price is unchanged (closing auction). Operational only.
- 2026-10-01: GitHub did not start any scheduled execution run on the first trade day; the trade was dispatched by hand at 16:10 UTC (20/20 orders accepted). Jobs can now also be started by an external scheduler; the weekly desks gained a guard so a week with a book is never decided twice. Operational only.
- 2026-10-01: all scheduled operations moved to one external scheduler (cron-job.org) dispatching the workflows; the GitHub cron triggers were removed from the weekly, execution, review and archive workflows. Schedule and request bodies are in fund/README.md. Operational only.
- 2026-09-30: position ledger (`fund/ledger.py`), an Excel file rebuilt after each weekly run and each execution/reconcile. Reporting only; no decision input changes.
- 2026-09-30: Amendment 5 before any live decision. A daily position review (`fund/review.py`, `fund_review.yml`) can exit, reduce or increase held names on confirmed material new news, traded at the same day's close with SPY re-hedged. The fund is scored piecewise between review closes. A new c7_noreview shadow book is added, and the challenger boundaries are recomputed for seven challengers. The ledger splits lots at review changes.
- 2026-09-30: reconciliation covers daily-review orders too. It now runs Tue–Sat at 01:07 UTC, one run per previous session. Also:
  - fills.csv gains a `source` column; re-reconciling one record no longer drops another's rows;
  - Alpaca cash activity (dividends on longs and shorts, fees, interest) is saved to `execution/activities.csv`;
  - the ledger values every lot boundary at the actual fill of the order traded there, so lot P&Ls add up to trading P&L;
  - the ledger lists review fills and slippage, and has a Cash activity sheet.
  Records only; no decision input changes.
- 2026-09-30: repository reduced to the fund. The legacy gold agent, its workflows, earlier protocols and reports are preserved on the `legacy-gold-agent` branch. No fund code or decision input changed.
- 2026-09-28: Amendment 4 before any live decision, from the evidence review (reports/Multi agent AI trading desk design.md).
  - Decision rules (pre-registered):
    - the gate needs alpha net of SPY and reversal;
    - STOP rules are reversal-adjusted;
    - Welch-winsorised, shrunk hedge beta;
    - dollar cap at 10%;
    - pinned DeepSeek provider with a frozen canary and a succession rule;
    - degraded runs hold last week's book;
    - fixed news cutoff;
    - ideation input sorted by attention;
    - halt semantics;
    - six shadow challengers with a promotion rule.
  - Operational:
    - prompts saved;
    - append-only archive with hashes;
    - weekly monitors (performance/monitor.csv).
- 2026-09-28, dry run 6: every LLM call pinned to DeepSeek's own endpoint returned 404. The account's no-training data policy excludes that provider, and the degraded-run rule correctly held the book flat. The provider check workflow confirmed Novita, DeepInfra, GMICloud, Fireworks and AtlasCloud serve the model; unpinned routing went to Together. The pin is now Novita with DeepInfra as the only fallback (Amendment 4, corrected before any live decision). Fixed the degraded-run log line and made the IC memo tolerate a missing FX book.
- 2026-09-28: a live (not dry-run) weekly run was dispatched at 06:25 UTC for as-of 2026-09-23, after that week's deadline. Its LLM calls all failed on the DeepSeek pin, and its performance step committed live state: a missed-deadline book and an **empty** model canary. That state was removed from `fund-data`; the attention history was kept. Guards added: the weekly workflow refuses a live run past its deadline, and the canary is frozen only from a week with at least 15 ok memos.
- 2026-09-28: the provider pin was removed at the owner's request, before any live decision; OpenRouter now routes to any available host. The serving provider is still logged per call and listed in `performance/monitor.csv`. The canary rule in Amendment 4 now covers host changes: pooling across a drift needs the canary to agree, and two consecutive weeks below its thresholds restart the clock.
- 2026-09-27: pipeline built; Protocol 6 pre-registered (181752c). No live decision yet.
- 2026-09-27, dry run 1 (asof 2026-09-23, run 36298379110), before any live decision:
  - research: `build.py` crashed on a fresh workspace (missing `data/state`, `site/data`); every memo ran without narratives. Directories are created, dashboard-tracked firms start from the dashboard's fitted story state, and the desk now fails loudly if no firm gets narratives.
  - PM/risk: the short-leg scale was clipped at 0.5, which left the dry-run book at net beta −0.36. Both legs are now scaled so that beta is exactly neutral at gross 2, as PROTOCOL_fund.md specifies.
- 2026-09-27: Amendment 1, hybrid narrative input (structure first, this week's articles as evidence), before any live decision.
- 2026-09-27: news archive is incremental: raw feeds and story state are saved to `fund-data` on every run (dry runs included), the dashboard's 20 feeds are merged in each week, and Finnhub is asked only for the gap since each firm's newest stored article. Embedding-cache keep-alive workflow added. Data plumbing only; no decision input changes.
- 2026-09-27: embedding cache stored permanently in a private Hugging Face dataset (fund/emb_store.py); Actions cache kept as fast path; keep-alive workflow removed. Data plumbing only.
- 2026-09-27: Amendment 2 before any live decision, after dry run 2. The ridge is out of the analyst and red-team inputs; they get raw price facts instead. The red team can only uphold, or weaken with a named flaw. Positions are sized by conviction, with no ridge fill, sector ≤ 30% NAV, dollar net ≤ 20% of gross, and an SPY beta hedge. Factor attribution and red-team calibration are added to performance. Rationale and ridge out-of-sample evidence are in PROTOCOL_fund.md.
- 2026-09-27, dry run 4 (run 36308406530, first Amendment 2 run), before any live decision:
  - state restore: `git checkout origin/fund-data -- fund_state fund_research` restored nothing because `fund_state` isn't on the branch yet (dry runs only save research data). As a result, 24 already-stored names re-fetched 91 days (~50 min). Each path is now restored separately, and the step prints the counts.
  - ideation: one share class per issuer (GOOG and GOOGL both got covered, which cost 6,384 articles of duplicate research).
  - LLM: an empty `content` (reasoning used up the budget) is retried; 3 tries instead of 2. EXPE's red-team review failed this way.
  - PM: floating-point tolerance on the sector and dollar caps (spurious "+0.30 -> +0.30" log).
- 2026-09-27: data desk: a daily S&P 500 news archive (fund/archive.py, Finnhub, one file per UTC day) in a private Hugging Face dataset. Research merges it for the coverage list once the 91-day window is complete. Rows are cleaned exactly as pipeline/fetch.py cleans them. Data plumbing only; the articles are the ones fetch.py would have fetched, and Polygon still comes from fetch.py.
- 2026-09-27: Amendment 3, before any live decision. Adds the execution desk (Alpaca paper, closing auction, flips, halts, reconciliation) and the go-live gate (O'Brien–Fleming looks at 13/26/39/52 weeks on the fund's excess return, with stop and operations rules). Returns are aligned to trading days and a week without a book is recorded as flat. Earnings in the holding week are now a price fact. Failures, halts and gate verdicts open GitHub issues.
- 2026-09-27, dry run 5 (run 36318184301): the restore fix works (57 feeds restored; stored names fetched +0 to +14 articles, only 6 new names pulled 91 days; research 33 min). The analyst desk then printed nothing for 82 minutes and the run was cancelled. OpenRouter keeps a slow request alive with whitespace, so the 300 s socket timeout never fired on a hung call. Fix (operational):
  - a hard 240 s deadline per LLM call, read in chunks with `read1`, verified against a fake server that sends whitespace forever;
  - desk time budgets: analysts 75 min, red team 45 min; names not started by then score 0 or keep the analyst score;
  - a progress line per memo and review.
