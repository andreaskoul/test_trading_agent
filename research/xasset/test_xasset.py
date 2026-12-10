"""xa-1 §8 contract tests, each with planted faults (source mutations) that it must catch.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/test_xasset.py

Writes reports/research/xasset/TESTS.md. Exit 0 only if every test passes on the real code and every mutation makes
its test fail.
"""
import importlib.util
import os
import sys
import types

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evalx as EV  # noqa: E402
import panel as PN  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset")
LOG = []
HISTORY = ("History (2026-12-10): the first run caught 8 of 10 mutations. The look-ahead fill was missed because the "
           "decision hour had no missing bar, and the universe look-ahead was missed because one extra day barely moves a "
           "30-day median. The tests were strengthened (decision hour inside an exchange outage; a perturbation that "
           "flips every zero-return share), not the code under test. The news-array test was added later the same day, with the "
           "guard it tests, before the dry run.")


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


# ---------------------------------------------------------------- fixtures

_FIX = {}


def fixture():
    if not _FIX:
        A, hours, syms, first = PN.load_hourly(pd.Timestamp("2021-12-31 23:59:59", tz="UTC"))
        T0 = 6000                                  # 2019-07-01 .. 2020-03-08
        A = {c: v[:T0].copy() for c, v in A.items()}
        hours = hours[:T0]
        rng = np.random.default_rng(1)
        N = len(syms)
        news = {"n_inf": rng.poisson(0.2, (T0, N)).astype(float), "n_all": rng.poisson(0.6, (T0, N)).astype(float),
                "m_inf": rng.poisson(3, T0).astype(float), "m_emb": rng.normal(size=(T0, 16))}
        _FIX.update(A=A, hours=hours, syms=syms, first=first, news=news)
    return _FIX


def perturb(A, news, k0, seed=7):
    """Alter every hour after grid hour k0 (i.e. every bar with open_time >= t_k0)."""
    rng = np.random.default_rng(seed)
    A2 = {c: v.copy() for c, v in A.items()}
    n2 = {c: v.copy() for c, v in news.items()}
    sl = slice(k0 + 1, None)
    A2["close"][sl] *= np.exp(rng.normal(0, 0.05, A2["close"][sl].shape))
    for c in ("rv", "rv_down", "qvol", "trades", "taker"):
        A2[c][sl] *= rng.uniform(0.2, 5.0, A2[c][sl].shape)
    A2["minutes"][sl] = rng.integers(0, 61, A2["minutes"][sl].shape)
    A2["n_ret"][sl] = np.minimum(A2["n_ret"][sl], A2["minutes"][sl])
    for c in n2:
        n2[c][sl] = rng.uniform(0, 9, n2[c][sl].shape)
    return A2, n2


def same(a, b):
    return np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True)


# ---------------------------------------------------------------- tests

def outage_hour(A, lo=5000):
    """First grid hour >= lo where some symbol has no bars but has bars in the hours before and after: a decision
    there depends on how missing closes are filled, so a fill that looks ahead must change its features."""
    m = A["minutes"]
    c = (m[lo:-1] == 0) & (m[lo - 1:-2] > 0) & (m[lo + 1:] > 0)
    return lo + int(np.argmax(c.any(1)))


def t_future(P):
    F = fixture()
    k0 = outage_hour(F["A"])
    e1, _ = P.universe(F["A"], F["hours"], F["syms"], F["first"])
    f1 = P.features(F["A"], F["hours"], F["syms"], e1, F["news"])
    A2, n2 = perturb(F["A"], F["news"], k0)
    e2, _ = P.universe(A2, F["hours"], F["syms"], F["first"])
    f2 = P.features(A2, F["hours"], F["syms"], e2, n2)
    s = slice(0, k0 + 1)
    ok = same(e1[s], e2[s]) and same(f1["X"][s], f2["X"][s]) and same(f1["feat_ok"][s], f2["feat_ok"][s]) \
        and same(f1["S"][s], f2["S"][s]) and same(f1["M"][s], f2["M"][s]) and same(f1["sig30"][s], f2["sig30"][s])
    changed = not same(f1["X"][k0 + 30:], f2["X"][k0 + 30:])            # the perturbation is not a no-op
    return bool(ok and changed)


def t_universe(P):
    F = fixture()
    hours = F["hours"]
    ms = pd.Timestamp("2020-03-01", tz="UTC")
    k_ms = hours.searchsorted(ms)                    # first hour of the month
    e1, t1 = P.universe(F["A"], hours, F["syms"], F["first"])
    rng = np.random.default_rng(3)
    A2 = {c: v.copy() for c, v in F["A"].items()}
    A2["qvol"][k_ms:] *= rng.uniform(0.01, 100.0, A2["qvol"][k_ms:].shape)
    A2["n_ret"][k_ms:] *= 1000.0                     # any look-ahead makes every zero share > 0.5
    A2["n_zero"][k_ms:] = A2["n_ret"][k_ms:]
    e2, t2 = P.universe(A2, hours, F["syms"], F["first"])
    return t1["2020-03"] == t2["2020-03"] and t1["2020-02"] == t2["2020-02"]


