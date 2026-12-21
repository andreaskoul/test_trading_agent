"""xa-1 §5: data assembly and the models (V0 HAR-X, ridge, LightGBM, k-means buckets, the deep cross-asset net D).

Every model is fitted on training rows chosen by the caller (evalx.train_mask) and returns forecasts for the rows it
is asked about. Standardisation statistics, smearing factors and penalties come from training rows only.
"""
import numpy as np
import pandas as pd

import panel as PN

HZ = PN.HZ
TASKS = [f"vol{H}" for H in HZ] + [f"ret{H}" for H in HZ]
HAR_COLS = ["rrv1", "rrv4", "rrv24", "rrv168", "lsig30"]


# ---------------------------------------------------------------- assembly

def assemble(P, start=PN.DEC_START):
    """Rows = eligible coin-hours with defined features and decisions >= start. Targets carry their own masks."""
    f, dec = P["f"], P["dec"]
    base = P["elig"] & f["feat_ok"] & (dec >= start)[:, None]
    k, j = np.nonzero(base)
    D = {"k": k, "j": j, "dec": dec[k], "X": f["X"][k, j], "M": f["M"][k], "S": f["S"][k],
         "sig30": f["sig30"][k, j], "ew_lrv24": f["ew_lrv24"][k], "btc_lrv24": f["btc_lrv24"][k]}
    for H in HZ:
        tg = P["tg"][H]
        D[f"ok{H}"] = tg["ok"][k, j]
        for c in ("y", "R", "res", "resn", "RV"):
            D[f"{c}{H}"] = tg[c][k, j]
    D["seq"] = sequences(f, k, j)
    return D


def sequences(f, k, j, L=24):
    """[n, L, 5] sequence channels (panel.sequence, vectorised)."""
    ch, s, q = f["ch"], f["sig30"][k, j], f["qv30"][k, j]
    kk = k[:, None] + np.arange(-L + 1, 1)[None, :]
    jj = j[:, None]
    r = np.nan_to_num(ch["rh"][kk, jj] / np.sqrt(s)[:, None])
    lrv = np.log(np.maximum(np.nan_to_num(ch["rvh"][kk, jj]), 1e-4 * s[:, None]) / s[:, None])
    av = np.log(np.maximum(ch["qv"][kk, jj], 1e-9 * q[:, None]) / q[:, None])
    tak = ch["tak"][kk, jj]
    ni = np.log1p(np.nan_to_num(ch["ninf"][kk, jj]))
    return np.stack([r, lrv, av, tak, ni], axis=-1).astype(np.float32)


class Std:
    """Column standardisation from training rows; non-finite values become 0 (the training mean); clip at ±5."""
    def __init__(self, Z):
        self.mu = np.nanmean(Z, 0)
        self.sd = np.nanstd(Z, 0)
        self.sd[~(self.sd > 0)] = 1.0
        self.mu = np.nan_to_num(self.mu)

    def __call__(self, Z):
        out = (Z - self.mu) / self.sd
        return np.clip(np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0), -5, 5).astype(np.float32)


def tab(D, idx):
    return np.concatenate([D["X"][idx], D["M"][idx]], axis=1)


# ---------------------------------------------------------------- V0: HAR-X (and B-vol)

def har_design(D, idx, buckets=None, n_b=6):
    cols = [PN.FEATURES.index(c) for c in HAR_COLS]
    dec = pd.DatetimeIndex(D["dec"][idx])
    hod = np.eye(24)[dec.hour.to_numpy()][:, 1:]
    dow = np.eye(7)[dec.dayofweek.to_numpy()][:, 1:]
    parts = [np.ones((len(idx), 1)), D["X"][idx][:, cols], D["ew_lrv24"][idx, None], D["btc_lrv24"][idx, None], hod, dow]
    if buckets is not None:
        parts.append(np.eye(n_b)[buckets][:, 1:])
    Z = np.concatenate(parts, axis=1)
    return np.nan_to_num(Z, nan=0.0)


