"""Measures of PREREG_news_events.md §2 and §5: minute prices around isolated headlines, against quiet controls.

Minute grid: Binance 1-minute klines indexed by open time; the return of minute m is log close(m) − log close(m − 1),
the move over [m, m + 1). Minute 0 of an event is floor(publication time), so its return contains the publication.

measure(r, i0, kept_idx_times, ...) works on integer minute positions; run(coin, cls, ...) returns per-event abnormal
values; boot(...) the day-clustered bootstrap.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import binance_load as BL  # noqa: E402
import guard  # noqa: E402
import heads as HD  # noqa: E402

SEED = 20261209
DAY = 1440
PRE, POST = 30, 120
SIG_END = 31                       # σ window: the 1,440 minutes ending at m0 − 31
BINS = [(-30, -15), (-15, -5), (-5, 0), (0, 1), (1, 5), (5, 15), (15, 30), (30, 60), (60, 120)]
W1, W2, WT = (5, 30), (30, 90), (30, 90)
GRID0 = pd.Timestamp("2019-12-01", tz="UTC")


def minute_grid(sym, end=HD.END):
    """Close-to-close log returns on the full minute grid GRID0 .. end (NaN where a minute is missing)."""
    end = guard.check(end)
    d, _ = BL.klines(sym)
    d = d.loc[(d.index >= GRID0 - pd.Timedelta(minutes=1)) & (d.index <= end)]
    d = d[~d.index.duplicated()]
    full = pd.date_range(GRID0 - pd.Timedelta(minutes=1), end.floor("min"), freq="1min", tz="UTC")
    c = d["close"].astype(float).reindex(full)
    r = np.log(c).diff().iloc[1:]
    return r


class Grid:
    def __init__(self, r):
        self.t0 = r.index[0]
        self.r = r.values.astype(float)
        self.n = len(self.r)
        ok = np.isfinite(self.r)
        self.a = np.where(ok, np.abs(self.r), 0.0)
        self.sq = np.where(ok, self.r ** 2, 0.0)
        self.rr = np.where(ok, self.r, 0.0)
        self.cA = np.r_[0.0, np.cumsum(self.a)]
        self.cS = np.r_[0.0, np.cumsum(self.sq)]
        self.cR = np.r_[0.0, np.cumsum(self.rr)]
        self.cM = np.r_[0, np.cumsum(~ok)]

    def pos(self, t):
        return ((pd.DatetimeIndex(t) - self.t0) // pd.Timedelta(minutes=1)).values.astype(np.int64)

    def s(self, cum, i, lo, hi):
        return cum[i + hi] - cum[i + lo]


def measure(G, i, sq=False):
    """Per position i (array): validity, σ, bin activities, continuation pieces. Bins are [lo, hi) minutes from i."""
    i = np.asarray(i, np.int64)
    inside = (i - SIG_END - DAY + 1 >= 0) & (i + POST <= G.n)
    j = np.where(inside, i, DAY + SIG_END)
    miss = G.s(G.cM, j, -PRE, POST) + G.s(G.cM, j, -SIG_END - DAY + 1, -SIG_END + 1)
    valid = inside & (miss == 0)
    cum = G.cS if sq else G.cA
    sig = G.s(cum, j, -SIG_END - DAY + 1, -SIG_END + 1) / DAY
    sig = np.where(sig > 0, sig, np.nan)
    act = np.column_stack([G.s(cum, j, lo, hi) / (hi - lo) / sig for lo, hi in BINS])
    ret = lambda lo, hi: G.s(G.cR, j, lo, hi)  # noqa: E731
    sigA = G.s(G.cA, j, -SIG_END - DAY + 1, -SIG_END + 1) / DAY
    sigA = np.where(sigA > 0, sigA, np.nan)
    s5, s30 = np.sign(ret(0, 5)), np.sign(ret(0, 30))
    cont = np.column_stack([s5 * ret(*W1) / sigA, s5 * ret(*W2) / sigA, s30 * ret(*WT) / sigA])
    first15 = G.s(cum, j, 0, 15) / 15 / sig
    return valid, act, cont, first15


def quiet(G, i, kept_pos):
    """True where no kept headline was published in [i − 30, i] (minute positions; a headline in minute i counts)."""
    lo = np.searchsorted(kept_pos, i - PRE, "left")
    hi = np.searchsorted(kept_pos, i, "right")
    return (hi - lo) == 0


OFFSETS = tuple(range(-60, 61, 15))                 # amendment E1: ±60 minutes around the same minute of day
PSEUDO_ORDER = (0, 15, -15, 30, -30, 45, -45, 60, -60)


def admissible(G, i, kept_pos, sq=False):
    v, a, c, f = measure(G, i, sq)
    return v & quiet(G, i, kept_pos) & np.isfinite(f), a, c, f


def abnormal(G, i0, kept_pos, sq=False, pseudo=False):
    """Event minus the mean of its admissible controls: every quiet, complete minute i0 − k·1440 + δ (k = 1..7,
    δ in OFFSETS), at least 3 (amendment E1). pseudo=True: the event is replaced by the first admissible minute of
    i0 − 8·1440 + δ (δ in PSEUDO_ORDER), and its controls are taken the same way from that minute."""
    base = np.asarray(i0, np.int64)
    if pseudo:
        found = np.zeros(len(base), bool)
        pick = base - 8 * DAY
        for d in PSEUDO_ORDER:
            ok = admissible(G, base - 8 * DAY + d, kept_pos, sq)[0] & ~found
            pick = np.where(ok, base - 8 * DAY + d, pick)
            found |= ok
        base = pick
    ve, ae, ce, fe = measure(G, base, sq)
    if pseudo:
        ve = ve & found
    acts, conts, firsts, cnt = 0.0, 0.0, 0.0, np.zeros(len(base))
    for k in range(1, 8):
        for d in OFFSETS:
            ok, ac, cc, fc = admissible(G, base - k * DAY + d, kept_pos, sq)
            cnt += ok
            acts = acts + np.where(ok[:, None], ac, 0.0)
            conts = conts + np.where(ok[:, None], cc, 0.0)
            firsts = firsts + np.where(ok, fc, 0.0)
    enough = cnt >= 3
    den = np.where(enough, cnt, np.nan)
    keep = ve & enough & np.isfinite(fe)
    return {"keep": keep, "drop_missing": ~ve, "drop_controls": ve & ~enough, "n_controls": cnt,
            "act": ae - acts / den[:, None], "cont": ce - conts / den[:, None], "first15": fe - firsts / den,
            "act_raw": ae, "first15_raw": fe}


def boot(values, days, draws=10_000, seed=SEED, stat=None):
    """Day-clustered bootstrap. values: per-event scalars or vectors; stat(sum_vector, count) -> scalar or vector
    (default: the mean of the first column). Returns (point, lo, hi), each a float or an array."""
    v = np.asarray(values, float)
    if v.ndim == 1:
        v = v[:, None]
    ok = np.all(np.isfinite(v), axis=1)
    v, days = v[ok], np.asarray(days)[ok]
    if not len(v):
        return np.nan, np.nan, np.nan
    u, inv = np.unique(days, return_inverse=True)
    S = np.zeros((len(u), v.shape[1]))
    np.add.at(S, inv, v)
    C = np.bincount(inv, minlength=len(u)).astype(float)
    stat = stat or (lambda s, c: s[..., 0] / c)
    point = np.asarray(stat(S.sum(0), C.sum()), float)
    rng = np.random.default_rng(seed)
    out = []
    for b0 in range(0, draws, 1000):
        idx = rng.integers(0, len(u), (min(1000, draws - b0), len(u)))
        out.append(np.asarray(stat(S[idx].sum(1), C[idx].sum(1)), float))
    out = np.concatenate(out, 0)
    lo, hi = np.quantile(out, [0.025, 0.975], axis=0)
    if point.ndim == 0:
        return float(point), float(lo), float(hi)
    return point, lo, hi


def mean_stat(s, c):
    return s / (c[..., None] if np.ndim(c) else c)


def speed_stat(cuts):
    """Share of cumulative abnormal activity over [0, 60) reached by each cut (minutes), from per-bin means."""
    widths = np.array([hi - lo for lo, hi in BINS])
    post = [k for k, (lo, hi) in enumerate(BINS) if lo >= 0 and hi <= 60]

    def f(s, c):
        m = s / (c[..., None] if np.ndim(c) else c)
        mass = m[..., post] * widths[post]
        tot = mass.sum(-1)
        ends = np.array([BINS[k][1] for k in post])
        return np.stack([mass[..., ends <= x].sum(-1) / tot for x in cuts], -1)
    return f