def t_targets(P):
    F = fixture()
    e, _ = P.universe(F["A"], F["hours"], F["syms"], F["first"])
    f = P.features(F["A"], F["hours"], F["syms"], e, F["news"])
    H, k0 = 4, 5000
    tg = P.targets(F["A"], F["hours"], f, e, H, pd.Timestamp("2021-12-31 23:59:59", tz="UTC"))
    j = 0                                            # BTC
    want = f["lc"][k0 + H, j] - f["lc"][k0, j]
    rv_want = F["A"]["rv"][k0 + 1:k0 + H + 1, j].sum() * 60 * H / F["A"]["n_ret"][k0 + 1:k0 + H + 1, j].sum()
    A2 = {c: v.copy() for c, v in F["A"].items()}
    A2["rv"][k0 + H + 1:] *= 7.0                     # beyond the target window
    tg2 = P.targets(A2, F["hours"], f, e, H, pd.Timestamp("2021-12-31 23:59:59", tz="UTC"))
    return bool(np.isclose(tg["R"][k0, j], want) and np.isclose(tg["RV"][k0, j], rv_want)
                and np.isclose(tg2["RV"][k0, j], tg["RV"][k0, j]))


def t_purge(E):
    dec = pd.date_range("2021-01-01", "2021-03-01", freq="h", tz="UTC")
    tau = pd.Timestamp("2021-02-01", tz="UTC")
    tr = E.train_mask(dec, tau, pd.Timestamp("2021-01-01", tz="UTC"))
    last = dec[tr].max()
    fit, stop = E.es_split(dec[tr])
    gap = dec[tr][stop].min() - dec[tr][fit].max()
    return bool(last + pd.Timedelta("24h") <= tau and gap >= pd.Timedelta("24h"))


def t_book(E):
    """Hand-computed path: 10 coins, quintile 2. Period 1: longs {0,1}, shorts {8,9}. Period 2: coin 1 drops to rank
    3 (above the median, kept), coin 0 to rank 7 (dropped); new top 2 {2,3}; shorts unchanged."""
    coins = np.arange(10)
    p1 = -np.arange(10.0)                            # rank = coin id
    p2 = -np.array([7, 3, 0, 1, 2, 4, 5, 6, 8, 9.0])
    r = np.full(10, 0.01)
    b = E.ls_book([(0, coins, p1, r), (1, coins, p2, r)], 0.001)
    # period 1: from flat: |w| = 4 x 0.5 = 2 -> cost 0.002; period 2: longs {1,2,3} at 1/3: coin 0 0.5->0 (0.5),
    # coin 1 0.5->1/3 (1/6), coins 2,3 0->1/3 (2/3) => 4/3; shorts unchanged
    return bool(np.isclose(b["turnover"].iloc[0], 2.0) and np.isclose(b["cost"].iloc[0], 0.002)
                and np.isclose(b["turnover"].iloc[1], 4 / 3) and b["n_long"].iloc[1] == 3)


def t_stats(E):
    x = np.array([1.0, -1.0, 2.0, 0.0, 3.0, -2.0, 1.0, 0.5])
    n, m = len(x), x.mean()
    e = x - m
    g0, g1 = e @ e / n, e[1:] @ e[:-1] / n
    se_want = np.sqrt((g0 + 2 * 0.5 * g1) / n)
    r = E.nw(x, 1)
    h = E.holm([0.01, 0.04, 0.03, 0.005])
    return bool(np.isclose(r["se"], se_want) and np.allclose(h, [0.03, 0.06, 0.06, 0.02])
                and np.isclose(E.qlike(2.0, 1.0), 1 - np.log(2.0)))


def t_news(N):
    """Arrays frozen at first use (CLAUDE.md rule 4): on the real 2020-21 news file, longer clean arrays pass; a changed
    informative count, a changed embedding sum and a reordered coin list are each refused."""
    import shutil
    import tempfile
    src = os.path.join(PN.XDIR, "news_20211231.npz")
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(src, tmp)
        N.XDIR = tmp
        z = np.load(src)
        h0 = pd.to_datetime(z["hours"], utc=True)
        hours = pd.date_range(h0[0], h0[-1] + pd.Timedelta("72h"), freq="h")
        ext = len(hours) - len(h0)
        pad = lambda a: np.concatenate([a, np.ones((ext,) + a.shape[1:], a.dtype)])
        base = dict(n_inf=pad(z["n_inf"]), n_all=pad(z["n_all"]), m_inf=pad(z["m_inf"]),
                    m_emb=pad(z["m_emb"].astype(np.float64)))
        codes = list(z["coins"])
        out = os.path.join(tmp, "news_20241231.npz")

        def refused(arr, c):
            try:
                N.frozen_overlap(out, hours, c, **arr)
                return False
            except SystemExit:
                return True

        b1 = {k: v.copy() for k, v in base.items()}
        b1["n_inf"][100, 3] += 1
        b2 = {k: v.copy() for k, v in base.items()}
        b2["m_emb"][5000, 2] += 0.01
        return bool(not refused(base, codes) and refused(b1, codes) and refused(b2, codes)
                    and refused(base, codes[::-1]))
    finally:
        shutil.rmtree(tmp)


