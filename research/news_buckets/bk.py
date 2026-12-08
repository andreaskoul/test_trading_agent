"""News-state buckets for BTC and ETH (reports/research/news_buckets/PREREG_news_buckets.md, revision R1).

State (§3), targets (§5), bucket algorithms (§4), records and choices (§6), bets and statistics (§7). Every function
that reads data goes through the crypto_news window guard: nothing after 2021-12-31 is built without a committed lock.

    states(coin, end)            -> 15-minute frame: 20 news means, li_z, n24, 11 market dims, targets per window
    grid(S, H, start, end)       -> rows at the window's decision times
    Prep(G_dev)                  -> frozen standardisation of state and targets; arm matrices; fit/record split
    fit_bucket_model(alg, ...)   -> BucketModel (K by the outcome-free rule; assign() from x alone)
    records / choose / bets / mu_return / mu_vol / p_value / power
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import dev_reduce as DR  # noqa: E402
import evaluate as EV  # noqa: E402
import features as FE  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402
import stream as STR  # noqa: E402

SEED = 20261208
THETA, L_MIN = 0.94, 30
HIST0 = pd.Timestamp("2019-10-01", tz="UTC")
DEV0 = pd.Timestamp("2020-04-01", tz="UTC")
DEV1 = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
VAL0, VAL1 = pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2024-12-31 23:59:59", tz="UTC")
WINDOWS = ("1h", "4h", "1d")
HALF = {"24h": 96.0, "7d": 672.0}                       # half-lives in 15-minute candles
NEWS = [f"u{h}_{j}" for h in HALF for j in range(10)] + ["li_z"]
MKT = ["r_1h", "r_4h", "r_1d", "r_7d", "r_30d", "har_1h", "har_1d", "har_1w", "har_30d", "lvol", "taker"]
SYM = {"btc": "BTCUSDT", "eth": "ETHUSDT"}
ALGS = ("GMM-J", "SupCon", "sUMAP", "PLS")
K_RANGE = range(12, 2, -1)
COST = 5e-4
CACHE = os.path.join(NL.ROOT, "news_buckets")


# ---------------------------------------------------------------- state and targets (§3, §5)
def news_block(coin, end, st=None, X=None):
    """Recency-weighted UMAP-10 means of the coin-tagged kept headlines usable by t, at 24 h and 7 d half-lives,
    log intensity as a trailing 90-day z-score, and the 24-hour weighted count n24. Tags: the archives' own coin
    fields; a title counts if any archive's copy of it carries the tag."""
    end = guard.check(end)
    if st is None:
        st, X = STR.stream(L_MIN, until=end)
    keep = st[st["dup_sim"] < THETA]
    raw = NL.load_all()
    tagged = set(raw.loc[raw[coin].fillna(False).astype(bool), "key"])
    keep = keep[keep["key"].isin(tagged)].reset_index(drop=True)
    Z = DR.place(DR.load("umap10"), keep, X).astype(np.float64)
    T = pd.date_range(HIST0 + pd.Timedelta(minutes=15), end.floor("15min"), freq="15min", tz="UTC")
    return news_state(keep, Z, T), keep[["avail", "title"]].assign(u0=Z[:, 0])


def news_state(keep, Z, T):
    """The news block on the candle grid T from headlines keep (avail) with map coordinates Z (§3)."""
    k, age = FE.arrival(keep, T)
    out = {}
    for h, hc in HALF.items():
        S, N = FE.ew_sums(k, age, Z, len(T), hc)
        M = np.where(N[:, None] > 1e-9, S / np.maximum(N, 1e-12)[:, None], np.nan)
        M = pd.DataFrame(M, index=T).ffill().values
        for j in range(Z.shape[1]):
            out[f"u{h}_{j}"] = M[:, j]
        if h == "24h":
            out["n24"] = N
    F = pd.DataFrame(out, index=T)
    F["li_z"] = FE.trailing_z(np.log1p(F[["n24"]]), days=90)["n24"]
    return F


