# Trade post-mortem fixes: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal.** Turn the post-mortem's fixes into evidence the owner can act on:

* freeze the five registered management rules and the adaptive manager;
* record their forward decisions weekly;
* replace the weak recycled-news detector;
* test a re-entry rule for the account halt on a century of data.

The traded fund is not touched.

**Architecture.**

* **Parts A–C are research.** They read `origin/fund-data` and write only:
  * `research/postmortem/`;
  * snapshots on `research-data`, under `fund_state/live/research/postmortem/`.
* **The rules stay pure functions of frozen records** (`adapt.py`). A weekly snapshot pins what they decided, with a
  code hash and a revision check, and a one-shot `read.py` applies the registered statistics.
* **Part D** is an independent pre-registered long-history study of halt re-entry rules (`research/halt/`). Any fund
  change after it is a protocol proposal for the owner, outside this plan.

**Tech stack.** Python 3, pandas, numpy, scipy (`read.py` only), `fund/guards.py` for the LLM, and the launchd
runner `fund/local/runner.py`.

**Spec.** `research/postmortem/REPORT_2026-11-29.md`, `research/postmortem/PREREG.md` and
`research/postmortem/README.md`, all on branch `research/trade-postmortem-20261129`.

## Global constraints

* **Deadline.** Task A1 must be pushed before **Mon 2026-11-30 16:15 UTC** (the first lifecycle run whose entries
  form the forward sample: entry day ≥ 2026-11-30).
* **The fund is frozen.** Nothing in `fund/` changes, except Task C1's runner job: an operational change with a
  `fund/CHANGELOG.md` line answering "could this change a decision?" (answer: no).
* **Append-only.** Research records are append-only. A change to `ledger.py`, `diagnose.py` or `adapt.py` after A1
  is a dated amendment in `PREREG.md`, written before the read.
* **LLM calls** go through `guards.guarded_llm` at temperature 0 with a fixed schema and no prices in prompts. Key
  needing commands run as `python3 ~/.claude/hooks/with_secrets.py '<command>'`, and those commands contain no file
  edits.
* **Fail loudly, after saving.** Every saving step fails loudly after its retries; there is no `|| true` on anything
  that writes a record. Quality gates save first, then exit non-zero.
* **Merging to `main`** (Task C1 only) is done by the owner, in a safe window: weekends, or Mon, Tue and Fri
  02:00–15:30 UTC.
* **Commits** end with the repo's attribution rule: no Co-Authored-By trailer (owner preference).
* **Reports** give returns as %/yr, lead with out-of-sample figures and label in-sample ones.

## Review focus