def main():
    import news as NW
    check("news arrays frozen at first use", t_news, NW, [
        ("informative counts not compared", mutant("news", '(("n_inf", n_inf), ("n_all", n_all), ("m_inf", m_inf))',
                                                   '(("n_all", n_all), ("m_inf", m_inf))')),
        ("embedding sums not compared", mutant("news", "if any(diff.values()) or emb > 1e-4:", "if any(diff.values()):")),
        ("coin order not checked", mutant("news", 'if (i < 0).any() or list(z["coins"]) != list(codes):',
                                          "if (i < 0).any():")),
    ])
    check("future invariance (features, universe rows, state, context)", t_future, PN, [
        ("close forward-filled from the future (bfill)", mutant("panel", "return df.ffill(limit=limit).to_numpy()",
                                                                "return df.bfill(limit=limit).to_numpy()")),
        ("window sums reach one hour ahead", mutant("panel", "out[w - 1:] = np.where(cn[w:] - cn[:-w] > 0, np.nan, c[w:] - c[:-w])",
                                                    "out[w - 1:-1] = np.where(cn[w + 1:] - cn[1:-w] > 0, np.nan, c[w + 1:] - c[1:-w])")),
    ])
    check("universe is point in time", t_universe, PN, [
        ("look-back includes the month's first day", mutant("panel", 'hours.searchsorted(ms - pd.Timedelta("30D")), hours.searchsorted(ms)',
                                                             'hours.searchsorted(ms - pd.Timedelta("29D")), hours.searchsorted(ms + pd.Timedelta("1D"))')),
    ])
    check("targets use hours k+1..k+H only", t_targets, PN, [
        ("variance window one hour too long", mutant("panel", "fwd = lambda x: np.concatenate([wsum(x, H)[H:], np.full((H,) + x.shape[1:], np.nan)])",
                                                     "fwd = lambda x: np.concatenate([wsum(x, H + 1)[H + 1:], np.full((H + 1,) + x.shape[1:], np.nan)])")),
    ])
    check("purge: training targets end before the forecast", t_purge, EV, [
        ("no purge", mutant("evalx", "return (dec >= start) & (dec <= tau - PURGE)", "return (dec >= start) & (dec < tau)")),
        ("no gap before the early-stopping span", mutant("evalx", "return dec_train <= t_s - PURGE, dec_train >= t_s",
                                                         "return dec_train < t_s, dec_train >= t_s")),
    ])
    check("book: turnover, cost and hysteresis", t_book, EV, [
        ("no hysteresis", mutant("evalx", "keep_l = {c for c in longs if c in pos and pos[c] < n / 2}", "keep_l = set()")),
        ("cost on half the turnover", mutant("evalx", 'df["cost"] = cost * df["turnover"]', 'df["cost"] = cost * df["turnover"] / 2')),
    ])
    check("Newey-West, Holm and QLIKE reference values", t_stats, EV, [
        ("Holm without the running maximum", mutant("evalx", "run = max(run, min(1.0, (m - i) * p[j]))", "run = min(1.0, (m - i) * p[j])")),
        ("Newey-West without the Bartlett weight", mutant("evalx", "v += 2.0 * (1.0 - l / (lag + 1.0)) * (e[l:] @ e[:-l]) / n",
                                                          "v += 2.0 * (e[l:] @ e[:-l]) / n")),
    ])
    n_mut = sum(len(c) for _, _, c in LOG)
    n_caught = sum(x for _, _, c in LOG for _, x in c)
    all_ok = all(ok for _, ok, _ in LOG) and n_caught == n_mut
    L = ["# xa-1 contract tests", "", "Written by `research/xasset/test_xasset.py`. Each test runs on the real code and "
         "on source mutations (planted faults) that it must catch.", "",
         "| test | real code | planted fault | caught |", "|---|---|---|---|"]
    for name, ok, caught in LOG:
        for i, (label, c) in enumerate(caught):
            L.append(f"| {name if i == 0 else ''} | {('pass' if ok else 'FAIL') if i == 0 else ''} | {label} | "
                     f"{'yes' if c else 'NO'} |")
    L += ["", f"Tests passing: {sum(ok for _, ok, _ in LOG)} of {len(LOG)}. Mutations caught: {n_caught} of {n_mut}.",
          "", "Result: " + ("ALL PASS" if all_ok else "FAILED"), "", HISTORY]
    os.makedirs(REP, exist_ok=True)
    open(os.path.join(REP, "TESTS.md"), "w").write("\n".join(L) + "\n")
    print("ALL PASS" if all_ok else "FAILED")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
