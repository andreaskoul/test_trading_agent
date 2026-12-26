"""Tests for the as-of name rule of the covariance (synthetic panel; no market data).

    python research/tree/Q4_portfolio/test_asof.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

T, N, t = 320, 40, 300
OLD, LATE, TODAY, NEVER, LEFT = 0, 5, 6, 7, 8


def synth():
    rng = np.random.default_rng(0)
    e = 0.01 * (rng.normal(size=(T, 1)) * rng.uniform(0, 1, N) + rng.normal(size=(T, N)))
    el = np.ones((T, N), bool)
    el[:t + 1, LATE] = False                                   # first eligible one session after t
    el[:t, TODAY] = False                                      # first eligible on t
    el[:, NEVER] = False
    el[t - 10:, LEFT] = False                                  # lost eligibility before t
    return {"e": e, "elig": el, "beta": np.tile(rng.uniform(0.5, 1.5, N), (T, 1)), "first_elig": np.zeros(N, int)}


def target(D):
    s = np.random.default_rng(1).normal(size=N)
    return lib.t_mvnl(s, D["elig"][t], D, t)


def main():
    D = synth()
    lib._COV.clear()
    old_idx, old_C, _ = lib.cov_at(D, t)
    old_w = target(D)
    assert len(old_idx) == N, "default must keep every name with enough history"

    A = lib.asof_names(D)
    assert "cov_first" not in D, "asof_names must not change its input"
    idx, C, vol = lib.cov_at(A, t)                             # same t, cache already holds the default result
    assert set(range(N)) - set(idx) == {LATE, NEVER}, sorted(set(range(N)) - set(idx))
    assert np.isnan(vol[[LATE, NEVER]]).all()

    # same answer as a panel from which the excluded names were deleted
    keep = np.setdiff1d(np.arange(N), [LATE, NEVER])
    held = dict(lib._COV)
    lib._COV.clear()
    _, C2, _ = lib.cov_at({"e": D["e"][:, keep]}, t)
    lib._COV.clear()
    lib._COV.update(held)
    np.testing.assert_allclose(C, C2, rtol=0, atol=0)

    # data of a late name moves nothing under the rule, and does move the default
    w = target(A)
    X = dict(D, e=D["e"].copy())
    X["e"][:, LATE] = np.random.default_rng(9).normal(size=T)
    lib._COV.clear()
    assert np.array_equal(target(lib.asof_names(X)), w)
    assert not np.array_equal(target(X), old_w)

    # default unchanged after the option was used, in either order
    lib._COV.clear()
    lib.cov_at(A, t)
    i3, C3, _ = lib.cov_at(D, t)
    assert np.array_equal(i3, old_idx) and np.array_equal(C3, old_C)
    print("ok")


if __name__ == "__main__":
    main()
