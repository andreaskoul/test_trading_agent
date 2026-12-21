"""xa-2 §5: data assembly and the networks, on xa-1's model code (research/xasset/models.py).

Reused unchanged from xa-1: Std, ridge, LightGBM, the k-means buckets, the network (build_net), the time grouping,
batching and losses. xa-2's own here:
* assembly on the point-in-time universe: price inputs X (23 features), M (15 context items), the 4-channel sequence,
  and, for the news arms, the news blocks of PREREG §2.4 (per coin: the coin's A2 block; market: A2 and A3-loose);
* the HAR design by feature name (panel2.FEATURES);
* the network's inputs per arm:
    P      price inputs only (D-P, D-PnoX with L = 0, D-P-2020 on later rows);
    PN     price inputs + the news blocks (UMAP-10) + the news flag (D-PN);
    PNpca  the same with the PCA-10 blocks (D-PN-pca);
    PNnocc the same with the blocks built without CryptoCompare (D-PN-noCC).
  Where the arm's flag is 0 (no news representation at t, or t not covered; amendment A2) its standardised news blocks
  are 0. The news blocks' standardisation comes from training rows with that flag on. Each set has its own flag
  (D["on_<set>"]): D-PN-noCC's coverage uses only its own archives (A2 item 5). D["news_on"] is UMAP-10's flag, the
  covered times of the N cells.
"""
import numpy as np
import pandas as pd

import models as MD  # xa-1
import panel2 as P2

HZ = P2.HZ
TASKS = MD.TASKS
HAR_COLS = MD.HAR_COLS
Std = MD.Std
NEWS_SETS = {"PN": "umap10", "PNpca": "pca10", "PNnocc": "nocc"}


# ---------------------------------------------------------------- assembly

def assemble(P, start, news=None):
    """Rows = eligible coin-hours with defined features and decisions >= start. news: {"sets": {set: (coin, market)}
    frames from news_blocks(), "flags": {set: Series of 0/1 indexed by decision time}}."""
    f, dec = P["f"], P["dec"]
    start = pd.Timestamp(start, tz="UTC") if pd.Timestamp(start).tzinfo is None else pd.Timestamp(start)
    base = P["elig"] & f["feat_ok"] & (dec >= start)[:, None]
    k, j = np.nonzero(base)
    D = {"k": k, "j": j, "dec": dec[k], "X": f["X"][k, j], "M": f["M"][k], "S": f["S"][k],
         "sig30": f["sig30"][k, j], "ew_lrv24": f["ew_lrv24"][k], "btc_lrv24": f["btc_lrv24"][k]}
    for H in HZ:
        tg = P["tg"][H]
        D[f"ok{H}"] = tg["ok"][k, j]
        for c in ("y", "R", "res", "resn", "RV"):
            D[f"{c}{H}"] = tg[c][k, j]
    D["seq"] = P2.sequences(f, k, j)
    if news is not None:
        attach_news(D, P, news)
    return D


def attach_news(D, P, news):
    dec = pd.DatetimeIndex(D["dec"])
    syms = np.asarray(P["syms"])[D["j"]]
    idx = pd.MultiIndex.from_arrays([dec, syms], names=["t", "symbol"])
    if set(news["flags"]) != set(news["sets"]):
        raise SystemExit("input_defect: every news set needs its own flag")
    for name, (coin, market) in news["sets"].items():
        D[f"on_{name}"] = news["flags"][name].reindex(dec).fillna(0).to_numpy(np.float32)
        D[f"XN_{name}"] = coin.reindex(idx).to_numpy(np.float32)
        D[f"MN_{name}"] = market.reindex(dec).to_numpy(np.float32)
    D["news_on"] = D["on_umap10"]


def news_blocks(folder, sets=("umap10", "pca10")):
    """The news frames written by news2.py: per coin (index t, symbol) and market (index t), one pair per map."""
    import os
    out = {}
    a3 = pd.read_parquet(os.path.join(folder, "market_A3_loose.parquet"))
    for m in sets:
        coin = pd.read_parquet(os.path.join(folder, f"coin_{m}.parquet")).set_index(["t", "symbol"]).sort_index()
        a2 = pd.read_parquet(os.path.join(folder, f"market_A2_{m}.parquet"))
        out[m] = (coin, pd.concat([a2, a3], axis=1))
    return out


def load_news(folder, nocc_folder=None):
    """The news inputs of PREREG §2.4 for assemble(): the UMAP-10 and PCA-10 sets from news2.py's run on the union of
    the archives and, if given, the UMAP-10 set of the run without CryptoCompare, as set "nocc". Each set's flag is
    its own run's coverage (covered.parquet, indexed by decision time). A time outside a run has no representation,
    so its flag is 0 (A2 item 2)."""
    import os
    sets = news_blocks(folder, ("umap10", "pca10"))
    cov = pd.read_parquet(os.path.join(folder, "covered.parquet"))["covered"].astype(float)
    flags = {"umap10": cov, "pca10": cov}
    if nocc_folder is not None:
        sets["nocc"] = news_blocks(nocc_folder, ("umap10",))["umap10"]
        flags["nocc"] = pd.read_parquet(os.path.join(nocc_folder, "covered.parquet"))["covered"].astype(float)
    return {"sets": sets, "flags": flags}


# ---------------------------------------------------------------- V0: HAR-X by feature name

