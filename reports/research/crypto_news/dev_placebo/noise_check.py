"""Development-window placebo: M + Gaussian noise columns, trees, same grid and refits as dev_models."""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/test_trading_agent/research/crypto_news")
import build as BD, market as MK, evaluate as EV
import dev_models as DM
C = json.load(open("/home/user/test_trading_agent/reports/research/crypto_news/DEV_MODELS.json"))["cells"]
news = pd.read_pickle("/home/user/crypto_data/feat/dev_news_0.94.pkl")
M, Y = BD.build_market("BTCUSDT", DM.START, DM.END)
out = {}
for H in ("1h", "4h", "1d"):
    n = MK.HORIZONS[H]; y = Y[H][0]
    common = y.notna() & M.notna().all(axis=1)
    for k, F in news.items():
        common &= F.reindex(M.index).notna().all(axis=1)
    common &= (M.index > DM.FIRST)
    fM = pd.read_pickle(f"/home/user/crypto_data/feat/dev_oos_0.94/{H}_M_trees.pkl")[str(tuple(C[f"{H}|M|trees"]["best"]))][common].values
    yy = y[common].values
    for k in (29, 125):
        Z = pd.DataFrame(np.random.default_rng(1000 + k).normal(size=(len(M), k)), M.index, [f"z{i}" for i in range(k)])
        P = EV.oos(pd.concat([M, Z], axis=1), y, n, "trees", DM.TREES, DM.FIRST, DM.LAST, pd.Timestamp(DM.START, tz="UTC"))
        mse = {h: float(((P.loc[common, h] - y[common]) ** 2).mean()) for h in P.columns}
        best = min(mse, key=mse.get)
        f = P.loc[common, best].values
        cw, p, _ = EV.clark_west(yy, fM, f, n)
        out[f"{H}|noise{k}"] = {"best": best, "r2": EV.r2_oos(yy, f), "r2_M": EV.r2_oos(yy, fM), "cw": cw, "p": p}
        print(H, f"M+noise{k}", out[f"{H}|noise{k}"], flush=True)
json.dump(out, open("/tmp/claude-0/s/961973735548/scratchpad/noise_check.json", "w"), indent=1)
