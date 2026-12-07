"""Mutation check of the contract tests (CLAUDE.md rule 12; PREREG A6 §5): each planted fault must fail its test.

    python3 research/crypto_news/mutation_check.py

Each mutation replaces one exact text (which must occur once) in a module of research/crypto_news, loads the
mutant in place of the module, and runs the named test, which must fail. The clean tree must then pass every named
test. Exit 1 if any mutation is not caught or a pattern no longer matches.
"""
import importlib
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_crypto_news as T  # noqa: E402

MUTATIONS = [
    ("secondary", "a.rolling(window, min_periods=min_pairs).cov(b)", "a.rolling(window, min_periods=min_pairs, center=True).cov(b)",
     "test_beta_is_trailing_ols_on_complete_pairs", "centred window"),
    ("secondary", "    out = cov / var\n", "    out = (cov / var).shift(-1)\n",
     "test_beta_is_trailing_ols_on_complete_pairs", "window one candle into the future"),
    ("secondary", 'ok = cA["complete"] & cB["complete"] & ', "ok = ",
     "test_beta_is_trailing_ols_on_complete_pairs", "ignores 'complete'"),
    ("evaluate", "            turn = turn + np.abs(", "            turn = turn + 0 * np.abs(",
     "test_hedged_sign_strategy_charges_both_legs", "ETH leg only"),
    ("evaluate", "            pos[~np.isfinite(bb)] = 0.0\n", "",
     "test_hedged_sign_strategy_charges_both_legs", "trades where b is missing"),
    ("evaluate", "    return np.exp(f_te) * np.mean(np.exp(ytr - f_tr))", "    return np.exp(f_te)",
     "test_variance_link_smearing_and_qlike", "no smearing (in-memory paths)"),
    ("evaluate", "    return np.exp(f_te) * np.mean(np.exp(ytr - f_tr))", "    return np.exp(f_te) * np.exp(np.mean(ytr - f_tr))",
     "test_variance_link_smearing_and_qlike", "exp(mean residual)"),
    ("evaluate", "            f = np.exp(f) * acc / n", "            f = np.exp(f)",
     "test_variance_link_smearing_and_qlike", "no smearing (streamed ridge)"),
    ("evaluate", "    t = _hac_t(d, lag)\n    return float(t), float(1 - norm.cdf(t))", "    t = _hac_t(-d, lag)\n    return float(t), float(1 - norm.cdf(t))",
     "test_diebold_mariano_direction_and_prevailing_mean", "DM sign flipped"),
    ("evaluate", "        tr = y.notna() & (idx >= train_start) & (idx + pd.Timedelta(minutes=15 * H) <= s)",
     "        tr = y.notna() & (idx >= train_start) & (idx <= s)",
     "test_diebold_mariano_direction_and_prevailing_mean", "prevailing mean without the purge"),
    ("evaluate", "for _, a in self.groups])[:, self.inv]", "for _, a in self.groups])",
     "test_cols_and_placebo_rows_equal_the_frames", "Cols rows without the column order"),
    ("evaluate", "ok &= p.notna if pm is None else p.notna[pm]", "ok &= p.notna",            # NaN rows enter the sums:
     "test_cols_and_placebo_rows_equal_the_frames", "placebo map ignores missing rows", "LinAlgError"),  # eigh fails
    ("read", '    if fam["bench"]:\n        for b in B[fam["bench"]]:\n            r &= b.notna().all(axis=1).values\n', "",
     "test_read_families_jobs_and_rows", "rows ignore the benchmark features"),
    ("read", "r &= F.notna if isinstance(F, EV.Cols) else", "r &= True if isinstance(F, EV.Cols) else",
     "test_read_families_jobs_and_rows", "rows ignore A1 (held as Cols)"),
    ("read", 'for w in (0,) + (tuple(cfg["shifts"]) if fam["placebo"] else ()):', 'for w in (0,) + tuple(cfg["shifts"]):',
     "test_read_families_jobs_and_rows", "placebos where condition 5 is not defined"),
    ("read", 'hp0=lambda H, k: sec_hp["S5"][f"{H}|M|{k}"])', "hp0=a4M)",
     "test_read_families_jobs_and_rows", "S5 benchmark with the return choice"),
    ("read", 'return (fam["target"], H, fam["bench"], "BENCH", kind, hp0, 0)', 'return ("btc", H, fam["bench"], "BENCH", kind, hp0, 0)',
     "test_read_families_jobs_and_rows", "every benchmark fitted to BTC"),
    ("read", "run = max(run, min(1.0, (m - i) * p[k]))", "run = min(1.0, (m - i) * p[k])",
     "test_read_decision_rules", "Holm without the step-down maximum"),
    ("read", '"3_periods": sum(g > 0 for g in c["gain_by_period"].values()) >= 2', '"3_periods": sum(g >= 0 for g in c["gain_by_period"].values()) >= 2',
     "test_read_decision_rules", "a zero period gain counted as a gain"),
    ("read", 'parts = list(self.B[bench]) if bench != "none" else []', "parts = list(self.B[bench]) if bench else []",
     "test_read_forecasts_compute_every_job_kind", "stage-1 job looked up as a benchmark", "KeyError"),
    ("read", 'if bench != "none" else []', 'if bench != "none" else list(self.B["M"])',
     "test_read_forecasts_compute_every_job_kind", "M added to stage 1"),
    ("read", "perms[-1] = EV.placebo_index(len(self.grid), shift)", "perms[0] = EV.placebo_index(len(self.grid), shift)",
     "test_read_forecasts_compute_every_job_kind", "placebo moves the benchmark"),
    ("read", 'hedge=E["beta"] if fam.get("hedge") else None', "hedge=None",
     "test_read_end_to_end_on_synthetic_data", "S3 sign strategy without the hedge"),
    ("read", "rows = pd.Series(R[f], index=grid)", 'rows = pd.Series(R["primary"], index=grid)',     # forecasts are
     "test_read_end_to_end_on_synthetic_data", "every family scored on the primary rows", "SystemExit"),  # missing: gate
    ("state", "done = {j: pd.read_pickle(path(j)) for j in jobs if os.path.exists(path(j))}", "done = {}",
     "test_state_checkpoints_resume_to_the_same_result", "checkpoints never read"),
    ("state", "for j in jobs:                                                   # assembled",
     "for j in jobs[::-1]:                                                   # assembled",
     "test_state_checkpoints_resume_to_the_same_result", "chunks assembled out of tau order"),
    # lock 2 (PREREG A6 §4, A8, A9)
    ("mplus", "LAG = pd.Timedelta(minutes=5)", "LAG = pd.Timedelta(minutes=0)",
     "test_mplus_reads_metrics_five_minutes_before_t_and_funding_settled_by_t", "M+ metrics read at t (no 5 min lag)"),
    ("mplus", "LAG = pd.Timedelta(minutes=5)", "LAG = pd.Timedelta(minutes=10)",
     "test_mplus_reads_metrics_five_minutes_before_t_and_funding_settled_by_t", "M+ metrics lagged 10 min"),
    ("mplus", 'side="right") - 1', 'side="left") - 1',
     "test_mplus_reads_metrics_five_minutes_before_t_and_funding_settled_by_t", "funding settled at t not used at t"),
    ("mplus", "    return u.where(u > 0)", "    return u",
     "test_mplus_duplicates_nonpositive_and_one_hour_carry", "non-positive metric values kept"),
    ("mplus", "ff = u.ffill(limit=CARRY)", "ff = u.ffill()",
     "test_mplus_duplicates_nonpositive_and_one_hour_carry", "carried forward without the one-hour limit"),
    ("mplus", 'm = m[["t"] + METRIC_COLS].drop_duplicates()', 'm = m[["t"] + METRIC_COLS]',
     "test_mplus_duplicates_nonpositive_and_one_hour_carry", "exact duplicate rows kept", "InputDefect"),
    ("mplus", 'taker = u["sum_taker_long_short_vol_ratio"]', 'taker = m["sum_taker_long_short_vol_ratio"]',
     "test_mplus_duplicates_nonpositive_and_one_hour_carry", "taker hour = 12 rows, not 12 stamps"),
    ("mplus", "v.rolling(MEAN30, min_periods=MEAN30_MIN).mean()", "v.rolling(MEAN30, min_periods=MEAN30_MIN, center=True).mean()",
     "test_mplus_thirty_day_mean_is_trailing", "30-day mean centred"),
    ("mplus", "v.rolling(MEAN30, min_periods=MEAN30_MIN).mean()", "v.rolling(MEAN30, min_periods=1).mean()",
     "test_mplus_thirty_day_mean_is_trailing", "30-day mean without the 15-day minimum"),
    ("stream", '        d = d[d["archive"].isin(archives)]\n    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)]'
     '.copy()\n    d["avail"] = availability(d, L_min)\n    d = d.sort_values(["avail", "archive", "key"]).drop_duplicates("key", '
     'keep="first")\n',
     '        pass\n    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)].copy()\n    d["avail"] = availability(d, '
     'L_min)\n    d = d.sort_values(["avail", "archive", "key"]).drop_duplicates("key", keep="first")\n    if archives is not '
     'None:\n        d = d[d["archive"].isin(archives)]\n',
     "test_archive_subset_comes_before_exact_and_near_duplicates", "archive subset after the exact-duplicate drop"),
    ("stream", '        d = d[d["archive"].isin(archives)]\n    d = d[d["published_utc"]',
     '        pass\n    d = d[d["published_utc"]',
     "test_archive_subset_comes_before_exact_and_near_duplicates", "archive subset ignored"),
    ("stream", "        if bad or not archives:", "        if False:",
     "test_archive_subset_comes_before_exact_and_near_duplicates", "unknown archive names accepted"),
    ("build", "q_novel=np.inf, W_days=W_days, ", "q_novel=np.inf, ",
     "test_state_window_passes_through_and_w7_keys_unchanged", "W dropped in state_run"),
    ("build", "state_run(keep, V, T, cadence, axes, key, workers, W_days)", "state_run(keep, V, T, cadence, axes, key, workers)",
     "test_state_window_passes_through_and_w7_keys_unchanged", "W dropped in a3_frame"),
    ("build", "tag(theta, L_min, T, keep, W_days),\n                                            W_days)",
     "tag(theta, L_min, T, keep, W_days))",
     "test_state_window_passes_through_and_w7_keys_unchanged", "W dropped in build_news"),
    ("build", 'return k if W_days == 7 else f"{k}_W{W_days}"', 'return f"{k}_W{W_days}"',
     "test_state_window_passes_through_and_w7_keys_unchanged", "W appended to every cache key"),
    ("build", "STR.stream(L_min, until=end, archives=archives)", "STR.stream(L_min, until=end)",
     "test_state_window_passes_through_and_w7_keys_unchanged", "archives dropped in build_news"),
    ("read2", '"BENCH", kind, hp, 0), (', '"BENCH", kind, hp0, 0), (',
     "test_read2_families_jobs_and_hyper_parameters", "decision benchmark at the benchmark's choice"),
    ("read2", "hp=lambda H, r, k: mp(H, k), hp0=a4M, placebo=False)", "hp=lambda H, r, k: mp(H, k), hp0=a4M, placebo=True)",
     "test_read2_families_jobs_and_hyper_parameters", "placebos for M+ vs M"),
    ("read2", "hp0=mp, placebo=True)", "hp0=a4M, placebo=True)",
     "test_read2_families_jobs_and_hyper_parameters", "M+ + A_k record benchmark at M's choice"),
    ("read2", 'hp=lambda H, r, k: dev2["W30"][f"{H}|A3:loose|{k}"]', "hp=a4",
     "test_read2_families_jobs_and_hyper_parameters", "W30 at the A4 choice, not its own"),
    ("read2", "        start = self.starts[bench]\n", '        start = self.starts["M"]\n',
     "test_read2_forecasts_train_each_benchmark_from_its_own_start", "every benchmark trained from M's start"),
    ("read2", "        fc.news = dict(fc.base_news)\n", "",
     "test_read2_end_to_end_on_synthetic_data", "a variant's news kept after its turn"),
    ("read2", "if byY.get(y, 0) < RD.KEPT_MIN * expected[v][y]:", "if False:",
     "test_read2_end_to_end_on_synthetic_data", "kept-headline counts not gated"),
    ("read2", 'if RD.sha256(os.path.join(rep, f)) != L["choices"][f]:', "if False:",
     "test_read2_checks_the_locked_choice_files", "choice files not compared with the lock"),
    ("read2", '        for w in (shifts if fam["placebo"] else ()):\n', "        for w in ():\n",
     "test_read2_end_to_end_on_synthetic_data", "rows not restricted to defined placebo images",
     "SystemExit:a forecast is missing on a scored row"),
    ("read2", '            if r["rows"] < ROWS_MIN * want:', "            if False:",
     "test_read2_end_to_end_on_synthetic_data", "scored rows not gated"),
    ("read2", '            want = expected_rows[f][H] if f in expected_rows else r["rows_at_t"]', '            want = r["rows_at_t"]',
     "test_read2_end_to_end_on_synthetic_data", "expected rows ignored", "SystemExit:scored rows < 99% of"),
    ("read2", "            if f in expected_at_t:\n", "            if False:\n",
     "test_read2_end_to_end_on_synthetic_data", "M+ families held to 94% of candles", "SystemExit:rows at t of"),
    ("read2", '                if r["rows_at_t"] < ROWS_MIN * expected_at_t[f][H]:', "                if False:",
     "test_read2_end_to_end_on_synthetic_data", "M+ rows at t not gated"),
    ("mplus", "    return u.where(u > 0)\n", "    return u.where(u > 0).fillna(1.0)\n",
     "test_mplus_blank_2022_fields_are_missing_and_leave_the_m_plus_rows", "blank metrics read as 1"),
    ("evaluate", "    exp = pf * py + (1 - pf) * (1 - py)\n", "    exp = 0.5\n",
     "test_direction_record_against_independent_calls", "expected hit = coin flip"),
    ("evaluate", "    b, t, p = hac_slope(u, d, lag)\n", "    b, t, p = hac_slope(u, d, 0)\n",
     "test_direction_record_against_independent_calls", "direction test without the HAC lag"),
    ("evaluate", "    nz = y != 0\n    u, d = (y[nz] > 0)", "    nz = y == y\n    u, d = (y[nz] > 0)",
     "test_direction_record_against_independent_calls", "zero returns counted as falls"),
]