def har_design(D, idx, buckets=None, n_b=6):
    cols = [P2.FEATURES.index(c) for c in HAR_COLS]
    dec = pd.DatetimeIndex(D["dec"][idx])
    hod = np.eye(24)[dec.hour.to_numpy()][:, 1:]
    dow = np.eye(7)[dec.dayofweek.to_numpy()][:, 1:]
    parts = [np.ones((len(idx), 1)), D["X"][idx][:, cols], D["ew_lrv24"][idx, None], D["btc_lrv24"][idx, None], hod,
             dow]
    if buckets is not None:
        parts.append(np.eye(n_b)[buckets][:, 1:])
    return np.nan_to_num(np.concatenate(parts, axis=1), nan=0.0)


def fit_har(D, tr, H, buckets=None):
    m = tr & D[f"ok{H}"]
    Z = har_design(D, np.where(m)[0], None if buckets is None else buckets[m])
    y = D[f"y{H}"][m]
    beta, *_ = np.linalg.lstsq(Z, y, rcond=None)
    return {"beta": beta, "smear": float(np.mean(np.exp(y - Z @ beta))), "H": H}


def pred_har(mod, D, idx, buckets=None):
    yhat = har_design(D, idx, buckets) @ mod["beta"]
    return yhat, np.exp(yhat) * mod["smear"] * mod["H"] * D["sig30"][idx]


# ---------------------------------------------------------------- the network's inputs per arm

class Inputs:
    """Standardisation of one arm's inputs, from the fit rows."""
    def __init__(self, D, fit_rows, arm):
        self.arm = arm
        self.sx, self.sm = Std(D["X"][fit_rows]), Std(D["M"][fit_rows])
        self.news = NEWS_SETS.get(arm)
        if self.news:
            on = D[f"on_{self.news}"][fit_rows] > 0
            if not on.any():
                raise SystemExit(f"input_defect: arm {arm} has no fit rows with news")
            self.sxn = Std(D[f"XN_{self.news}"][fit_rows[on]])
            self.smn = Std(D[f"MN_{self.news}"][fit_rows[on]])

    def __call__(self, D, rows):
        x, m = self.sx(D["X"][rows]), self.sm(D["M"][rows])
        if not self.news:
            return x, m
        on = D[f"on_{self.news}"][rows][:, None]
        xn = self.sxn(D[f"XN_{self.news}"][rows]) * on
        mn = self.smn(D[f"MN_{self.news}"][rows]) * on
        return np.concatenate([x, xn], 1), np.concatenate([m, mn, on], 1).astype(np.float32)


class DTask:
    """xa-1's DTask with xa-2's inputs (the attributes _batch reads: x, seq, m, Y, W, G)."""
    def __init__(self, D, rows, inp, tstats):
        self.x, self.m = inp(D, rows)
        self.seq = D["seq"][rows]
        Y = np.zeros((len(rows), 6), np.float32)
        Wt = np.zeros((len(rows), 6), np.float32)
        for i, t in enumerate(TASKS):
            y, ok = MD.task_target(D, t)
            mu, sd = tstats[t]
            v = (y[rows] - mu) / sd
            good = ok[rows] & np.isfinite(v)
            Y[good, i], Wt[good, i] = v[good], 1.0
        self.Y, self.W = Y, Wt
        self.G, self.kk = MD.group_by_time(D["k"][rows])


def fit_d(D, fit_rows, stop_rows, cfg, seed, arm="P", max_epochs=25, patience=3, batch=32, sub=2, log=None):
    """xa-1's fit_d (AdamW 1e-3, weight decay 1e-4, gradient clip 1, early stopping on the stop span) for one arm."""
    torch, _ = MD._torch()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    inp = Inputs(D, fit_rows, arm)
    tstats = {}
    for t in TASKS:
        y, ok = MD.task_target(D, t)
        v = y[fit_rows][ok[fit_rows]]
        tstats[t] = (float(np.mean(v)), float(np.std(v)) or 1.0)
    Tf = DTask(D, fit_rows, inp, tstats)
    Ts = DTask(D, stop_rows, inp, tstats)
    net = MD.build_net(Tf.x.shape[1], Tf.m.shape[1], cfg["d"], cfg["L"], seq_c=Tf.seq.shape[2])
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4)
    times = np.arange(len(Tf.G))[::sub]
    best, best_state, bad, hist = np.inf, None, 0, []
    for ep in range(max_epochs):
        net.train()
        perm = rng.permutation(times)
        for s in range(0, len(perm), batch):
            x, seq, m, pad, Y, Wt = MD._batch(Tf, perm[s:s + batch], torch)
            out = net(x, seq, m, pad)
            loss = (((out - Y) ** 2) * Wt).sum() / Wt.sum().clamp(min=1)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        vl = MD.eval_loss(net, Ts, torch)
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
    return {"net": net, "inp": inp, "tstats": tstats, "arm": arm, "stop_loss": best, "hist": hist,
            "epochs": len(hist), "cfg": cfg}


def pred_d(mod, D, rows, batch=256):
    """Standardised outputs [len(rows), 6] (TASKS order), in the order of rows."""
    torch, _ = MD._torch()
    T = DTask(D, rows, mod["inp"], mod["tstats"])
    out = np.zeros((len(rows), 6), np.float32)
    mod["net"].eval()
    with torch.no_grad():
        for s in range(0, len(T.G), batch):
            gi = np.arange(s, min(s + batch, len(T.G)))
            x, seq, m, pad, _, _ = MD._batch(T, gi, torch)
            o = mod["net"](x, seq, m, pad).numpy()
            G = T.G[gi]
            out[G[G >= 0]] = o[G >= 0]
    return out


destd = MD.destd
