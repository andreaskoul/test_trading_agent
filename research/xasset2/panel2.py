"""xa-2 §2.3–§4: the hourly panel on the point-in-time universe (xa-1 §3 without its news items).

Decision time t_k is the end of grid hour k (hours[k] + 1 h). Features at t_k use grid hours 0..k only; targets for
horizon H use hours k+1..k+H. The formulas are xa-1's (research/xasset/panel.py, whose helpers wsum, lag and ffill are
reused unchanged); the differences are PREREG_xasset2 §2.3 and §3:
* the universe of the month containing t_k is read from universe_<last>.json (daily-bar rules, point in time);
* the 23 price features are xa-1's 29 less its 6 news items; the age feature counts from the coin's history start
  (rule 5's restart), recorded per month in the universe record;
* the market state S_t has xa-1's 12 items less item 11 (abnormal headline count): 11 items;
* the context m_t is S_t plus hour-of-day and day-of-week (sine, cosine): 15 items;
* the sequence has 4 channels (xa-1's less log1p n_inf).
Features are computed in blocks of symbols (memory); every block uses the same market series.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/panel2.py [--start 2018-01-01] [--stop 2024-12-31]

prints coverage (scored and expected coin-hours per year and horizon) and the universe sizes.
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import hourly2 as H2  # noqa: E402
import window as W  # noqa: E402
import panel as PN  # noqa: E402  (xa-1: wsum, lag, ffill, corr_stats)

ROOT = H2.ROOT
XDIR = os.path.join(ROOT, "xasset2")
HZ = PN.HZ
W30 = PN.W30
wsum, lag, ffill = PN.wsum, PN.lag, PN.ffill
NEWS_F = ("ninf1", "ninf24", "ninf168", "abninf24", "nall24", "abnall24")
FEATURES = [f for f in PN.FEATURES if f not in NEWS_F]
STATE = [s for s in PN.STATE if s != "abnnews24"]
CONTEXT = STATE + ["hod_s", "hod_c", "dow_s", "dow_c"]
SEQ = ["r", "lrv", "avol", "tak"]
COLS = [c for c in H2.HR.COLS if c not in ("close", "last_open")]
BLOCK = 32


def code_sha():
    h = hashlib.sha256()
    for f in ("hourly2.py", "panel2.py", "universe.py", "window.py"):
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


# ---------------------------------------------------------------- inputs

def load_universe():
    last = W.last_month()
    u = json.load(open(os.path.join(XDIR, f"universe_{last}.json")))
    starts = {r["month"]: r.get("hist_start", {}) for r in u["months"]}
    return u["universe"], starts


def load_hourly(end):
    """Arrays [T, N] on the hourly grid from the first frozen month to end, checked against the manifest."""
    end = W.check(end)
    last = W.last_month()
    man = json.load(open(os.path.join(XDIR, f"hourly_manifest_{last}.json")))
    if man.get("bad"):
        raise SystemExit(f"input_defect: hourly manifest lists bad files {man['bad'][:5]}")
    files = man["files"]
    syms = sorted(man["symbols"], key=lambda s: (s not in ("BTCUSDT", "ETHUSDT"), s))
    first = min(k.split("/")[1] for k in files)
    hours = pd.date_range(pd.Timestamp(first + "-01", tz="UTC"), end.floor("h"), freq="h")
    T, N = len(hours), len(syms)
    A = {c: np.zeros((T, N)) for c in COLS}
    A["close"] = np.full((T, N), np.nan)
    col = {s: j for j, s in enumerate(syms)}
    for k, rec in files.items():
        s, m = k.split("/")
        if pd.Timestamp(m + "-01", tz="UTC") > end:
            continue
        p = os.path.join(H2.OUT2, s, f"{m}.parquet")
        if H2.HR.sha256(p) != rec["sha256"]:
            raise SystemExit(f"input_defect: {k} differs from the manifest")
        a = pd.read_parquet(p)
        idx = hours.get_indexer(a.index)
        ok = idx >= 0
        for c in A:
            A[c][idx[ok], col[s]] = a[c].to_numpy(float)[ok]
    return A, hours, syms


# ---------------------------------------------------------------- universe (§2.3)

def universe(hours, syms, uni, starts):
    """elig[k, j]: symbol j is in the universe of the month containing t_k = hours[k] + 1 h; start[k, j]: its history
    start (ns) for that month, NaN elsewhere."""
    dec = hours + pd.Timedelta("1h")
    T, N = len(hours), len(syms)
    elig = np.zeros((T, N), bool)
    start = np.full((T, N), np.nan)
    col = {s: j for j, s in enumerate(syms)}
    mon = dec.tz_localize(None).to_period("M").astype(str)
    table = {}
    for m, ss in uni.items():
        rows = np.where(mon == m)[0]
        if len(rows) == 0:
            continue
        js = [col[s] for s in ss if s in col]
        if len(js) != len(ss):
            raise SystemExit(f"input_defect: universe {m} has symbols without hourly bars: "
                             f"{sorted(set(ss) - set(col))[:5]}")
        elig[np.ix_(rows, js)] = True
        for s in ss:
            start[rows, col[s]] = pd.Timestamp(starts[m][s], tz="UTC").value
        table[m] = list(ss)
    return elig, start, table


# ---------------------------------------------------------------- features (§3)

def market_series(A, elig, syms):
    with np.errstate(divide="ignore", invalid="ignore"):
        nret = A["n_ret"]
        lc_raw = np.log(A["close"])
        lc = ffill(lc_raw, 3)
        rh = lc_raw - lag(lc_raw, 1)
        rvh = np.where(nret > 0, A["rv"] * 60.0 / np.maximum(nret, 1), np.nan)
        ew_r = np.nanmean(np.where(elig, rh, np.nan), axis=1)
        ew_rv = np.nanmean(np.where(elig, rvh, np.nan), axis=1)
    ew_r24 = wsum(np.nan_to_num(ew_r)[:, None], 24)[:, 0]
    ew_r168 = wsum(np.nan_to_num(ew_r)[:, None], 168)[:, 0]
    return {"lc": lc, "rh": rh, "rvh": rvh, "ew_r": ew_r, "ew_rv": ew_rv, "ew_r24": ew_r24, "ew_r168": ew_r168,
            "btc_rh": rh[:, syms.index("BTCUSDT")]}


def co_move(rh, ew_r, btc, w=168):
    """xa-1's co_move for a block of columns: 168 h beta and correlation with the EW market, correlation with BTC."""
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
    with np.errstate(divide="ignore", invalid="ignore"):
        beta, corr = roll(rh, np.broadcast_to(ew_r[:, None], rh.shape))
        _, cb = roll(rh, np.broadcast_to(btc[:, None], rh.shape))
    return beta, corr, cb