def market_block(sym, end):
    """The 11 market dimensions on the 15-minute grid, the targets y_H, v_H = log RV and the HAR benchmark h_H."""
    end = guard.check(end)
    c = MK.candles(sym, HIST0 - pd.Timedelta(days=40), end)
    M = MK.base(c)
    lc = np.log(c["close"])
    lcf = lc.ffill()                     # a lagged close inside an outage: the last close before it (R1, §3)
    for k, n in (("r_1h", 4), ("r_4h", 16), ("r_1d", 96), ("r_7d", 672), ("r_30d", 2880)):
        M[k] = lc - lcf.shift(n)
    M["har_30d"] = np.log(c["rv15"].rolling(2880, min_periods=2400).mean() + 1e-12)
    out = M[MKT].copy()
    har = M[["har_1h", "har_1d", "har_1w"]]
    for H in WINDOWS:
        y, rv = MK.targets(c, H)
        out[f"y_{H}"], out[f"rv_{H}"] = y, rv
        lrv = np.log(rv.where(rv > 0))
        f = EV.oos(har, lrv, MK.HORIZONS[H], "ridge", [1e-6], DEV0 - pd.Timedelta(days=31), end,
                   pd.Timestamp("2020-01-01", tz="UTC"), link="log_smear")
        out[f"h_{H}"] = f.iloc[:, 0]
    return out.loc[out.index > HIST0]


def states(coin, end, news=None):
    F, heads = news if news is not None else news_block(coin, end)
    return F.join(market_block(SYM[coin], end), how="inner"), heads


def decision_times(idx, H):
    if H == "1h":
        return idx.minute == 0
    if H == "4h":
        return (idx.minute == 0) & (idx.hour % 4 == 0)
    return (idx.minute == 0) & (idx.hour == 0)


def grid(S, H, start, end):
    G = S.loc[(S.index >= start) & (S.index <= end) & decision_times(S.index, H)].copy()
    G["y"], G["rv"], G["h"] = G[f"y_{H}"], G[f"rv_{H}"], G[f"h_{H}"]
    G["e"] = np.log(G["rv"].where(G["rv"] > 0)) - np.log(G["h"])
    G["defined"] = G[NEWS + MKT].notna().all(axis=1) & (G["n24"] >= 5)
    return G


def fit_month(idx):
    """Fit months A: odd calendar months; record months B: even ones (R1)."""
    return np.asarray(idx.month % 2 == 1)


# ---------------------------------------------------------------- frozen standardisation (§3–§4)
class Prep:
    """Frozen on the development grid G: state means and sds (all defined development rows), target location and
    scale and the 9-class cut points (fit months A only)."""

    def __init__(self, G):
        d = G[G["defined"]]
        self.mu, self.sd = d[NEWS + MKT].mean(), d[NEWS + MKT].std().replace(0, 1.0)
        a = d[fit_month(d.index) & d["y"].notna().values & d["e"].notna().values]
        self.ybar, self.ysd, self.esd = a["y"].mean(), a["y"].std(), a["e"].std()
        self.ycut = np.quantile((a["y"] - self.ybar) / self.ysd, [1 / 3, 2 / 3])
        self.ecut = np.quantile(a["e"] / self.esd, [1 / 3, 2 / 3])

    def x(self, G, arm, news_from=None):
        """Arm matrix: N (news), Mk (market) or C (both, each block divided by the root of its dimension).
        news_from: a frame whose news columns replace G's (the 52-week placebo)."""
        src = G if news_from is None else news_from
        zn = ((src[NEWS] - self.mu[NEWS]) / self.sd[NEWS]).values / np.sqrt(len(NEWS))
        zm = ((G[MKT] - self.mu[MKT]) / self.sd[MKT]).values / np.sqrt(len(MKT))
        return {"N": zn, "Mk": zm, "C": np.hstack([zn, zm])}[arm]

    def targets(self, G):
        yt = ((G["y"] - self.ybar) / self.ysd).values
        et = (G["e"] / self.esd).values
        cls = np.digitize(yt, self.ycut) * 3 + np.digitize(et, self.ecut)
        return yt, et, cls


# ---------------------------------------------------------------- algorithms (§4)
def _kmeans(Z, K):
    from sklearn.cluster import KMeans
    return KMeans(n_clusters=K, init="k-means++", n_init=50, random_state=SEED).fit(Z)


