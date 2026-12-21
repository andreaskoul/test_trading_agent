"""xa-2 §8 contract tests, each with planted faults (source mutations) that it must catch.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/test_xasset2.py [--no-panel]

Writes reports/research/xasset2/TESTS.md (not with --no-panel, which skips the tests on the real hourly bars). Exit 0 only if every test passes on the real code and every mutation makes
its test fail. The pattern (mutant, check) is xa-1's (research/xasset/test_xasset.py).
"""
import os
import sys
import types

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import universe as UV  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
LOG = []


XA1 = os.path.join(os.path.dirname(HERE), "xasset")                # xa-1's shared code (evalx, models, panel)


def mutant(modname, old, new, folder=HERE):
    """A copy of module `modname` (in `folder`) with one source replacement (the planted fault)."""
    src = open(os.path.join(folder, modname + ".py")).read()
    if src.count(old) != 1:
        raise RuntimeError(f"mutation anchor not unique in {modname}: {old[:60]}")
    m = types.ModuleType(modname + "_mut")
    m.__file__ = os.path.join(folder, modname + "_mut.py")
    exec(compile(src.replace(old, new), m.__file__, "exec"), m.__dict__)
    return m


def check(name, fn, real, mutations):
    ok_real = fn(real)
    caught = []
    for label, mod in mutations:
        try:
            res = fn(mod)
        except (Exception, SystemExit):            # a crash or a refusal under mutation stops the pipeline: caught
            res = False
        caught.append((label, not res))
    LOG.append((name, ok_real, caught))
    print(name, "PASS" if ok_real else "FAIL", "| mutations caught:", [f"{l}: {'yes' if c else 'NO'}" for l, c in caught])


# ---------------------------------------------------------------- universe fixture (synthetic daily bars, 2018)

M1, M2 = "2018-09", "2018-10"
MONTHS = [str(p) for p in pd.period_range("2018-02", M2, freq="M")]
LEV = frozenset({"LEVTYPEDUSDT"})                                 # typed LEVERAGED in the (synthetic) registry