def coin_block(A, cols, mk, hours, start):
    """The 23 features, the coverage flag and sigma30 / qv30 for the symbols `cols` (xa-1's formulas)."""
    a = {c: A[c][:, cols] for c in A}
    mins, nret = a["minutes"], a["n_ret"]
    lc, rh = mk["lc"][:, cols], mk["rh"][:, cols]
    with np.errstate(divide="ignore", invalid="ignore"):
        m30 = wsum(mins, W30)
        sig30 = np.where(m30 >= 0.9 * 60 * W30, wsum(a["rv"], W30) * 60.0 / wsum(nret, W30), np.nan)
        sig30 = np.where(sig30 > 0, sig30, np.nan)
        qv30 = wsum(a["qvol"], W30) / W30
        tr30 = wsum(a["trades"], W30) / W30
        F = {}
        for w in (1, 4, 24, 72, 168):
            F[f"ret{w}"] = (lc - lag(lc, w)) / np.sqrt(sig30 * w)
        for w in (1, 4, 24, 168):
            rvw = wsum(a["rv"], w) * 60.0 * w / wsum(nret, w)
            F[f"rrv{w}"] = np.log(np.maximum(rvw, 1e-4 * w * sig30) / (w * sig30))
        F["lsig30"] = np.log(sig30)
        F["down24"] = wsum(a["rv_down"], 24) / np.maximum(wsum(a["rv"], 24), 1e-30)
        for w in (1, 24):
            q = wsum(a["qvol"], w)
            F[f"avol{w}"] = np.log(np.maximum(q, 1e-9 * qv30) / (w * qv30))
            F[f"tak{w}"] = wsum(a["taker"], w) / np.maximum(q, 1e-30) - 0.5
        F["atr24"] = np.log(np.maximum(wsum(a["trades"], 24), 1.0) / (24 * tr30))
        F["rel24"] = ((lc - lag(lc, 24)) - mk["ew_r24"][:, None]) / np.sqrt(sig30 * 24)
        F["rel168"] = ((lc - lag(lc, 168)) - mk["ew_r168"][:, None]) / np.sqrt(sig30 * 168)
        F["beta168"], F["corr168"], F["corrbtc168"] = co_move(rh, mk["ew_r"], mk["btc_rh"])
        F["lqv30"] = np.log(np.maximum(qv30, 1e-9))
        dec_ns = (hours + pd.Timedelta("1h")).values.astype("datetime64[ns]").astype(np.int64).astype(float)
        F["lage"] = np.log(np.clip((dec_ns[:, None] - start[:, cols]) / 86400e9, 1.0, 365.0))
        X = np.stack([F[f] for f in FEATURES], axis=-1).astype(np.float32)
        cov_ok = (nret >= 30) & (wsum(mins, 24) >= 0.9 * 1440) & (wsum(mins, 168) >= 0.9 * 10080) \
            & np.isfinite(sig30)
    return X, cov_ok & np.isfinite(X).all(-1), sig30, qv30