class Embed:
    """A map from x to an embedding, fitted on fit-month rows with their targets; transform uses x alone."""

    def __init__(self, alg, X, yt, et, cls):
        self.alg = alg
        if alg == "U":
            self.f = None
        elif alg == "PLS":
            from sklearn.cross_decomposition import PLSRegression
            self.f = PLSRegression(n_components=2, scale=False).fit(X, np.c_[yt, et])
        elif alg == "sUMAP":
            import umap
            self.f = umap.UMAP(n_components=5, n_neighbors=30, min_dist=0.0, target_metric="categorical",
                               target_weight=0.5, random_state=SEED).fit(X, y=cls)
        elif alg == "SupCon":
            self.f = supcon_fit(X, cls)
        else:
            raise ValueError(alg)

    def transform(self, X):
        if self.f is None:
            return X
        if self.alg == "PLS":
            return self.f.transform(X)
        if self.alg == "sUMAP":
            return self.f.transform(X)
        return supcon_embed(self.f, X)


def supcon_loss(z, y, tau=0.1):
    """Supervised contrastive loss (Khosla et al. 2020, L_out): z on the unit sphere, y integer classes."""
    import torch
    sim = z @ z.T / tau
    n = len(z)
    eye = torch.eye(n, dtype=torch.bool)
    sim = sim.masked_fill(eye, -1e9)
    logp = sim - torch.logsumexp(sim, dim=1, keepdim=True)
    pos = (y[:, None] == y[None, :]) & ~eye
    npos = pos.sum(1)
    ok = npos > 0
    return -((logp * pos).sum(1)[ok] / npos[ok]).mean()


def supcon_fit(X, cls, steps=3000, batch=512):
    import torch
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1)
    net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], 64), torch.nn.ReLU(), torch.nn.Linear(64, 64),
                              torch.nn.ReLU(), torch.nn.Linear(64, 8))
    opt = torch.optim.Adam(net.parameters(), lr=1e-3, weight_decay=1e-4)
    Xt, yt = torch.tensor(X, dtype=torch.float32), torch.tensor(cls, dtype=torch.long)
    g = torch.Generator().manual_seed(SEED)
    b = min(batch, len(Xt))
    for _ in range(steps):
        ix = torch.randperm(len(Xt), generator=g)[:b]
        z = torch.nn.functional.normalize(net(Xt[ix]), dim=1)
        loss = supcon_loss(z, yt[ix])
        opt.zero_grad()
        loss.backward()
        opt.step()
    net.eval()
    return net


def supcon_embed(net, X):
    import torch
    with torch.no_grad():
        return torch.nn.functional.normalize(net(torch.tensor(X, dtype=torch.float32)), dim=1).numpy().astype(
            np.float64)


class GMMJ:
    """Joint Gaussian mixture on [x, w·(ỹ, ẽ)], diagonal covariances; assignment by the x-marginal posterior."""

    def __init__(self, X, yt, et, K):
        from sklearn.mixture import GaussianMixture
        self.dx = X.shape[1]
        self.w = np.sqrt(X.var(0).sum() / 2.0)
        J = np.hstack([X, self.w * np.c_[yt, et]])
        g = GaussianMixture(K, covariance_type="diag", n_init=10, random_state=SEED, reg_covar=1e-4).fit(J)
        self.mu, self.var, self.logpi = g.means_[:, :self.dx], g.covariances_[:, :self.dx], np.log(g.weights_)
        self.K = K

    def logdens(self, X):
        """(n, K) log N(x; mu_k, var_k) on the state block only."""
        d = (X[:, None, :] - self.mu[None]) ** 2 / self.var[None]
        return -0.5 * (d.sum(2) + np.log(2 * np.pi * self.var).sum(1)[None])

    def label(self, X):
        L = self.logdens(X)
        lab = np.argmax(L + self.logpi[None], 1)
        return lab, L[np.arange(len(X)), lab]