def run(modname, a, b, test, expect="AssertionError"):
    """The mutant replaces the module in sys.modules and in every loaded module that holds a reference to it (the test
    module's own top-level imports included), so the test runs the mutant's code. Caught only if the test fails with
    the expected exception: a failure for another reason (e.g. the pool cannot pickle a function) is not a catch.
    `expect` may be "Type:text": then the exception's message must also contain the text (for the read's gate, whose
    SystemExit carries the failed check)."""
    src = open(os.path.join(HERE, f"{modname}.py")).read()
    if src.count(a) != 1:
        return f"PATTERN COUNT {src.count(a)}"
    orig = sys.modules[modname]
    m = types.ModuleType(modname)
    m.__file__ = orig.__file__
    exec(compile(src.replace(a, b), f"{modname}_mutant", "exec"), m.__dict__)
    refs = []
    for mod in list(sys.modules.values()):
        try:
            refs += [(mod, k) for k, v in list(vars(mod).items()) if v is orig]
        except TypeError:
            pass
    sys.modules[modname] = m
    for mod, k in refs:
        setattr(mod, k, m)
    try:
        getattr(T, test)()
        return "NOT CAUGHT"
    except (Exception, SystemExit) as e:  # noqa: BLE001   SystemExit: the read's own quality gate
        got = type(e).__name__
        want, _, text = expect.partition(":")
        return f"caught ({got})" if got == want and text in str(e) else f"WRONG REASON ({got}: {str(e)[:60]})"
    finally:
        sys.modules[modname] = orig
        for mod, k in refs:
            setattr(mod, k, orig)


if __name__ == "__main__":
    for mod in ("secondary", "evaluate", "read", "state", "mplus", "stream", "build", "read2"):
        importlib.import_module(mod)
    bad = 0
    for modname, a, b, test, label, *expect in MUTATIONS:
        r = run(modname, a, b, test, *expect)
        bad += not r.startswith("caught")
        print(f"{r:22s} {label:45s} {test}")
    for test in sorted({mu[3] for mu in MUTATIONS}):
        getattr(T, test)()
    print(f"clean tree passes all named tests; mutations caught: {len(MUTATIONS) - bad} of {len(MUTATIONS)}")
    sys.exit(1 if bad else 0)