def features(A, hours, syms, elig, start):
    T, N = A["minutes"].shape
    mk = market_series(A, elig, syms)
    X = np.empty((T, N, len(FEATURES)), np.float32)
    feat_ok = np.zeros((T, N), bool)
    sig30, qv30 = np.full((T, N), np.nan), np.full((T, N), np.nan)
    for b in range(0, N, BLOCK):
        cols = np.arange(b, min(b + BLOCK, N))
        X[:, cols], feat_ok[:, cols], sig30[:, cols], qv30[:, cols] = coin_block(A, cols, mk, hours, start)
    S, extra = state(A, syms, elig, mk, sig30, qv30)
    M = context(S, hours)
    with np.errstate(divide="ignore", invalid="ignore"):
        tak = A["taker"] / np.maximum(A["qvol"], 1e-30) - 0.5
    ch = {"rh": mk["rh"].astype(np.float32), "rvh": mk["rvh"].astype(np.float32),
          "qv": A["qvol"].astype(np.float32), "tak": np.where(A["qvol"] > 0, tak, 0.0).astype(np.float32)}
    return {"X": X, "feat_ok": feat_ok, "S": S, "M": M, "sig30": sig30, "qv30": qv30, "lc": mk["lc"], "ch": ch,
            "ew_r": mk["ew_r"], **extra}