def fit_har(D, tr, H, buckets=None):
    m = tr & D[f"ok{H}"]
    Z = har_design(D, np.where(m)[0], None if buckets is None else buckets[m])
    y = D[f"y{H}"][m]
    beta, *_ = np.linalg.lstsq(Z, y, rcond=None)
    smear = float(np.mean(np.exp(y - Z @ beta)))
    return {"beta": beta, "smear": smear, "H": H}


def pred_har(mod, D, idx, buckets=None):
    Z = har_design(D, idx, buckets)
    yhat = Z @ mod["beta"]
    return yhat, np.exp(yhat) * mod["smear"] * mod["H"] * D["sig30"][idx]


# ---------------------------------------------------------------- ridge and LightGBM

def task_target(D, task):
    H = int(task[3:])
    if task.startswith("vol"):
        return D[f"y{H}"], D[f"ok{H}"]
    return np.clip(D[f"resn{H}"], -5, 5), D[f"ok{H}"]


def fit_ridge(D, tr, fit_part, stop_part, task, grid=tuple(10.0 ** np.arange(-2, 5))):
    y, ok = task_target(D, task)
    trm = tr & ok
    std = Std(tab(D, np.where(trm)[0]))
    Zf, yf = std(tab(D, np.where(fit_part & ok)[0])), y[fit_part & ok]
    Zs, ys = std(tab(D, np.where(stop_part & ok)[0])), y[stop_part & ok]
    best = None
    for a in grid:
        b = ridge_solve(Zf, yf, a)
        e = np.mean((ys - (Zs @ b[1:] + b[0])) ** 2)
        if best is None or e < best[0]:
            best = (e, a)
    Z, yy = std(tab(D, np.where(trm)[0])), y[trm]
    b = ridge_solve(Z, yy, best[1])
    smear = float(np.mean(np.exp(yy - (Z @ b[1:] + b[0])))) if task.startswith("vol") else 1.0
    return {"b": b, "std": std, "alpha": best[1], "smear": smear, "task": task}


def ridge_solve(Z, y, a):
    mz, my = Z.mean(0), y.mean()
    Zc = Z - mz
    w = np.linalg.solve(Zc.T @ Zc + a * len(y) / 100.0 * np.eye(Z.shape[1]), Zc.T @ (y - my))   # λ = 10^k n / 100
    return np.r_[my - mz @ w, w]


def pred_ridge(mod, D, idx):
    Z = mod["std"](tab(D, idx))
    return Z @ mod["b"][1:] + mod["b"][0]


def fit_lgbm(D, tr, fit_part, stop_part, task, seed=0, threads=4):
    import lightgbm as lgb
    y, ok = task_target(D, task)
    std = Std(tab(D, np.where(tr & ok)[0]))
    fi, si = np.where(fit_part & ok)[0], np.where(stop_part & ok)[0]
    params = {"objective": "regression", "num_leaves": 31, "learning_rate": 0.05, "min_data_in_leaf": 500,
              "feature_fraction": 0.8, "bagging_fraction": 0.8, "bagging_freq": 1, "seed": seed, "verbose": -1,
              "num_threads": threads}
    dtr = lgb.Dataset(std(tab(D, fi)), y[fi])
    dva = lgb.Dataset(std(tab(D, si)), y[si], reference=dtr)
    bst = lgb.train(params, dtr, num_boost_round=2000, valid_sets=[dva],
                    callbacks=[lgb.early_stopping(50, verbose=False)])
    smear = 1.0
    if task.startswith("vol"):
        smear = float(np.mean(np.exp(y[si] - bst.predict(std(tab(D, si)), num_iteration=bst.best_iteration))))
    return {"bst": bst, "std": std, "smear": smear, "task": task, "rounds": int(bst.best_iteration)}


def pred_lgbm(mod, D, idx):
    return mod["bst"].predict(mod["std"](tab(D, idx)), num_iteration=mod["bst"].best_iteration)


def vol_forecast(yhat, smear, H, sig30):
    return np.exp(yhat) * smear * H * sig30


# ---------------------------------------------------------------- buckets (§5 B)