def episodes_and_share(lab, idx, defined):
    """Per bucket: episodes (maximal runs of consecutive days whose 00:00 state is in it) and share of days."""
    day = idx.hour == 0
    lab, idx, ok = lab[day], idx[day], defined[day]
    s = pd.Series(np.where(ok, lab, -1), index=idx.normalize())
    s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="D", tz="UTC"), fill_value=-1)
    starts = (s != s.shift(1)) & (s >= 0)
    ep = starts.groupby(s).sum()
    share = s[s >= 0].value_counts() / max(1, (s >= 0).sum())
    return ep, share


def k_rule(lab, K, idx, defined, groups=None):
    """Every bucket: ≥ 10 episodes and ≥ 5% of days. With groups (R3, pooled coins): episodes counted per coin and
    summed; shares over all coin-days."""
    if groups is None:
        ep, share = episodes_and_share(lab, idx, defined)
        return all(ep.get(k, 0) >= 10 and share.get(k, 0) >= 0.05 for k in range(K))
    ep, days, n = pd.Series(dtype=float), pd.Series(dtype=float), 0
    for g in np.unique(groups):
        i = groups == g
        e, s = episodes_and_share(lab[i], idx[i], defined[i])
        nd = int(((idx[i].hour == 0) & defined[i]).sum())
        ep = ep.add(e, fill_value=0)
        days = days.add(s * nd, fill_value=0)
        n += nd
    return all(ep.get(k, 0) >= 10 and days.get(k, 0) / max(n, 1) >= 0.05 for k in range(K))


class BucketModel:
    """Fitted on fit-month rows; K by the outcome-free rule on all development rows; abstain thresholds from the
    record months. assign(X) uses x alone and returns labels, -1 for abstain."""

    def __init__(self, alg, X, yt, et, cls, idx, defined, fitm, groups=None):
        self.alg = alg
        tr = defined & fitm & np.isfinite(yt) & np.isfinite(et)
        self.n_fit = int(tr.sum())
        self.K = None
        if alg != "GMM-J":
            self.emb = Embed(alg, X[tr], yt[tr], et[tr], cls[tr])
            Zd = self.emb.transform(X[defined])
            Zall = np.full((len(X), Zd.shape[1]), np.nan)
            Zall[defined] = Zd
            for K in K_RANGE:
                km = _kmeans(Zall[tr], K)
                lab = np.full(len(X), -1)
                lab[defined] = km.predict(Zall[defined])
                if k_rule(lab, K, idx, defined, groups):
                    self.K, self.km = K, km
                    break
        else:
            for K in K_RANGE:
                g = GMMJ(X[tr], yt[tr], et[tr], K)
                lab = np.full(len(X), -1)
                lab[defined] = g.label(X[defined])[0]
                if k_rule(lab, K, idx, defined, groups):
                    self.K, self.g = K, g
                    break
        if self.K is None:
            return
        rec = defined & ~fitm
        lab, score = self._raw(X[rec])
        if alg == "GMM-J":                 # abstain below the component's 5th percentile of x-log-density
            self.thr = np.array([np.quantile(score[lab == k], 0.05) if (lab == k).any() else np.inf
                                 for k in range(self.K)])
        else:                              # abstain beyond the bucket's 95th percentile of distance
            self.thr = np.array([np.quantile(score[lab == k], 0.95) if (lab == k).any() else -np.inf
                                 for k in range(self.K)])

    def _raw(self, X):
        if self.alg == "GMM-J":
            return self.g.label(X)
        Z = self.emb.transform(X)
        lab = self.km.predict(Z)
        return lab, np.linalg.norm(Z - self.km.cluster_centers_[lab], axis=1)

    def assign(self, X, defined):
        out = np.full(len(X), -1)
        if self.K is None or not defined.any():
            return out
        lab, score = self._raw(X[defined])
        bad = score < self.thr[lab] if self.alg == "GMM-J" else score > self.thr[lab]
        out[np.where(defined)[0]] = np.where(bad, -1, lab)
        return out


# ---------------------------------------------------------------- records and choices (§6)
def nw_se(x, lag=5):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 3:
        return np.nan
    u = x - x.mean()
    v = u @ u / n
    for j in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - j / (lag + 1)) * (u[j:] @ u[:-j]) / n
    return np.sqrt(max(v, 0) / n)