def state(A, syms, elig, mk, sig30, qv30):
    """xa-1's market state less its news item (11 items, in the order of STATE)."""
    rh, lc, rvh = mk["rh"], mk["lc"], mk["rvh"]
    T, N = rh.shape
    S = np.full((T, len(STATE)), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        S[:, 0], S[:, 1] = mk["ew_r24"], mk["ew_r168"]
        ew_rv24 = wsum(np.nan_to_num(mk["ew_rv"])[:, None], 24)[:, 0]
        ew_sig30 = wsum(np.nan_to_num(mk["ew_rv"])[:, None], W30)[:, 0] / W30
        S[:, 2] = np.log(ew_rv24 / (24 * ew_sig30))
        r24 = lc - lag(lc, 24)
        r24e = np.where(elig, r24, np.nan)
        S[:, 6] = np.nanstd(r24e, axis=1) / np.sqrt(ew_rv24)
        S[:, 7] = np.nanmean(np.where(np.isfinite(r24e), (r24e > 0).astype(float), np.nan), axis=1)
        alt = np.ones(N, bool)
        alt[[syms.index("BTCUSDT"), syms.index("ETHUSDT")]] = False
        S[:, 8] = r24[:, syms.index("BTCUSDT")] - np.nanmean(np.where(elig & alt[None, :], r24, np.nan), axis=1)
        q24 = wsum(A["qvol"], 24)
        S[:, 9] = np.nanmean(np.where(elig, np.log(np.maximum(q24, 1e-9) / (24 * np.maximum(qv30, 1e-9))), np.nan),
                             axis=1)
        tk = wsum(A["taker"], 24) / np.maximum(q24, 1e-30) - 0.5
        S[:, 10] = np.nanmean(np.where(elig, tk, np.nan), axis=1)
        for k in range(168, T):
            cols = np.where(elig[k])[0]
            if len(cols) < 5:
                continue
            S[k, 3], S[k, 5] = PN.corr_stats(rh[k - 167:k + 1, cols])
            c24, _ = PN.corr_stats(rh[k - 23:k + 1, cols])
            S[k, 4] = c24 - S[k, 3]
        extra = {"ew_lrv24": np.log(ew_rv24),
                 "btc_lrv24": np.log(wsum(rvh[:, [syms.index("BTCUSDT")]], 24)[:, 0])}
    return S, extra


def context(S, hours):
    dec = hours + pd.Timedelta("1h")
    hod, dow = dec.hour.to_numpy(), dec.dayofweek.to_numpy()
    return np.column_stack([S, np.sin(2 * np.pi * hod / 24), np.cos(2 * np.pi * hod / 24),
                            np.sin(2 * np.pi * dow / 7), np.cos(2 * np.pi * dow / 7)]).astype(np.float32)


def sequences(f, k, j, L=24):
    """[n, L, 4]: hourly return / sqrt(sig30), log(rv / sig30), log abnormal volume, taker - 0.5 (xa-1's channels
    less the headline count); missing hours are 0 (rv at its floor)."""
    ch, s, q = f["ch"], f["sig30"][k, j], f["qv30"][k, j]
    kk = k[:, None] + np.arange(-L + 1, 1)[None, :]
    jj = j[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.nan_to_num(ch["rh"][kk, jj] / np.sqrt(s)[:, None])
        lrv = np.log(np.maximum(np.nan_to_num(ch["rvh"][kk, jj]), 1e-4 * s[:, None]) / s[:, None])
        av = np.log(np.maximum(ch["qv"][kk, jj], 1e-9 * q[:, None]) / q[:, None])
    return np.stack([r, lrv, av, ch["tak"][kk, jj]], axis=-1).astype(np.float32)


# ---------------------------------------------------------------- targets (§4, xa-1's)

def targets(A, hours, f, elig, H, end):
    """Variance and return targets for horizon H at each decision k (hours k+1..k+H)."""
    W.check(hours[-1] + pd.Timedelta("1h") - pd.Timedelta("1s"))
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


# ---------------------------------------------------------------- build and coverage

def build(start, stop, with_targets=True, end=None):
    end = W.allowed_end() if end is None else W.check(end)
    A, hours, syms = load_hourly(end)
    uni, starts = load_universe()
    elig, hstart, table = universe(hours, syms, uni, starts)
    f = features(A, hours, syms, elig, hstart)
    dec = hours + pd.Timedelta("1h")
    win = (dec >= pd.Timestamp(start, tz="UTC")) & (dec <= pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h"))
    out = {"hours": hours, "dec": dec, "syms": syms, "elig": elig, "table": table, "win": win, "f": f, "A": A}
    if with_targets:
        out["tg"] = {H: targets(A, hours, f, elig, H, end) for H in HZ}
    return out


def expected(A, hours, elig, win, H):
    """xa-1 A1 (a): the coin-hours that the coverage rules alone admit, from minute and return counts (no prices), by a
    code path separate from features() and targets() (xa-1's, without its news start)."""
    mins, nret = A["minutes"], A["n_ret"]
    T = len(hours)
    near = wsum((mins > 0).astype(float), 4) > 0
    ok = (nret >= 30) & (wsum(mins, 24) >= 0.9 * 1440) & (wsum(mins, 168) >= 0.9 * 10080) \
        & (wsum(mins, W30) >= 0.9 * 60 * W30)
    for w in (1, 4, 24, 72, 168):
        ok &= lag(near.astype(float), w) > 0
    fwd_m = np.concatenate([wsum(mins, H)[H:], np.full((H, mins.shape[1]), np.nan)])
    fwd_near = np.concatenate([near[H:], np.zeros((H, mins.shape[1]), bool)])
    ok &= (fwd_m >= 0.9 * 60 * H) & fwd_near
    in_grid = (np.arange(T) + H < T)[:, None]
    return ok & elig & win[:, None] & in_grid


def coverage(P):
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
    return rep, {m: len(v) for m, v in P["table"].items()}


GATE = {"unexplained_max_share": 0.001, "scored_min_share": 0.95, "min_symbols": 25}     # A7 item 1: xa-1 A1 (a)-(c)


def coverage_conditions(rep, months, gate=GATE):
    """A7 item 1's three conditions on coverage()'s counts, from the integer fields: (a) cells where expected - scored
    exceeds 0.1% of eligible, or a scored row is not expected; (b) cells with scored < 95% of eligible; (c) months of
    `months` (the caller's window) with fewer than 25 eligible symbols. read2.gate fails on any; dev_coverage records
    them for the development years."""
    a = {k: {"short": v["expected"] - v["scored"], "eligible": v["eligible"],
             "scored_not_expected": v["scored_not_expected"]}
         for k, v in rep.items()
         if v["expected"] - v["scored"] > gate["unexplained_max_share"] * v["eligible"] or v["scored_not_expected"] > 0}
    b = {k: round(v["scored"] / max(v["eligible"], 1), 5) for k, v in rep.items()
         if v["scored"] < gate["scored_min_share"] * v["eligible"]}
    c = {m: n for m, n in sorted(months.items()) if n < gate["min_symbols"]}
    return a, b, c


def main():
    a = sys.argv
    uni, _ = load_universe()
    start = a[a.index("--start") + 1] if "--start" in a else min(uni) + "-01"
    stop = a[a.index("--stop") + 1] if "--stop" in a else "2024-12-31"
    P = build(start, stop)
    rep, months = coverage(P)
    print(json.dumps({"coverage": rep, "universe_sizes": months}, indent=1))


if __name__ == "__main__":
    main()
