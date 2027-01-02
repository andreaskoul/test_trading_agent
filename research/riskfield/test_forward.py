"""Contract tests for the forward beta records (research/riskfield/forward.py).

    cd research/quant_trials && PYTHONPATH=. python ../riskfield/test_forward.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forward as FWD  # noqa: E402


def _bars(days, names, rng, drop=()):
    """Synthetic regular-session bars: 13 bars a day per name; `drop` = (day index, name, bar k) to remove."""
    rows = []
    px = {n: 100.0 for n in names}
    for i, d in enumerate(days):
        for n in names:
            px[n] *= np.exp(rng.normal(0, 0.005))                      # overnight
            for k in range(13):
                o = px[n]
                px[n] *= np.exp(rng.normal(0, 0.003))
                if (i, n, k) not in drop:
                    rows.append((d, n, k, o, px[n]))
    return pd.DataFrame(rows, columns=["date", "ticker", "k", "open", "close"])


def test_day_returns_match_the_research_definition():
    """Overnight = log(open of the 09:30 bar / previous 15:30 close); then 13 intraday returns; the 14 sum to the
    close-to-close log return."""
    rng = np.random.default_rng(0)
    days = pd.bdate_range("2026-09-01", periods=5)
    b = _bars(days, ["AAA", "SPY"], rng)
    R = FWD.day_returns(b, days, ["AAA", "SPY"])
    assert R.shape == (5, 14, 2)
    assert np.isnan(R[0, 0]).all()                                      # no previous close on the first day
    c = b[b.k == 12].pivot(index="date", columns="ticker", values="close")[["AAA", "SPY"]].to_numpy()
    cc = np.diff(np.log(c), axis=0)
    assert np.allclose(R[1:].sum(1), cc, atol=1e-12)


def test_a_day_missing_a_bar_or_with_a_jump_is_missing():
    rng = np.random.default_rng(1)
    days = pd.bdate_range("2026-09-01", periods=3)
    b = _bars(days, ["AAA", "SPY"], rng, drop={(1, "AAA", 5)})
    R = FWD.day_returns(b, days, ["AAA", "SPY"])
    assert np.isnan(R[1, :, 0]).all() and np.isfinite(R[1, :, 1]).all()
    b2 = b.copy()
    b2.loc[(b2.date == days[2]) & (b2.ticker == "SPY") & (b2.k == 7), "close"] *= 2.0     # a bad print
    R2 = FWD.day_returns(b2, days, ["AAA", "SPY"])
    assert np.isnan(R2[2, :, 1]).all()


def test_hf_beta_recovers_a_known_beta_and_needs_enough_days():
    rng = np.random.default_rng(2)
    T = 63
    rm = rng.normal(0, 0.004, (T, 14))
    R = np.stack([1.5 * rm + rng.normal(0, 0.001, (T, 14)), rm], -1)
    b = FWD.hf_beta(R, 1, 50)
    assert abs(b[0] - 1.5) < 0.02 and abs(b[1] - 1) < 1e-12
    R[:20, :, 0] = np.nan
    assert np.isnan(FWD.hf_beta(R, 1, 50)[0])


def test_ols_beta_is_the_funds_ingredient():
    """B0 = 2/3 x ols_beta + 1/3 must equal the shrunk beta the S&P panel builds (sp500_test.build)."""
    rng = np.random.default_rng(3)
    T = 300
    rm = rng.normal(0, 0.01, T)
    r = np.column_stack([0.8 * rm + rng.normal(0, 0.01, T), 1.3 * rm + rng.normal(0, 0.02, T)])
    r[5, 1] = np.nan
    lo, hi = np.minimum(-2 * rm, 4 * rm)[:, None], np.maximum(-2 * rm, 4 * rm)[:, None]
    w = pd.DataFrame(np.clip(r, lo, hi))
    m = pd.Series(rm)
    ref = (2 / 3) * w.rolling(252, min_periods=200).cov(m).div(m.rolling(252, min_periods=200).var(), axis=0).values + 1 / 3
    got = 2 / 3 * FWD.ols_beta(r, rm, T - 1) + 1 / 3
    assert np.allclose(got, ref[-1], atol=1e-10), (got, ref[-1])


def test_b1_uses_the_frozen_coefficients():
    import json
    c = json.load(open(FWD.FROZEN))
    assert set(c) >= {"intercept", "hf21", "hf63", "ols"}
    assert abs(FWD.b1(c, 1.0, 1.0, 1.0) - (c["intercept"] + c["hf21"] + c["hf63"] + c["ols"])) < 1e-12
    assert 0.9 < c["hf21"] + c["hf63"] + c["ols"] < 1.1                 # a blend, not a rescaling


def test_split_in_cache_forces_a_refetch(tmp=None):
    """A symbol whose overlap closes changed (split re-adjustment) is fetched again over the whole window."""
    import tempfile
    rng = np.random.default_rng(4)
    days = pd.bdate_range("2026-09-01", periods=8)
    full = _bars(days, ["AAA", "SPY"], rng)
    with tempfile.TemporaryDirectory() as d:
        FWD.BARS = os.path.join(d, "bars.parquet")
        full[full.date <= days[4]].to_parquet(FWD.BARS)                  # cached through day 4
        later = full.copy()
        later.loc[later.ticker == "AAA", ["open", "close"]] /= 2          # AAA split 2:1 after caching
        calls = []

        def fake(symbols, start, end):
            calls.append((tuple(symbols), str(start)))
            x = later[later.ticker.isin(symbols) & (later.date >= pd.Timestamp(start)) & (later.date <= pd.Timestamp(end))]
            return x.reset_index(drop=True)
        real, FWD.fetch = FWD.fetch, fake
        try:
            got = FWD.bars_for(["AAA", "SPY"], days[2:], days)
        finally:
            FWD.fetch = real
        assert calls[0][1] == str(days[4].date())                        # one overlap session
        assert (("AAA",), str(days[2].date())) in calls                   # AAA refetched over the window
        R = FWD.day_returns(got, days[2:], ["AAA", "SPY"])
        assert np.isfinite(R[1:]).all() and np.nanmax(np.abs(R)) < 0.1         # no split jump inside the window


def test_first_fetch_into_an_empty_cache_keeps_numeric_prices():
    """2026-11-07 dry run: concatenating onto an empty cache made prices objects and np.log failed."""
    import tempfile
    rng = np.random.default_rng(5)
    days = pd.bdate_range("2026-09-01", periods=4)
    full = _bars(days, ["AAA", "SPY"], rng)
    with tempfile.TemporaryDirectory() as d:
        FWD.BARS = os.path.join(d, "bars.parquet")
        real, FWD.fetch = FWD.fetch, lambda symbols, start, end: full[full.ticker.isin(symbols)].reset_index(drop=True)
        try:
            got = FWD.bars_for(["AAA", "SPY"], days, days)
        finally:
            FWD.fetch = real
        R = FWD.day_returns(got, days, ["AAA", "SPY"])
        assert np.isfinite(R[1:]).all()
        assert pd.read_parquet(FWD.BARS).close.dtype == float


def test_requests_never_ask_for_sip_bars_newer_than_15_minutes():
    """2026-11-11: the weekly screen at 22:15 UTC asked for bars to 04:00 UTC the next day; Alpaca refused every request
    (HTTP 403, recent SIP data). The end is capped at now - 16 minutes; past windows are unchanged."""
    real_now, real_get = FWD._now, FWD._get
    urls = []
    try:
        FWD._get = lambda u: urls.append(u) or {"bars": {}}
        FWD._now = lambda: pd.Timestamp("2026-11-11T22:16:00Z")          # the weekly screen's start
        FWD._chain(["AAPL"], "2026-08-01", "2026-11-11")
        assert "end=2026-11-11T22%3A00%3A00Z" in urls[-1], urls[-1]
        FWD._now = lambda: pd.Timestamp("2026-11-13T03:45:00Z")          # the Friday S&P job
        FWD._chain(["AAPL"], "2026-08-01", "2026-11-12")
        assert "end=2026-11-13T03%3A29%3A00Z" in urls[-1], urls[-1]       # Thursday's 21:00 UTC close is inside
        FWD._now = lambda: pd.Timestamp("2026-11-20T00:00:00Z")          # a past window keeps its end
        FWD._chain(["AAPL"], "2026-08-01", "2026-11-05")
        assert "end=2026-11-06T04%3A00%3A00Z" in urls[-1], urls[-1]
    finally:
        FWD._now, FWD._get = real_now, real_get


# --------------------------------------------------- Amendment 5b: scoring the ensemble book in the ledger
def _ledger_case(weights, names, no_bars=(), no_b1=(), old_rows=(), seed=6):
    """Run ledger() on one synthetic record of 21 later sessions, in a temporary folder. `no_bars`: names whose bars
    stop before the window; `no_b1`: names recorded without a B1. -> (row, rows on disk, exit message or None,
    realised betas, the record)."""
    import contextlib
    import io
    import json
    import tempfile
    import types
    rng = np.random.default_rng(seed)
    S = pd.bdate_range("2026-12-03", periods=22)                         # the record's Thursday, then 21 sessions
    bars = _bars(S, [n for n in names if n not in no_bars] + ["SPY"], rng)
    betas = {n: {"B0": round(0.8 + 0.1 * i, 5), "B1": None if n in no_b1 else round(0.9 + 0.1 * i, 5)}
             for i, n in enumerate(names)}
    ens = {f"book_beta_{k}": sum(x * (betas.get(n, {}).get(k) or 0.0) for n, x in weights.items()) for k in ("B0", "B1")}
    rec = {"asof": "2026-12-03", "betas": betas, "members": len(names), "coverage_hf63": 1.0, "ens": ens}
    syms = list(names) + ["SPY"]
    real = dict(zip(names, FWD.hf_beta(FWD.day_returns(bars[bars.date > S[0]], S[1:], syms), len(syms) - 1, 17)[:-1]))
    with tempfile.TemporaryDirectory() as d:
        beta, spx = os.path.join(d, "beta"), os.path.join(d, "spx")
        os.makedirs(beta), os.makedirs(spx)
        json.dump(rec, open(os.path.join(beta, "beta_2026-12-03.json"), "w"))
        json.dump({"books": {"fw_ensemble": {"weights": weights}}}, open(os.path.join(spx, "spx_2026-12-03.json"), "w"))
        if old_rows:
            json.dump({"rows": list(old_rows)}, open(os.path.join(beta, "ledger.json"), "w"))
        keep = FWD.REC, FWD.bars_for, sys.modules.get("spx_live")
        FWD.REC = beta
        FWD.bars_for = lambda symbols, sessions, all_sessions: bars[bars.ticker.isin(symbols) & bars.date.isin(sessions)]
        sys.modules["spx_live"] = types.SimpleNamespace(build=lambda: {"S": S})
        msg = None
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                FWD.ledger()
        except SystemExit as e:
            msg = e.code
        finally:
            FWD.REC, FWD.bars_for = keep[:2]
            if keep[2] is None:
                del sys.modules["spx_live"]
            else:
                sys.modules["spx_live"] = keep[2]
        rows = json.load(open(os.path.join(beta, "ledger.json")))["rows"]
        assert json.load(open(os.path.join(beta, "page.json")))["rows"] == rows      # both files saved, also before an exit
    return next(r for r in rows if r["asof"] == "2026-12-03"), rows, msg, real, rec


NAMES = ["AAA", "BBB", "CCC", "DDD"]
FIGURES = ("ens_realised_beta", "ens_residual_B0", "ens_residual_B1")


def _expect(row, w, covered, real, rec):
    br = sum(w[n] * real[n] for n in covered)
    b0, b1 = (sum(w[n] * rec["betas"][n][k] for n in covered) for k in ("B0", "B1"))
    want = (br, br - b0, br - b1)
    assert np.allclose([row[k] for k in FIGURES], want, atol=1e-12), (row, want)
    assert np.allclose([row["ens_book_beta_B0"], row["ens_book_beta_B1"]], (b0, b1), atol=1e-12)


def test_book_is_scored_without_a_name_that_has_no_bars():
    """2026-11-12 and 2026-11-19: AES and TECH stopped trading inside the window and blanked the whole book."""
    w = {"AAA": 0.5, "BBB": -0.3, "CCC": 0.18, "DDD": -0.02}
    row, _, msg, real, rec = _ledger_case(w, NAMES, no_bars=("DDD",))
    assert np.isnan(real["DDD"]) and msg is None
    assert row["ens_missing"] == ["DDD"] and row["ens_names"] == 3 and abs(row["ens_coverage"] - 0.98) < 1e-12
    _expect(row, w, ["AAA", "BBB", "CCC"], real, rec)


def test_a_name_without_b1_leaves_all_three_sums():
    """2026-12-31: ERIE had a B0 but no B1; the record counts it as zero in the B1 sum only."""
    w = {"AAA": 0.5, "BBB": -0.3, "CCC": 0.17, "DDD": 0.03}
    row, _, msg, real, rec = _ledger_case(w, NAMES, no_b1=("DDD",))
    assert np.isfinite(real["DDD"]) and msg is None
    assert row["ens_missing"] == ["DDD"]
    _expect(row, w, ["AAA", "BBB", "CCC"], real, rec)


def test_low_coverage_blanks_the_book_saves_then_exits():
    w = {"AAA": 0.5, "BBB": -0.3, "CCC": 0.14, "DDD": 0.06}                  # 94% covered
    row, _, msg, real, rec = _ledger_case(w, NAMES, no_bars=("DDD",))
    assert msg and "2026-12-03" in msg and "DDD" in msg
    assert all(row[k] is None for k in FIGURES)
    assert abs(row["ens_coverage"] - 0.94) < 1e-12 and row["ens_names"] == 3 and row["ens_missing"] == ["DDD"]
    assert np.isfinite([row["ens_book_beta_B0"], row["ens_book_beta_B1"], row["mse_B0"], row["mse_B1"]]).all()


def test_full_coverage_gives_the_figures_of_the_earlier_code():
    """With every held name valid, the figures equal realised - the record's stored book betas (the code before 5b)."""
    w = {"AAA": 0.5, "BBB": -0.3, "CCC": 0.15, "DDD": -0.05}
    row, _, msg, real, rec = _ledger_case(w, NAMES)
    br = sum(x * real[n] for n, x in w.items())
    want = (br, br - rec["ens"]["book_beta_B0"], br - rec["ens"]["book_beta_B1"])
    assert msg is None and np.allclose([row[k] for k in FIGURES], want, atol=1e-12)
    assert row["ens_coverage"] == 1.0 and row["ens_missing"] == []


def test_rows_already_in_the_ledger_do_not_change():
    old = [{"asof": a, "from": "x", "to": "y", "names": 498, "mse_B0": 0.1, "mse_B1": 0.05, "computed_with_data_to": "z",
            "ens_realised_beta": None, "ens_residual_B0": None, "ens_residual_B1": None} for a in ("2026-11-12", "2026-11-19")]
    _, rows, msg, _, _ = _ledger_case({"AAA": 1.0}, NAMES, old_rows=old)
    assert msg is None and rows[:2] == old and len(rows) == 3


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
