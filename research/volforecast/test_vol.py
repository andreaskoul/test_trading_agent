"""Contract tests for the volatility study's data layer (research/volforecast). Each test has a planted fault that it
must reject. Run: ~/.fund-runner/venv-vol/bin/python -I research/volforecast/test_vol.py"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as DATA  # noqa: E402
import features as F  # noqa: E402

IDX = pd.bdate_range("2020-01-01", periods=300)


def _series(vals):
    return pd.Series(np.asarray(vals, float), index=IDX[:len(vals)])


def test_forward_target_window_is_t_plus_1_to_t_plus_h():
    rv = _series(np.arange(1, 101))
    for H in (1, 5, 22):
        y = F.forward_target(rv, H)
        t = 10
        assert abs(y.iloc[t] - H * np.mean(np.arange(t + 2, t + 2 + H))) < 1e-9, H   # rv[t+1..t+H] = t+2..t+H+1
        assert y.iloc[-H:].isna().all()                                            # incomplete windows dropped
        assert y.iloc[:-H].notna().all()


def test_forward_target_fault_includes_day_t():
    """Planted fault: a target that includes day t (shift 0) must disagree with the registered one."""
    rv = _series(np.arange(1, 101))
    bad = 5 * rv.rolling(5).mean().shift(-4)                                      # rv[t..t+4]
    assert (F.forward_target(rv, 5) - bad).abs().max() > 1


def test_forward_target_valid_share():
    v = np.ones(60)
    v[11:13] = np.nan                                                              # 2 of the 5 days after t=10 missing
    y5 = F.forward_target(_series(v), 5)
    assert np.isnan(y5.iloc[10])                                                   # 3/5 valid < 80%
    v[12] = 1
    y5 = F.forward_target(_series(v), 5)
    assert abs(y5.iloc[10] - 5.0) < 1e-12                                          # 4/5 valid: H x mean of valid


def _frame(n=300, seed=0):
    rng = np.random.default_rng(seed)
    r = rng.standard_normal(n) * 0.01
    c = 100 * np.exp(np.cumsum(r))
    o = c * np.exp(rng.standard_normal(n) * 0.002)
    h = np.maximum(o, c) * np.exp(np.abs(rng.standard_normal(n)) * 0.004)
    lo = np.minimum(o, c) * np.exp(-np.abs(rng.standard_normal(n)) * 0.004)
    D = pd.DataFrame({"open": o, "high": h, "low": lo, "close": c}, index=IDX[:n])
    D["ret"] = np.log(D["close"]).diff()
    D["rv"] = D["ret"] ** 2 * (1 + rng.random(n))
    D["r2"] = D["ret"] ** 2
    return D


def test_features_have_no_lookahead():
    D = _frame()
    X0 = F.common_features(D)
    t0 = 200
    D2 = D.copy()
    D2.iloc[t0 + 1:, :] = D2.iloc[t0 + 1:, :] * 3                                  # change only the future
    X1 = F.common_features(D2)
    a, b = X0.iloc[:t0 + 1], X1.iloc[:t0 + 1]
    assert np.allclose(a.values, b.values, equal_nan=True), "a feature at t moved when only t+1.. changed"


def test_lookahead_fault_is_detected():
    """Planted fault: a centred rolling mean reads the future; the same comparison must catch it."""
    D = _frame()
    t0 = 200
    D2 = D.copy()
    D2.iloc[t0 + 1:, :] *= 3
    f0 = D["rv"].rolling(5, center=True).mean().iloc[:t0 + 1]
    f1 = D2["rv"].rolling(5, center=True).mean().iloc[:t0 + 1]
    assert not np.allclose(f0.values, f1.values, equal_nan=True)


def test_masked_days_are_excluded_from_features():
    D = _frame()
    mask = pd.Series(False, index=D.index)
    mask.iloc[150] = True
    D2 = D.copy()
    D2.iloc[150, D2.columns.get_loc("rv")] = 1e3                                    # a huge report-day value
    X = F.common_features(D2, mask=mask)
    assert X["rv_w"].iloc[150:155].max() < 1                                         # never enters the averages


def test_realised_measures():
    rng = np.random.default_rng(1)
    r = rng.standard_normal(200_000) * 0.001
    m = DATA.measures(r)
    assert abs(m["rv"] - (r ** 2).sum()) < 1e-15
    assert abs(m["rs_pos"] + m["rs_neg"] - m["rv"]) < 1e-12
    assert abs(m["bv"] / m["rv"] - 1) < 0.01                                        # Gaussian: BV ~ RV
    rj = r.copy()
    rj[1000] = 0.05                                                                 # a jump
    mj = DATA.measures(rj)
    assert mj["rv"] - mj["bv"] > 0.5 * 0.05 ** 2                                    # BV is robust to the jump


def test_to15_sums_triples():
    R5 = pd.DataFrame(np.arange(78 * 2, dtype=float).reshape(2, 78), index=IDX[:2],
                      columns=[f"r{i:02d}" for i in range(1, 79)])
    R5.iloc[1, 3:6] = np.nan
    Q = F.to15(R5)
    assert Q.shape == (2, 26)
    assert Q.iloc[0, 0] == 0 + 1 + 2 and Q.iloc[0, 25] == 75 + 76 + 77
    assert np.isnan(Q.iloc[1, 1])                                                   # all three missing -> NaN


def test_early_close_truncation():
    F.EARLY = {pd.Timestamp("2020-01-02")}
    D = pd.DataFrame(np.ones((2, 26)), index=IDX[:2], columns=[f"q{i:02d}" for i in range(1, 27)])
    R = F.intraday(D, 15)
    assert R.iloc[1].notna().sum() == 14 and R.iloc[0].notna().sum() == 26          # 09:30-13:00 = 14 slots
    F.EARLY = None


def test_rolling_ls_matches_brute_force():
    """The cumulative-sum rolling regression equals lstsq on rows p-H-WIN .. p-H-1, weighted or not."""
    import models as M
    rng = np.random.default_rng(3)
    T, H = 1800, 5
    X = np.column_stack([np.ones(T), rng.random((T, 3))])
    y = X @ [0.1, 1, 2, -1] + rng.standard_normal(T) * 0.1
    y[rng.random(T) < 0.05] = np.nan
    w = rng.random(T) + 0.5
    for ww in (None, w):
        beta, n, _, _ = M.rolling_ls(X, y, H, w=ww)
        for p in (M.MINROWS + H + 50, 1200, T - 1):
            lo, hi = max(0, p - H - M.WIN), p - H
            ok = np.isfinite(y[lo:hi])
            sw = np.sqrt(np.ones(hi - lo) if ww is None else ww[lo:hi])[ok]
            b = np.linalg.lstsq(X[lo:hi][ok] * sw[:, None], y[lo:hi][ok] * sw, rcond=None)[0]
            assert np.allclose(beta[p], b, atol=1e-8), (p, beta[p], b)
            assert n[p] == ok.sum()


def test_rolling_ls_fault_window_off_by_one():
    """Planted fault: a window that includes row p-H (target not yet closed) must give different coefficients."""
    import models as M
    rng = np.random.default_rng(4)
    T, H = 1500, 5
    X = np.column_stack([np.ones(T), rng.random((T, 2))])
    y = X @ [0.0, 1, 1] + rng.standard_normal(T)
    beta, _, _, _ = M.rolling_ls(X, y, H)
    p = 1200
    lo, hi = p - H - M.WIN + 1, p - H + 1                                          # shifted by one: leaks row p-H
    b_bad = np.linalg.lstsq(X[lo:hi], y[lo:hi], rcond=None)[0]
    assert not np.allclose(beta[p], b_bad, atol=1e-10)


def test_stop_hits_matches_loop():
    import evaluate as EV
    rng = np.random.default_rng(5)
    idx = pd.MultiIndex.from_product([["A", "B"], IDX[:200]], names=["asset", "date"])
    ret = pd.Series(rng.standard_normal(400) * 0.02, index=idx)
    ret.iloc[50] = np.nan
    P = pd.DataFrame({"ret": ret})
    F = pd.DataFrame({"m": rng.random(400) * 0.01 + 0.002}, index=idx)
    H = 10
    rows = idx[(np.arange(400) % 200) < 180]
    got, _ = EV.stop_hits(P, F, H, ["m"], rows)
    hit = tot = 0
    for a in ("A", "B"):
        r = ret.loc[a].values
        for p in range(180):
            if p + H >= 200 or np.isnan(r[p + 1:p + H + 1]).any():
                continue
            path = np.cumsum(r[p + 1:p + H + 1])
            W = math.sqrt(F.loc[(a, IDX[p]), "m"])
            hit += (path.min() <= -2 * W) + (path.max() >= 2 * W)
            tot += 2
    assert abs(got["m"] - hit / tot) < 1e-12, (got["m"], hit / tot)


# ===================================================================================== Amendment 3 contracts
def _pooled_panel(n_assets=6, n=900, seed=7, H=5):
    """A small synthetic panel with the columns S6, S8 and the combinations read."""
    rng = np.random.default_rng(seed)
    rows = []
    cal = pd.bdate_range("2016-01-04", periods=n)
    for a in range(n_assets):
        rv = pd.Series(np.exp(rng.standard_normal(n) * 0.3) * 1e-4 * (1 + a / 5), index=cal)
        D = pd.DataFrame({"rv": rv, "r2": rv * rng.chisquare(1, n), "ret": rng.standard_normal(n) * 0.01})
        D["open"] = D["high"] = D["low"] = D["close"] = 100.0
        D["high"] = 101.0
        X = pd.concat([F.common_features(D), F.targets(D, horizons=(H,))], axis=1)
        X["mkt_ew5"], X["mkt_lr"] = X["ew5"], X["lr"]
        for c in ("mkt_rv_d", "mkt_rv_w", "mkt_rv_m"):
            X[c] = X["rv_d"]
        X["asset"] = f"A{a}"
        rows.append(X)
    P = pd.concat(rows)
    P.index.name = "date"
    return P.reset_index().set_index(["asset", "date"]).sort_index()


def test_s6_uses_only_targets_closed_before_origin():
    import models as M
    H = 5
    P = _pooled_panel(H=H)
    d0 = P.index.get_level_values("date").unique()[700]
    base = M.s6_pooled(P, H, "2030-01-01")
    P2 = P.copy()
    late = pd.to_datetime(P2[f"end{H}"]) >= d0                                     # targets not closed before d0
    P2.loc[late, f"y{H}"] = P2.loc[late, f"y{H}"] * 50
    alt = M.s6_pooled(P2, H, "2030-01-01")
    at = P.index.get_level_values("date") <= d0
    assert np.allclose(base[at].values, alt[at].values, equal_nan=True)
    assert not np.allclose(base[~at].values, alt[~at].values, equal_nan=True)     # the perturbation is visible later


def test_s8_trains_before_january():
    import models as M
    H = 5
    P = _pooled_panel(H=H, n=1300)
    Y = 2019
    base = M.s8_trees(P, H, "2030-01-01", "crypto")
    P2 = P.copy()
    late = pd.to_datetime(P2[f"end{H}"]) >= pd.Timestamp(f"{Y}-01-01")
    P2.loc[late, f"y{H}"] = P2.loc[late, f"y{H}"] * 50
    alt = M.s8_trees(P2, H, "2030-01-01", "crypto")
    yr = P.index.get_level_values("date").year == Y
    assert np.allclose(base[yr].values, alt[yr].values, equal_nan=True)


def test_garch_state_uses_no_future_return():
    import models as M
    rng = np.random.default_rng(8)
    r = pd.Series(rng.standard_t(6, 900) * 0.01, index=pd.bdate_range("2016-01-04", periods=900))
    _, s1, _, _ = M._garch_asset(("x", r))
    q = 700
    r2 = r.copy()
    r2.iloc[q + 1:] *= 5
    _, s1b, _, _ = M._garch_asset(("x", r2))
    assert np.allclose(s1.iloc[:q + 1].values, s1b.iloc[:q + 1].values, equal_nan=True)


def test_adaptive_weights_use_scores_strictly_before_origin():
    import evaluate as EV
    import models as M
    H = 5
    P = _pooled_panel(H=H, n=400)
    comps = M.COMBO["crypto"]
    rng = np.random.default_rng(9)
    Fm = pd.DataFrame({m: P["rv_w"].values * H * np.exp(rng.standard_normal(len(P)) * 0.2) for m in comps},
                      index=P.index)
    Fm["C1"] = Fm[comps].mean(1)
    Y = P[f"y{H}"].astype(float)
    end = pd.to_datetime(P[f"end{H}"])
    d0 = P.index.get_level_values("date").unique()[300]
    _, c3, _ = EV.adaptive(Fm, Y, end, "crypto", H)
    Y2 = Y.copy()
    Y2[(end == d0).values] *= 30                                                    # scores dated exactly d0
    _, c3b, _ = EV.adaptive(Fm, Y2, end, "crypto", H)
    at = P.index.get_level_values("date") == d0
    assert np.allclose(c3[at].values, c3b[at].values)                               # not used at d0 itself
    nxt = P.index.get_level_values("date") > d0
    assert not np.allclose(c3[nxt].values, c3b[nxt].values)                        # used from the next date on


def test_index_market_factor_is_lagged():
    idx = pd.MultiIndex.from_product([["^A", "^B"], pd.bdate_range("2020-01-01", periods=60)], names=["asset", "date"])
    P = pd.DataFrame({"rv_d": np.random.default_rng(10).random(len(idx))}, index=idx).reset_index().set_index("date")
    mk = F.index_market_factor(P)
    d0 = mk.index[30]
    P2 = P.copy()
    P2.loc[P2.index == d0, "rv_d"] = 1e6                                           # a huge same-date value
    mk2 = F.index_market_factor(P2)
    assert mk.loc[d0].equals(mk2.loc[d0])                                           # never seen on its own date
    assert not mk.loc[mk.index[31]].equals(mk2.loc[mk.index[31]])


def test_kappa_matches_brute_force_window():
    import models as M
    rng = np.random.default_rng(11)
    T, H = 1600, 5
    g = pd.DataFrame({f"y{H}": rng.random(T) + 0.5, f"y{H}_r2": rng.random(T) + 0.2})
    k = M.kappa(g, H)
    p = 1400
    lo, hi = p - H - M.WIN, p - H
    want = g[f"y{H}_r2"].values[lo:hi].sum() / g[f"y{H}"].values[lo:hi].sum()
    assert abs(k[p] - want) < 1e-12


def test_failed_fit_is_not_carried_forward():
    import models as M
    idx = pd.bdate_range("2020-01-01", periods=10)
    comp = pd.Series([1.0, 2.0, np.nan, 4.0], index=idx[[0, 2, 4, 6]])             # a failed fit on idx[4]
    out = M._fill_dropped(comp, idx)
    assert out[idx[1]] == 1.0 and out[idx[3]] == 2.0                                # dropped days carry the state
    assert np.isnan(out[idx[4]])                                                    # a failed fit stays missing


def test_read_guard_refuses_dirty_and_locked(tmp=None):
    import shutil
    import subprocess as sp
    import tempfile
    import evaluate as EV
    d = tempfile.mkdtemp(prefix="volguard_")
    try:
        sp.run(["git", "init", "-q", d], check=True)
        sp.run(["git", "-C", d, "config", "user.email", "t@t"], check=True)
        sp.run(["git", "-C", d, "config", "user.name", "t"], check=True)
        os.makedirs(os.path.join(d, "research", "volforecast"))
        f = os.path.join(d, "research", "volforecast", "models.py")
        open(f, "w").write("x = 1\n")
        sp.run(["git", "-C", d, "add", "."], check=True)
        sp.run(["git", "-C", d, "commit", "-qm", "c"], check=True)
        assert EV.dirty(["research/volforecast/models.py"], cwd=d) == []
        open(f, "a").write("y = 2\n")                                               # an uncommitted change
        assert EV.dirty(["research/volforecast/models.py"], cwd=d) == ["research/volforecast/models.py"]
        assert EV.lock_exists(cwd=d, refs=["HEAD"]) is None
        lock = os.path.join(d, "research", "volforecast", "READ_VOL.lock")
        open(lock, "w").write("{}")
        sp.run(["git", "-C", d, "add", "."], check=True)
        sp.run(["git", "-C", d, "commit", "-qm", "lock"], check=True)
        os.remove(lock)                                                              # deleting the file is not enough
        assert EV.lock_exists(cwd=d, refs=["HEAD"]) == "HEAD"
    finally:
        shutil.rmtree(d)


def test_load_panel_refuses_changed_panel():
    import evaluate as EV
    orig = EV.DATA.load_manifest
    EV.DATA.load_manifest = lambda: {"panels": {"crypto": "0" * 64}}
    try:
        try:
            EV.load_panel("crypto")
            raise AssertionError("a panel whose sha differs from the manifest was loaded")
        except SystemExit:
            pass
    finally:
        EV.DATA.load_manifest = orig


def test_cik_acceptance_rule():
    assert DATA.cik_accepted({"wikidata"}, {"Electronic Arts"}, ["ELECTRONIC ARTS INC."])
    assert DATA.cik_accepted({"wikipedia", "wikidata"}, set(), ["SOMETHING ELSE"])        # two sources agree
    assert not DATA.cik_accepted({"wikipedia"}, set(), ["HOLOGIC INC"])                  # one source, no name
    # planted fault: a wrong company sharing only generic words must be rejected
    assert not DATA.cik_accepted({"wikidata"}, {"First American Financial Corp"}, ["FIRST FINANCIAL BANCORP"])
    assert DATA.cik_accepted({"wikidata"}, {"Hologic"}, ["HOLOGIC INC"])


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("ok  ", name)
        except Exception as e:                                                       # noqa: BLE001
            fails += 1
            print("FAIL", name, repr(e)[:200])
    sys.exit(1 if fails else 0)