def shrink(m, s):
    """Empirical Bayes toward 0: m·τ²/(τ² + s²), τ² = max(0, var(m) − mean(s²)). Buckets with no estimate stay NaN."""
    m, s = np.asarray(m, float), np.asarray(s, float)
    ok = np.isfinite(m) & np.isfinite(s)
    out = np.full(len(m), np.nan)
    if ok.sum() < 2:
        return out
    tau2 = max(0.0, np.var(m[ok]) - np.mean(s[ok] ** 2))
    out[ok] = m[ok] * tau2 / (tau2 + s[ok] ** 2) if tau2 > 0 else 0.0
    return out


def records(lab, G, prep):
    """Per bucket on the rows given (the record months): m_k (mean of y − ȳ) and, for volatility (R2), g_k = log of
    the bucket's mean rv/h relative to the mean rv/h of all scored rows (the QLIKE-optimal scale), with NW SEs
    (delta method for g), per-year raw values, periods and entries (a period in k after a period not in k)."""
    yex = (G["y"] - prep.ybar).values
    q = (G["rv"] / G["h"]).values
    q = np.where(np.isfinite(q) & (q > 0), q, np.nan)
    yr = G.index.year.values
    sc = np.isfinite(q)
    base = sc & G["defined"].values                    # every scored row with a defined state
    qall = np.nanmean(q[base]) if base.any() else np.nan
    qall_y = {y: np.nanmean(q[base & (yr == y)]) if (base & (yr == y)).any() else np.nan for y in (2020, 2021)}
    prev = np.r_[-1, lab[:-1]]
    R = []
    for k in range(int(lab.max()) + 1 if (lab >= 0).any() else 0):
        i = lab == k
        r = {"k": k, "n": int(i.sum()), "entries": int((i & (prev != k)).sum())}
        x = yex[i & np.isfinite(yex)]
        r["m"], r["s_m"] = (float(x.mean()) if len(x) else np.nan), (nw_se(x) if len(x) > 2 else np.nan)
        xq = q[i & sc]
        if len(xq) > 2 and np.isfinite(qall):
            r["g"], r["s_g"] = float(np.log(xq.mean() / qall)), float(nw_se(xq) / xq.mean())
        else:
            r["g"], r["s_g"] = np.nan, np.nan
        for y in (2020, 2021):
            xy = yex[i & np.isfinite(yex) & (yr == y)]
            r[f"m_{y}"] = float(xy.mean()) if len(xy) else np.nan
            qy = q[i & sc & (yr == y)]
            r[f"g_{y}"] = float(np.log(qy.mean() / qall_y[y])) if len(qy) and np.isfinite(qall_y[y]) else np.nan
        R.append(r)
    return R


def choose(R, K):
    """Return sides (+1/−1/0) and volatility adjustments (shrunk g or 0) per bucket (§6)."""
    if not R:
        return np.zeros(K), np.zeros(K)
    full = {r["k"]: r for r in R}
    rr = [full.get(k, {"n": 0, "entries": 0, "m": np.nan, "s_m": np.nan, "g": np.nan, "s_g": np.nan,
                       "m_2020": np.nan, "m_2021": np.nan, "g_2020": np.nan, "g_2021": np.nan}) for k in range(K)]
    sm = shrink([r["m"] for r in rr], [r["s_m"] for r in rr])
    sg = shrink([r["g"] for r in rr], [r["s_g"] for r in rr])
    side, adj = np.zeros(K), np.zeros(K)
    for k, r in enumerate(rr):
        cost = 2 * COST * r["entries"] / r["n"] if r["n"] else np.inf
        if np.isfinite(sm[k]) and abs(sm[k]) > cost and np.sign(r["m_2020"]) == np.sign(r["m_2021"]) == np.sign(sm[k]):
            side[k] = np.sign(sm[k])
        if np.isfinite(sg[k]) and abs(sg[k]) >= 0.05 and np.sign(r["g_2020"]) == np.sign(r["g_2021"]) == np.sign(sg[k]):
            adj[k] = sg[k]
    return side, adj


