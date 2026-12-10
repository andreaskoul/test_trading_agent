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
           "REPEGUSDT": 4.5e7}                                    # volume: the 4a volume test keeps TIGHT
    vol.update({f"ALT{k:02d}USDT": 1e8 * (0.9 ** k) for k in range(12)})
    Q = pd.DataFrame({s: v * np.exp(rng.normal(0, 0.2, n)) for s, v in vol.items()}, index=idx)
    gap = (idx >= "2018-07-01") & (idx < "2018-07-15")
    C.loc[gap, ["REUSEUSDT", "REPEGUSDT"]] = np.nan
    start = pd.Timestamp(M1 + "-01", tz="UTC")
    miss = [start - pd.Timedelta(days=d) for d in (3, 9, 17, 25)]
    C.loc[miss, "THINUSDT"] = np.nan
    Q = Q.where(C.notna())
    return C, Q


def returns(C):
    lc = np.log(C)
    return lc - lc.shift(1)


EXPECT_M1 = {"BTCUSDT", "TWINUSDT", "TIGHTUSDT"} | {f"ALT{k:02d}USDT" for k in range(12)}
EXPECT_M2 = EXPECT_M1 | {"REUSEUSDT", "THINUSDT", "REPEGUSDT"}


def t_universe_rules(U):
    """Typed-leveraged, pegged (by the test and by its 12-month memory), claim, inverse and leveraged products, re-used
    and thin symbols are excluded; distinct coins are kept, including one at corr 0.98 and a large one tracking BTC."""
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


# ---------------------------------------------------------------- report

def main():
    check("universe rules (A4: typed leveraged, peg test and memory, claim/inverse/leveraged, reuse gap, coverage)",
          t_universe_rules, UV, [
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
    check("news coverage (7 days before t's day, by availability)", t_covered, NW, [
        ("t's own day counted", mutant("news2", "    for i in range(1, 8):\n        ok &= (D - pd.Timedelta(days=i))",
                                       "    for i in range(0, 7):\n        ok &= (D - pd.Timedelta(days=i))")),
        ("publication time instead of availability", mutant(
            "news2", "days = pd.DatetimeIndex(STR.availability(raw, L_min)).dropna()",
            "days = pd.DatetimeIndex(raw[\"published_utc\"]).dropna()")),
        ("6 days instead of 7", mutant("news2", "    for i in range(1, 8):\n        ok &= (D - pd.Timedelta(days=i))",
                                       "    for i in range(1, 7):\n        ok &= (D - pd.Timedelta(days=i))")),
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