def fit_buckets(S_dec, k=6, seed=0):
    from sklearn.cluster import KMeans
    ok = np.isfinite(S_dec).all(1)
    mu, sd = S_dec[ok].mean(0), S_dec[ok].std(0)
    km = KMeans(n_clusters=k, init="k-means++", n_init=50, random_state=seed).fit((S_dec[ok] - mu) / sd)
    return {"mu": mu, "sd": sd, "C": km.cluster_centers_}


def assign_buckets(B, S):
    """Nearest centroid over the finite coordinates (scaled by the number used)."""
    Z = (S - B["mu"]) / B["sd"]
    fin = np.isfinite(Z)
    Zf = np.where(fin, Z, 0.0)
    d = ((Zf[:, None, :] - B["C"][None, :, :]) ** 2 * fin[:, None, :]).sum(-1) / np.maximum(fin.sum(1), 1)[:, None]
    return d.argmin(1)


# ---------------------------------------------------------------- D: the deep cross-asset network

def _torch():
    import torch
    import torch.nn as nn
    return torch, nn


def build_net(fx, fm, d, L, heads=4, drop=0.1, seq_c=5):
    torch, nn = _torch()

    class XNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.mx = nn.Sequential(nn.Linear(fx, d), nn.GELU(), nn.Linear(d, d))
            self.conv = nn.Sequential(nn.Conv1d(seq_c, d, 3, padding=1), nn.GELU(),
                                      nn.Conv1d(d, d, 3, padding=2, dilation=2), nn.GELU())
            self.cproj = nn.Linear(2 * d, d)
            self.mm = nn.Sequential(nn.Linear(fm, d), nn.GELU())
            self.gam, self.bet = nn.Linear(d, d), nn.Linear(d, d)
            self.L = L
            if L > 0:
                layer = nn.TransformerEncoderLayer(d, heads, 2 * d, drop, batch_first=True, norm_first=True,
                                                   activation="gelu")
                self.enc = nn.TransformerEncoder(layer, L, enable_nested_tensor=False)
            self.drop = nn.Dropout(drop)
            self.head = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 6))

        def forward(self, x, seq, m, pad):
            B, N, _ = x.shape
            c = self.conv(seq.reshape(B * N, seq.shape[2], seq.shape[3]).transpose(1, 2))
            c = self.cproj(torch.cat([c.mean(-1), c[..., -1]], -1)).reshape(B, N, -1)
            e = self.mx(x) + c
            g = self.mm(m)
            e = (1 + self.gam(g))[:, None, :] * e + self.bet(g)[:, None, :]
            e = self.drop(e)
            if self.L > 0:
                e = self.enc(e, src_key_padding_mask=pad)
            return self.head(e)

    return XNet()


def group_by_time(k_rows):
    """Row indices grouped by decision index, padded to the largest group: G [n_times, n_max] (-1 = pad)."""
    s = pd.Series(np.arange(len(k_rows))).groupby(np.asarray(k_rows))
    groups = [g.values for _, g in s]
    n_max = max(len(g) for g in groups)
    G = np.full((len(groups), n_max), -1, np.int64)
    for i, g in enumerate(groups):
        G[i, :len(g)] = g
    return G, np.array(sorted(s.groups.keys()))


class DTask:
    """Inputs and targets for D on a set of rows, with the training standardisation."""
    def __init__(self, D, rows, sx, sm, tstats, no_news=False):
        self.x = sx(D["X"][rows])
        self.m = sm(D["M"][rows])
        self.seq = D["seq"][rows].copy()
        if no_news:
            self.x[:, NEWS_X] = 0.0
            self.m[:, NEWS_M] = 0.0
            self.seq[..., 4] = 0.0
        Y = np.zeros((len(rows), 6), np.float32)
        W = np.zeros((len(rows), 6), np.float32)
        for i, t in enumerate(TASKS):
            y, ok = task_target(D, t)
            mu, sd = tstats[t]
            v = (y[rows] - mu) / sd
            good = ok[rows] & np.isfinite(v)
            Y[good, i], W[good, i] = v[good], 1.0
        self.Y, self.W = Y, W
        self.G, self.kk = group_by_time(D["k"][rows])


