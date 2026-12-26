"""Contract tests for read_m1.py with planted faults (PREREG_M1 section 13, item 6). Synthetic panels only: no market
return of the window is read here.

    python3 -I -W ignore research/multiasset/test_read.py <scratch folder>

Each named fault is a code mutation of read_m1.py that the named test must catch. The three faults the
pre-registration names: a look-ahead in the signal, a splice in the wrong month (the read refuses a panel whose
splice months differ from data_m1.json, and bills a month off), and a placebo that uses the market's own score.
"""
import json
import math
import shutil
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = (HERE / "read_m1.py").read_text()
sys.path.insert(0, str(HERE))
import data_m1  # noqa: E402

MONTHS = data_m1.months_between("1975-01", "2026-11")
START = {"CA": "1977-01", "GOLD": "2005-02"}
SD = {"equity": 0.045, "bond": 0.02, "currency": 0.03, "commodity": 0.045}


def load(src, name):
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / "read_m1.py")
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


def synth(kind, seed=7):
    """A 14-market panel shaped like M-1's. kind 'iid': independent noise. kind 'trend': each market's excess return
    keeps a sign for 18-40 months (its own period and phase) plus noise, so a trend book earns and a book that
    trades another market's timing does not."""
    rng = np.random.default_rng(seed)
    rf = {m: 0.003 + 0.002 * math.sin(i / 40) for i, m in enumerate(MONTHS)}
    r = {}
    mk = [m[0] for m in data_m1.MARKETS]
    cls = {m[0]: m[1] for m in data_m1.MARKETS}
    for j, name in enumerate(mk):
        first = START.get(name, "1975-01")
        sd = SD[cls[name]]
        period, phase = 18 + 2 * j, 5 * j
        r[name] = {}
        for i, m in enumerate(MONTHS):
            if m < first:
                continue
            drift = 0.0 if kind == "iid" else 0.6 * sd * (1 if ((i + phase) // period) % 2 == 0 else -1)
            r[name][m] = rf[m] + drift + rng.normal(0, sd)
    return r, rf


CACHE = {}


def panel(D, kind="iid"):
    key = (id(D), kind)
    if key not in CACHE:
        r, rf = synth(kind)
        R, RF = D.frame(MONTHS, r, rf)
        X = D.excess(R, RF)
        S, V = D.scores(X), D.vols(X)
        W = D.weights(S, V)
        CACHE[key] = (r, rf, R, RF, X, S, V, W)
    return CACHE[key]


def synth_rates():
    """S12 inputs shaped like data_m1.load_rates(): US month-end and month-mean 3-month rates that differ, a 10-year
    rate, and five foreign rates with the real start and end months plus planted holes (AUD 1990-05/06, CAD
    1995-01..04) for the t-2 / t-3 rule."""
    rates = {"us3m_end": {}, "us3m_avg": {}, "us10y_end": {}}
    span = {"JPY": ("2002-04", "2026-09"), "GBP": ("1957-01", "2026-01"), "CHF": ("1999-07", "2026-10"),
            "CAD": ("1956-01", "2026-10"), "AUD": ("1968-01", "2026-10")}
    holes = {"AUD": {"1990-05", "1990-06"}, "CAD": {"1995-01", "1995-02", "1995-03", "1995-04"}}
    for c in span:
        rates[c] = {}
    for i, m in enumerate(MONTHS):
        rates["us3m_end"][m] = 5 + 3 * math.sin(i / 17)
        rates["us3m_avg"][m] = rates["us3m_end"][m] + 0.8 * math.sin(i / 5)
        rates["us10y_end"][m] = 6 + 2.5 * math.sin(i / 23 + 1)
        for j, c in enumerate(span):
            if span[c][0] <= m <= span[c][1] and m not in holes.get(c, ()):
                rates[c][m] = 5 + 3 * math.sin(i / (11 + 3 * j) + j)
    return rates


def prev(m):
    y, k = int(m[:4]), int(m[5:])
    return f"{y - 1}-12" if k == 1 else f"{y}-{k - 1:02d}"


def carry_hand(rates):
    """S12 scores written out from PREREG section 11, independently of read_m1."""
    out = {}
    for m in MONTHS:
        row = {n: float("nan") for n in [x[0] for x in data_m1.MARKETS]}
        row["UST10"] = float(np.sign(rates["us10y_end"][m] - rates["us3m_end"][m]))
        for c in ("JPY", "GBP", "CHF", "CAD", "AUD"):
            q = m
            for _ in range(3):
                q = prev(q)
                if q in rates[c] and q in rates["us3m_avg"]:
                    row[c] = float(np.sign(rates[c][q] - rates["us3m_avg"][q]))
                    break
        out[ts(m)] = row
    return pd.DataFrame(out).T


def ts(m):
    return pd.Timestamp(m + "-01") + pd.offsets.MonthEnd(0)


COST = {e: 0.0002 for e in [m[2] for m in data_m1.MARKETS]} | {e: 0.0005 for e in ("FXY", "FXB", "FXF", "FXC", "FXA")}


# -------------------------------------------------------------------------------------------------------------- tests
def t_signal_hand(D):
    """Score of three markets at three months, by hand from the raw synthetic returns and bills (same month)."""
    r, rf, R, RF, X, S, V, W = panel(D)
    ok = True
    for name, m in [("JP", "1980-06"), ("CA", "1977-12"), ("GBP", "2001-03")]:
        i = MONTHS.index(m)
        xs = [r[name][MONTHS[j]] - rf[MONTHS[j]] for j in range(i - 11, i + 1)]
        sg = lambda v: (v > 0) - (v < 0)  # noqa: E731
        want = (sg(xs[-1]) + sg(sum(xs[-3:])) + sg(sum(xs))) / 3
        ok &= abs(S.at[ts(m), name] - want) < 1e-12
        ok &= abs(X.at[ts(m), name] - (r[name][m] - rf[m])) < 1e-15
    return bool(ok)


def t_lookahead(D):
    """Changing every return after 1990-06 changes no score, volatility, target or book return through 1990-06."""
    r, rf, R, RF, X, S, V, W = panel(D)
    R2 = R.copy()
    R2.loc[ts("1990-07"):] = R2.loc[ts("1990-07"):] * -3 + 0.01
    X2 = D.excess(R2, RF)
    S2, V2 = D.scores(X2), D.vols(X2)
    W2 = D.weights(S2, V2)
    cut = ts("1990-06")
    same = lambda a, b: bool(((a.loc[:cut] - b.loc[:cut]).abs().fillna(0) < 1e-15).all().all()  # noqa: E731
                             and (a.loc[:cut].isna() == b.loc[:cut].isna()).all().all())
    b1 = D.run_book(R, RF, W, COST).daily["ret"].loc[:cut]
    b2 = D.run_book(R2, RF, W2, COST).daily["ret"].loc[:cut]
    return same(S, S2) and same(V, V2) and same(W, W2) and bool((b1 - b2).abs().max() < 1e-15)


def ewma_vol_hand(xs, com=12):
    a = 1 / (1 + com)
    w = [(1 - a) ** i for i in range(len(xs))]
    return math.sqrt(12 * sum(wi * x * x for wi, x in zip(w, reversed(xs))) / sum(w))


def t_weights_hand(D):
    """Targets at 1990-06 and 2010-06 from the registered formula, with the volatility computed by hand."""
    r, rf, R, RF, X, S, V, W = panel(D)
    rho = {"equity": 0.37, "bond": 0.38, "currency": 0.10, "commodity": 0.07}
    cls = {m[0]: m[1] for m in data_m1.MARKETS}
    ok = True
    for m in ("1990-06", "2010-06"):
        i = MONTHS.index(m)
        present = [n for n in r if sum(1 for x in MONTHS[:i + 1] if x in r[n]) >= 12]
        classes = sorted({cls[n] for n in present})
        C = len(classes)
        scale = 0.015 / math.sqrt(C + C * (C - 1) * 0.14)
        for n in r:
            if n not in present:
                ok &= W.at[ts(m), n] == 0.0
                continue
            k = sum(1 for p in present if cls[p] == cls[n])
            rc = 1 / math.sqrt(k * (1 + (k - 1) * rho[cls[n]]))
            xs = [r[n][x] - rf[x] for x in MONTHS[:i + 1] if x in r[n]]
            want = S.at[ts(m), n] * scale * rc / ewma_vol_hand(xs)
            ok &= abs(W.at[ts(m), n] - want) < 1e-12
    return bool(ok)


def t_entry(D):
    """Canada (first return 1977-01) first has a target at 1977-12; gold (2005-02) at 2006-01; the book starts at
    1975-12. The same entry holds for a single lookback (S2)."""
    r, rf, R, RF, X, S, V, W = panel(D)
    first = lambda n: str(W[n][W[n].fillna(0) != 0].index[0].date())[:7]  # noqa: E731
    s1 = D.scores(X, (1,))        # S2's 1-month lookback alone still waits for 12 months of history
    return (first("CA") == "1977-12" and first("GOLD") == "2006-01" and first("US") == "1975-12"
            and bool(W.loc[:ts("1975-11")].isna().all().all())
            and str(s1["CA"].dropna().index[0].date())[:7] == "1977-12")


def t_book_month_hand(D):
    """Lag 0: the book's return before costs in month t is the targets set at t-1 times month t's returns, plus
    bills on cash, less the borrow fee on shorts."""
    r, rf, R, RF, X, S, V, W = panel(D)
    bk = D.run_book(R, RF, W, COST)
    ok = True
    for m in ("1980-06", "1999-01", "2015-09"):
        t, p = ts(m), ts(MONTHS[MONTHS.index(m) - 1])
        w = W.loc[p].fillna(0.0)
        rr = R.loc[t].fillna(0.0)
        want = float((w * rr).sum() + (1 - w.clip(lower=0).sum()) * RF[t] - (-w.clip(upper=0)).sum() * 0.005 / 12)
        ok &= abs(bk.daily.at[t, "ret_before_cost"] - want) < 1e-12
    return bool(ok)


def t_placebo_cross(D):
    """Placebo k: market i trades the score of market i + k (mod 14), sized by its own volatility and budget."""
    r, rf, R, RF, X, S, V, W = panel(D)
    names = list(S.columns)
    ok = True
    for k in (1, 5, 13):
        P = D.placebo_scores(S, k)
        for i, n in enumerate(names):
            ok &= bool(((P[n] - S[names[(i + k) % 14]]).abs().fillna(0) == 0).all())
            ok &= bool((P[n].isna() == S[names[(i + k) % 14]].isna()).all())
    present = S.notna() & V.notna()
    Wp = D.weights(D.placebo_scores(S, 1), V, present)
    t = ts("1990-06")
    for i, n in enumerate(names):
        partner = S.at[t, names[(i + 1) % 14]]
        if present.at[t, n] and W.at[t, n] != 0:
            want = (0.0 if not np.isfinite(partner) else W.at[t, n] / S.at[t, n] * partner) if S.at[t, n] else None
            if want is not None:
                ok &= abs(Wp.at[t, n] - want) < 1e-12
    return bool(ok)


def t_placebo_destroys_timing(D):
    """On the trend panel the book beats both placebos by a wide margin, and each placebo earns little."""
    r, rf, R, RF, X, S, V, W = panel(D, "trend")
    x = D.net_excess(D.run_book(R, RF, W, COST), RF)
    present = S.notna() & V.notna() & (V > 0)
    ok = x.mean() > 0.0005
    for make in (D.placebo_scores, D.own_time_scores):
        pl = pd.concat([D.net_excess(D.run_book(R, RF, D.weights(make(S, k), V, present), COST), RF)
                        for k in range(1, 14)], axis=1).mean(axis=1)
        ok &= x.mean() - pl.mean() > 0.0004 and abs(pl.mean()) < x.mean() / 3
    return bool(ok)


def t_placebo_own(D):
    """Own-time placebo (section 6, 2026-12-26), written out by hand: at market m's j-th scored month, placebo k
    holds m's score from scored month (j - floor(k n / 14)) mod n. Each market keeps its own scores (so its long
    bias) and its own months. A span whose last shift leaves under 13 months forward is refused: n = 150 and n = 168
    (12 forward); n = 182 (13 forward, 13 back) passes. The back limit (12) cannot fail on its own: with K = 14 the
    last shift leaves ceil(n/14) months forward and the first goes floor(n/14) back, so 13 forward implies n >= 169
    and at least 12 back. read_m1 keeps both checks, as PREREG section 6 states them."""
    r, rf, R, RF, X, S, V, W = panel(D)
    ok = True
    for k in (1, 7, 13):
        P = D.own_time_scores(S, k)
        for m in S.columns:
            s = S[m].dropna()
            n, vals, idx = len(s), list(s.to_numpy()), list(s.index)
            d = k * n // 14
            want = pd.Series({idx[j]: vals[(j - d) % n] for j in range(n)})
            ok &= bool((P[m].isna() == S[m].isna()).all())
            ok &= bool((P[m].loc[idx] - want.loc[idx]).abs().max() == 0)
            ok &= sorted(P[m].dropna()) == sorted(vals)
    ok &= len(S["GOLD"].dropna()) * 7 // 14 >= 12           # the synthetic gold span is short, like the real one

    def refused(n):
        T = S[["US"]].copy()
        T.iloc[:, 0] = np.nan
        T.iloc[-n:, 0] = 1.0
        T = T.reindex(columns=S.columns)
        try:
            D.own_time_scores(T, 1)
            D.own_time_scores(T, 13)
        except D.InputDefect:
            return True
        return False
    return bool(ok and refused(150) and refused(168) and not refused(182))


def t_panel_record(D):
    """The read refuses a panel whose splice month, first month or coverage differs from data_m1.json, or a
    record whose status is not ok. The recorded panel itself passes."""
    rec = json.loads((HERE / "data_m1.json").read_text())
    meta = {m: dict(v) for m, v in rec["panel"]["markets"].items()} | {"_coverage": dict(rec["panel"]["coverage"])}
    D.check_panel(meta, rec)
    bad = 0
    for change in ("splice", "first", "coverage", "status"):
        m2 = json.loads(json.dumps(meta))
        r2 = json.loads(json.dumps(rec))
        if change == "splice":
            m2["JP"]["etf_first_month"] = "1996-05"
        elif change == "first":
            m2["GOLD"]["first_month"] = "2005-01"
        elif change == "coverage":
            m2["_coverage"]["market_months"] -= 1
        else:
            r2["status"] = "input_defect"
        try:
            D.check_panel(m2, r2)
        except D.InputDefect:
            bad += 1
    return bad == 4


def t_nw_hand(D):
    x = np.random.default_rng(3).normal(0.001, 0.01, 611)
    x[1:] += 0.4 * x[:-1]
    e = x - x.mean()
    T = len(x)
    lrv = sum(e[i] * e[i] for i in range(T)) / T
    for j in range(1, 6):
        lrv += 2 * (1 - j / 6) * sum(e[i] * e[i - j] for i in range(j, T)) / T
    t = x.mean() / math.sqrt(lrv / T)
    nw = D.newey_west(x)
    return nw["lag"] == 5 and abs(nw["t"] - t) < 1e-9 and abs(nw["p"] - (1 - D.PHI.cdf(t))) < 1e-12


def t_bootstrap(D):
    """p is about 0.5 for a zero-mean series, near 0 for a clearly positive one, near 1 for a negative one, and the
    same twice with the same seed."""
    rng = np.random.default_rng(5)
    z = rng.normal(0, 0.01, 611)
    idx = D.boot_index(611, 2000, 12, 99)
    p0 = D.bootstrap_p(z - z.mean(), idx)
    pp = D.bootstrap_p(z - z.mean() + 0.003, idx)
    pn = D.bootstrap_p(z - z.mean() - 0.003, idx)
    again = D.bootstrap_p(z - z.mean() + 0.003, D.boot_index(611, 2000, 12, 99))
    return 0.4 < p0 < 0.6 and pp < 0.01 and pn > 0.99 and pp == again


def t_boot_blocks(D):
    """The stationary bootstrap's mean block length is 12 months."""
    idx = D.boot_index(611, 400, 12, 1)
    breaks = (np.diff(idx, axis=1) != 1) & ~((idx[:, :-1] == 610) & (idx[:, 1:] == 0))
    mean_block = idx.size / (breaks.sum() + idx.shape[0])
    return 10.5 < mean_block < 13.5


def t_decision(D):
    pf = lambda p, a2=1e-3, a3=1e-3, a4=1e-3: D.decide("pass_fail", p, a2, a3, a4)  # noqa: E731
    ok = pf(0.0010)["admit"] and not pf(0.00103)["admit"]
    ok &= not pf(0.0005, a2=-1e-4)["admit"] and not pf(0.0005, a3=-1e-4)["admit"]
    ok &= not pf(0.0005, a4=-1e-4)["admit"] and pf(0.0005)["conditions"] == {"A1": True, "A2": True, "A3": True,
                                                                              "A4": True}
    # precision (section 10 as amended 2026-12-26): stop if I_L's upper < 0, else propose if I_R's lower > 0.
    # h_L and h_R are set large, so a rule that still used them would give other verdicts.
    pr = lambda IL, IR: D.decide("precision", 1, 0, 0, 0, IL, IR, 0.5, 0.5)["verdict"]  # noqa: E731
    stop, prop, meas = "stop the line", "propose a powered read on new data", "measurement only"
    ok &= pr([-0.4, -0.01], [-0.5, -0.05]) == stop and pr([-0.4, -0.01], [0.01, 0.2]) == stop
    ok &= pr([-0.1, 0.3], [0.01, 0.25]) == prop and pr([0.2, 0.6], [0.1, 0.5]) == prop
    ok &= pr([-0.4, 0.0], [-0.5, 0.3]) == meas and pr([0.05, 0.6], [0.0, 0.5]) == meas
    ok &= pr([0.05, 0.6], [-0.02, 0.5]) == meas
    d = D.decide("precision", 1, 0, 0, 0, [-0.1, 0.3], [0.01, 0.25], 0.062, 0.136)
    ok &= d["h_L_recorded"] == 0.062 and d["h_R_recorded"] == 0.136 and d["counts_in_N"] is False
    return bool(ok) and abs(D.P_BAR - 0.10 / 98) < 1e-15


def t_precision_path(D):
    """analyse() in precision mode passes the L series' interval as I_L and the R series' as I_R, over the same
    bootstrap draws, and A3 reports the own-time placebo, not the cross-wired one."""
    r, rf, R, RF, X, S, V, W = panel(D, "trend")
    res, x = D.analyse(R, RF, COST, mode="precision", h_L=0.062, h_R=0.136, draws=300, secondaries=False)
    xr = D.net_excess(D.run_book(R, RF, W, D.r_cost(COST)), RF)
    idx = D.boot_index(len(x), 300, D.BLOCK, D.SEED)
    dec = res["decision"]
    return bool(dec["sharpe_interval_95_L"] == D.sharpe_ci(x, idx) and dec["sharpe_interval_95_R"] == D.sharpe_ci(xr, idx)
                and dec["sharpe_interval_95_L"] != dec["sharpe_interval_95_R"]
                and res["A3"]["construction"].startswith("own-time"))


def t_window_fold(D):
    """The net excess series covers exactly the window's months, and the costs paid before the window (the first
    trade at 1975-12) are in its first month."""
    r, rf, R, RF, X, S, V, W = panel(D)
    bk = D.run_book(R, RF, W, COST)
    x = D.net_excess(bk, RF)
    ret = bk.daily["ret"]
    pre = ret.loc[:ts("1975-12")]
    win = (ret - RF.reindex(ret.index)).loc[ts("1976-01"):]
    return (len(x) == 611 and str(x.index[0].date())[:7] == "1976-01" and len(pre) == 1 and pre.iloc[0] < 0
            and abs(x.sum() - (win.sum() + pre.sum())) < 1e-12)


def t_r_cost(D):
    rc = D.r_cost({"A": 0.0002, "B": 0.0003, "C": 0.0005})
    return rc == {"A": 0.0005, "B": 0.0006, "C": 0.001}


def t_long_flat(D):
    r, rf, R, RF, X, S, V, W = panel(D)
    W2 = D.weights(S, V, long_flat=("JPY", "CHF"))
    return bool((W2["JPY"].dropna() >= 0).all() and (W2["CHF"].dropna() >= 0).all()
                and (W2["GBP"].dropna() < 0).any() and ((W2["GBP"] - W["GBP"]).abs().fillna(0) == 0).all())


def t_s6(D):
    r, rf, R, RF, X, S, V, W = panel(D)
    bk = D.run_book(R, RF, W, COST)
    x = D.net_excess(bk, RF)
    y = D.levered(x, bk)
    t, p = ts("1990-06"), ts("1990-05")
    want = x[t] - bk.holdings.loc[p].clip(lower=0).sum() * 0.01 / 12
    return abs(y[t] - want) < 1e-15 and bool((y <= x + 1e-18).all())


def t_core_monthly(D):
    """Core excess by calendar month = compounded core return minus compounded bills, from the engine's daily
    core returns (check_exposure.engine), on a synthetic daily US market."""
    import check_exposure
    rng = np.random.default_rng(11)
    days = pd.bdate_range("2001-01-01", "2003-12-31")
    mkt = rng.normal(0.0004, 0.01, len(days))
    rfv = np.full(len(days), 0.0001)
    daily = {str(d.date()): (a, b) for d, a, b in zip(days, mkt, rfv)}
    x = D.core_monthly_excess(daily)
    d = pd.DataFrame({"mkt": mkt, "rf": rfv}, index=days)
    ret = check_exposure.engine(d.mkt, d.rf, check_exposure.targets(d.mkt)["P3"])
    sl = ret.loc["2002-03-01":"2002-03-31"]
    want = float(np.prod(1 + sl) - np.prod(1 + d.rf.loc[sl.index]))
    return abs(x[ts("2002-03")] - want) < 1e-12


def t_alpha(D):
    rng = np.random.default_rng(4)
    idx = pd.DatetimeIndex([ts(m) for m in MONTHS[:600]])
    c = pd.Series(rng.normal(0.004, 0.04, 600), index=idx)
    y = 0.002 + 0.5 * c + pd.Series(rng.normal(0, 0.002, 600), index=idx)
    a = D.alpha_on_core(y, c)
    return abs(a["alpha_month"] - 0.002) < 3e-4 and abs(a["beta"] - 0.5) < 0.02 and a["months"] == 600


def t_a5(D):
    idx = pd.DatetimeIndex([ts(m) for m in MONTHS[12:]])
    carried = pd.Series(np.where(idx < ts("1993-01"), 0.01, -0.0001), index=idx)
    even = pd.Series(0.001, index=idx)
    return D.a5_flag(carried)["flag"] and not D.a5_flag(even)["flag"]


def t_lock(D):
    """--read refuses without a lock, with a changed file, with a key missing, with an h_L that is not the power
    table's lock row, with a long_flat that is not the Alpaca record's (2026-12-26), with a changed Alpaca record,
    or with an Alpaca record that is not ok (even when its hash is in the lock); a lock that matches passes."""
    tmp = Path(tempfile.mkdtemp(dir=SCRATCH))
    root = tmp / "root"                                    # a copy of the locked files, for the Alpaca cases
    for f in D.LOCKED_FILES:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / f, root / f)
    row = json.loads((ROOT / "research/multiasset/power_m1.json").read_text())["lock_row"]
    flat = ["DE", "UK", "FR", "JPY", "GBP", "CAD", "AUD"]  # by hand from ALPACA_M1.json (EWG EWU EWQ FXY FXB FXC FXA)
    lock = {"files": {f: D.sha(ROOT / f) for f in D.LOCKED_FILES}, "mode": "pass_fail", "cost_L": {},
            "long_flat": flat, "h_L": row["h_L"], "h_R": row["h_R"], "owner_signoff": "test"}
    alp = json.loads((ROOT / D.ALPACA).read_text())
    refused = 0
    cases = ("missing", "changed", "key", "h", "flat_short", "flat_order", "alpaca_changed", "alpaca_status")
    for case in cases:
        p = tmp / f"{case}.json"
        L = json.loads(json.dumps(lock))
        r = ROOT
        if case == "changed":
            L["files"]["research/multiasset/book.py"] = "0" * 64
        if case == "key":
            del L["owner_signoff"]
        if case == "h":
            L["h_L"] = row["h_L"] + 0.001
        if case == "flat_short":
            L["long_flat"] = flat[:-1]
        if case == "flat_order":
            L["long_flat"] = sorted(flat)
        if case in ("alpaca_changed", "alpaca_status"):
            a = json.loads(json.dumps(alp))
            if case == "alpaca_changed":           # a field no rule reads: only the hash check can refuse it
                a["retrieved_utc"] = "2026-12-27T00:00:00Z"
            else:
                a["status"] = "defect"
            (root / D.ALPACA).write_text(json.dumps(a))
            if case == "alpaca_status":
                L["files"][D.ALPACA] = D.sha(root / D.ALPACA)
            r = root
        if case != "missing":
            p.write_text(json.dumps(L))
        try:
            D.check_lock(p, r)
        except SystemExit:
            refused += 1
        shutil.copyfile(ROOT / D.ALPACA, root / D.ALPACA)
    good = tmp / "good.json"
    good.write_text(json.dumps(lock))
    try:
        ok = D.check_lock(good, ROOT)["mode"] == "pass_fail" and D.check_lock(good, root)["long_flat"] == flat
    except SystemExit:
        return False
    return refused == len(cases) and ok


def t_analyse_runs(D):
    """The whole analysis runs on the trend panel, reports every registered part, and admits a strong trend book
    when the core is unrelated."""
    r, rf, R, RF, X, S, V, W = panel(D, "trend")
    rng = np.random.default_rng(8)
    core = pd.Series(rng.normal(0.004, 0.04, 610), index=R.index[12:622])
    res, x = D.analyse(R, RF, COST, core=core, draws=300, rates=synth_rates())
    keys = {"A1", "A2", "A3", "A4", "A5", "decision", "secondary"}
    s13 = res["secondary"]["S13"]
    cross_ok = (isinstance(s13["cross_wired_placebo"], dict)
                and abs(res["A3"]["placebo"]["mean_month"] - s13["cross_wired_placebo"]["mean_month"]) > 1e-9
                and abs(s13["book_minus_cross_wired_month"]
                        - (res["A1"]["L"]["mean_month"] - s13["cross_wired_placebo"]["mean_month"])) < 1e-12)
    sec = {"S1_class_alone", "S2_lookback_alone", "S3_subperiods", "S4_costs", "S5_borrow_fee",
           "S6_levered_financing", "S7_without_US", "S8_long_flat", "S10_deflated_sharpe", "S11_gross_capped",
           "S13", "S12_carry"}
    return (keys <= set(res) and sec <= set(res["secondary"]) and res["months"] == 611
            and res["decision"]["admit"] and res["A4"]["last"] == "2026-10"
            and isinstance(res["secondary"]["S12_carry"], dict) and cross_ok)


def t_carry_hand(D):
    """Every S12 score equals the hand version; spot checks of the start, end and hole rules."""
    rates = synth_rates()
    idx = pd.DatetimeIndex([ts(m) for m in MONTHS])
    C, H = D.carry_scores(rates, idx), carry_hand(rates)[D.MARKETS]
    same = ((C == H) | (C.isna() & H.isna())).all().all()
    spot = (np.isfinite(C.at[ts("2026-04"), "GBP"]) and np.isnan(C.at[ts("2026-05"), "GBP"])
            and np.isnan(C.at[ts("2002-04"), "JPY"]) and np.isfinite(C.at[ts("2002-05"), "JPY"])
            and np.isnan(C.at[ts("1995-05"), "CAD"]) and np.isfinite(C.at[ts("1990-07"), "AUD"])
            and C[[m for m in D.MARKETS if D.CLASS[m] in ("equity", "commodity")]].isna().all().all())
    return bool(same and spot)


def t_carry_lookahead(D):
    """A score at month-end t does not move when month t's foreign and US-mean rates, or month t+1's bond rates,
    change; it does move when month t-1's foreign rate changes sign against the US rate."""
    rates = synth_rates()
    idx = pd.DatetimeIndex([ts(m) for m in MONTHS])
    base = D.carry_scores(rates, idx)
    ok = True
    for m, c in (("1990-03", "AUD"), ("2010-06", "GBP"), ("2015-09", "JPY")):
        bumped = json.loads(json.dumps(rates))
        bumped[c][m] = -bumped[c][m] + 40
        bumped["us3m_avg"][m] = 99.0
        nxt = MONTHS[MONTHS.index(m) + 1]
        bumped["us10y_end"][nxt] = -50.0
        C = D.carry_scores(bumped, idx)
        ok &= C.at[ts(m), c] == base.at[ts(m), c] and C.at[ts(m), "UST10"] == base.at[ts(m), "UST10"]
        flip = json.loads(json.dumps(rates))
        flip[c][prev(m)] = rates["us3m_avg"][prev(m)] - 2 * base.at[ts(m), c]
        ok &= D.carry_scores(flip, idx).at[ts(m), c] == -base.at[ts(m), c]
    return bool(ok)


def t_s12(D):
    """S12 targets at 1990-06 from the formula (classes present: bond and the three currencies with a rate), the
    50/50 book as the mean of the two targets, and the reported correlation."""
    r, rf, R, RF, X, S, V, W = panel(D, "trend")
    rates = synth_rates()
    C = D.carry_scores(rates, R.index)
    present, Wc = D.carry_weights(C, V)
    t = ts("1990-06")
    scale = 0.015 / math.sqrt(2 + 2 * 0.14)
    i = MONTHS.index("1990-06")
    ok = True
    for n in D.MARKETS:
        if n in ("UST10", "GBP", "CAD", "AUD"):
            k = 1 if n == "UST10" else 3
            rho = 0.38 if n == "UST10" else 0.10
            xs = [r[n][x] - rf[x] for x in MONTHS[:i + 1] if x in r[n]]
            want = C.at[t, n] * scale / math.sqrt(k * (1 + (k - 1) * rho)) / ewma_vol_hand(xs)
            ok &= abs(Wc.at[t, n] - want) < 1e-12
        else:
            ok &= Wc.at[t, n] == 0.0
    x = D.net_excess(D.run_book(R, RF, W, COST), RF)
    out = D.s12(R, RF, V, W, x, COST, (), rates)
    xc = D.net_excess(D.run_book(R, RF, Wc, COST), RF)
    half = pd.DataFrame(0.5 * (W.fillna(0.0).values + Wc.fillna(0.0).values), index=W.index, columns=W.columns)
    half[W.isna() & Wc.isna()] = np.nan
    xh = D.net_excess(D.run_book(R, RF, half, COST), RF)
    ok &= abs(out["S12d_50_50"]["mean_month"] - xh.mean()) < 1e-15
    ok &= abs(out["S12a_carry"]["mean_month"] - xc.mean()) < 1e-15
    ok &= abs(out["S12c_corr_with_trend"] - np.corrcoef(x.values, xc.values)[0, 1]) < 1e-12
    ok &= out["months_scored"]["JPY"] == len(data_m1.months_between("2002-05", "2026-11"))
    return bool(ok)


def t_rates_record(D):
    """The read refuses rates whose coverage differs from data_m1.json."""
    rates = synth_rates()
    meta = {"us": {"months": 623}}
    real = D.data_m1.load_rates
    D.data_m1.load_rates = lambda: (rates, meta)
    try:
        ok = D.load_rates({"rates": meta}) is rates
        try:
            D.load_rates({"rates": {"us": {"months": 622}}})
            ok = False
        except D.InputDefect:
            pass
    finally:
        D.data_m1.load_rates = real
    return bool(ok)


TESTS = {f.__name__: f for f in [t_signal_hand, t_lookahead, t_weights_hand, t_entry, t_book_month_hand,
                                 t_placebo_cross, t_placebo_own, t_placebo_destroys_timing, t_panel_record, t_nw_hand, t_bootstrap,
                                 t_boot_blocks, t_decision, t_window_fold, t_r_cost, t_long_flat, t_s6,
                                 t_core_monthly, t_alpha, t_a5, t_lock, t_analyse_runs, t_precision_path,
                                 t_carry_hand, t_carry_lookahead, t_s12, t_rates_record]}

FAULTS = [
    ("look-ahead in the signal", "trends = [np.sign(X.rolling(k, min_periods=k).sum())",
     "trends = [np.sign(X.shift(-1).rolling(k, min_periods=k).sum())", "t_lookahead"),
    ("look-ahead in the volatility", "return book.ewma_vol(X, com=COM", "return book.ewma_vol(X.shift(-1), com=COM",
     "t_lookahead"),
    ("bills a month off (splice of the excess return)", "return R.sub(RF, axis=0)", "return R.sub(RF.shift(1), axis=0)",
     "t_signal_hand"),
    ("panel splice not checked against the record", "if meta[m][key] != rec[\"markets\"][m][key]:", "if False:",
     "t_panel_record"),
    ("placebo uses the market's own score", "S[MARKETS[(i + k) % K]]", "S[MARKETS[i]]", "t_placebo_cross"),
    ("fill a month late", "band={m: 0.0 for m in cols}, lag=0,", "band={m: 0.0 for m in cols}, lag=1,",
     "t_book_month_hand"),
    ("joins after 11 months", "HISTORY = 12 ", "HISTORY = 11 ", "t_entry"),
    ("across-class correlation dropped", "math.sqrt(C + C * (C - 1) * RHO_X)", "math.sqrt(C + C * (C - 1) * 0.0)",
     "t_weights_hand"),
    ("within-class correlation dropped", "rc = 1.0 / math.sqrt(n * (1 + (n - 1) * RHO[c]))", "rc = 1.0 / math.sqrt(n)",
     "t_weights_hand"),
    ("Newey-West lag 4", "NW_LAG = 5 ", "NW_LAG = 4 ", "t_nw_hand"),
    ("bootstrap p the wrong side", "np.mean(centred >= x.mean())", "np.mean(centred <= x.mean())", "t_bootstrap"),
    ("bootstrap blocks twice as long", "new = rng.random(draws) < 1.0 / block",
     "new = rng.random(draws) < 1.0 / (2 * block)", "t_boot_blocks"),
    ("bar at 0.05 / 98", "P_BAR = ALPHA / N_DECISIONS", "P_BAR = 0.05 / N_DECISIONS", "t_decision"),
    ("A3 sign flipped", "\"A3\": a3_diff > 0", "\"A3\": a3_diff < 0", "t_decision"),
    ("admit on any condition", "\"admit\": all(cond.values())", "\"admit\": any(cond.values())", "t_decision"),
    ("stop verdict on I_L's lower bound", "\"stop the line\" if interval_L[1] < 0.0", "\"stop the line\" if interval_L[0] < 0.0",
     "t_decision"),
    ("stop verdict against h_L", "if interval_L[1] < 0.0", "if interval_L[1] < h_L", "t_decision"),
    ("propose verdict against h_R", "if interval_R[0] > 0.0", "if interval_R[0] > h_R", "t_decision"),
    ("propose verdict on the L interval", "if interval_R[0] > 0.0", "if interval_L[0] > 0.0", "t_decision"),
    ("I_R computed on the L series", "sharpe_ci(xr, idx) if mode == \"precision\"", "sharpe_ci(x, idx) if mode == \"precision\"",
     "t_precision_path"),
    ("own-time shift in the wrong direction", "np.roll(s.to_numpy(), d)", "np.roll(s.to_numpy(), -d)", "t_placebo_own"),
    ("own-time shift fixed at 37 months", "d = (k * n) // K", "d = 37 * k", "t_placebo_own"),
    # Not a planted fault: dropping the back limit ("if n - d < OWN_MIN_FWD:") is an equivalent mutation. With K = 14,
    # n - floor(13 n / 14) = ceil(n / 14) >= 13 implies n >= 169, so d_1 = floor(n / 14) >= 12 (2026-12-26 run: caught
    # by nothing, as this predicts).
    ("own-time forward limit not checked", "if d < OWN_MIN_BACK or n - d < OWN_MIN_FWD:", "if d < OWN_MIN_BACK:",
     "t_placebo_own"),
    ("own-time shift over the whole index, not the scored span",
     "        P.loc[s.index, m] = np.roll(s.to_numpy(), d)\n",
     "        P[m] = np.roll(S[m].to_numpy(), d)\n", "t_placebo_own"),
    ("A3 uses the cross-wired placebo", "Wp = weights(own_time_scores(S, k), V, present, long_flat=long_flat)",
     "Wp = weights(placebo_scores(S, k), V, present, long_flat=long_flat)", "t_analyse_runs"),
    ("costs before the window dropped", "x.iloc[0] += float(pre.sum())", "pass", "t_window_fold"),
    ("R cost = L", "max(0.0005, 2 * v)", "max(0.0005, v)", "t_r_cost"),
    ("long-flat ignored", "W[m] = W[m].clip(lower=0.0)", "W[m] = W[m]", "t_long_flat"),
    ("S6 financing credited", "return x - longs * 0.01 / 12", "return x + longs * 0.01 / 12", "t_s6"),
    ("core excess without bills", "x = g(ret) - g(rf)", "x = g(ret)", "t_core_monthly"),
    ("carry look-ahead: the gap of month t", "            q = data_m1.prev_month(q)\n            back.append(q)",
     "            back.append(q)\n            q = data_m1.prev_month(q)", "t_carry_lookahead"),
    ("carry rate carried to t-4", "CARRY_LAGS = (1, 2, 3) ", "CARRY_LAGS = (1, 2, 3, 4) ", "t_carry_hand"),
    ("currency gap against the US month-end", 'np.sign(f[q] - rates["us3m_avg"][q])',
     'np.sign(f[q] - rates["us3m_end"][q])', "t_carry_hand"),
    ("bond spread flipped", 'np.sign(rates["us10y_end"][m] - rates["us3m_end"][m])',
     'np.sign(rates["us3m_end"][m] - rates["us10y_end"][m])', "t_carry_hand"),
    ("markets without a carry score in the budget", "    present = C.notna() & V.notna() & (V > 0)\n",
     "    present = V.notna() & (V > 0)\n", "t_s12"),
    ("50/50 book adds the targets", "0.5 * W.add(Wc, fill_value=0.0)", "W.add(Wc, fill_value=0.0)", "t_s12"),
    ("rates not checked against the record", "    if meta != rec:\n", "    if False:\n", "t_rates_record"),
    ("lock h_L not checked against the power table", "    if abs(lock[\"h_L\"] - row[\"h_L\"]) > 1e-12 or",
     "    if False and abs(lock[\"h_L\"] - row[\"h_L\"]) > 1e-12 or", "t_lock"),
    ("lock hashes not checked", "bad = [f for f in LOCKED_FILES if lock.get(\"files\", {}).get(f) != sha(root / f)]",
     "bad = []", "t_lock"),
    ("lock long_flat not checked against the Alpaca record", "    if list(lock[\"long_flat\"]) != want:\n",
     "    if False:\n", "t_lock"),
    ("Alpaca status not checked", "    if alp.get(\"status\") != \"ok\":\n", "    if False:\n", "t_lock"),
    ("Alpaca record not among the locked files", "\"research/multiasset/power_m1.json\", \"reports/research/multiasset/ALPACA_M1.json\"]",
     "\"research/multiasset/power_m1.json\"]", "t_lock"),
    ("long_flat taken as ETF tickers", "want = [m for m in MARKETS if ETF[m] in alp[\"long_flat\"]]",
     "want = list(alp[\"long_flat\"])", "t_lock"),
    ("long_flat order not checked", "    if list(lock[\"long_flat\"]) != want:\n",
     "    if sorted(lock[\"long_flat\"]) != sorted(want):\n", "t_lock"),
]


def run_tests(D):
    CACHE.clear()          # keyed by id(module): ids are reused once a module is freed
    res = {}
    for name, f in TESTS.items():
        try:
            res[name] = bool(f(D))
        except (Exception, SystemExit) as e:  # a crash or an exit is a failure of that test
            res[name] = False
            res[name + "_error"] = f"{type(e).__name__}: {e}"
    return res


def main():
    global SCRATCH
    SCRATCH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir())
    only = sys.argv[2:]          # optional: names of faults to run (for debugging); none = all
    bad = 0
    clean = run_tests(load(SRC, "read_clean"))
    for name in TESTS:
        ok = clean[name]
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} clean: {name}" + ("" if ok else f"  {clean.get(name + '_error', '')}"))
    for label, old, new, must in FAULTS:
        if only and label not in only:
            continue
        if SRC.count(old) != 1:
            print(f"FAIL fault '{label}': its line occurs {SRC.count(old)} times in read_m1.py")
            bad += 1
            continue
        res = run_tests(load(SRC.replace(old, new), "read_fault"))
        failed = [n for n in TESTS if not res[n]]
        good = bool(failed) and (must is None or must in failed)
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} fault '{label}': caught by {failed if failed else 'nothing'}"
              + ("" if must is None or must in failed else f"; {must} did not catch it"), flush=True)
    print(f"{len(TESTS)} tests on synthetic panels, {len(FAULTS)} planted faults:",
          "all tests pass and every fault is caught" if not bad else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
