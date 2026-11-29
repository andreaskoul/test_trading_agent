"""Contract tests for the halt re-entry study (python3 research/halt/test_halt.py). Synthetic paths with known answers."""
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import halt                                                       # noqa: E402


def series(vals):
    return pd.Series(vals, index=pd.bdate_range("2000-01-03", periods=len(vals)), dtype=float)


def path(after=0.0, n=60, down=11):
    """-1% a day for `down` sessions (0.99^11 = 0.895: the 10% drawdown is first reached at the 11th close), then
    `after` a day."""
    return series([-0.01] * down + [after] * (n - down))


def run(rule, r=None, above=None, rf=0.0):
    r = path() if r is None else r
    above = series([False] * len(r)) if above is None else above
    return halt.apply(r, series([rf] * len(r)), above.astype(bool), rule, w=series([1.0] * len(r)), cost=0.0)


def test_halts_at_exactly_10pct():
    _, flat = run("after20")
    assert not flat.iloc[10] and flat.iloc[11]            # triggered at the 11th close (t = 10), flat from t = 11
    _, flat = run("none")
    assert not flat.any()


def test_never_stays_flat():
    _, flat = run("never", r=path(after=0.01))
    assert flat.iloc[11:].all()


def test_after20_resumes_on_21st():
    _, flat = run("after20")
    assert flat.iloc[11:31].all() and not flat.iloc[31]


def test_trend_needs_5_flat_sessions_and_close_above_ma():
    above = series([False] * 20 + [True] * 40)
    _, flat = run("trend", above=above)
    assert flat.iloc[20] and not flat.iloc[21]
    above = series([False] * 12 + [True] * 48)            # above the average after only 1 flat session
    _, flat = run("trend", above=above)
    assert flat.iloc[15] and not flat.iloc[16]            # the 5th flat close is t = 15


def test_recover5_uses_shadow_not_realised_nav():
    r = path(after=0.03)                                  # the unhalted core is back within 5% of its peak at t = 13
    out, flat = run("recover5", r=r)
    assert flat.iloc[15] and not flat.iloc[16]            # waits for 5 flat sessions; the realised NAV never recovered
    assert (1 + out.iloc[:16]).prod() < 0.95


def test_flat_earns_rf():
    out, flat = run("never", rf=0.0001)
    assert np.allclose(out[flat], 0.0001)


def test_results_written_once():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "results.json")
    open(p, "w").write("{}")
    try:
        halt.main(out=p)
        assert False, "should refuse"
    except SystemExit:
        pass
    assert open(p).read() == "{}"


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} halt contract tests pass")