NEWS_X = [PN.FEATURES.index(c) for c in ("ninf1", "ninf24", "ninf168", "abninf24", "nall24", "abnall24")]
NEWS_M = [PN.CONTEXT.index(c) for c in ["abnnews24"] + [f"pc{i}" for i in range(16)] + ["nonews"]]


def _batch(T, gi, torch):
    G = T.G[gi]
    pad = G < 0
    r = np.where(pad, 0, G)
    x = torch.from_numpy(T.x[r])
    seq = torch.from_numpy(T.seq[r])
    m = torch.from_numpy(T.m[r[:, 0]])
    Y = torch.from_numpy(T.Y[r])
    W = torch.from_numpy(T.W[r] * (~pad)[..., None])
    return x, seq, m, torch.from_numpy(pad), Y, W


def fit_d(D, fit_rows, stop_rows, cfg, seed, no_news=False, max_epochs=25, patience=3, batch=32, sub=1, log=None):
    """Train one D on fit_rows with early stopping on stop_rows. Returns the model and its standardisation.
    sub > 1 trains on every sub-th decision time of the fit span (all rows at those times)."""
    torch, nn = _torch()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    allr = np.r_[fit_rows, stop_rows]
    sx, sm = Std(D["X"][fit_rows]), Std(D["M"][fit_rows])
    tstats = {}
    for t in TASKS:
        y, ok = task_target(D, t)
        v = y[fit_rows][ok[fit_rows]]
        tstats[t] = (float(np.mean(v)), float(np.std(v)) or 1.0)
    Tf = DTask(D, fit_rows, sx, sm, tstats, no_news)
    Ts = DTask(D, stop_rows, sx, sm, tstats, no_news)
    net = build_net(Tf.x.shape[1], Tf.m.shape[1], cfg["d"], cfg["L"])
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
    times = np.arange(len(Tf.G))[::sub]
    best, best_state, bad = np.inf, None, 0
    hist = []
    for ep in range(max_epochs):
        net.train()
        perm = rng.permutation(times)
        for s in range(0, len(perm), batch):
            x, seq, m, pad, Y, W = _batch(Tf, perm[s:s + batch], torch)
            out = net(x, seq, m, pad)
            loss = (((out - Y) ** 2) * W).sum() / W.sum().clamp(min=1)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        vl = eval_loss(net, Ts, torch)
        hist.append(vl)
        if log:
            log(f"  epoch {ep} stop-loss {vl:.5f}")
        if vl < best - 1e-6:
            best, bad = vl, 0
            best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    net.load_state_dict(best_state)
    return {"net": net, "sx": sx, "sm": sm, "tstats": tstats, "no_news": no_news, "stop_loss": best, "hist": hist,
            "epochs": len(hist), "cfg": cfg}


def eval_loss(net, T, torch, batch=256):
    net.eval()
    num, den = 0.0, 0.0
    with torch.no_grad():
        for s in range(0, len(T.G), batch):
            x, seq, m, pad, Y, W = _batch(T, np.arange(s, min(s + batch, len(T.G))), torch)
            out = net(x, seq, m, pad)
            num += float((((out - Y) ** 2) * W).sum())
            den += float(W.sum())
    return num / max(den, 1.0)


def pred_d(mod, D, rows, batch=256):
    """Standardised outputs [len(rows), 6] (in the order of TASKS), in the order of rows."""
    torch, _ = _torch()
    T = DTask(D, rows, mod["sx"], mod["sm"], mod["tstats"], mod["no_news"])
    out = np.zeros((len(rows), 6), np.float32)
    mod["net"].eval()
    with torch.no_grad():
        for s in range(0, len(T.G), batch):
            gi = np.arange(s, min(s + batch, len(T.G)))
            x, seq, m, pad, _, _ = _batch(T, gi, torch)
            o = mod["net"](x, seq, m, pad).numpy()
            G = T.G[gi]
            out[G[G >= 0]] = o[G >= 0]
    return out


def destd(mod, out, task):
    mu, sd = mod["tstats"][task]
    return out[:, TASKS.index(task)] * sd + mu
