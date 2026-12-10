"""xa-2 §8 contract tests, each with planted faults (source mutations) that it must catch.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/test_xasset2.py

Writes reports/research/xasset2/TESTS.md. Exit 0 only if every test passes on the real code and every mutation makes
its test fail. The pattern (mutant, check) is xa-1's (research/xasset/test_xasset.py).
"""
import os
import sys
import types

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import universe as UV  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
LOG = []


def mutant(modname, old, new):
    """A copy of module `modname` with one source replacement (the planted fault)."""
    src = open(os.path.join(HERE, modname + ".py")).read()
    if src.count(old) != 1:
        raise RuntimeError(f"mutation anchor not unique in {modname}: {old[:60]}")
    m = types.ModuleType(modname + "_mut")
    m.__file__ = os.path.join(HERE, modname + "_mut.py")
    exec(compile(src.replace(old, new), m.__file__, "exec"), m.__dict__)
    return m


def check(name, fn, real, mutations):
    ok_real = fn(real)
    caught = []
    for label, mod in mutations:
        try:
            res = fn(mod)
        except Exception:                          # a crash under mutation stops the pipeline: counted as caught
            res = False
        caught.append((label, not res))
    LOG.append((name, ok_real, caught))
    print(name, "PASS" if ok_real else "FAIL", "| mutations caught:", [f"{l}: {'yes' if c else 'NO'}" for l, c in caught])


# ---------------------------------------------------------------- universe fixture (synthetic daily bars, 2018)

M1, M2 = "2018-09", "2018-10"


