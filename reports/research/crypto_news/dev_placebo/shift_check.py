"""Development-window placebo: the real news features shifted circularly by 365 days (alignment broken,
persistence kept), trees, same grid and refits as dev_models, compared with M trees and with the aligned cell."""
import json, sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/test_trading_agent/research/crypto_news")
import build as BD, market as MK, evaluate as EV
import dev_models as DM
C = json.load(open("/home/user/test_trading_agent/reports/research/crypto_news/DEV_MODELS.json"))["cells"]
news = pd.read_pickle("/home/user/crypto_data/feat/dev_news_0.94.pkl")
M, Y = BD.build_market("BTCUSDT", DM.START, DM.END)
assert len(M) == 70175 and (np.diff(M.index.values).astype("timedelta64[m]").astype(int) == 15).all()
out = {}
for H in ("1h", "4h", "1d"):
    n = MK.HORIZONS[H]; y = Y[H][0]
    common = y.notna() & M.notna().all(axis=1)
    for k, F in news.items():
        common &= F.reindex(M.index).notna().all(axis=1)
    common &= (M.index > DM.FIRST)
    yy = y[common].values
    fM = pd.read_pickle(f"/home/user/crypto_data/feat/dev_oos_0.94/{H}_M_trees.pkl")[str(tuple(C[f"{H}|M|trees"]["best"]))][common].values
    for name in ("A3:loose", "A2:umap10"):
        F = news[name].reindex(M.index)
        Fs = pd.DataFrame(np.roll(F.values, 365 * 96, axis=0), M.index, F.columns)
        P = EV.oos(pd.concat([M, Fs], axis=1), y, n, "trees", DM.TREES, DM.FIRST, DM.LAST, pd.Timestamp(DM.START, tz="UTC"))
        mse = {h: float(((P.loc[common, h] - y[common]) ** 2).mean()) for h in P.columns}
        best = min(mse, key=mse.get)
        f = P.loc[common, best].values
        cw, p, _ = EV.clark_west(yy, fM, f, n)
        a = C[f"{H}|{name}|trees"]
        out[f"{H}|{name}"] = {"best": best, "r2_shifted": EV.r2_oos(yy, f), "cw_shifted": cw,
                             "r2_aligned": a["dev_r2_vs_zero"], "cw_aligned": a["dev_cw"], "r2_M": a["dev_r2_M"]}
        print(H, name, {k: (round(v, 5) if isinstance(v, float) else v) for k, v in out[f"{H}|{name}"].items()}, flush=True)
json.dump(out, open("/tmp/claude-0/s/961973735548/scratchpad/shift_check.json", "w"), indent=1)
