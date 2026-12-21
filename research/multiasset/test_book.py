"""Contract tests for book.py (action plan, action 11), with planted faults.

    python3 -I -W ignore research/multiasset/test_book.py

1. Every test runs on book.py as written and must pass.
2. Each planted fault is a one-line change to book.py's source, loaded as a separate module; the tests must fail
   on it. The four faults the action plan names (a one-day look-ahead, a missed roll, a doubled cost, a flipped
   sign) must each be caught by the test written for it, not only by some test.
Exit 0 only if both hold. Tests use synthetic data with hand-computed answers; no market data.
"""
import sys, types
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = (HERE / "book.py").read_text()


def load(src, name):
    mod = types.ModuleType(name)
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


def days(n, start="2001-01-01"):
    return pd.bdate_range(start, periods=n)


def close(a, b, tol=1e-12):
    """Equal within tol; NaN equals NaN only where both are NaN."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    both = np.isnan(a) & np.isnan(b)
    return bool(a.shape == b.shape and np.all(both | (np.abs(a - b) <= tol)))


def one(B, ret, rf, tgt, kinds=None, cost=0.0, band=0.0, **kw):
    cols = list(ret.columns)
    kinds = kinds or {c: "funded" for c in cols}
    return B.run(ret, rf, tgt, kinds, {c: cost for c in cols}, {c: band for c in cols}, **kw)


# --------------------------------------------------------------------------------------------------------- the tests
def t_timing_hand(B):
    """Signal on day 3 (0-based); lag 1 fills at the close of day 4; the first P&L is day 5's return."""
    ix = days(8)
    ret = pd.DataFrame({"a": [0.01] * 8}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": [np.nan, np.nan, np.nan, 1.0, 1.0, 1.0, 1.0, 1.0]}, index=ix)
    b = one(B, ret, rf, tg, lag=1)
    h = b.holdings["a"]
    return (b.daily.index[0] == ix[4] and close(h.loc[ix[4]], 1.0) and close(b.daily.ret.loc[ix[4]], 0.0)
            and close(b.daily.ret.loc[ix[5]], 0.01))


def t_lookahead_invariance(B):
    """Changing returns after day d and targets after day d - lag must not change any book return up to day d."""
    rng = np.random.default_rng(1)
    ix = days(300)
    ret = pd.DataFrame(rng.normal(0, 0.01, (300, 3)), index=ix, columns=list("abc"))
    rf = pd.Series(0.0001, index=ix)
    tg = pd.DataFrame(rng.normal(0, 0.5, (300, 3)), index=ix, columns=list("abc"))
    ok = True
    for lag in (0, 1, 2):
        d = 150
        base = one(B, ret, rf, tg, cost=0.0005, lag=lag).daily.ret
        r2, t2 = ret.copy(), tg.copy()
        r2.iloc[d + 1:] = rng.normal(0, 0.05, r2.iloc[d + 1:].shape)
        t2.iloc[d - lag + 1:] = rng.normal(0, 2, t2.iloc[d - lag + 1:].shape)
        alt = one(B, r2, rf, t2, cost=0.0005, lag=lag).daily.ret
        ok = ok and close(base.loc[:ix[d]], alt.loc[:ix[d]], 1e-15)
    return ok


def t_cost_exact(B):
    """Two assets; costs 10 bp and 30 bp; trades from 0 to (0.5, -0.4) then to (0.2, 0.1)."""
    ix = days(4)
    ret = pd.DataFrame({"a": 0.0, "b": 0.0}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": [0.5, 0.5, 0.2, 0.2], "b": [-0.4, -0.4, 0.1, 0.1]}, index=ix)
    b = B.run(ret, rf, tg, {"a": "funded", "b": "funded"}, {"a": 0.001, "b": 0.003}, {"a": 0.0, "b": 0.0}, lag=0)
    c = b.daily.cost
    return close(c.iloc[0], 0.5 * 0.001 + 0.4 * 0.003) and close(c.iloc[1], 0.0) and \
        close(c.iloc[2], 0.3 * 0.001 + 0.5 * 0.003) and close(b.daily.ret.iloc[2], -c.iloc[2])


def t_sign(B):
    """Long 0.5 of an asset that rises 2%, short 0.5 of one that rises 1%, no rates: +1.0% - 0.5% = +0.5%."""
    ix = days(3)
    ret = pd.DataFrame({"a": [0.0, 0.02, 0.0], "b": [0.0, 0.01, 0.0]}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": [0.5] * 3, "b": [-0.5] * 3}, index=ix)
    b = one(B, ret, rf, tg, lag=0)
    return close(b.daily.ret.iloc[1], 0.005)


def t_financing(B):
    """1.3 funded long pays rf + 1% on 0.3; a funded short of 0.5 earns no rebate and pays its 2% fee; an excess
    instrument uses no cash."""
    ix = days(3)
    rf = pd.Series(0.0002, index=ix)
    z = pd.DataFrame({"a": 0.0}, index=ix)
    lev = B.run(z, rf, pd.DataFrame({"a": 1.3}, index=ix), {"a": "funded"}, {"a": 0.0}, {"a": 0.0}, lag=0)
    sh = B.run(z, rf, pd.DataFrame({"a": -0.5}, index=ix), {"a": "funded"}, {"a": 0.0}, {"a": 0.0}, lag=0,
               borrow_fee={"a": 0.02})
    fut = B.run(z, rf, pd.DataFrame({"a": 3.0}, index=ix), {"a": "excess"}, {"a": 0.0}, {"a": 0.0}, lag=0)
    return (close(lev.daily.ret.iloc[1], -0.3 * (0.0002 + 0.01 / 252))
            and close(sh.daily.ret.iloc[1], 0.0002 - 0.5 * 0.02 / 252)
            and close(fut.daily.ret.iloc[1], 0.0002))


def t_monthly_rates(B):
    """Monthly rows: a 1.3 long pays (rf + 1%/12) on 0.3; a 0.5 short pays 2%/12; vol annualises with sqrt(12)."""
    ix = pd.date_range("2001-01-31", periods=3, freq="ME")
    rf = pd.Series(0.004, index=ix)
    z = pd.DataFrame({"a": 0.0}, index=ix)
    lev = B.run(z, rf, pd.DataFrame({"a": 1.3}, index=ix), {"a": "funded"}, {"a": 0.0}, {"a": 0.0}, lag=0,
                periods_per_year=12)
    sh = B.run(z, rf, pd.DataFrame({"a": -0.5}, index=ix), {"a": "funded"}, {"a": 0.0}, {"a": 0.0}, lag=0,
               periods_per_year=12, borrow_fee={"a": 0.02})
    r = pd.DataFrame({"a": [0.03, -0.03] * 30}, index=pd.date_range("2001-01-31", periods=60, freq="ME"))
    v = B.ewma_vol(r, com=12, min_periods=12, periods_per_year=12)
    return (close(lev.daily.ret.iloc[1], -0.3 * (0.004 + 0.01 / 12))
            and close(sh.daily.ret.iloc[1], 0.004 - 0.5 * 0.02 / 12)
            and close(v.iloc[-1, 0], 0.03 * 12 ** 0.5))


def t_drift(B):
    """50/50 book; +10% and -10% in one day; no rates: weights drift to 0.55 and 0.45 before any trade."""
    ix = days(3)
    ret = pd.DataFrame({"a": [0.0, 0.10, 0.0], "b": [0.0, -0.10, 0.0]}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": [0.5, np.nan, np.nan], "b": [0.5, np.nan, np.nan]}, index=ix)
    b = one(B, ret, rf, tg, lag=0)
    return close(b.holdings.iloc[1].to_numpy(), [0.55, 0.45])


def t_band(B):
    """Targets wander within a 0.05 band around the first fill: no trade after it; a 0.06 move trades."""
    ix = days(5)
    ret = pd.DataFrame({"a": 0.0}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": [0.50, 0.54, 0.46, 0.53, 0.56]}, index=ix)
    b = one(B, ret, rf, tg, lag=0, band=0.05)
    return close(b.daily.turnover.to_numpy(), [0.5, 0, 0, 0, 0.06])


def t_monthly(B):
    """Monthly rebalance: with lag 1 fills come the session after each month's last session; with lag 0 at it.
    The final, partial month (to 2001-04-10) does not trade."""
    ix = pd.bdate_range("2001-01-01", "2001-04-10")
    ret = pd.DataFrame({"a": 0.0}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": np.arange(len(ix), dtype=float) / 100}, index=ix)
    b = one(B, ret, rf, tg, lag=1, rebalance="monthly")
    fills = list(b.daily.index[b.daily.turnover > 0].strftime("%Y-%m-%d"))
    b0 = one(B, ret, rf, tg, lag=0, rebalance="monthly")
    fills0 = list(b0.daily.index[b0.daily.turnover > 0].strftime("%Y-%m-%d"))
    return (fills == ["2001-02-01", "2001-03-01", "2001-04-02"]
            and fills0 == ["2001-01-31", "2001-02-28", "2001-03-30"])


def t_gross_cap(B):
    """Targets (1.5, -1.5) with a 1.9 cap scale to (0.95, -0.95)."""
    ix = days(2)
    ret = pd.DataFrame({"a": 0.0, "b": 0.0}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": 1.5, "b": -1.5}, index=ix)
    b = one(B, ret, rf, tg, lag=0, max_gross=1.9)
    return close(b.holdings.iloc[0].to_numpy(), [0.95, -0.95])


def t_ewma_past_only(B):
    """The volatility estimate up to day d must not change when later returns change."""
    rng = np.random.default_rng(2)
    ix = days(400)
    r = pd.DataFrame({"a": rng.normal(0, 0.01, 400)}, index=ix)
    v1 = B.ewma_vol(r)
    r2 = r.copy()
    r2.iloc[201:] *= 5
    v2 = B.ewma_vol(r2)
    return close(v1.iloc[:201], v2.iloc[:201], 1e-15) and np.isnan(v1.iloc[58, 0]) and np.isfinite(v1.iloc[59, 0])


def _futures():
    ix = days(6)
    # contract F1 trades at 100 until day 3, F2 at 102 throughout: a 2% contango, no price change within a contract
    px = pd.DataFrame({"F1": [100.0, 100, 100, 100, np.nan, np.nan], "F2": [102.0] * 6}, index=ix)
    return ix, px


def t_roll_no_splice(B):
    """Rolling from F1 to F2 at the close of day 2: every daily return is 0, not +2% on the roll."""
    ix, px = _futures()
    held = pd.Series(["F1", "F1", "F2", "F2", "F2", "F2"], index=ix)
    r = B.held_contract_returns(px, held)
    return close(r.iloc[1:].to_numpy(), np.zeros(5))


def t_roll_missed(B):
    """Holding F1 after its last price (a missed roll) is an input defect."""
    ix, px = _futures()
    held = pd.Series(["F1", "F1", "F1", "F1", "F1", "F2"], index=ix)
    try:
        B.held_contract_returns(px, held)
    except B.InputDefect:
        return True
    return False


def t_contracts(B):
    """Input contracts: missing rf, a partly missing target, a missing return on a held asset, one cost for all."""
    ix = days(5)
    ret = pd.DataFrame({"a": 0.01, "b": 0.01}, index=ix)
    rf = pd.Series(0.0, index=ix)
    tg = pd.DataFrame({"a": 0.5, "b": 0.5}, index=ix)
    k = {"a": "funded", "b": "funded"}
    cz = {"a": 0.0, "b": 0.0}
    cases = [
        lambda: B.run(ret, rf.iloc[:-1], tg, k, cz, cz),
        lambda: B.run(ret, rf, tg.assign(b=[0.5, np.nan, 0.5, 0.5, 0.5]), k, cz, cz, lag=0),
        lambda: B.run(ret.assign(a=[0.01, 0.01, np.nan, 0.01, 0.01]), rf, tg, k, cz, cz, lag=0),
        lambda: B.run(ret, rf, tg, k, 0.001, cz),
    ]
    caught = 0
    for f in cases:
        try:
            f()
        except B.InputDefect:
            caught += 1
    return caught == len(cases)


TESTS = {f.__name__: f for f in (t_timing_hand, t_lookahead_invariance, t_cost_exact, t_sign, t_financing, t_monthly_rates, t_drift,
                                  t_band, t_monthly, t_gross_cap, t_ewma_past_only, t_roll_no_splice, t_roll_missed,
                                  t_contracts)}

# ----------------------------------------------------------------------------------------------------- planted faults
# (name, original line, faulty line, the test that must catch it; None = any test)
FAULTS = [
    ("one-day look-ahead in the fill", "s = t - lag\n", "s = t - lag + 1\n", "t_lookahead_invariance"),
    ("missed roll: returns spliced across contracts",
     "p0, p1 = px[cid].iloc[i - 1], px[cid].iloc[i]",
     "p0, p1 = px[cid].iloc[i - 1], px[held.iloc[i]].iloc[i]", "t_roll_no_splice"),
    ("doubled cost", "cst = float(np.sum(c * dlt))", "cst = float(np.sum(2 * c * dlt))", "t_cost_exact"),
    ("flipped sign", "pnl = float(np.sum(h * r))", "pnl = float(np.sum(-h * r))", "t_sign"),
    ("look-ahead in the volatility estimate", "(returns ** 2).ewm(", "(returns.shift(-1) ** 2).ewm(", None),
    ("missed roll not flagged", "if not (np.isfinite(p0) and np.isfinite(p1)) or p0 <= 0:",
     "if False:", None),
    ("no drift between fills", "h = h * (1.0 + r) / (1.0 + gross_ret)", "h = h", None),
    ("borrowing at rf only", "cash * (rfa[t] + borrow_spread / ppy)", "cash * rfa[t]", None),
    ("short proceeds earn rf", "fin += short_funded * rebate * rfa[t]", "fin += short_funded * rfa[t]", None),
    ("no borrow fee", "borrow = np.sum(np.maximum(-h, 0.0) * fee) / ppy", "borrow = 0.0", None),
    ("band ignored", "move = np.abs(goal - h) > b", "move = np.abs(goal - h) >= 0", None),
    ("excess instrument uses cash", 'funded = np.array([kinds[a] == "funded" for a in assets])',
     "funded = np.array([True for a in assets])", None),
    ("partial last period trades", "last[-1] = False", "last[-1] = True", None),
    ("gross cap ignored", "if max_gross is not None and g > max_gross:", "if False:", None),
    ("missing return on a held asset ignored", "if np.isnan(r[live]).any():", "if False:", None),
    ("annual rates divided by 252 whatever the row frequency", "fin = cash * rfa[t] if cash >= 0 else cash * (rfa[t] + borrow_spread / ppy)",
     "fin = cash * rfa[t] if cash >= 0 else cash * (rfa[t] + borrow_spread / DAYS)", "t_monthly_rates"),
    ("volatility annualised with 252 for monthly rows", "mean() * periods_per_year)", "mean() * DAYS)", "t_monthly_rates"),
    ("cost not deducted", "out[t] = [gross_ret - cst,", "out[t] = [gross_ret,", None),
]


def run_tests(B):
    res = {}
    for name, f in TESTS.items():
        try:
            res[name] = bool(f(B))
        except Exception as e:  # a crash is a failure of that test
            res[name] = False
            res[name + "_error"] = f"{type(e).__name__}: {e}"
    return res


def main():
    bad = 0
    clean = run_tests(load(SRC, "book_clean"))
    for name in TESTS:
        ok = clean[name]
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} clean: {name}" + ("" if ok else f"  {clean.get(name + '_error', '')}"))
    for label, old, new, must in FAULTS:
        if SRC.count(old) != 1:
            print(f"FAIL fault '{label}': its line occurs {SRC.count(old)} times in book.py")
            bad += 1
            continue
        res = run_tests(load(SRC.replace(old, new), "book_fault"))
        failed = [n for n in TESTS if not res[n]]
        good = bool(failed) and (must is None or must in failed)
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} fault '{label}': caught by {failed if failed else 'nothing'}"
              + ("" if must is None or must in failed else f"; {must} did not catch it"))
    print(f"{len(TESTS)} tests on the clean engine, {len(FAULTS)} planted faults:",
          "all tests pass and every fault is caught" if not bad else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
