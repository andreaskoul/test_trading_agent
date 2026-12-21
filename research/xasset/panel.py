"""xa-1 §2.3–§4: the hourly panel (universe, features, market state, targets).

Everything is a pure function of the frozen hourly arrays and the news arrays, so the contract tests can alter the
inputs and recompute. Decision time t_k is the end of grid hour k (hours[k] + 1 h); features at t_k use grid hours
0..k only; targets for horizon H use hours k+1..k+H.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/panel.py [--start 2020-02-01] [--stop 2021-12-31]

writes <ROOT>/xasset/panel_<code>_<stop>.npz (rows = eligible coin-hours with defined features, decisions in
[start, stop]) and prints coverage against the eligible coin-hours.
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import guard  # noqa: E402
import hourly as HR  # noqa: E402

ROOT = HR.ROOT
XDIR = os.path.join(ROOT, "xasset")
GRID_START = pd.Timestamp("2019-07-01", tz="UTC")
DEC_START = pd.Timestamp("2020-02-01", tz="UTC")
K_UNIV, MIN_AGE, MAX_ZERO = 30, pd.Timedelta("60D"), 0.5
LUNA_CUT = pd.Timestamp("2022-05-01", tz="UTC")
HZ = (1, 4, 24)
W30 = 720
FEATURES = ["ret1", "ret4", "ret24", "ret72", "ret168", "rrv1", "rrv4", "rrv24", "rrv168", "lsig30", "down24",
            "avol1", "avol24", "atr24", "tak1", "tak24", "rel24", "rel168", "beta168", "corr168", "corrbtc168",
            "ninf1", "ninf24", "ninf168", "abninf24", "nall24", "abnall24", "lqv30", "lage"]
STATE = ["ew24", "ew168", "abnvol", "corr168", "dcorr24", "absorb168", "disp24", "breadth24", "btc_alt24",
         "abnqv24", "abnnews24", "tak24"]
CONTEXT = STATE + ["hod_s", "hod_c", "dow_s", "dow_c"] + [f"pc{i}" for i in range(16)] + ["nonews"]
SEQ = ["r", "lrv", "avol", "tak", "ninf"]


def code_sha():
    h = hashlib.sha256()
    for f in ("hourly.py", "news.py", "panel.py"):
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


# ---------------------------------------------------------------- inputs

def first_bar(sym):
    """Earliest month with a Binance zip for the symbol (listing), as a timestamp (BTC/ETH predate the grid)."""
    d = os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m")
    m = min(f.split("-1m-")[1][:7] for f in os.listdir(d) if f.endswith(".zip"))
    return pd.Timestamp(m + "-01", tz="UTC")


def load_hourly(end):
    """Arrays [T, N] on the hourly grid GRID_START .. end, from the frozen hourly files (checked against the
    manifest; input_defect otherwise)."""
    end = guard.check(end)
    man = json.load(open(HR.MANIFEST))
    if man.get("bad"):
        raise SystemExit(f"input_defect: hourly manifest lists bad files {man['bad'][:5]}")
    files = man["files"]
    hours = pd.date_range(GRID_START, end.floor("h"), freq="h")
    syms = man["symbols"]
    T, N = len(hours), len(syms)
    A = {c: np.zeros((T, N)) for c in HR.COLS if c not in ("close", "last_open")}
    A["close"] = np.full((T, N), np.nan)
    months = [str(p) for p in pd.period_range(GRID_START.tz_localize(None).to_period("M"),
                                              end.tz_localize(None).to_period("M"), freq="M")]
    for j, s in enumerate(syms):
        for m in months:
            k = f"{s}/{m}"
            p = os.path.join(HR.OUT, s, f"{m}.parquet")
            if k not in files:
                if os.path.exists(HR.zip_path(s, m)):
                    raise SystemExit(f"input_defect: {k} has a zip but no hourly file in the manifest")
                continue
            if HR.sha256(p) != files[k]["sha256"]:
                raise SystemExit(f"input_defect: {k} differs from the manifest")
            a = pd.read_parquet(p)
            idx = hours.get_indexer(a.index)
            ok = idx >= 0
            for c in A:
                A[c][idx[ok], j] = a[c].to_numpy(float)[ok]
    first = np.array([first_bar(s).value for s in syms], dtype=np.int64)
    return A, hours, syms, first


def load_news(hours, syms, path=None):
    """News arrays aligned to grid hours: row k holds the headlines counted at decision time hours[k] + 1 h.
    Rows before the news start are NaN."""
    if path is None:
        cands = sorted(f for f in os.listdir(XDIR) if f.startswith("news_") and f.endswith(".npz") and "pca" not in f)
        path = os.path.join(XDIR, cands[-1])
    z = np.load(path, allow_pickle=False)
    dec = pd.to_datetime(z["hours"], utc=True)
    T = len(hours)
    idx = (hours + pd.Timedelta("1h")).get_indexer(dec)
    ok = idx >= 0
    col = {c: i for i, c in enumerate(z["coins"])}
    cj = np.array([col[s[:-4]] for s in syms])
    out = {"n_inf": np.full((T, len(syms)), np.nan), "n_all": np.full((T, len(syms)), np.nan),
           "m_inf": np.full(T, np.nan), "m_emb": np.full((T, 16), np.nan)}
    out["n_inf"][idx[ok]] = z["n_inf"][ok][:, cj]
    out["n_all"][idx[ok]] = z["n_all"][ok][:, cj]
    out["m_inf"][idx[ok]] = z["m_inf"][ok]
    out["m_emb"][idx[ok]] = z["m_emb"][ok]
    return out, path


# ---------------------------------------------------------------- helpers

def wsum(x, w):
    """Sum over grid hours k-w+1..k; NaN for k < w-1 and for windows that contain a NaN (only those windows)."""
    x = np.asarray(x, dtype=float)
    nan = np.isnan(x)
    z = np.zeros((1,) + x.shape[1:])
    c = np.cumsum(np.concatenate([z, np.where(nan, 0.0, x)]), axis=0)
    cn = np.cumsum(np.concatenate([z, nan.astype(float)]), axis=0)
    out = np.full(x.shape, np.nan)
    out[w - 1:] = np.where(cn[w:] - cn[:-w] > 0, np.nan, c[w:] - c[:-w])
    return out


def lag(x, w):
    out = np.full(x.shape, np.nan)
    out[w:] = x[:-w]
    return out


def ffill(x, limit):
    df = pd.DataFrame(x)
    return df.ffill(limit=limit).to_numpy()


# ---------------------------------------------------------------- universe (§2.3)

def universe(A, hours, syms, first):
    """elig[k, j]: symbol j is in the universe of the month containing decision time hours[k] + 1 h. Months start
    at 2019-08 (the first with 30 days of bars) so that the EW market series have history at DEC_START; decisions
    before DEC_START are never scored."""
    T, N = A["minutes"].shape
    dec = hours + pd.Timedelta("1h")
    months = pd.period_range((GRID_START + pd.offsets.MonthBegin(1)).tz_localize(None).to_period("M"),
                             dec[-1].tz_localize(None).to_period("M"), freq="M")   # from 2019-08: EW history
    elig = np.zeros((T, N), bool)
    table = {}
    luna = syms.index("LUNAUSDT") if "LUNAUSDT" in syms else -1
    for m in months:
        ms = pd.Timestamp(m.start_time, tz="UTC")
        lo, hi = hours.searchsorted(ms - pd.Timedelta("30D")), hours.searchsorted(ms)
        if lo < 0 or hi - lo != W30:
            continue
        nz, nr = A["n_zero"][lo:hi].sum(0), A["n_ret"][lo:hi].sum(0)
        daily = A["qvol"][lo:hi].reshape(30, 24, N).sum(1)
        med = np.median(daily, axis=0)
        age_ok = (ms.value - first) >= MIN_AGE.value
        zero_ok = (nr > 0) & (nz <= MAX_ZERO * np.maximum(nr, 1))
        ok = age_ok & zero_ok & (med > 0)
        if luna >= 0 and ms >= LUNA_CUT:
            ok[luna] = False
        cand = np.where(ok)[0]
        top = cand[np.argsort(-med[cand], kind="stable")][:K_UNIV]
        rows = (dec >= ms) & (dec < ms + pd.offsets.MonthBegin(1))
        elig[np.ix_(rows, top)] = True
        table[str(m)] = sorted(syms[j][:-4] for j in top)
    return elig, table


# ---------------------------------------------------------------- features (§3)

def features(A, hours, syms, elig, news):
    T, N = A["minutes"].shape
    mins, nret = A["minutes"], A["n_ret"]
    with np.errstate(divide="ignore", invalid="ignore"):
        lc_raw = np.log(A["close"])
        lc = ffill(lc_raw, 3)
        rvh = np.where(nret > 0, A["rv"] * 60.0 / np.maximum(nret, 1), np.nan)    # coverage-scaled hourly rv
        rh = lc_raw - lag(lc_raw, 1)                                              # hourly return (both hours present)
        m30 = wsum(mins, W30)
        sig30 = np.where(m30 >= 0.9 * 60 * W30, wsum(A["rv"], W30) * 60.0 / wsum(nret, W30), np.nan)
        sig30 = np.where(sig30 > 0, sig30, np.nan)
        qv30 = wsum(A["qvol"], W30) / W30
        tr30 = wsum(A["trades"], W30) / W30
        F = {}
        for w in (1, 4, 24, 72, 168):
            F[f"ret{w}"] = (lc - lag(lc, w)) / np.sqrt(sig30 * w)
        rvw = {}
        for w in (1, 4, 24, 168):
            rvw[w] = wsum(A["rv"], w) * 60.0 * w / wsum(nret, w)
            F[f"rrv{w}"] = np.log(np.maximum(rvw[w], 1e-4 * w * sig30) / (w * sig30))
        F["lsig30"] = np.log(sig30)
        F["down24"] = wsum(A["rv_down"], 24) / np.maximum(wsum(A["rv"], 24), 1e-30)
        for w in (1, 24):
            q = wsum(A["qvol"], w)
            F[f"avol{w}"] = np.log(np.maximum(q, 1e-9 * qv30) / (w * qv30))
            F[f"tak{w}"] = wsum(A["taker"], w) / np.maximum(q, 1e-30) - 0.5
        F["atr24"] = np.log(np.maximum(wsum(A["trades"], 24), 1.0) / (24 * tr30))
        # equal-weight market over the eligible coins of each hour's decision month
        rh_e = np.where(elig, rh, np.nan)
        ew_r = np.nanmean(rh_e, axis=1)
        ew_rv = np.nanmean(np.where(elig, rvh, np.nan), axis=1)
        ew_r24, ew_r168 = wsum(np.nan_to_num(ew_r)[:, None], 24)[:, 0], wsum(np.nan_to_num(ew_r)[:, None], 168)[:, 0]
        F["rel24"] = ((lc - lag(lc, 24)) - ew_r24[:, None]) / np.sqrt(sig30 * 24)
        F["rel168"] = ((lc - lag(lc, 168)) - ew_r168[:, None]) / np.sqrt(sig30 * 168)
        b, c, cb = co_move(rh, ew_r, syms)
        F["beta168"], F["corr168"], F["corrbtc168"] = b, c, cb
        # news
        ni, na = news["n_inf"], news["n_all"]
        for w in (1, 24, 168):
            F[f"ninf{w}"] = np.log1p(wsum(ni, w))
        base_i, base_a = wsum(ni, W30) * 24 / W30, wsum(na, W30) * 24 / W30
        F["abninf24"] = np.log1p(wsum(ni, 24)) - np.log1p(base_i)
        F["nall24"] = np.log1p(wsum(na, 24))
        F["abnall24"] = np.log1p(wsum(na, 24)) - np.log1p(base_a)
        F["lqv30"] = np.log(np.maximum(qv30, 1e-9))
        dec_ns = (hours + pd.Timedelta("1h")).values.astype("datetime64[ns]").astype(np.int64)
        age_days = (dec_ns[:, None] - np.asarray(syms_first_cache(syms))[None, :]) / 86400e9
        F["lage"] = np.log(np.clip(age_days, 1.0, 365.0))
        X = np.stack([F[f] for f in FEATURES], axis=-1).astype(np.float32)
        cov_ok = (nret >= 30) & (wsum(mins, 24) >= 0.9 * 1440) & (wsum(mins, 168) >= 0.9 * 10080) & np.isfinite(sig30)
        feat_ok = cov_ok & np.isfinite(X).all(-1)
        S, extra = state(A, hours, syms, elig, rh, lc, sig30, rvh, ew_r, ew_rv, ew_r24, ew_r168, qv30, news)
        M = context(S, hours, news)
        ch = channels(rh, rvh, A, qv30, ni)
    return {"X": X, "feat_ok": feat_ok, "S": S, "M": M, "sig30": sig30, "qv30": qv30, "lc": lc, "rvh": rvh, "ch": ch,
            **extra}


_FIRST = {}


def syms_first_cache(syms):
    return [_FIRST[s] if s in _FIRST else _FIRST.setdefault(s, first_bar(s).value) for s in syms]


def co_move(rh, ew_r, syms, w=168):
    """168 h beta and correlation of each coin's hourly return with the EW market, and correlation with BTC, from
    hours where both are present."""
    def roll(x, y):
        v = np.isfinite(x) & np.isfinite(y)
        x0, y0 = np.where(v, x, 0.0), np.where(v, y, 0.0)
        n = wsum(v.astype(float), w)
        sx, sy = wsum(x0, w), wsum(y0, w)
        sxy, sxx, syy = wsum(x0 * y0, w), wsum(x0 * x0, w), wsum(y0 * y0, w)
        cov = sxy / n - sx * sy / n ** 2
        vx, vy = sxx / n - (sx / n) ** 2, syy / n - (sy / n) ** 2
        ok = n >= 0.9 * w
        return np.where(ok, cov / vy, np.nan), np.where(ok, cov / np.sqrt(vx * vy), np.nan)
    ew = np.broadcast_to(ew_r[:, None], rh.shape)
    beta, corr = roll(rh, ew)
    btc = rh[:, syms.index("BTCUSDT")]
    _, cb = roll(rh, np.broadcast_to(btc[:, None], rh.shape))
    return beta, corr, cb


def state(A, hours, syms, elig, rh, lc, sig30, rvh, ew_r, ew_rv, ew_r24, ew_r168, qv30, news):
    T, N = rh.shape
    S = np.full((T, len(STATE)), np.nan)
    S[:, 0], S[:, 1] = ew_r24, ew_r168
    ew_rv24 = wsum(np.nan_to_num(ew_rv)[:, None], 24)[:, 0]
    ew_sig30 = wsum(np.nan_to_num(ew_rv)[:, None], W30)[:, 0] / W30
    S[:, 2] = np.log(ew_rv24 / (24 * ew_sig30))
    r24 = lc - lag(lc, 24)
    r24e = np.where(elig, r24, np.nan)
    S[:, 6] = np.nanstd(r24e, axis=1) / np.sqrt(ew_rv24)
    S[:, 7] = np.nanmean(np.where(np.isfinite(r24e), (r24e > 0).astype(float), np.nan), axis=1)
    alt = np.ones(N, bool)
    alt[[syms.index("BTCUSDT"), syms.index("ETHUSDT")]] = False
    S[:, 8] = r24[:, syms.index("BTCUSDT")] - np.nanmean(np.where(elig & alt[None, :], r24, np.nan), axis=1)
    q24 = wsum(A["qvol"], 24)
    S[:, 9] = np.nanmean(np.where(elig, np.log(np.maximum(q24, 1e-9) / (24 * np.maximum(qv30, 1e-9))), np.nan), axis=1)
    m24 = wsum(news["m_inf"][:, None], 24)[:, 0]
    S[:, 10] = np.log1p(m24) - np.log1p(wsum(news["m_inf"][:, None], W30)[:, 0] * 24 / W30)
    tk = wsum(A["taker"], 24) / np.maximum(q24, 1e-30) - 0.5
    S[:, 11] = np.nanmean(np.where(elig, tk, np.nan), axis=1)
    # correlation structure of the current universe over 168 h and 24 h
    for k in range(168, T):
        cols = np.where(elig[k])[0]
        if len(cols) < 5:
            continue
        S[k, 3], S[k, 5] = corr_stats(rh[k - 167:k + 1, cols])
        c24, _ = corr_stats(rh[k - 23:k + 1, cols])
        S[k, 4] = c24 - S[k, 3]
    extra = {"ew_lrv24": np.log(ew_rv24), "btc_lrv24": np.log(wsum(rvh[:, [syms.index("BTCUSDT")]], 24)[:, 0]),
             "ew_r": ew_r, "m24": m24, "emb24": wsum(news["m_emb"], 24)}
    return S, extra


def corr_stats(R, min_share=0.9):
    """Mean pairwise correlation and absorption ratio (largest eigenvalue share) of the columns with >= 90% present
    rows; missing values are set to the column mean."""
    ok = np.isfinite(R).mean(0) >= min_share
    R = R[:, ok]
    if R.shape[1] < 5:
        return np.nan, np.nan
    mu = np.nanmean(R, 0)
    Z = np.where(np.isfinite(R), R - mu, 0.0)
    sd = np.sqrt((Z ** 2).sum(0))
    if (sd <= 0).any():
        return np.nan, np.nan
    C = (Z.T @ Z) / np.outer(sd, sd)
    n = C.shape[0]
    mean_off = (C.sum() - n) / (n * (n - 1))
    ev = np.linalg.eigvalsh(C)
    return mean_off, ev[-1] / n


def context(S, hours, news):
    dec = hours + pd.Timedelta("1h")
    hod, dow = dec.hour.to_numpy(), dec.dayofweek.to_numpy()
    m24 = wsum(news["m_inf"][:, None], 24)[:, 0]
    emb = wsum(news["m_emb"], 24)
    with np.errstate(invalid="ignore", divide="ignore"):
        pc = np.where(m24[:, None] > 0, emb / np.maximum(m24, 1)[:, None], 0.0)
    pc = np.where(np.isfinite(m24)[:, None], pc, np.nan)
    M = np.column_stack([S, np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24), np.sin(2 * np.pi * dow / 7),
                         np.cos(2 * np.pi * dow / 7), pc, np.where(np.isfinite(m24), (m24 == 0).astype(float), np.nan)])
    return M.astype(np.float32)


def channels(rh, rvh, A, qv30, ni):
    """Raw hourly channels for the sequence (normalised by the decision time's sigma30 and qv30 when sliced)."""
    tak = A["taker"] / np.maximum(A["qvol"], 1e-30) - 0.5
    return {"rh": rh, "rvh": rvh, "qv": A["qvol"], "tak": np.where(A["qvol"] > 0, tak, 0.0), "ninf": ni}


def sequence(ch, k, j, sig30, qv30, L=24):
    """[L, 5] for decision k, coin j: hourly return / sqrt(sig30), log(rv / sig30), log abnormal volume, taker - 0.5,
    log1p informative count; missing hours are 0 (and rv at its floor)."""
    s, q = sig30[k, j], qv30[k, j]
    sl = slice(k - L + 1, k + 1)
    r = np.nan_to_num(ch["rh"][sl, j] / np.sqrt(s))
    lrv = np.log(np.maximum(np.nan_to_num(ch["rvh"][sl, j]), 1e-4 * s) / s)
    av = np.log(np.maximum(ch["qv"][sl, j], 1e-9 * q) / q)
    return np.column_stack([r, lrv, av, ch["tak"][sl, j], np.log1p(np.nan_to_num(ch["ninf"][sl, j]))])


# ---------------------------------------------------------------- targets (§4)

def targets(A, hours, f, elig, H, end):
    """Variance and return targets for horizon H at each decision k (hours k+1..k+H). The guard is called with the
    last hour used."""
    guard.check(hours[-1] + pd.Timedelta("1h") - pd.Timedelta("1s"))
    if hours[-1] + pd.Timedelta("1h") - pd.Timedelta("1s") > end:
        raise SystemExit("targets beyond the allowed end")
    mins, nret, rv = A["minutes"], A["n_ret"], A["rv"]
    fwd = lambda x: np.concatenate([wsum(x, H)[H:], np.full((H,) + x.shape[1:], np.nan)])   # noqa: E731
    m_f, n_f, rv_f = fwd(mins), fwd(nret), fwd(rv)
    with np.errstate(divide="ignore", invalid="ignore"):
        RV = rv_f * 60.0 * H / n_f
        lc = f["lc"]
        R = np.concatenate([lc[H:] - lc[:-H], np.full((H, lc.shape[1]), np.nan)])
        ok = (m_f >= 0.9 * 60 * H) & (RV > 0) & np.isfinite(R) & elig & f["feat_ok"]
        y = np.log(RV / (H * f["sig30"]))
        Rm = np.where(ok, R, np.nan)
        res = R - np.nanmean(Rm, axis=1, keepdims=True)
        resn = res / np.sqrt(H * f["sig30"])
    return {"ok": ok, "RV": RV, "R": R, "y": y, "res": res, "resn": resn}


# ---------------------------------------------------------------- build

def build(start, stop, with_targets=True, news_path=None):
    end = guard.allowed_end()
    A, hours, syms, first = load_hourly(end)
    news, npath = load_news(hours, syms, news_path)
    elig, table = universe(A, hours, syms, first)
    f = features(A, hours, syms, elig, news)
    dec = hours + pd.Timedelta("1h")
    win = (dec >= pd.Timestamp(start, tz="UTC")) & (dec <= pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h"))
    out = {"hours": hours, "dec": dec, "syms": syms, "elig": elig, "table": table, "win": win, "f": f, "A": A,
           "news_path": npath}
    if with_targets:
        out["tg"] = {H: targets(A, hours, f, elig, H, end) for H in HZ}
    return out


def expected(A, hours, elig, win, H):
    """A1: the coin-hours that the coverage rules alone admit, from minute and return counts (no prices), by a code
    path separate from features() and targets(). Rows lost beyond these are unexplained."""
    mins, nret = A["minutes"], A["n_ret"]
    T = len(hours)
    pres = (mins > 0).astype(float)
    near = wsum(pres, 4) > 0                                   # a bar in hours k-3..k
    ok = (nret >= 30) & (wsum(mins, 24) >= 0.9 * 1440) & (wsum(mins, 168) >= 0.9 * 10080) \
        & (wsum(mins, W30) >= 0.9 * 60 * W30)
    for w in (1, 4, 24, 72, 168):
        ok &= lag(near.astype(float), w) > 0
    dec = hours + pd.Timedelta("1h")
    ok &= (dec >= NEWS_FULL)[:, None]
    fwd_m = np.concatenate([wsum(mins, H)[H:], np.full((H, mins.shape[1]), np.nan)])
    fwd_near = np.concatenate([near[H:], np.zeros((H, mins.shape[1]), bool)])
    ok &= (fwd_m >= 0.9 * 60 * H) & fwd_near
    in_grid = (np.arange(T) + H < T)[:, None]
    return ok & elig & win[:, None] & in_grid


NEWS_FULL = pd.Timestamp("2020-01-31 01:00", tz="UTC")    # first decision with 30 days of news history


def coverage(P):
    """Scored coin-hours per year and horizon against eligible coin-hours whose target window ends in the grid."""
    dec, win, elig = P["dec"], P["win"], P["elig"]
    T = len(dec)
    rep = {}
    for H, tg in P["tg"].items():
        in_grid = np.arange(T) + H < T
        e = elig & (win & in_grid)[:, None]
        s = tg["ok"] & e
        x = expected(P["A"], P["hours"], elig, win, H)
        for y in sorted(set(dec[win].year)):
            yr = (dec.year == y)[:, None]
            ne, ns, nx = int((e & yr).sum()), int((s & yr).sum()), int((x & yr).sum())
            rep[f"{y} H{H}"] = {"eligible": ne, "expected": nx, "scored": ns,
                                "share": round(ns / max(ne, 1), 5), "unexplained": round((nx - ns) / max(ne, 1), 5),
                                "scored_not_expected": int((s & ~x & yr).sum())}
    months = {m: len(v) for m, v in P["table"].items()}
    return rep, months


def main():
    a = sys.argv
    start = a[a.index("--start") + 1] if "--start" in a else str(DEC_START.date())
    stop = a[a.index("--stop") + 1] if "--stop" in a else "2021-12-31"
    P = build(start, stop)
    rep, months = coverage(P)
    print(json.dumps({"coverage": rep, "universe_sizes": months}, indent=1))


if __name__ == "__main__":
    main()