def universe_fixture(seed=11):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-01-01", "2018-12-31", freq="D", tz="UTC")
    n = len(idx)
    btc = rng.normal(0, 0.03, n)
    r = {"BTCUSDT": btc}
    for k in range(12):                                          # distinct coins, corr with BTC about 0.5
        r[f"ALT{k:02d}USDT"] = 0.8 * btc + rng.normal(0, 0.04, n)
    r["STABLEUSDT"] = rng.normal(0, 0.001, n)                    # pegged
    r["UPUSDT"] = 3 * btc + rng.normal(0, 0.01, n)               # leveraged long, untyped: rule 4c
    r["DOWNUSDT"] = -3 * btc + rng.normal(0, 0.01, n)            # inverse, untyped: rule 4b
    r["TWINUSDT"] = btc + rng.normal(0, 0.006, n)                # distinct, corr about 0.98 with BTC: kept (A4)
    r["REUSEUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)          # ticker reuse: 14-day gap, restart 2018-07-15
    r["THINUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)           # 26 of the 30 days before M1, and present on M1's day 1
    r["LEVTYPEDUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)       # behaves like a coin, typed LEVERAGED: rule 1'
    r["STOPUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)           # a coin that stops trading 2 days before M2: rule 2'
    r["HALTUSDT"] = 0.8 * btc + rng.normal(0, 0.04, n)           # its last bar is the day before M2: eligible at M2
    lapse = rng.normal(0, 0.001, n)                              # pegged at M1; a wobble in September un-pegs the
    sep = (idx >= "2018-09-01") & (idx < "2018-10-01")           # 60-day test at M2: rule 3' keeps it out
    lapse[sep] = rng.normal(0, 0.03, sep.sum())
    r["LAPSEUSDT"] = lapse
    repeg = rng.normal(0, 0.001, n)                              # pegged before its 14-day gap, a coin after it: the
    after = idx >= "2018-07-15"                                  # memory does not cross the restart (rule 5)
    repeg[after] = 0.8 * btc[after] + rng.normal(0, 0.04, after.sum())
    r["REPEGUSDT"] = repeg
    C = pd.DataFrame({s: 100 * np.exp(np.cumsum(v)) for s, v in r.items()}, index=idx)
    C["WRAPUSDT"] = C["BTCUSDT"] * np.exp(rng.normal(0, 0.002, n))      # a claim on BTC: stationary ratio, rule 4a
    C["TIGHTUSDT"] = C["BTCUSDT"] * np.exp(rng.normal(0, 0.002, n))     # tracks BTC as tightly, but trades half BTC's
    vol = {"BTCUSDT": 1e9, "STABLEUSDT": 5e9, "WRAPUSDT": 1e7, "UPUSDT": 3e8, "DOWNUSDT": 2e8, "REUSEUSDT": 5e7,
           "THINUSDT": 4e7, "TWINUSDT": 3e7, "TIGHTUSDT": 5e8, "LEVTYPEDUSDT": 7e8, "LAPSEUSDT": 3e9,
           "REPEGUSDT": 4.5e7, "STOPUSDT": 6e7, "HALTUSDT": 5.5e7}  # volume: the 4a volume test keeps TIGHT
    vol.update({f"ALT{k:02d}USDT": 1e8 * (0.9 ** k) for k in range(12)})
    Q = pd.DataFrame({s: v * np.exp(rng.normal(0, 0.2, n)) for s, v in vol.items()}, index=idx)
    gap = (idx >= "2018-07-01") & (idx < "2018-07-15")
    C.loc[gap, ["REUSEUSDT", "REPEGUSDT"]] = np.nan
    start = pd.Timestamp(M1 + "-01", tz="UTC")
    miss = [start - pd.Timedelta(days=d) for d in (3, 9, 17, 25)]
    C.loc[miss, "THINUSDT"] = np.nan
    C.loc[C.index >= pd.Timestamp(M2 + "-01", tz="UTC") - pd.Timedelta(days=2), "STOPUSDT"] = np.nan   # 28 of 30 days
    C.loc[C.index >= pd.Timestamp(M2 + "-01", tz="UTC"), "HALTUSDT"] = np.nan                         # from day M2 on
    Q = Q.where(C.notna())
    return C, Q


def returns(C):
    lc = np.log(C)
    return lc - lc.shift(1)


EXPECT_M1 = {"BTCUSDT", "TWINUSDT", "TIGHTUSDT", "STOPUSDT", "HALTUSDT"} | {f"ALT{k:02d}USDT" for k in range(12)}
EXPECT_M2 = (EXPECT_M1 - {"STOPUSDT"}) | {"REUSEUSDT", "THINUSDT", "REPEGUSDT"}


def t_universe_rules(U):
    """Typed-leveraged, pegged (by the test and by its 12-month memory), claim, inverse and leveraged products, re-used
    and thin symbols, and a symbol without a bar on the day before m (A6), are excluded; distinct coins are kept,
    including one at corr 0.98 and a large one tracking BTC."""
    C, Q = universe_fixture()
    out, _ = U.universe_months(C, Q, returns(C), MONTHS, LEV)
    return set(out.get(M1, [])) == EXPECT_M1 and set(out.get(M2, [])) == EXPECT_M2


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
    upto = MONTHS[:MONTHS.index(M1) + 1]
    a, _ = U.universe_months(C, Q, returns(C), upto, LEV)
    b, _ = U.universe_months(C2, Q2, returns(C2), upto, LEV)
    return a == b and set(a[M1]) == EXPECT_M1


def t_typed_registry(U):
    """Rule 1' reads the registry's typed permissionSets, refuses a registry the manifest did not record, and refuses a
    pair without the typed field (CLAUDE.md rule 1). Names are not read: an UP-named coin that is not typed stays."""
    import hashlib
    import json
    import tempfile
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    os.makedirs(os.path.join(tmp, "xasset2", "registry"))
    syms = [{"symbol": "BTCUSDT", "permissionSets": [["SPOT", "MARGIN"]]},
            {"symbol": "LEVXUSDT", "permissionSets": [["LEVERAGED"]]},      # typed, a name without UP/DOWN
            {"symbol": "JUPUSDT", "permissionSets": [["SPOT"]]},            # a coin whose name ends in UP
            {"symbol": "OLDDOWNUSDT", "permissionSets": [["SPOT"]]}]        # a name ending in DOWN, not typed

    def run(entries, sha_ok=True):
        raw = json.dumps({"symbols": entries}).encode()
        open(os.path.join(tmp, "xasset2", "registry", "exchangeInfo.json"), "wb").write(raw)
        man = {"registry_sha256": hashlib.sha256(raw).hexdigest() if sha_ok else "0" * 64,
               "usdt_pairs": {e["symbol"]: {"months": ["2020-01"]} for e in entries}}
        return U.typed_leveraged(tmp, man)

    ok = run(syms) == frozenset({"LEVXUSDT"})
    for entries, sha_ok in ((syms[:3] + [{"symbol": "OLDDOWNUSDT"}], True), (syms, False)):
        try:
            run(entries, sha_ok)
            ok = False                                               # a missing field or an unrecorded registry passed
        except SystemExit as e:
            ok = ok and str(e).startswith("input_defect")
    return ok


# ---------------------------------------------------------------- per-coin news fixture (synthetic stream)

def news_fixture(seed=3, n=400):
    rng = np.random.default_rng(seed)
    t0 = pd.Timestamp("2021-03-01", tz="UTC")
    T = pd.date_range(t0 + pd.Timedelta(minutes=15), t0 + pd.Timedelta(days=12), freq="15min", tz="UTC")
    avail = t0 + pd.to_timedelta(np.sort(rng.uniform(0, 12 * 86400, n)), unit="s")
    pool = [frozenset({"AAA"}), frozenset({"BBB"}), frozenset({"AAA", "BBB"}), frozenset()]
    st = pd.DataFrame({"avail": pd.DatetimeIndex(avail).astype("datetime64[ns, UTC]"),
                       "key": [f"k{i}" for i in range(n)],
                       "coins": [pool[j] for j in rng.integers(0, 4, n)],
                       "dup_sim": np.where(rng.random(n) < 0.2, rng.uniform(0.94, 1.0, n), rng.uniform(0, 0.94, n))})
    keep = st[st["dup_sim"] < 0.94].reset_index(drop=True)
    Z = rng.normal(0, 1, (len(keep), 10)).astype(np.float32)
    hrs = pd.date_range(t0 + pd.Timedelta(hours=1), t0 + pd.Timedelta(days=12), freq="h", tz="UTC")
    return st, keep, Z, T, hrs


def reference_coin(NW, st, keep, Z, code, T, hrs):
    """An independent restatement of PREREG §2.4 per coin, from the crypto-news functions."""
    FE, BD = NW.FE, NW.BD
    sel_st = st[[code in c for c in st["coins"]]].reset_index(drop=True)
    m = np.array([code in c for c in keep["coins"]])
    ech = FE.echo(sel_st, 0.94, T)
    A2 = FE.a2(keep[m].reset_index(drop=True), Z[m], T, ech)
    A2 = BD.z_cols(A2, [c for c in A2.columns if c.startswith("n_")])
    return A2.reindex(hrs)


def same_frame(a, b):
    return a.shape == b.shape and np.allclose(a.values.astype(float), b.values.astype(float), equal_nan=True,
                                              rtol=0, atol=1e-6)


def t_coin_subset(NW):
    """The per-coin A2 block equals features.a2 on exactly the coin's headlines (echo with near duplicates)."""
    st, keep, Z, T, hrs = news_fixture()
    H, _, _ = NW.coin_frame(st, keep, Z, "AAA", T, hrs)
    R = reference_coin(NW, st, keep, Z, "AAA", T, hrs)
    return same_frame(H, R) and np.nanmax(H["echo_6h"].values) > 0


def t_coin_future(NW):
    """The block at hour t is unchanged when headlines available after t are altered or added."""
    st, keep, Z, T, hrs = news_fixture()
    cut = hrs[len(hrs) // 2]
    H, _, _ = NW.coin_frame(st, keep, Z, "AAA", T, hrs)
    st2 = st.copy()
    late = st2["avail"] > cut
    st2.loc[late, "dup_sim"] = 0.99                                   # every later headline becomes a near duplicate
    extra = pd.DataFrame({"avail": [cut + pd.Timedelta(minutes=1)] * 5, "key": [f"x{i}" for i in range(5)],
                          "coins": [frozenset({"AAA"})] * 5, "dup_sim": [0.1] * 5})
    st2 = pd.concat([st2, extra], ignore_index=True).sort_values("avail", kind="stable").reset_index(drop=True)
    keep2 = st2[st2["dup_sim"] < 0.94].reset_index(drop=True)
    rng = np.random.default_rng(9)
    Z2 = np.empty((len(keep2), 10), np.float32)
    old = dict(zip(keep["key"], Z))
    for i, k in enumerate(keep2["key"]):
        Z2[i] = old[k] if k in old else rng.normal(0, 5, 10)
    H2, _, _ = NW.coin_frame(st2, keep2, Z2, "AAA", T, hrs)
    early = hrs <= cut
    return same_frame(H.loc[early], H2.loc[early]) and not same_frame(H.loc[~early], H2.loc[~early])


def t_tags(NW):
    """Tags: union over a title's rows; a code counts only if a coin-only field (not CryptoCompare) carries it."""
    raw = pd.DataFrame({"key": ["k1", "k1", "k2", "k3", "k3", "k4"],
                        "archive": ["cryptocompare", "cryptopanic", "cryptocompare", "cryptovision", "cryptopanic",
                                    "katelabs"],
                        "coins": [frozenset({"REGULATION", "AAA"}), frozenset({"AAA"}), frozenset({"MARKET"}),
                                  frozenset({"BBB"}), frozenset({"CCC"}), frozenset({"DDD"})]})
    st = pd.DataFrame({"key": ["k1", "k2", "k3", "k9"]})
    t, vocab = NW.tags_from(raw, st)
    return (list(t) == [frozenset({"AAA"}), frozenset(), frozenset({"BBB", "CCC"}), frozenset()]
            and vocab == frozenset({"AAA", "BBB", "CCC", "DDD"}))


def t_daily_reader(U):
    """A3: zero-trade rows are dropped (even a post-delisting microsecond row in a 2024 file); a traded row stamped in
    microseconds in a 2024 file is an input_defect; 2025 files may carry microseconds."""
    import io as _io
    import tempfile
    import zipfile as _zf
    root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    d0 = pd.Timestamp("2024-10-01", tz="UTC").value // 10 ** 6

    def put(sym, month, rows):
        p = os.path.join(root, "binance", "spot", "monthly", "klines", sym, "1d")
        os.makedirs(p, exist_ok=True)
        buf = _io.StringIO()
        for r in rows:
            buf.write(",".join(str(x) for x in r) + "\n")
        with _zf.ZipFile(os.path.join(p, f"{sym}-1d-{month}.zip"), "w") as z:
            z.writestr(f"{sym}-1d-{month}.csv", buf.getvalue())

    day = 86400000
    ok_rows = [(d0 + i * day, 1, 1, 1, 1.0 + i, 10, d0 + (i + 1) * day - 1, 100.0, 5, 1, 1, 0) for i in range(3)]
    put("AAAUSDT", "2024-10", ok_rows + [((d0 + 4 * day) * 1000, 1, 1, 1, 1.0, 0, (d0 + 2 * day) * 1000, 0.0, 0, 0,
                                          0, 0)])
    put("BBBUSDT", "2024-10", ok_rows + [((d0 + 4 * day) * 1000, 1, 1, 1, 1.0, 9, (d0 + 5 * day - 1) * 1000, 5.0, 3, 1,
                                          1, 0)])
    j0 = pd.Timestamp("2025-01-01", tz="UTC").value // 10 ** 6
    put("CCCUSDT", "2025-01", [((j0 + i * day) * 1000, 1, 1, 1, 2.0, 10, (j0 + (i + 1) * day - 1) * 1000, 50.0, 4, 1,
                                1, 0) for i in range(2)])
    U.DROPPED.clear()
    a = U.read_daily(root, "AAAUSDT", ["2024-10"])
    c = U.read_daily(root, "CCCUSDT", ["2025-01"])
    try:
        U.read_daily(root, "BBBUSDT", ["2024-10"])
        refused = False
    except SystemExit:
        refused = True
    return len(a) == 3 and len(U.DROPPED) == 1 and refused and len(c) == 2 and c.index[0] == pd.Timestamp(
        "2025-01-01", tz="UTC")


def t_covered(NW):
    """Coverage (PREREG §2.4): t is covered iff some archive has a headline *available* on each of the 7 UTC days before
    t's day. Headlines on days 1..12 of 2025-12 except day 5; one title published 23:45 on day 5 becomes available on
    day 6 (publication + 30 min), so day 5 stays empty."""
    pub = [pd.Timestamp(f"2025-12-{d:02d} 10:00", tz="UTC") for d in range(1, 13) if d != 5]
    pub.append(pd.Timestamp("2025-12-05 23:45", tz="UTC"))
    raw = pd.DataFrame({"published_utc": pd.DatetimeIndex(pub).astype("datetime64[ns, UTC]")})
    raw["available_utc"] = pd.Series(pd.NaT, index=raw.index, dtype="datetime64[ns, UTC]")
    hours = pd.DatetimeIndex([pd.Timestamp("2025-12-12 00:00", tz="UTC"), pd.Timestamp("2025-12-12 13:00", tz="UTC"),
                              pd.Timestamp("2025-12-13 00:00", tz="UTC"), pd.Timestamp("2025-12-13 23:00", tz="UTC"),
                              pd.Timestamp("2025-12-14 05:00", tz="UTC")])
    c = NW.covered(hours, raw).tolist()
    # day 12 needs days 5..11 (5 empty); day 13 needs 6..12; day 14 needs 7..13 (13 empty)
    return c == [False, False, True, True, False]


# ---------------------------------------------------------------- panel fixture (real hourly bars, 2018-06 .. 2019-12)

_PFIX = {}
P_END = pd.Timestamp("2019-12-31 23:59:59", tz="UTC")


def panel_fixture():
    if not _PFIX:
        import panel2 as P2
        A, hours, syms = P2.load_hourly(P_END)
        uni, starts = P2.load_universe()
        elig, hstart, _ = P2.universe(hours, syms, uni, starts)
        _PFIX.update(A=A, hours=hours, syms=syms, elig=elig, hstart=hstart)
    return _PFIX


def gap_hour(A, lo=9000):
    """First grid hour k >= lo where some symbol has no bars, had bars at k - 1, and has bars again within k+1..k+3:
    a fill that reads ahead (bfill, limit 3) takes its close at k from after k. The fixture has four such hours (637,
    3366, 12722, 13010; 2026-12-10), and at each no eligible symbol has bars (an exchange-wide outage), so no row is
    defined at k itself; t_panel_future compares sequences at an ordinary hour instead (xa-1's test, strengthened
    the same way: TESTS.md history)."""
    m = A["minutes"]
    T = len(m)
    back = np.zeros_like(m, bool)
    for g in (1, 2, 3):
        back[1:T - g] |= m[1 + g:T] > 0
    c = np.zeros_like(m, bool)
    c[1:] = (m[1:] == 0) & (m[:-1] > 0) & back[1:]
    ks = np.where(c[lo:].any(1))[0]
    if not len(ks):
        raise RuntimeError("no gap hour in the fixture")
    return lo + int(ks[0])


def perturb_hourly(A, k0, seed=7):
    """Alter every hour after grid hour k0: closes, variances, volumes, trades and minute counts."""
    rng = np.random.default_rng(seed)
    A2 = {c: v.copy() for c, v in A.items()}
    sl = slice(k0 + 1, None)
    A2["close"][sl] *= np.exp(rng.normal(0, 0.05, A2["close"][sl].shape))
    for c in ("rv", "rv_down", "qvol", "trades", "taker"):
        A2[c][sl] *= rng.uniform(0.2, 5.0, A2[c][sl].shape)
    A2["minutes"][sl] = rng.integers(0, 61, A2["minutes"][sl].shape)
    A2["n_ret"][sl] = np.minimum(A2["n_ret"][sl], A2["minutes"][sl])
    A2["n_zero"][sl] = np.minimum(A2["n_zero"][sl], A2["n_ret"][sl])
    return A2


def same(a, b):
    return np.array_equal(np.asarray(a), np.asarray(b), equal_nan=True)


def t_panel_future(P):
    """Features, coverage flags, state, context and sequences at t_k are unchanged when every hour after k is altered.
    Two anchors: k = 9000, an ordinary hour with eligible rows, where the sequences ending at k are also compared; and
    the first gap hour >= 9000 (gap_hour), where a fill that reads ahead changes the features at k."""
    F = panel_fixture()
    A, hours, syms, elig, hs = F["A"], F["hours"], F["syms"], F["elig"], F["hstart"]
    f1 = P.features(A, hours, syms, elig, hs)
    ok = True
    for k0, with_seq in ((9000, True), (gap_hour(A), False)):
        f2 = P.features(perturb_hourly(A, k0), hours, syms, elig, hs)
        s = slice(0, k0 + 1)
        ok = ok and all(same(f1[c][s], f2[c][s]) for c in ("X", "feat_ok", "S", "M", "sig30", "qv30"))
        ok = ok and not same(f1["X"][k0 + 30:], f2["X"][k0 + 30:])      # the perturbation is not a no-op
        if with_seq:
            k, j = np.nonzero(elig[s] & f1["feat_ok"][s])
            near = k >= k0 - 48                                  # rows whose 24 h sequence ends at most 48 h before k0
            ok = ok and (k[near] == k0).any() and same(P.sequences(f1, k[near], j[near]),
                                                        P.sequences(f2, k[near], j[near]))
    return bool(ok)


def t_panel_targets(P):
    """Targets for horizon H at t_k use hours k+1..k+H only: R = lc[k+H] - lc[k]; RV from those hours' rv and return
    counts; altering the hours outside the window does not move them."""
    F = panel_fixture()
    A, hours, elig = F["A"], F["hours"], F["elig"]
    f = P.features(A, hours, F["syms"], elig, F["hstart"])
    H, j, k0 = 4, 0, 9000                                        # j = 0: BTC
    tg = P.targets(A, hours, f, elig, H, P_END)
    want_R = f["lc"][k0 + H, j] - f["lc"][k0, j]
    want_RV = A["rv"][k0 + 1:k0 + H + 1, j].sum() * 60 * H / A["n_ret"][k0 + 1:k0 + H + 1, j].sum()
    A2 = {c: v.copy() for c, v in A.items()}
    A2["rv"][k0 + H + 1:] *= 7.0
    A2["rv"][:k0 + 1] *= 7.0
    tg2 = P.targets(A2, hours, f, elig, H, P_END)
    return bool(np.isfinite(want_R) and np.isclose(tg["R"][k0, j], want_R) and np.isclose(tg["RV"][k0, j], want_RV)
                and np.isclose(tg2["RV"][k0, j], tg["RV"][k0, j]))


# ---------------------------------------------------------------- the coverage conditions (A7 item 1; read2's gate)

def t_coverage_conditions(P):
    """panel2.coverage_conditions from integer counts: (a) expected - scored above 0.1% of eligible (strictly), or any
    scored row not expected; (b) scored below 95% of eligible; (c) months below 25 eligible symbols."""
    rep = {"2019 H1": {"eligible": 100000, "expected": 99000, "scored": 98900, "scored_not_expected": 0},  # 0.1%: no
           "2019 H4": {"eligible": 100000, "expected": 99000, "scored": 98899, "scored_not_expected": 0},  # (a)
           "2020 H1": {"eligible": 100000, "expected": 94000, "scored": 94000, "scored_not_expected": 1},  # (a), (b)
           "2020 H4": {"eligible": 100000, "expected": 95000, "scored": 95000, "scored_not_expected": 0}}  # 95%: no
    a, b, c = P.coverage_conditions(rep, {"2019-01": 25, "2019-02": 24})
    return bool(sorted(a) == ["2019 H4", "2020 H1"] and a["2019 H4"]["short"] == 101
                and a["2020 H1"]["scored_not_expected"] == 1 and b == {"2020 H1": 0.94} and c == {"2019-02": 24})


# ---------------------------------------------------------------- models2: the news inputs per arm (A2 items 2, 5)

def t_news_flags(M):
    """D-PN-noCC's inputs use the noCC run's own flag: its blocks are 0 where that flag is 0, the flag is appended to the
    context, and the blocks are standardised on fit rows where that flag is 1. The union's flag differs."""
    rng = np.random.default_rng(4)
    n_t, n_c = 40, 3
    k, j = np.repeat(np.arange(n_t), n_c), np.tile(np.arange(n_c), n_t)
    dec = pd.date_range("2022-01-01", periods=n_t, freq="h", tz="UTC")
    D = {"k": k, "j": j, "dec": dec[k], "X": rng.normal(size=(len(k), 23)).astype(np.float32),
         "M": rng.normal(size=(len(k), 15)).astype(np.float32)}
    D["on_umap10"] = (np.arange(n_t) % 2 == 0).astype(np.float32)[k]       # the union's coverage
    D["on_nocc"] = (np.arange(n_t) % 3 == 0).astype(np.float32)[k]         # the noCC run's coverage
    D["news_on"] = D["on_umap10"]
    for name in ("umap10", "nocc"):
        D[f"XN_{name}"] = rng.normal(5, 2, (len(k), 65)).astype(np.float32)
        D[f"MN_{name}"] = rng.normal(-3, 4, (len(k), 95)).astype(np.float32)
    rows = np.arange(len(k))
    fit = rows[:len(k) * 3 // 4]
    inp = M.Inputs(D, fit, "PNnocc")
    x, m = inp(D, rows)
    off = D["on_nocc"][rows] == 0
    on_fit = fit[D["on_nocc"][fit] > 0]
    mu_ok = np.allclose(inp.sxn.mu, D["XN_nocc"][on_fit].mean(0), atol=1e-5) and \
        np.allclose(inp.smn.mu, D["MN_nocc"][on_fit].mean(0), atol=1e-5)
    return bool((x[off, 23:] == 0).all() and (m[off, 15:-1] == 0).all() and (x[~off, 23:] != 0).any()
                and np.array_equal(m[:, -1], D["on_nocc"][rows]) and mu_ok)


# ---------------------------------------------------------------- news2: placement gate inputs (§8, A7 item 3)

def t_placement(NW):
    """Kept headlines in (s0, end] without a finite coordinate, or without an A3 assignment while the state in force at
    their arrival was defined (>= min_nodes headlines in [tau - 7 d, tau); arrivals in (tau, next tau] belong to tau);
    those arriving under an undefined state are recorded apart. Decoys before and after the window."""
    ts = pd.to_datetime(["2024-12-31 20:00", "2024-12-31 21:00", "2024-12-31 22:00", "2024-12-31 23:00",
                         "2025-01-01 00:00", "2025-01-01 03:00", "2025-01-01 06:00", "2025-01-01 07:00",
                         "2025-01-01 08:00", "2025-01-02 00:00", "2025-01-02 01:00"], utc=True)
    keep = pd.DataFrame({"avail": ts})
    Zu = np.zeros((len(ts), 10), np.float32)
    Zu[2, :] = np.nan                  # before the window: not counted
    Zu[7, 3] = np.nan                  # in the window, one coordinate missing: counted
    Zu[10, :] = np.nan                 # after the window: not counted
    Zs = {"umap10": Zu, "pca10": np.zeros((len(ts), 10), np.float32)}
    S = pd.DataFrame({"n_nodes": 0}, index=pd.date_range("2025-01-01", periods=5, freq="6h", tz="UTC"))
    Fl = pd.DataFrame({"idx": [7, 9]})  # 8 arrives under the defined 06:00 state and is missing: counted
    out, info = NW.placement(keep, Zs, S, Fl, pd.Timestamp("2025-01-01", tz="UTC"),
                             pd.Timestamp("2025-01-02", tz="UTC"), min_nodes=5)
    return out == {"umap10": 1, "pca10": 0, "A3_unassigned_with_state": 1} and info == {
        "window_kept": 5, "A3_without_state": 2, "A3_assigned_without_state": 0} \
        and NW.unplaced_defects(out) == {"umap10": 1, "A3_unassigned_with_state": 1} \
        and NW.unplaced_defects({"umap10": 0, "pca10": 0, "A3_unassigned_with_state": 0}) == {}


# ---------------------------------------------------------------- study2: the N-ret cell (§7.2)

def t_nret(S):
    """N-ret: D-PN's E1 net minus D-P's, per period, at covered rebalance times only; D-PN's own net at h_R likewise."""
    t = np.arange(10)
    pn_L = pd.DataFrame({"t": t, "net": np.linspace(0.001, 0.010, 10)})
    pn_R = pd.DataFrame({"t": t, "net": np.linspace(-0.004, 0.005, 10)})
    p_L = pd.DataFrame({"t": t, "net": np.full(10, 0.002)})
    p_R = pd.DataFrame({"t": t, "net": np.full(10, -0.001)})
    cov = pd.Series([True] * 5 + [False] * 5, index=t)
    kdec = pd.Series(pd.date_range("2025-06-01", periods=10, freq="D", tz="UTC"), index=t)
    out = S.n_ret_cell((pn_L, pn_R), (p_L, p_R), cov, kdec)
    d = pn_L["net"].values[:5] - 0.002
    dR = pn_R["net"].values[:5] + 0.001
    return bool(np.isclose(out["mean"], d.mean()) and out["periods"] == 5 and out["n"] == 5
                and np.isclose(out["pn_net_hR"], pn_R["net"].values[:5].mean())
                and np.isclose(out["hR"]["mean"], dR.mean()) and out["hR"]["n"] == 5)


# ---------------------------------------------------------------- dev2: power inputs, grid choice, cache (A5)

def t_power(DV):
    """A5 item 4: the covered share from §2.4's dates (hand count: 2025-01-01..2025-12-04, 338 days, and
    2026-02-08..2026-05-01, 83 days, of 699), xa-1's n_read on the test window, N cells scaled by the share, and
    P = Phi(delta / SE_test - z) with delta = half the inner estimate."""
    from scipy import stats as _st
    cs = DV.covered_share()
    share_ok = cs["covered_days"] == 421 and cs["days"] == 699
    n_ok = (DV.n_test("P-vol-1") == 699 * 24 - 1 and DV.n_test("B-ret-24") == 699 * 24 - 24
            and DV.n_test("P-ret-4") == 699 * 6 and DV.n_test("P-ret-24") == 698)
    cell = {"mean": 1e-3, "se": 4e-4, "n": 26000}
    prim = {}
    for c in DV.S2.PRIMARY:
        if c.startswith("P-ret"):
            prim[c] = {"book": {"hL": {"mean_net": 1e-3, "se": 4e-4, "n": 26000}}}
        elif c.startswith("B-ret"):
            prim[c] = {"cw": dict(cell)}
        else:
            prim[c] = dict(cell)
    pw = DV.power_table(prim, cs["share"])
    se_t = 4e-4 * np.sqrt(26000 / (699 * 24 - 1))
    want = _st.norm.cdf(0.5e-3 / se_t - DV.S2.Z_PROG)
    return bool(share_ok and n_ok and np.isclose(pw["P-vol-1"]["power"], want)
                and pw["N-vol-1"]["n_test"] == int(round((699 * 24 - 1) * 421 / 699)))


def t_choose(DV):
    """A5 item 1: the lowest mean of the nine losses (not the first refit's), ties to the first in GRID order."""
    a = [0.90] * 3 + [0.975] * 6                                 # mean 0.95
    grid = [{"cfg": {"d": 32, "L": 1}, "inner_loss": [0.80] * 3 + [1.10] * 6},      # best in 2022, mean 1.0
            {"cfg": {"d": 32, "L": 2}, "inner_loss": list(a)},
            {"cfg": {"d": 64, "L": 1}, "inner_loss": list(a)},                      # tied with (32, 2)
            {"cfg": {"d": 64, "L": 2}, "inner_loss": [1.20] * 9}]
    return DV.choose(grid) == {"d": 32, "L": 2}


def t_cache(DV):
    """A cached network (weights kept, class rebuilt) gives the same outputs as the network that was fitted."""
    import pickle
    import models as MD
    torch, _ = MD._torch()
    torch.manual_seed(0)
    net = MD.build_net(23, 15, 32, 2, seq_c=4)
    net.eval()
    x, seq = torch.randn(2, 5, 23), torch.randn(2, 5, 24, 4)
    mm, pad = torch.randn(2, 15), torch.zeros(2, 5, dtype=torch.bool)
    with torch.no_grad():
        y0 = net(x, seq, mm, pad)
    m2 = DV.thaw(pickle.loads(pickle.dumps(DV.freeze({"net": net, "cfg": {"d": 32, "L": 2}, "epochs": 3}))))
    with torch.no_grad():
        y1 = m2["net"](x, seq, mm, pad)
    return bool(torch.equal(y0, y1) and m2["epochs"] == 3)


# ---------------------------------------------------------------- report

def main():
    check("universe rules (A4, A6: typed leveraged, peg test and memory, claim/inverse/leveraged, reuse gap, coverage, "
          "last day)", t_universe_rules, UV, [
        ("typed LEVERAGED ignored", mutant("universe", "        if s in lev:                                                # rule 1 (A4): typed LEVERAGED",
                                           "        if False:")),
        ("peg test off", mutant("universe", "elif sd[s] < PEG * btc:", "elif sd[s] < 0 * btc:")),
        ("peg memory off", mutant("universe", "            if mem:                                                 # rule 3 (A4)",
                                  "            if False:                                               # rule 3 (A4)")),
        ("peg memory crosses a restart", mutant("universe", "if p > r0 and 1 <=", "if True and 1 <=")),
        ("claim test off", mutant("universe", "(rng <= RANGE_MAX)", "(rng <= -1.0)")),
        ("claim range 0.10 (a distinct coin read as a claim)", mutant("universe", "(rng <= RANGE_MAX)", "(rng <= 0.10)")),
        ("claim volume test off", mutant("universe", "(vr <= VOL_GUARD)", "(vr <= np.inf)")),
        ("inverse test off", mutant("universe", "(corr <= INV_RHO)", "(corr <= -2.0)")),
        ("leveraged test off", mutant("universe", "(beta >= LEV_BETA)", "(beta >= 1e9)")),
        ("beta of o on s", mutant("universe", "        beta = cov / (dy ** 2).sum(axis=0)",
                                  "        beta = cov / (dx ** 2).sum(axis=0)")),
        ("correlation alone excludes (the A3 rule)", mutant(
            "universe", "hit = np.where(claim | inverse | levered)[0]",
            "hit = np.where(claim | inverse | levered | ((n >= MIN_COMMON) & (np.abs(corr) >= 0.97)))[0]")),
        ("compared with excluded symbols too", mutant("universe", "        cmp_idx = ki ", "        cmp_idx = list(range(i)) ")),
        ("reuse gap ignored", mutant("universe", "big = np.where(gaps >= GAP_DAYS + 1)[0]",
                                     "big = np.where(gaps >= 10 ** 6)[0]")),
        ("coverage 20 of 30", mutant("universe", "HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 27, 60",
                                     "HIST_DAYS, COVER_DAYS, COVER_MIN, RET_DAYS = 60, 30, 20, 60")),
        ("no bar on the day before m admitted (A6 off)", mutant(
            "universe", "if not bool(pres.get(start - pd.Timedelta(days=1), False)):",
            "if False:")),
        ("last-day bar read on day m (look-ahead)", mutant(
            "universe", "if not bool(pres.get(start - pd.Timedelta(days=1), False)):",
            "if not bool(pres.get(start, False)):")),
    ])
    check("universe point in time (bars from m on altered)", t_universe_pit, UV, [
        ("60-day window includes day m", mutant(
            "universe", "w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index < start)",
            "w60 = (C.index >= start - pd.Timedelta(days=RET_DAYS)) & (C.index <= start)")),
        ("30-day window includes day m", mutant(
            "universe", "w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index < start)",
            "w30 = (C.index >= start - pd.Timedelta(days=COVER_DAYS)) & (C.index <= start)")),
    ])
    check("typed registry field (rule 1', CLAUDE.md rule 1)", t_typed_registry, UV, [
        ("names instead of the typed field", mutant(
            "universe", '        if "LEVERAGED" in {p for g in ps for p in g}:',
            '        if s.endswith(("UPUSDT", "DOWNUSDT")):')),
        ("missing field read as untyped", mutant(
            "universe", '            raise SystemExit(f"input_defect: {s} has no typed permissionSets in the registry")',
            "            continue")),
        ("registry not checked against the manifest", mutant(
            "universe", '    if hashlib.sha256(raw).hexdigest() != man["registry_sha256"]:', "    if False:")),
    ])
    check("daily reader (A3: zero-trade rows dropped; stamp units checked)", t_daily_reader, UV, [
        ("zero-trade rows kept", mutant("universe", "        d = d[~zero]\n", "")),
        ("microseconds accepted before 2025", mutant(
            "universe", 'if m < "2025-01" and (us_t.any() or us_c.any()):', 'if False and (us_t.any() or us_c.any()):')),
        ("2025 microseconds read as milliseconds", mutant(
            "universe", "t, ct = np.where(us_t, t // 1000, t), np.where(us_c, ct // 1000, ct)", "pass")),
    ])
    import news2 as NW                                           # imports the crypto-news modules it reuses
    check("per-coin news block = features.a2 on the coin's headlines", t_coin_subset, NW, [
        ("echo from kept headlines only", mutant("news2", "ech = FE.echo(st[in_st].reset_index(drop=True), THETA, T)",
                                                 "ech = FE.echo(keep[in_keep].reset_index(drop=True), THETA, T)")),
        ("wrong coin selection", mutant("news2", "in_keep = keep[\"coins\"].map(lambda c: code in c).values",
                                        "in_keep = keep[\"coins\"].map(lambda c: code not in c).values")),
        ("intensities not standardised", mutant("news2", "    A2 = BD.z_cols(A2, [c for c in A2.columns if "
                                                "c.startswith(\"n_\")])\n    return hourly",
                                                "    return hourly")),
    ])
    check("per-coin news point in time (headlines after t altered)", t_coin_future, NW, [
        ("hourly read one candle late", mutant("news2", "    return F.reindex(hours)",
                                               "    return F.shift(-1).reindex(hours)")),
        ("availability moved 1 h earlier (PREREG §8)", mutant(
            "news2", "A2 = FE.a2(keep[in_keep].reset_index(drop=True), Z[in_keep], T, ech)",
            "A2 = FE.a2(keep[in_keep].assign(avail=keep['avail'][in_keep] - pd.Timedelta('1h')).reset_index(drop=True),"
            " Z[in_keep], T, ech)")),
    ])
    check("coin tags (H1 rule)", t_tags, NW, [
        ("CryptoCompare topics admitted", mutant("news2", "frozenset(c) & vocab if isinstance",
                                                 "frozenset(c) if isinstance")),
        ("vocabulary includes CryptoCompare", mutant("news2", "raw.loc[raw[\"archive\"] != \"cryptocompare\", \"coins\"]",
                                                     "raw.loc[raw[\"archive\"] != \"none\", \"coins\"]")),
    ])
    check("test-window headlines placed and assigned (§8, A7 item 3)", t_placement, NW, [
        ("window ignored", mutant("news2", "    win = (a > pd.Timestamp(s0).value) & (a <= pd.Timestamp(end).value)",
                                  "    win = np.ones(len(a), bool)")),
        ("window end excluded", mutant("news2", "(a <= pd.Timestamp(end).value)", "(a < pd.Timestamp(end).value)")),
        ("arrival read under its own tau", mutant("news2", 'pos = np.searchsorted(taus, a, side="left") - 1',
                                                  'pos = np.searchsorted(taus, a, side="right") - 1')),
        ("state window includes tau", mutant("news2", 'hi = np.searchsorted(a, taus, "left")',
                                             'hi = np.searchsorted(a, taus, "right")')),
        ("assignment not checked", mutant("news2", '        assigned[Fl["idx"].values] = True',
                                          "        assigned[:] = True")),
        ("a row with one finite coordinate passes", mutant("news2", "~np.isfinite(Z).all(1)",
                                                           "~np.isfinite(Z).any(1)")),
        ("run gate ignores a single unplaced headline", mutant("news2", "if v != 0}", "if v > 1}")),
    ])
    check("news coverage (7 days before t's day, by availability)", t_covered, NW, [
        ("t's own day counted", mutant("news2", "    for i in range(1, 8):\n        ok &= (D - pd.Timedelta(days=i))",
                                       "    for i in range(0, 7):\n        ok &= (D - pd.Timedelta(days=i))")),
        ("publication time instead of availability", mutant(
            "news2", "days = pd.DatetimeIndex(STR.availability(raw, L_min)).dropna()",
            "days = pd.DatetimeIndex(raw[\"published_utc\"]).dropna()")),
        ("6 days instead of 7", mutant("news2", "    for i in range(1, 8):\n        ok &= (D - pd.Timedelta(days=i))",
                                       "    for i in range(1, 7):\n        ok &= (D - pd.Timedelta(days=i))")),
    ])
    import models2 as M2m
    import study2 as S2m
    check("news inputs per arm (A2 items 2, 5: the noCC arm's own flag)", t_news_flags, M2m, [
        ("noCC blocks gated by the union's flag", mutant("models2", 'on = D[f"on_{self.news}"][rows][:, None]',
                                                         'on = D["news_on"][rows][:, None]')),
        ("noCC standardised on the union's flag", mutant("models2", 'on = D[f"on_{self.news}"][fit_rows] > 0',
                                                         'on = D["news_on"][fit_rows] > 0')),
        ("blocks not zeroed where the flag is 0", mutant("models2", 'xn = self.sxn(D[f"XN_{self.news}"][rows]) * on',
                                                         'xn = self.sxn(D[f"XN_{self.news}"][rows])')),
        ("standardised on every fit row", mutant("models2", 'self.sxn = Std(D[f"XN_{self.news}"][fit_rows[on]])',
                                                 'self.sxn = Std(D[f"XN_{self.news}"][fit_rows])')),
    ])
    check("N-ret cell (covered periods only)", t_nret, S2m, [
        ("every period scored", mutant("study2", "out = EV.nw(dd[cv], 5)", "out = EV.nw(dd, 5)")),
        ("D-PN's own net over every period", mutant("study2", 'float(pn_R["net"].values[cv].mean())',
                                                    'float(pn_R["net"].values.mean())')),
        ("h_R difference against D-P's h_L net", mutant("study2", 'pn_R["net"].values[cv] - p_R["net"].values[cv]',
                                                        'pn_R["net"].values[cv] - p_L["net"].values[cv]')),
        ("h_R difference over every period", mutant("study2", 'pn_R["net"].values[cv] - p_R["net"].values[cv]',
                                                    'pn_R["net"].values - p_R["net"].values')),
    ])
    import dev2 as DV
    check("power inputs (A5 item 4: covered share, n test, N scaling, halved delta)", t_power, DV, [
        ("t's own day counted", mutant("dev2", "    for i in range(1, 8):\n        ok &= (days - pd.Timedelta(days=i))",
                                       "    for i in range(0, 7):\n        ok &= (days - pd.Timedelta(days=i))")),
        ("N cells not scaled", mutant("dev2", "        if c.startswith(\"N-\"):\n            nt = int(round(nt * share))\n",
                                      "")),
        ("delta not halved", mutant("dev2", "        delta = 0.5 * stat", "        delta = stat")),
        ("E1 periods counted as hours", mutant("dev2", "    return hours // H - (1 if H == 24 else 0)",
                                               "    return hours - H")),
    ])
    check("grid choice (A5 item 1: mean of nine losses, ties in GRID order)", t_choose, DV, [
        ("the 2022 refit's losses only", mutant("dev2", 'float(np.mean(g["inner_loss"]))',
                                                'float(np.mean(g["inner_loss"][:3]))')),
        ("highest loss chosen", mutant("dev2", "    return min(grid, key=", "    return max(grid, key=")),
        ("ties to the last", mutant("dev2", "    return min(grid, key=", "    return min(grid[::-1], key=")),
    ])
    check("cache round trip (weights kept, network rebuilt)", t_cache, DV, [
        ("weights not restored", mutant("dev2", "    net.load_state_dict(st)\n", "")),
    ])
    import evalx as EV
    import test_xasset as TX1                                    # xa-1's tests of the shared code, carried over (§8)
    check("purge: training targets end before the forecast (xa-1, carried over)", TX1.t_purge, EV, [
        ("no purge", mutant("evalx", "return (dec >= start) & (dec <= tau - PURGE)", "return (dec >= start) & (dec < tau)",
                            XA1)),
        ("no gap before the early-stopping span", mutant("evalx", "return dec_train <= t_s - PURGE, dec_train >= t_s",
                                                         "return dec_train < t_s, dec_train >= t_s", XA1)),
    ])
    check("book: turnover, cost and hysteresis (xa-1, carried over)", TX1.t_book, EV, [
        ("no hysteresis", mutant("evalx", "keep_l = {c for c in longs if c in pos and pos[c] < n / 2}", "keep_l = set()",
                                 XA1)),
        ("cost on half the turnover", mutant("evalx", 'df["cost"] = cost * df["turnover"]',
                                             'df["cost"] = cost * df["turnover"] / 2', XA1)),
    ])
    check("Newey-West, Holm and QLIKE reference values (xa-1, carried over)", TX1.t_stats, EV, [
        ("Holm without the running maximum", mutant("evalx", "run = max(run, min(1.0, (m - i) * p[j]))",
                                                    "run = min(1.0, (m - i) * p[j])", XA1)),
        ("Newey-West without the Bartlett weight", mutant("evalx", "v += 2.0 * (1.0 - l / (lag + 1.0)) * (e[l:] @ e[:-l]) / n",
                                                          "v += 2.0 * (e[l:] @ e[:-l]) / n", XA1)),
    ])
    import panel2 as P2c
    check("coverage conditions (A7 item 1: read2's gate, and the development record)", t_coverage_conditions, P2c, [
        ("(a) at 0.1% inclusive", mutant("panel2", '> gate["unexplained_max_share"] * v["eligible"]',
                                         '>= gate["unexplained_max_share"] * v["eligible"]')),
        ("(a) ignores rows not expected", mutant("panel2", 'or v["scored_not_expected"] > 0}', "or False}")),
        ("(b) at 95% inclusive", mutant("panel2", 'if v["scored"] < gate["scored_min_share"]',
                                        'if v["scored"] <= gate["scored_min_share"]')),
        ("(c) at 25 inclusive", mutant("panel2", 'if n < gate["min_symbols"]', 'if n <= gate["min_symbols"]')),
    ])
    if "--no-panel" not in sys.argv:
        import panel2 as P2m
        check("panel future invariance (features, flags, state, context, sequences; hours after k altered)",
              t_panel_future, P2m, [
            ("closes filled from the future", mutant("panel2", "lc = ffill(lc_raw, 3)",
                                                     "lc = pd.DataFrame(lc_raw).bfill(limit=3).to_numpy()")),
            ("features read hour k+1", mutant("panel2", "a = {c: A[c][:, cols] for c in A}",
                                              "a = {c: np.roll(A[c][:, cols], -1, axis=0) for c in A}")),
            ("state correlation reads hour k+1", mutant("panel2", "PN.corr_stats(rh[k - 167:k + 1, cols])",
                                                        "PN.corr_stats(rh[k - 166:k + 2, cols])")),
            ("sequence includes hour k+1", mutant("panel2", "kk = k[:, None] + np.arange(-L + 1, 1)[None, :]",
                                                  "kk = k[:, None] + np.arange(-L + 2, 2)[None, :]")),
        ])
        check("panel targets use hours k+1..k+H only", t_panel_targets, P2m, [
            ("variance window one hour too long", mutant(
                "panel2", "wsum(x, H)[H:], np.full((H,) + x.shape[1:], np.nan)",
                "wsum(x, H + 1)[H + 1:], np.full((H + 1,) + x.shape[1:], np.nan)")),
            ("return one hour late", mutant(
                "panel2", "R = np.concatenate([lc[H:] - lc[:-H], np.full((H, lc.shape[1]), np.nan)])",
                "R = np.concatenate([lc[H + 1:] - lc[1:-H], np.full((H + 1, lc.shape[1]), np.nan)])")),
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
    if "--no-panel" in sys.argv:                                 # a partial run (before the hourly bars exist):
        print("PARTIAL (panel tests not run; TESTS.md not written):", lines[-3])   # never written as the record
        sys.exit(0 if all_ok else 1)
    os.makedirs(REP, exist_ok=True)
    with open(os.path.join(REP, "TESTS.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(lines[-1])
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
