"""Per-candle news features with memory: A1 (raw 768-d), A2 (UMAP map), A3 (Leiden cluster state + flow).

PREREG_crypto_news.md §3. Every function takes the headline stream (stream.stream) restricted to kept headlines
(dup_sim < theta) plus the near-duplicate flags for the echo feature, and the candle grid T (closes, UTC).
Information at t: headlines with avail <= t. The candle (t - 15 min, t] holds the headlines that arrive in it.
"""
import numpy as np
import pandas as pd

HALF = {"1h": 4.0, "6h": 24.0, "24h": 96.0}                                  # half-lives in candles
CANDLE = pd.Timedelta(minutes=15)


def candle_index(avail, T):
    """Index of the candle (t - 15 min, t] that each availability falls in; -1 outside the grid."""
    a = avail.values.astype("datetime64[ns]").astype(np.int64)
    t = T.values.astype("datetime64[ns]").astype(np.int64)
    k = np.searchsorted(t, a, side="left")                               # first t >= a
    k[(k >= len(t)) | (a <= t[0] - CANDLE.value)] = -1
    return k


def ew_sums(k, age_min, V, nT, half_candles):
    """S(t) = sum_i 2^(-(t - a_i)/h) v_i over i with a_i <= t, recursively per candle. Returns (nT, d), (nT,)."""
    d = V.shape[1]
    lam = 2.0 ** (-1.0 / half_candles)
    w_in = 2.0 ** (-(age_min / 15.0) / half_candles)                    # weight inside the arrival candle
    add = np.zeros((nT, d), np.float64)
    cnt = np.zeros(nT, np.float64)
    ok = k >= 0
    np.add.at(add, k[ok], V[ok] * w_in[ok, None])
    np.add.at(cnt, k[ok], w_in[ok])
    S = np.empty_like(add)
    N = np.empty_like(cnt)
    s, n = np.zeros(d), 0.0
    for i in range(nT):
        s = lam * s + add[i]
        n = lam * n + cnt[i]
        S[i], N[i] = s, n
    return S, N


def arrival(st, T):
    k = candle_index(st["avail"], T)
    t = T.values.astype("datetime64[ns]").astype(np.int64)
    a = st["avail"].values.astype("datetime64[ns]").astype(np.int64)
    age = np.where(k >= 0, (t[np.clip(k, 0, None)] - a) / 6e10, 0.0)      # minutes between arrival and t
    return k, age


def echo(st_all, theta, T):
    """Share of near duplicates among all arrivals, EW at 1 h and 6 h."""
    k, age = arrival(st_all, T)
    dup = (st_all["dup_sim"].values >= theta).astype(np.float64)[:, None]
    out = {}
    for h in ("1h", "6h"):
        D, N = ew_sums(k, age, dup, len(T), HALF[h])
        out[f"echo_{h}"] = np.where(N > 1e-9, D[:, 0] / np.maximum(N, 1e-12), np.nan)
    return pd.DataFrame(out, index=T)


def mean_memory(st, V, T, halves=("1h", "6h", "24h"), with_var=False, keep_means=None):
    """Weighted mean vectors (carried forward when no weight), intensities, optional weighted variances.

    Each block is cast to float32 before stacking (the same values as stacking in float64 and casting after, with
    less memory); only the float64 means named in keep_means (all if None) are returned for later use.
    """
    k, age = arrival(st, T)
    cols, blocks = [], []
    means = {}
    for h in halves:
        S, N = ew_sums(k, age, V, len(T), HALF[h])
        M = np.where(N[:, None] > 1e-9, S / np.maximum(N, 1e-12)[:, None], np.nan)
        del S
        M = pd.DataFrame(M, index=T).ffill().values                    # no news: last available mean
        blocks.append(M.astype(np.float32))
        cols += [f"m{h}_{j}" for j in range(V.shape[1])]
        blocks.append(np.log1p(N)[:, None].astype(np.float32))
        cols.append(f"n_{h}")
        if with_var:
            S2, _ = ew_sums(k, age, V ** 2, len(T), HALF[h])
            var = np.where(N[:, None] > 1e-9, S2 / np.maximum(N, 1e-12)[:, None] - M ** 2, np.nan)
            del S2
            blocks.append(var.astype(np.float32))
            cols += [f"v{h}_{j}" for j in range(V.shape[1])]
        if keep_means is None or h in keep_means:
            means[h] = M
        del M
    return pd.DataFrame(np.hstack(blocks), index=T, columns=cols), means


def a1(st, X, T, ech):
    F, means = mean_memory(st, X[st["row"].values], T, keep_means=("1h", "24h"))
    shock = pd.DataFrame((means["1h"] - means["24h"]).astype(np.float32), index=T,
                         columns=[f"shock_{j}" for j in range(X.shape[1])])
    return pd.concat([F, shock, ech], axis=1)


def a2(st, Z, T, ech):
    """Z: the frozen UMAP (or PCA) coordinates of each kept headline, aligned with st rows."""
    F, _ = mean_memory(st, Z, T, with_var=True)
    return pd.concat([F, ech], axis=1)


def trailing_z(F, days=90):
    """Standardise each column by its trailing mean and sd over `days` (excluding the current row)."""
    n = days * 96
    mu = F.shift(1).rolling(n, min_periods=n // 3).mean()
    sd = F.shift(1).rolling(n, min_periods=n // 3).std()
    return (F - mu) / sd.replace(0, np.nan)