def universe_fixture(seed=11):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-01-01", "2018-12-31", freq="D", tz="UTC")
    n = len(idx)
    btc = rng.normal(0, 0.03, n)
    r = {"BTCUSDT": btc}
    for k in range(12):                                          # distinct coins, corr with BTC about 0.6
        r[f"ALT{k:02d}USDT"] = 0.8 * btc + rng.normal(0, 0.04, n)
    r["STABLEUSDT"] = rng.normal(0, 0.001, n)                    # pegged
    r["WRAPUSDT"] = btc + rng.normal(0, 0.002, n)                # wrapped copy of BTC
    r["UPUSDT"] = 3 * btc + rng.normal(0, 0.01, n)               # leveraged long
    r["DOWNUSDT"] = -3 * btc + rng.normal(0, 0.01, n)            # leveraged short: negative correlation
    r["REUSEUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)          # ticker reuse: 14-day gap, restart 2018-07-15
    r["THINUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)           # 26 of the 30 days before M1, and present on M1's day 1
    C = pd.DataFrame({s: 100 * np.exp(np.cumsum(v)) for s, v in r.items()}, index=idx)
    vol = {"BTCUSDT": 1e9, "STABLEUSDT": 5e9, "WRAPUSDT": 1e7, "UPUSDT": 3e8, "DOWNUSDT": 2e8, "REUSEUSDT": 5e7,
           "THINUSDT": 4e7}
    vol.update({f"ALT{k:02d}USDT": 1e8 * (0.9 ** k) for k in range(12)})
    Q = pd.DataFrame({s: v * np.exp(rng.normal(0, 0.2, n)) for s, v in vol.items()}, index=idx)
    gap = (idx >= "2018-07-01") & (idx < "2018-07-15")
    C.loc[gap, "REUSEUSDT"] = np.nan
    start = pd.Timestamp(M1 + "-01", tz="UTC")
    miss = [start - pd.Timedelta(days=d) for d in (3, 9, 17, 25)]
    C.loc[miss, "THINUSDT"] = np.nan
    Q = Q.where(C.notna())
    return C, Q


def returns(C):
    lc = np.log(C)
    return lc - lc.shift(1)


EXPECT_M1 = {"BTCUSDT"} | {f"ALT{k:02d}USDT" for k in range(12)}
EXPECT_M2 = EXPECT_M1 | {"REUSEUSDT", "THINUSDT"}


def t_universe_rules(U):
    """Pegged, wrapped, leveraged (both signs), re-used and thin symbols are excluded; the distinct ones kept."""
    C, Q = universe_fixture()
    R = returns(C)
    _, a = U.month_universe(C, Q, R, M1)
    _, b = U.month_universe(C, Q, R, M2)
    return set(a) == EXPECT_M1 and set(b) == EXPECT_M2


def t_universe_pit(U):
    """Eligibility for month m is unchanged when every bar from m on is altered (jumps, deletions, volumes)."""
    C, Q = universe_fixture()
    start = pd.Timestamp(M1 + "-01", tz="UTC")
    C2, Q2 = C.copy(), Q.copy()
    later = C2.index >= start
    rng = np.random.default_rng(5)
    C2.loc[later] = C2.loc[later].values * np.exp(rng.normal(0, 0.5, C2.loc[later].shape))
    C2.loc[later, "STABLEUSDT"] = C2.loc[later, "STABLEUSDT"] * 10      # a jump at m: a look-ahead un-pegs it
    C2.loc[later, "THINUSDT"] = np.nan                                  # a deletion from m on
    Q2.loc[later] = Q2.loc[later].values[:, ::-1]
    Q2 = Q2.where(C2.notna())
    _, a = U.month_universe(C, Q, returns(C), M1)
    _, b = U.month_universe(C2, Q2, returns(C2), M1)
    return a == b and set(a) == EXPECT_M1


# ---------------------------------------------------------------- report

def main():
    check("universe rules (peg, duplicate both signs, reuse gap, coverage)", t_universe_rules, UV, [
        ("peg rule off", mutant("universe", "elif sd[s] < PEG * btc:", "elif sd[s] < 0 * btc:")),
        ("duplicate threshold off", mutant("universe", "corr[i, :i] >= RHO", "corr[i, :i] >= 2.0")),
        ("signed correlation (no abs)", mutant("universe", ".corr(min_periods=MIN_COMMON).abs().values",
                                                ".corr(min_periods=MIN_COMMON).values")),
        ("reuse gap ignored", mutant("universe", "big = np.where(gaps >= GAP_DAYS + 1)[0]",
                                     "big = np.where(gaps >= 10 ** 6)[0]")),
        ("coverage 20 of 30", mutant("universe", "TOP, PEG, RHO, GAP_DAYS, MIN_COMMON, MIN_ELIG = 30, 0.25, 0.97, 7, 40, 10\n"
                                     "HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 27, 60",
                                     "TOP, PEG, RHO, GAP_DAYS, MIN_COMMON, MIN_ELIG = 30, 0.25, 0.97, 7, 40, 10\n"
                                     "HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 20, 60")),
    ])
    check("universe point in time (bars from m on altered)", t_universe_pit, UV, [
        ("60-day window includes day m", mutant(
            "universe", "w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index < start)",
            "w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index <= start)")),
        ("30-day window includes day m", mutant(
            "universe", "w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index < start)",
            "w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index <= start)")),
    ])
    n_mut = sum(len(c) for _, _, c in LOG)
    n_caught = sum(sum(1 for _, x in c if x) for _, _, c in LOG)
    all_ok = all(ok for _, ok, _ in LOG) and n_caught == n_mut
    lines = ["# xa-2 contract tests (`research/xasset2/test_xasset2.py`)", "",
             "Each test runs on the real code, then on source mutations (planted faults) that it must catch.", "",
             "| test | real code | mutations caught |", "|---|---|---|"]
    for name, ok, caught in LOG:
        lines.append(f"| {name} | {'pass' if ok else 'FAIL'} | "
                     + "; ".join(f"{l}: {'caught' if c else 'MISSED'}" for l, c in caught) + " |")
    lines += ["", f"{len(LOG)} tests; {n_caught} of {n_mut} mutations caught.", "",
              "ALL PASS" if all_ok else "NOT ALL PASS"]
    os.makedirs(REP, exist_ok=True)
    with open(os.path.join(REP, "TESTS.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(lines[-1])
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
