"""Contract tests for the news-state buckets (PREREG_news_buckets.md §11). Each check is run on the clean input and on a
planted fault; the fault must make it fail. Real fixtures: fixtures/btc_1d_dev.parquet (the BTC 1-day development
grid), fixtures/eth_1d_dev.parquet (ETH, built the same way; the procedure reproduces the BTC fixture exactly) and
fixtures/heads_btc.parquet (400 kept BTC-tagged headlines). Tests 11-14 cover revision R3 (pooling, annual refit).

    python -I research/news_buckets/test_buckets.py      # prints one line per test; exits 1 on any failure
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bk  # noqa: E402

FIX = os.path.join(HERE, "fixtures")
FAILED = []


def ok(cond, name, msg=""):
    print(("PASS " if cond else "FAIL ") + name + (f": {msg}" if msg and not cond else ""), flush=True)
    if not cond:
        FAILED.append(name)


def grid_fixture():
    G = pd.read_parquet(os.path.join(FIX, "btc_1d_dev.parquet"))
    G.index = pd.DatetimeIndex(G.index)
    return G


# 1. no headline usable after t enters the news state
def check_news_no_lookahead(heads, T, t_ix, extra_avail):
    Z = heads[["u0"]].values
    base = bk.news_state(heads, Z, T).iloc[t_ix]
    h2 = pd.concat([heads, pd.DataFrame({"avail": [extra_avail], "title": ["x"], "u0": [99.0]})], ignore_index=True)
    h2 = h2.sort_values("avail").reset_index(drop=True)
    new = bk.news_state(h2, h2[["u0"]].values, T).iloc[t_ix]
    return bool(np.allclose(base.fillna(-7).values, new.fillna(-7).values))


def test_news_no_lookahead():
    h = pd.read_parquet(os.path.join(FIX, "heads_btc.parquet"))
    h["avail"] = pd.to_datetime(h["avail"], utc=True)
    T = pd.date_range(h["avail"].min().ceil("15min"), h["avail"].max().ceil("15min"), freq="15min", tz="UTC")
    t_ix = len(T) // 2
    t = T[t_ix]
    ok(check_news_no_lookahead(h, T, t_ix, t + pd.Timedelta(minutes=1)), "news: a headline available 1 min after t "
       "does not change the state at t")
    ok(not check_news_no_lookahead(h, T, t_ix, t + pd.Timedelta(minutes=1) - pd.Timedelta(minutes=bk.L_MIN)),
       "news (fault: publication time without L): the check flags it")


# 2. the fit uses fit months only; records use record months only
def synth(n=1200, seed=1):
    r = np.random.default_rng(seed)
    idx = pd.date_range("2020-04-01", periods=n, freq="D", tz="UTC")
    c = r.integers(0, 4, n)
    X = r.normal(size=(n, 6)) * 0.3 + np.eye(4, 6)[c] * 2
    yt, et = r.normal(size=n) + 0.5 * (c == 1), r.normal(size=n)
    cls = np.digitize(yt, [-0.4, 0.4]) * 3 + np.digitize(et, [-0.4, 0.4])
    return idx, X, yt, et, cls


def check_fit_months(alg, fitm_fault=False):
    idx, X, yt, et, cls = synth()
    fitm = bk.fit_month(idx)
    defined = np.ones(len(idx), bool)
    f = (fitm | (np.arange(len(idx)) % 2 == 0)) if fitm_fault else fitm      # fault: half the record rows fitted
    m1 = bk.BucketModel(alg, X, yt, et, cls, idx, defined, f)
    y2, e2, c2 = yt.copy(), et.copy(), cls.copy()
    r = np.random.default_rng(2)
    y2[~fitm], e2[~fitm] = r.permutation(y2[~fitm]) * 3, r.permutation(e2[~fitm]) * 3
    c2[~fitm] = r.permutation(c2[~fitm])
    m2 = bk.BucketModel(alg, X, y2, e2, c2, idx, defined, f)
    return m1.K == m2.K and m1.K is not None and np.array_equal(m1.assign(X, defined), m2.assign(X, defined))


def test_fit_months():
    for alg in ("PLS", "GMM-J"):
        ok(check_fit_months(alg), f"{alg}: changing record-month targets leaves the fitted buckets unchanged")
        ok(not check_fit_months(alg, fitm_fault=True), f"{alg} (fault: record months in the fit): the check flags it")


def check_records_rows(G, prep, rows):
    lab = np.zeros(len(G), int)
    R0 = bk.records(lab[rows], G[rows], prep)
    G2 = G.copy()
    G2.loc[G2.index[bk.fit_month(G2.index)], "y"] += 1.0          # perturb the fit-month targets only
    R1 = bk.records(lab[rows], G2[rows], prep)
    return R0[0]["m"] == R1[0]["m"]


def test_records_rows():
    G = grid_fixture()
    prep = bk.Prep(G)
    rec = ~bk.fit_month(G.index)
    ok(check_records_rows(G, prep, rec), "records: fit-month targets do not enter the record-month records")
    ok(not check_records_rows(G, prep, np.ones(len(G), bool)), "records (fault: all rows): the check flags it")


# 3. abstain
def test_abstain():
    idx, X, yt, et, cls = synth()
    m = bk.BucketModel("U", X, yt, et, cls, idx, np.ones(len(idx), bool), bk.fit_month(idx))
    far = np.full((1, X.shape[1]), 50.0)
    near = m.km.cluster_centers_[:1]
    ok(m.assign(far, np.ones(1, bool))[0] == -1 and m.assign(near, np.ones(1, bool))[0] == 0,
       "abstain: a far state is assigned to no bucket; a centroid to its bucket")
    thr = m.thr.copy()
    m.thr[:] = np.inf
    ok(m.assign(far, np.ones(1, bool))[0] != -1, "abstain (fault: no threshold): the far state is assigned, so the "
       "check above would fail")
    m.thr = thr


# 4. episodes
def test_episodes():
    idx = pd.date_range("2020-04-01", periods=8, freq="D", tz="UTC")
    lab = np.array([0, 0, 1, 1, 0, 0, 0, 1])
    defined = np.array([1, 1, 1, 1, 1, 0, 1, 1], bool)
    ep, share = bk.episodes_and_share(lab, idx, defined)
    ok(ep.get(0) == 3 and ep.get(1) == 2 and abs(share.get(0) - 4 / 7) < 1e-12,
       "episodes: an undefined day breaks a run; shares over defined days", f"{dict(ep)}, {dict(share)}")
    ep2, _ = bk.episodes_and_share(lab, idx, np.ones(8, bool))
    ok(ep2.get(0) != 3, "episodes (fault: undefined day treated as defined): the count differs")


# 5. shrinkage
def test_shrink():
    m, s = np.array([0.1, -0.1, 0.0, 0.2]), np.full(4, 0.05)
    tau2 = np.var(m) - 0.0025
    want = m * tau2 / (tau2 + 0.0025)
    ok(np.allclose(bk.shrink(m, s), want), "shrinkage: m·τ²/(τ²+s²), τ² = var(m) − mean(s²)")
    ok(not np.allclose(m * np.var(m) / (np.var(m) + 0.0025), want), "shrinkage (fault: τ² = var(m)): differs")
    ok(np.all(bk.shrink(m, np.full(4, 1.0)) == 0), "shrinkage: τ² = 0 shrinks every bucket to 0")


# 6. cost identity and d̄ over the scored window
def test_costs():
    G = grid_fixture()
    lab = np.zeros(len(G), int)
    side = np.array([1.0])
    r0 = bk.return_series(lab, side, G, cost=0.0)
    sc = G["defined"].values & np.isfinite(G["y"].values)
    ok(np.isclose(r0["net"].mean(), (np.exp(G["y"].values[sc]) - 1).mean()),
       "cost identity: always long at zero cost earns the mean of exp(y) − 1")
    r5 = bk.return_series(lab, side, G, cost=5e-4)
    ok(not np.isclose(r5["net"].mean(), r0["net"].mean()), "cost identity (fault: 5 bp charged): differs")
    G2 = G.copy()
    G2.iloc[5:40, G2.columns.get_loc("defined")] = False
    z = bk.return_series(lab, side, G2, cost=0.0)["z"]
    ok(np.allclose(z.values, 0.0), "d̄ over the scored rows: a position held in every scored period has zero timing")
    d = np.where(G2["defined"].values, 1.0, 0.0)
    gross = np.exp(G2["y"].values) - 1
    sc2 = G2["defined"].values & np.isfinite(gross)
    zf = (d - d.mean()) * gross
    ok(not np.allclose(zf[sc2], 0.0), "d̄ (fault: mean over all rows, undefined included): timing is not zero")


# 7. determinism
def test_determinism():
    G = grid_fixture()
    prep = bk.Prep(G)
    d = G["defined"].values & G["y"].notna().values & G["e"].notna().values
    X = prep.x(G, "C")[d][:300]
    cls = prep.targets(G)[2][d][:300]
    e1 = bk.supcon_embed(bk.supcon_fit(X, cls, steps=200), X)
    e2 = bk.supcon_embed(bk.supcon_fit(X, cls, steps=200), X)
    ok(np.array_equal(e1, e2), "SupCon: the same seed gives the same embedding")
    s0 = bk.SEED
    bk.SEED = s0 + 1
    e3 = bk.supcon_embed(bk.supcon_fit(X, cls, steps=200), X)
    bk.SEED = s0
    ok(not np.array_equal(e1, e3), "SupCon (fault: another seed): the embedding differs, so the check can fail")


# 8. bootstrap p
def test_bootstrap():
    r = np.random.default_rng(5)
    x = r.normal(size=2000)
    x = x - x.mean()
    p0 = bk.stationary_bootstrap_p(x, draws=20_000)
    xs = x + 5 / np.sqrt(2000)
    p5 = bk.stationary_bootstrap_p(xs, draws=20_000)
    ok(0.3 < p0 < 0.7 and p5 < 0.01, "bootstrap: p ≈ 0.5 at mean 0; p < 0.01 at 5 standard errors", f"{p0}, {p5}")

    def uncentred(x, draws=20_000, block=10, seed=1):
        rng = np.random.default_rng(seed)
        n = len(x)
        means = [x[(rng.integers(0, n) + np.arange(n)) % n].mean() for _ in range(2000)]
        return np.mean(np.array(means) >= x.mean())
    ok(not (uncentred(xs) < 0.01), "bootstrap (fault: uncentred resampling): it does not reject at 5 SE")


# 9. SupCon loss
def test_supcon_loss():
    import torch
    y = torch.tensor([0, 0, 1, 1, 2, 2])
    good = torch.nn.functional.normalize(torch.eye(3)[y] + 0.01 * torch.randn(6, 3, generator=torch.Generator()
                                                                              .manual_seed(0)), dim=1)
    bad = torch.nn.functional.normalize(torch.eye(3)[torch.tensor([0, 1, 2, 0, 1, 2])], dim=1)
    ok(float(bk.supcon_loss(good, y)) < float(bk.supcon_loss(bad, y)),
       "SupCon loss: lower when same-class states sit together")


# 10. volatility records on the RV/h scale, relative to all rows (R2)
def test_vol_scale():
    G = grid_fixture().iloc[:300].copy()
    G["defined"] = True
    G["h"] = 1e-4
    G["rv"] = 0.7e-4                            # a common level bias: RV/h = 0.7 in every bucket
    G["e"] = np.log(G["rv"] / G["h"])
    prep = bk.Prep(grid_fixture())
    lab = np.arange(len(G)) % 3
    R = bk.records(lab, G, prep)
    ok(all(abs(r["g"]) < 1e-12 for r in R), "volatility: a level bias common to all buckets gives g = 0")
    ok(abs(np.mean(G["e"].values[lab == 0])) > 0.05, "volatility (fault: g = mean of log RV − log h): |g| > 0.05, so "
       "every bucket would be chosen")


# 11. R3 pooled K rule: episodes counted per coin and summed
def check_pooled_k(rule):
    idx1 = pd.date_range("2020-04-01", periods=60, freq="D", tz="UTC")
    # coin 0: bucket 1 in 6 two-day runs; coin 1: bucket 1 in 5 two-day runs (11 summed); bucket 0 everywhere else
    a = np.zeros(60, int)
    b = np.zeros(60, int)
    for j in range(6):
        a[5 + 9 * j: 7 + 9 * j] = 1
    for j in range(5):
        b[3 + 11 * j: 5 + 11 * j] = 1
    lab = np.r_[a, b]
    idx = idx1.append(idx1)
    groups = np.r_[np.zeros(60, int), np.ones(60, int)]
    defined = np.ones(120, bool)
    lab9 = lab.copy()
    lab9[60 + 3: 60 + 5] = 0                    # remove one of coin 1's runs: 10 summed episodes, still passes
    lab8 = lab9.copy()
    lab8[5: 7] = 0                              # and one of coin 0's: 9 summed, fails
    return (rule(lab, 2, idx, defined, groups), rule(lab9, 2, idx, defined, groups),
            rule(lab8, 2, idx, defined, groups)) == (True, True, False)


def test_pooled_k():
    ok(check_pooled_k(bk.k_rule), "pooled K rule: 6 + 5 and 6 + 4 episodes pass, 5 + 4 = 9 fails (floor 10)")
    first = lambda lab, K, idx, d, g: bk.k_rule(lab[g == 0], K, idx[g == 0], d[g == 0])   # noqa: E731
    ok(not check_pooled_k(first), "pooled K rule (fault: episodes of the first coin only): the check flags it")


# 12. R3 pooled volatility records: RV/h relative to each coin's own mean
def check_pooled_vol(coin_ids):
    import pool
    G = grid_fixture().iloc[:300]
    t = np.r_[G.index.values, G.index.values]
    q = np.r_[np.full(300, 0.7), np.full(300, 1.3)]              # coin 0 always under, coin 1 always over its h
    lab = np.r_[np.where(np.arange(300) % 5 == 0, 1, 0), np.where(np.arange(300) % 5 == 0, 0, 1)]
    R = pool.records_pooled(lab, np.zeros(600), q, np.ones(600, bool), coin_ids, pd.DatetimeIndex(t, tz="UTC"))
    return all(abs(r["g"]) < 1e-12 and abs(r["g_h1"]) < 1e-12 and abs(r["g_h2"]) < 1e-12 for r in R)


def test_pooled_vol():
    coin = np.r_[np.zeros(300, int), np.ones(300, int)]
    ok(check_pooled_vol(coin), "pooled volatility: a level bias of each coin gives g = 0 in every bucket and half")
    ok(not check_pooled_vol(np.zeros(600, int)), "pooled volatility (fault: one normalisation for both coins): "
       "the check flags it")


# 13. R3 refit: rows after dev_end do not enter the fit, the records or the choices
def eth_fixture():
    G = pd.read_parquet(os.path.join(FIX, "eth_1d_dev.parquet"))
    G.index = pd.DatetimeIndex(G.index)
    return G


def check_dev_end(dev_end, fit_end):
    import pool
    Gs = {"btc": grid_fixture(), "eth": eth_fixture()}
    m1, _, R1 = pool.fit_from_grids(Gs, "C", "PLS", fit_end)
    r = np.random.default_rng(3)
    Gs2 = {}
    for c, G in Gs.items():
        G = G.copy()
        late = G.index > dev_end
        for col in ("y", "e"):
            G.loc[late, col] = r.permutation(G.loc[late, col].values) * 3
        G.loc[late, "rv"] = G.loc[late, "rv"] * np.exp(r.normal(size=late.sum()))
        Gs2[c] = G
    m2, _, R2 = pool.fit_from_grids(Gs2, "C", "PLS", fit_end)
    if m1.K is None or m1.K != m2.K:
        return False
    X = bk.Prep(Gs["btc"][Gs["btc"].index <= fit_end]).x(Gs["btc"], "C")
    same_lab = np.array_equal(m1.assign(X, Gs["btc"]["defined"].values), m2.assign(X, Gs["btc"]["defined"].values))
    same_rec = all(np.isclose(a["m"], b["m"], equal_nan=True) and np.isclose(a["g"], b["g"], equal_nan=True)
                   for a, b in zip(R1, R2))
    return same_lab and same_rec and np.array_equal(m1.side, m2.side) and np.array_equal(m1.adj, m2.adj)


def test_dev_end():
    end = pd.Timestamp("2021-06-30 23:59:59", tz="UTC")
    ok(check_dev_end(end, end), "refit: changing targets after dev_end leaves buckets, records and choices unchanged")
    ok(not check_dev_end(end, pd.Timestamp("2021-12-31 23:59:59", tz="UTC")),
       "refit (fault: fit window runs past the perturbed rows): the check flags it")


# 14. R3 sign check on the first and second half of the record rows
def test_halves():
    import pool
    base = {"k": 0, "n": 400, "entries": 4, "m": 0.01, "s_m": 0.001, "g": 0.0, "s_g": 0.01, "g_h1": 0.0, "g_h2": 0.0}
    rows = [dict(base, m_h1=0.012, m_h2=-0.002), dict(base, k=1, m=-0.01, m_h1=-0.01, m_h2=-0.01)]
    side, _ = pool.choose_halves(rows, 2)
    ok(side[0] == 0 and side[1] == -1, "halves: a bucket whose halves disagree in sign is not chosen", f"{side}")
    wrong = [dict(r, m_h2=r["m_h1"]) for r in rows]                   # fault: the first half used twice
    side_f, _ = pool.choose_halves(wrong, 2)
    ok(side_f[0] != 0, "halves (fault: first half used for both): the bucket is chosen, so the check can fail")


if __name__ == "__main__":
    for f in (test_news_no_lookahead, test_fit_months, test_records_rows, test_abstain, test_episodes, test_shrink,
              test_costs, test_determinism, test_bootstrap, test_supcon_loss, test_vol_scale, test_pooled_k,
              test_pooled_vol, test_dev_end, test_halves):
        f()
    print(f"{len(FAILED)} failed: {FAILED}" if FAILED else "all checks passed")
    sys.exit(1 if FAILED else 0)