# ---------------------------------------------------------------- bets and statistics (§7)
def qlike(rv, h):
    q = rv / h
    return q - np.log(q) - 1


def return_series(lab, side, G, cost=COST):
    """Per period with a defined state: z_t = (d_t − d̄)(exp(y)−1) − c|d_t − d_{t−1}| and the net r_t. d̄ is the mean
    position over the scored rows. Undefined periods hold no position (d = 0) and are not scored."""
    d = np.where(lab >= 0, side[np.clip(lab, 0, None)] if len(side) else 0.0, 0.0)
    d = np.where(G["defined"].values, d, 0.0)
    dprev = np.r_[0.0, d[:-1]]
    gross = np.exp(G["y"].values) - 1
    sc = G["defined"].values & np.isfinite(gross)
    dbar = d[sc].mean() if sc.any() else 0.0
    z = (d - dbar) * gross - cost * np.abs(d - dprev)
    net = d * gross - cost * np.abs(d - dprev)
    return pd.DataFrame({"z": z, "net": net, "d": d}, index=G.index)[sc]


def vol_series(lab, adj, G):
    a = np.where(lab >= 0, adj[np.clip(lab, 0, None)] if len(adj) else 0.0, 0.0)
    a = np.where(G["defined"].values, a, 0.0)
    rv, h = G["rv"].values, G["h"].values
    sc = G["defined"].values & np.isfinite(rv) & (rv > 0) & np.isfinite(h)
    hh = h * np.exp(a)
    z = qlike(rv, h) - qlike(rv, hh)
    return pd.DataFrame({"z": z, "d": a}, index=G.index)[sc]


def stationary_bootstrap_p(x, block=10, draws=100_000, seed=SEED, chunk=500):
    """One-sided p for mean > 0: share of stationary-bootstrap means of the centred series at or above the mean."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 10:
        return np.nan
    m = x.mean()
    u = np.r_[x - m, x - m]
    cs = np.r_[0.0, np.cumsum(u)]
    rng = np.random.default_rng(seed)
    hits = 0
    nb = int(np.ceil(n / block * 3)) + 10
    for s in range(0, draws, chunk):
        c = min(chunk, draws - s)
        L = rng.geometric(1.0 / block, size=(c, nb))
        st = rng.integers(0, n, size=(c, nb))
        cum = np.cumsum(L, 1)
        Lc = np.where(cum <= n, L, np.maximum(0, n - (cum - L)))
        tot = (cs[st + Lc] - cs[st]).sum(1)
        hits += int((tot / n >= m).sum())
    return (hits + 1) / (draws + 1)


def nw_p(x, lag=5):
    from scipy.stats import norm
    x = np.asarray(x, float)
    se = nw_se(x, lag)
    return float(norm.sf(x.mean() / se)) if se and se > 0 else np.nan


def p_value(x):
    return max(nw_p(x), stationary_bootstrap_p(x))


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(np.where(np.isfinite(p), p, np.inf))
    m = int(np.isfinite(p).sum())
    adj = np.full(len(p), np.nan)
    run = 0.0
    for r, i in enumerate(o):
        if not np.isfinite(p[i]):
            continue
        run = max(run, min(1.0, (m - r) * p[i]))
        adj[i] = run
    return adj


def bet_episodes(d):
    d = np.asarray(d) != 0
    return int((d & ~np.r_[False, d[:-1]]).sum())


def power(z_dev, n_val, alpha_z):
    """P = Φ(δ/SE − z): δ = ½ development μ, SE = σ·√(D/n), D = NW long-run variance / variance (lag 5)."""
    from scipy.stats import norm
    x = np.asarray(z_dev, float)
    x = x[np.isfinite(x)]
    if len(x) < 10 or x.mean() <= 0:
        return 0.0, {}
    sig = x.std()
    D = (nw_se(x) ** 2 * len(x)) / sig ** 2 if sig > 0 else np.nan
    se = sig * np.sqrt(D / n_val)
    return float(norm.cdf(0.5 * x.mean() / se - alpha_z)), {"delta": 0.5 * x.mean(), "sigma": sig, "D": D,
                                                              "n_val": n_val, "se": se}