1. **A fund-data record revised after a snapshot saw it** (a rebuild changes a recorded day's return). The next
   snapshot must flag `revised_record` and exit non-zero, never quietly re-score. Pinned by A2,
   `test_snapshot_flags_revised_day`.
2. **A forward lot missing its frozen entry record** (`entries.json` has no beta or sigma, so `sigma_e` is NaN). The
   lot must appear as `input_defect`, counted in coverage, not silently dropped by every rule. Pinned by A2,
   `test_snapshot_counts_lot_without_frozen_entry`.
3. **The model book stops recording during the halt** (lifecycle job down for days). The snapshot compares the
   sessions in `state.json` rows with the SPY sessions in `returns.csv` and reports gaps. Pinned by A2,
   `test_snapshot_reports_missing_sessions`.
4. **The read is run early, or twice.** It refuses, and writes nothing. Pinned by A3, `test_read_refuses_early` and
   `test_read_refuses_when_spent`.
5. **An LLM answer quotes evidence that is not in the article**, or the provider fails. No label is stored, that
   increase falls back to the lexical detector and is counted, and the batch gate fails above a 25% bad share.
   Pinned by B1, `test_classify_rejects_ungrounded_evidence` and `test_gate_fails_on_bad_share`.

---

## Part A: freeze, record, read

### Task A1: Pre-freeze changes, then freeze the registration (deadline above)

**Files:**
- Modify: `research/postmortem/adapt.py`. In `no_increase("recycled")`, use `ctx["novelty"]` labels when present.
- Create: `research/postmortem/frozen.py`
- Modify: `research/postmortem/PREREG.md`. Add two sections, "Frozen code" and "H5 detector".
- Test: `research/postmortem/test_postmortem.py`

**Interfaces:**
- Produces:
  - `frozen.code_hash() -> str`: sha256 over the bytes of `ledger.py`, `diagnose.py` and `adapt.py`, in that order.
  - `frozen.REGISTERED: str`: the hash written into PREREG.md.
  - `ctx["novelty"]: dict[str, str]`, keyed `"<lot id>|<increase day>"`, with values in `{"recycled", "other_firm",
    "irrelevant", "novel"}`. `context(T, novelty=None)` gains the optional argument.

Steps:

- [ ] **Step 1: write the failing tests.**

```python
def test_recycled_rule_uses_novelty_labels_when_given():
    dec = [{"day": "2026-11-09", "action": "entry", "from": 0, "to": 100.0},
           {"day": "2026-11-11", "action": "news_increase", "from": 100.0, "to": 150.0}]
    t, p = lot(4, decisions=dec)
    t["increase_quotes"] = [{"day": "2026-11-11", "quotes": ["X Inc wins a new $2B contract"]}]
    assert adapt.no_increase("recycled")(t, p, {"novelty": {"c|X|2026-11-11": "novel"}}) is None
    s, _ = adapt.no_increase("recycled")(t, p, {"novelty": {"c|X|2026-11-11": "recycled"}})
    assert np.allclose(s, [1, 1, 2 / 3, 2 / 3])

def test_code_hash_matches_prereg():
    import frozen
    assert frozen.code_hash() == frozen.REGISTERED
    assert frozen.REGISTERED in open(os.path.join(HERE, "PREREG.md")).read()
```

- [ ] **Step 2: run the tests and confirm they fail.** Run `python3 research/postmortem/test_postmortem.py`.
  Expected: FAIL (`ctx["novelty"]` is ignored; there is no module `frozen`).
- [ ] **Step 3: implement the label lookup** in `adapt.no_increase`.
  * A label in `ctx.get("novelty", {})` decides "bad" (label ≠ `novel`).
  * Without a label, keep the lexical `recycled()` test.
  * `main()` loads `out/novelty.json` into `ctx` when that file exists **and** `out/novelty_validation.json` says
    `"passed": true`.
- [ ] **Step 4: implement `frozen.py`** (`code_hash`, `REGISTERED`). Run the tests and confirm all 8 pass.
- [ ] **Step 5: amend `PREREG.md`** before committing.
  * **"Frozen code"** holds the `code_hash()` value.
  * **"H5 detector"** says: H5 uses the LLM labels of Task B2 if, on the 28 hand-labelled increases, they find
    **≥ 15 of 18** non-novel increases and raise **≤ 2 of 10** false alarms. Otherwise it uses the lexical detector.
    The validation runs before 2027-03-06, and forward outcomes are not examined for it.
- [ ] **Step 6: re-run the whole post-mortem.** Run
  `python3 research/postmortem/run.py --state /tmp/fd/fund_state/live`. Expected: exit 0. The in-sample tables are
  unchanged; with no `novelty.json`, the lexical path is used.
- [ ] **Step 7: commit** the post-mortem files and `docs/superpowers/plans/`, then push:
  `git push -u origin research/trade-postmortem-20261129`.
  * Commit message: `"Trade post-mortem: ledger, issues, rules, walk-forward manager; forward read registered (code
    hash <h>)"`.
  * Then post the commit sha and the hash as a comment on a new issue, "Post-mortem rules: registration timestamp".
    GitHub's server time is the timestamp.

### Task A2: Weekly forward snapshot with coverage and revision checks

**Files:**
- Create: `research/postmortem/forward.py`
- Create: `research/postmortem/fixtures/ttwo/`. A real slice of `fund_state/live`: `lifecycle/state.json` cut to
  lots `2026-11-11|TTWO` and `2026-11-18|TTWO`, their `returns.csv` rows plus SPY rows, `entries.json` entries,
  `news/<day>.json` for their sessions, and `2026-11-11/` and `2026-11-18/` with `lifecycle.json`, `screen.json` and
  `book.json`. It is built by `fixtures/make_ttwo.py` from `/tmp/fd/fund_state/live`, and committed.
- Test: `research/postmortem/test_forward.py`

**Interfaces:**
- Consumes:
  - `ledger.build(base) -> (T, P, S)`;
  - `adapt.RULES`, `adapt.context(T, novelty)`, `adapt.deltas(T, P, ctx, names)`, `adapt.manager(T, P, ctx)`;
  - `frozen.code_hash()` and `frozen.REGISTERED`.
- Produces:
  - **Function:** `forward.snapshot(base: str, out_dir: str, today: str, start: str = "2026-11-30") -> dict`.
  - **Output file:** `<out_dir>/<today>.json`.
  - **Fields:**
    - `code_hash`, `fund_data_sha`, `today`;
    - `lots`: per forward lot, `id`, `entry_day`, `status` (`ok` or `input_defect`), and per rule `delta` and
      `action`;
    - `paths`: the forward lots' `[id, day, e, pnl_e, verdict]`;
    - `manager_log`;
    - `defects`;
    - `batch_sha256`, a sha256 of the JSON without this field.
  - **Exit codes:** `main()` exits 2 on a code-hash mismatch, before writing. It exits 1 after writing if `defects`
    is non-empty.

Steps:

- [ ] **Step 1: write the failing tests**, each on a temporary copy of the fixture.
  * `test_snapshot_refuses_changed_code`: monkeypatch `frozen.code_hash` to return `"x"`; `main` exits 2 and no file
    is written.
  * `test_snapshot_covers_every_forward_entry`: use `start="2026-11-11"`; both TTWO lots are present, and
    `len(lots)` equals the count of entry events from `start` in `state.json`.
  * `test_snapshot_flags_revised_day`: take a snapshot, change one recorded TTWO return in `returns.csv` by 1e-4,
    take the next snapshot (`today` one week later); `defects` contains
    `{"kind": "revised_record", "id": "2026-11-11|TTWO", "day": ...}`.
  * `test_snapshot_counts_lot_without_frozen_entry`: delete one lot's `entries.json` key. That lot has
    `status == "input_defect"`, every rule's `delta` is `None`, and it is still counted in coverage.
  * `test_snapshot_reports_missing_sessions`: drop one date from `state.json` rows; `defects` contains
    `{"kind": "missing_session", "day": ...}`.
  * `test_batch_hash_is_stable`: two snapshots of the same input have the same `batch_sha256`.
- [ ] **Step 2: run** `python3 research/postmortem/test_forward.py`. Expected: FAIL (no module `forward`).
- [ ] **Step 3: implement `snapshot`.**
  * **Revision check.** Load the latest earlier `<out_dir>/*.json`. Every `(id, day)` it holds must match the new
    `e` within 1e-12.
  * **Missing sessions.** The SPY sessions in `returns.csv` from `start` must all appear in the `state.json` rows.
  * **Input defects.** A lot whose `sigma_e` is NaN gets `input_defect`.
- [ ] **Step 4: run the tests.** Expected: 6 pass. Then run
  `python3 research/postmortem/forward.py --state /tmp/fd/fund_state/live --out /tmp/pm_snap --today 2026-11-29` and
  open the JSON. Expected: 0 forward lots, no defects, exit 0.
- [ ] **Step 5: commit** `research/postmortem/forward.py`, `test_forward.py` and `fixtures/`, with the message
  `"Post-mortem: weekly forward snapshot (code hash, coverage, revision checks)"`.

### Task A3: The one-shot read

**Files:**
- Create: `research/postmortem/read.py`
- Test: `research/postmortem/test_read.py`

**Interfaces:**
- Consumes:
  - `adapt.deltas`, `adapt.summarise`, `adapt.manager`;
  - the latest snapshot from A2.
- Produces:
  - **Function:** `read.verdicts(D: dict[str, pd.DataFrame], n_cohorts: int) -> dict[str, dict]`.
  - **What it computes:** a one-sided t over cohort sums (df = cohorts − 1) and Holm at 0.05 across H1–H6.
  - **Each verdict carries:** `verdict` (`supported`, `rejected` or `inconclusive`), `t`, `p`, `holm_ok`,
    `vs_null_usd`, `losers_helped`, `winners_hurt`, `cohorts_needed`.
  - **`cohorts_needed`** = `ceil(n × (t_crit / t_obs)²)` when `t_obs > 0`, else `None`.
  - **`read.main()`:**
    - refuses before 2027-03-06, and when `READ_SPENT.json` exists;
    - with fewer than 10 cohorts, defers and exits 0 with a message, until 2027-04-30, after which it reads
      regardless;
    - otherwise writes `out/forward_read.json`, `REPORT_forward_read.md` and `READ_SPENT.json`
      (`{"read_at", "snapshot", "batch_sha256"}`).
  - **Tie-break:** if both H1 and H2 are supported, propose the one with the larger `vs_null_usd`.
  - **`--dry-run`** runs on given frames and writes nothing.

Steps:

- [ ] **Step 1: write the failing tests**, on synthetic cohort-delta frames.
  * `test_verdict_rules`:
    * a rule with Δ ≤ 0 is `rejected`;
    * a Holm-significant rule with `vs_null_usd <= 0` is `inconclusive`;
    * one with `losers_helped <= winners_hurt` is `inconclusive`;
    * one meeting all three conditions is `supported`.
  * `test_holm_order`: with six p values `[0.001, 0.009, 0.02, 0.03, 0.2, 0.5]`, `holm_ok` holds for exactly the
    first two.
  * `test_read_refuses_early`: `main(today="2027-03-05")` exits non-zero and writes nothing.
  * `test_read_refuses_when_spent`.
  * `test_read_defers_under_10_cohorts`: 9 cohorts on 2027-03-06 defer; 9 cohorts on 2027-04-30 read.
  * `test_cohorts_needed`: n = 8, t_obs = 1.0, t_crit = 2.0 gives 32.
- [ ] **Step 2: run** `python3 research/postmortem/test_read.py`. Expected: FAIL.
- [ ] **Step 3: implement** `verdicts` and `main` in `research/postmortem/read.py`.
- [ ] **Step 4: run the tests.** Expected: 6 pass.
- [ ] **Step 5: commit** `research/postmortem/read.py` and `test_read.py`, with the message
  `"Post-mortem: one-shot forward read (Holm, null, verdicts, spent marker)"`.

## Part B: novelty detector for news increases

### Task B1: LLM classifier with grounding and a batch gate

**Files:**
- Create: `research/postmortem/novelty.py`
- Test: `research/postmortem/test_novelty.py`

**Interfaces:**
- Consumes:
  - `guards.guarded_llm(system, user, check, temperature=0.0) -> (status, out, meta, err, log)`;
  - `guards.quality_gate(statuses, max_bad_share=0.25, min_n=4) -> (ok, stats)`.
  - Import with `sys.path.insert(0, "fund")`.
- Produces:
  - **`novelty.classify(company, thesis, first_reported, quote) -> dict`**, returning
    `{"status", "label", "votes", "evidence", "providers", "log"}`.
  - **Answer schema:** `{"label": one of the 4 labels, "evidence": "<verbatim span of the quote, 8-200 chars>"}`.
  - **The check rejects** a label outside the 4, and evidence that is not a substring of the quote (after
    whitespace normalisation).
  - **Three passes:**
    - passes 1 and 2 use two wordings;
    - pass 3 uses wording 1 with the quote placed before the thesis;
    - a pass that fails on transport is re-run once.
  - **Result:**
    - **Label:** the majority of the passes with status `ok`, and only if at least 2 of them agree.
    - **Otherwise** `status = "no_majority"` and `label = None`.
    - **Input contract:** a quote under 20 characters or an empty thesis gives `status = "input_defect"`, with no
      call made.
  - **`novelty.label_all(T, out_path, only_new=False) -> dict`** writes `out/novelty.json` as
    `{"<lot>|<day>": label}`, ok labels only.
  - **Logs:** all records go to `out/novelty_log.jsonl` (raw rejected answers and providers).
  - **Exit:** `main()` saves, then exits 1 if `quality_gate` fails.

Steps:

- [ ] **Step 1: write the failing tests** (no network: monkeypatch `novelty.guarded_llm`).
  * `test_classify_rejects_ungrounded_evidence`: the check function returns an error for evidence absent from the
    quote, and passes the ROL fixture evidence `"sales rose 6.2% year on year"`.
  * `test_majority_of_three`: answers `[recycled, recycled, novel]` give `recycled`; `[recycled, novel, transport
    error twice]` give `no_majority`.
  * `test_input_defect_no_call`: a 10-character quote gives `input_defect`, and the stub is never called.
  * `test_gate_fails_on_bad_share`: 2 of 5 defects make `main` save, then exit 1.
  * `test_prompt_has_no_prices`: the built prompt contains no `$` amounts besides those in the quote or thesis, and
    no `price` field.
- [ ] **Step 2: run** `python3 research/postmortem/test_novelty.py`. Expected: FAIL.
- [ ] **Step 3: implement `novelty.py`.**
  * **System prompt:** define the 4 labels exactly as `increase_labels.json`'s `_note` does.
  * **User prompt:** company, thesis, thesis first-report date, and the quote.
- [ ] **Step 4: run the tests.** Expected: 5 pass.
- [ ] **Step 5: commit** `research/postmortem/novelty.py` and `test_novelty.py`, with the message
  `"Post-mortem: grounded LLM novelty labels for news increases (3 passes, majority, gate)"`.

### Task B2: Validate once against the hand labels (registered criteria)

**Files:**
- Create: `research/postmortem/validate_novelty.py`, which writes `out/novelty_validation.json`.

**Interfaces:**
- **Consumes:** `novelty.classify`, `increase_labels.json`, and the A1 criteria (≥ 15/18 recall, ≤ 2/10 false
  alarms).
- **Produces:** `out/novelty_validation.json` =
  `{"recall": [k, 18], "false_alarms": [k, 10], "passed": bool, "per_item": [...], "at": iso}`.
- **Refuses** to overwrite an existing file (one validation).

Steps:

- [ ] **Step 1: test** `test_validation_criteria`: synthetic per-item results with recall 15/18 and false alarms
  2/10 pass; 14/18 fails; 3/10 fails. Run it; expected FAIL; implement; run again; expected PASS.
- [ ] **Step 2: run once with the key.** Run
  `python3 ~/.claude/hooks/with_secrets.py 'python3 research/postmortem/validate_novelty.py'`. Expected: about
  84–100 calls, the file written, exit 0.
- [ ] **Step 3: inspect content, not status.** Open 5 `per_item` rows (2 recycled, 1 other firm, 2 novel) next to
  their quotes in `trades.json`, and confirm that the evidence spans support the labels. Note the result in the
  commit message.
- [ ] **Step 4: re-run the post-mortem.** Run `python3 research/postmortem/run.py --state /tmp/fd/fund_state/live`.
  * If validation passed, `no_recycled_inc` now uses the labels.
  * Check that `frozen.code_hash()` is unchanged, since only data files changed.
- [ ] **Step 5: commit** `validate_novelty.py`, `out/novelty_validation.json`, `out/novelty.json` and
  `out/novelty_log.jsonl`, with the message `"Post-mortem: novelty detector validated once: recall k/18, false
  alarms k/10, passed=<bool>"`.

## Part C: weekly job

### Task C1: `postmortem` runner job (operational change on `main`, owner merges)

**Files:**
- Modify: `fund/local/runner.py`.
  - `SCHEDULE["postmortem"] = {"days": "5", "at": "03:00", "late": 600}`, which is Saturday after Friday's
    reconcile.
  - `NEEDS["postmortem"] = ["OPENROUTER_API_KEY"]`.
  - `GROUP["postmortem"] = "r5"`.
  - Add `job_postmortem`, the dispatcher entry and the CLI `choices`.
- Modify: `research/postmortem/run.py`. Add a `--weekly` flag that, after the three steps, runs
  `forward.py --out fund_state/live/research/postmortem` and `novelty.py --only-new`. The latter is skipped when
  validation did not pass.
- Modify: `fund/CHANGELOG.md`. One line: the research job; it writes only `research-data`; it cannot change a
  decision.
- Test: `fund/tests/test_runner_status.py`.

**Interfaces:**
- **Consumes:** `R5_RESTORE`; `QS_COMMIT`, whose pattern this job follows, giving
  `PM_COMMIT = QS_COMMIT.replace('git commit -q -m "qshadow research books', 'git commit -q -m "postmortem
  snapshot')`; and `issue(j, title, body_cmd)`.
- **Job steps:**
  1. Restore research records (`R5_RESTORE`).
  2. `git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data`.
  3. `python research/postmortem/run.py --weekly`.
  4. Commit to research-data (`PM_COMMIT`, `when="always"`).
  5. `issue(j, "Fund research: post-mortem snapshot problem", ...)`.

Steps:

- [ ] **Step 1: write the failing test** `test_postmortem_job_scheduled_and_saves_loudly`. It asserts that:
  * `"postmortem"` is in `R.SCHEDULE`, `R.NEEDS` and `R.GROUP` (with `GROUP == "r5"`);
  * `"|| true"` is not in `R.PM_COMMIT`;
  * `'if [ -z "$pushed" ]'` and `"exit 1"` are in `R.PM_COMMIT`;
  * the dispatcher maps `"postmortem"` to `R.job_postmortem`.
- [ ] **Step 2: run** `python fund/tests/test_runner_status.py`. Expected: FAIL.
- [ ] **Step 3: implement** the runner entries, `job_postmortem` and `run.py --weekly`.
- [ ] **Step 4: run the required fund tests (CLAUDE.md rule 12) and the post-mortem tests.** Expected: all pass.

  ```
  python fund/tests/test_guards.py && python fund/tests/test_core.py && python fund/tests/test_halt_margin.py
  python fund/tests/test_runner_status.py && python3 research/postmortem/test_postmortem.py
  ```

- [ ] **Step 5: dry-run the job script locally, without pushing.** Run
  `python3 research/postmortem/run.py --weekly --state /tmp/fd/fund_state/live`. Expected: a snapshot in
  `fund_state/live/research/postmortem/`, and exit 0.
- [ ] **Step 6: commit and open a PR to `main`.** Commit the runner, `run.py` and the CHANGELOG with the message
  `"Runner: weekly post-mortem snapshot job (research-data only; no decision changes)"`, then open the PR.
- [ ] **Step 7: after the merge.** The owner merges in a safe window; then reinstall the runner (`bash
  fund/local/install.sh`) and confirm `python fund/local/runner.py status` lists `postmortem`.

## Part D: halt re-entry study (independent; one read)

### Task D1: Pre-register, implement, test

**Files:**
- Create: `research/halt/PREREG.md`, written and committed **before** any run.
- Create: `research/halt/halt.py`
- Create: `research/halt/test_halt.py`

**Interfaces:**
- **Consumes:**
  - `research/exposure/exposure.py`: `french()`, `weights(r)["P3"]` (the 1.3×/0.7× 200-day core),
    `policy_returns(r, rf, w, cost)`, `stats`, `stationary_boot_idx`, `holm`;
  - data: `.cache/exposure/F-F_Research_Data_Factors_daily.csv`, copied from
    `.claude/worktrees/bridge-cse_019mcjbN9fJynJzU8BymrTH2/.cache/exposure/`.
- **Produces:** `halt.apply(ret: pd.Series, rf: pd.Series, idx_above_ma: pd.Series, rule: str) -> (pd.Series,
  pd.Series)`, returning the realised return and a flat mask.
- **Halt trigger:**
  - on the policy's own NAV at the close: drawdown from peak ≥ 10%, or 5-session return ≤ −5%;
  - it goes flat from the next session, earning rf;
  - the peak resets at re-entry.
- **Rules:**

  | rule | behaviour |
  |---|---|
  | `none` | no halt |
  | `never` | the current fund: flat to the end |
  | `after20` | resume on the 21st flat session |
  | `trend` | resume at the first close above the 200-day average after ≥ 5 flat sessions |
  | `recover5` | resume when the shadow (unhalted) NAV is within 5% of its peak |

- **Registered statistics:**
  - **Primary:** the Sharpe difference vs `none`, using a stationary bootstrap (block 20, 2,000 draws, seed
    20261129), one-sided, with Holm across `after20`, `trend` and `recover5`.
  - **Also reported:** CAGR %/yr, max drawdown, worst 12 months, share of time flat.
  - **Verdicts:**
    - a rule is **supported** if its Sharpe difference vs `none` is ≥ 0 and its max drawdown is better by
      ≥ 5 points;
    - **rejected** if its Sharpe is lower by more than 0.05 with a Holm-significant bootstrap;
    - **inconclusive** otherwise.
  - **`never`** is reported, not tested.

Steps:

- [ ] **Step 1: write and commit `research/halt/PREREG.md`** with the values above, before the code.
- [ ] **Step 2: write the failing tests.**
  * `test_halts_at_exactly_10pct`: a synthetic path falling 1% a day halts on the session after the drawdown first
    reaches ≥ 10%.
  * `test_never_stays_flat`.
  * `test_after20_resumes_on_21st`.
  * `test_trend_needs_5_flat_sessions_and_close_above_ma`.
  * `test_recover5_uses_shadow_not_realised_nav`.
  * `test_flat_earns_rf`.
- [ ] **Step 3: run** `python3 research/halt/test_halt.py`. Expected: FAIL. Implement `halt.apply` and `main()`
  (which writes `research/halt/results.json`). Run again. Expected: 6 pass.
- [ ] **Step 4: run once** with `python3 research/halt/halt.py`. Then write `research/halt/REPORT.md`, leading with
  the registered verdicts.
- [ ] **Step 5: commit** (message: `"Halt re-entry study (one read): <verdicts>"`) and push the branch. Any change to
  `fund/execute.py` or `fund/lifecycle.py` is a separate owner-approved protocol, not part of this plan.

## Not in this plan, deliberately

* **Price-based kill conditions.** The registered `cap3_unless_news` and `skip_disagreed` already test "the market
  decides". A new rule now would widen the multiple-testing family after registration.
* **Re-tuning thresholds on the in-sample tables.** The rule thresholds are fixed by the A1 code hash.
* **Resuming the account.** That is the owner's decision (issues #193 and #201). Part D informs it.
