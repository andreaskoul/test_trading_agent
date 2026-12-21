"""Features of PREREG_SENT.md §3 from the frozen proxy files, joined to the volatility study's crypto panel.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/sent_features.py build    # -> .cache/sentiment/panel_sent.parquet (sha in SENT_MANIFEST)

Every proxy is LAGGED one UTC day (shift(1) on the daily UTC calendar), so a feature at origin t uses proxy days
<= t - 1 only. No statistic of any target is computed here.
"""
import glob
import io
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import sent_data as SD  # noqa: E402

FAM = {"F1": ["a_coin", "a_mkt"], "F2": ["s_lvl", "s_chg", "g_tone", "g_vol"], "F3": ["iv", "vrp"],
       "F4": ["fr", "afr", "doi", "ls", "tk"]}
FAM["F5"] = [c for k in ("F1", "F2", "F3", "F4") for c in FAM[k]]
CAL = pd.date_range("2015-07-01", SD.END, freq="D")


def _checked(name):
    p = os.path.join(SD.CACHE, name)
    m = SD.man()
    if name not in m["files"] or SD.sha(p) != m["files"][name]:
        raise SystemExit(f"{name}: missing or sha256 differs from SENT_MANIFEST (rule 4)")
    return p


def fng():
    d = json.load(open(_checked("fng.json")))["data"]
    s = pd.Series({pd.Timestamp(int(x["timestamp"]), unit="s").normalize(): float(x["value"]) for x in d}).sort_index()
    return s.reindex(CAL)


def wiki(key):
    name = f"wiki/{key}.json"
    if name not in SD.man()["files"]:
        return pd.Series(np.nan, index=CAL)
    it = json.load(open(_checked(name)))["items"]
    s = pd.Series({pd.Timestamp(x["timestamp"][:8]): float(x["views"]) for x in it}).sort_index()
    return s.reindex(CAL)


def gdelt(key, mode):
    out = {}
    for name in sorted(k for k in SD.man()["files"] if k.startswith(f"gdelt/{key}_{mode}_")):
        j = json.load(open(_checked(name)))
        for ser in j.get("timeline", []):
            for x in ser.get("data", []):
                out[pd.Timestamp(x["date"][:8])] = float(x["value"])
    return pd.Series(out).sort_index().reindex(CAL)


def dvol(c):
    d = json.load(open(_checked(f"dvol/{c}.json")))
    s = pd.Series({pd.Timestamp(int(x[0]), unit="ms").normalize(): float(x[4]) for x in d}).sort_index()   # close
    return s.reindex(CAL)


def _zips(kind, sym):
    return sorted(k for k in SD.man()["files"] if k.startswith(f"binance/{kind}/{sym}/"))


def funding(sym):
    rows = []
    for name in _zips("fundingRate", sym):
        with zipfile.ZipFile(_checked(name)) as z:
            D = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
        rows.append(pd.DataFrame({"t": pd.to_datetime(D["calc_time"], unit="ms").dt.normalize(),
                                  "r": pd.to_numeric(D["last_funding_rate"], errors="coerce")}))
    if not rows:
        return pd.Series(np.nan, index=CAL)
    R = pd.concat(rows)
    return R.groupby("t")["r"].mean().reindex(CAL)


def metrics(sym):
    rows = []
    for name in _zips("metrics", sym):
        with zipfile.ZipFile(_checked(name)) as z:
            D = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
        D["t"] = pd.to_datetime(D["create_time"]).dt.normalize()
        for c in ("sum_open_interest_value", "sum_toptrader_long_short_ratio", "sum_taker_long_short_vol_ratio"):
            D[c] = pd.to_numeric(D[c], errors="coerce")                         # early files hold "" -> NaN
        rows.append(D.groupby("t").agg(oi=("sum_open_interest_value", "last"),
                                       ls=("sum_toptrader_long_short_ratio", "mean"),
                                       tk=("sum_taker_long_short_vol_ratio", "mean")))
    if not rows:
        return pd.DataFrame(np.nan, index=CAL, columns=["oi", "ls", "tk"])
    return pd.concat(rows).sort_index().groupby(level=0).last().reindex(CAL)


def coin_features(sym, rv_m):
    """The registered transforms for one coin on the UTC calendar, then the one-day lag."""
    m7 = lambda s: s.rolling(7, min_periods=5).mean()                          # noqa: E731
    m90 = lambda s: s.rolling(90, min_periods=60).mean()                       # noqa: E731
    F = pd.DataFrame(index=CAL)
    w, wm = wiki(sym), wiki("MARKET")
    F["a_coin"] = np.log1p(m7(w)) - np.log1p(m90(w))
    F["a_mkt"] = np.log1p(m7(wm)) - np.log1p(m90(wm))
    g = fng()
    F["s_lvl"] = (m7(g) - 50) / 50
    F["s_chg"] = (g - g.shift(7)) / 50
    F["g_tone"] = m7(gdelt("crypto", "timelinetone"))
    gv = gdelt("crypto", "timelinevolraw")
    F["g_vol"] = np.log(m7(gv)) - np.log(m90(gv))
    dv = dvol("ETH" if sym == "ETHUSDT" else "BTC")
    F["iv"] = np.log((dv / 100) ** 2 / 365)
    F["vrp"] = F["iv"] - np.log(rv_m.reindex(CAL))
    fr = funding(sym)
    F["fr"] = m7(fr) * 1000
    F["afr"] = F["fr"].abs()
    M = metrics(sym)
    F["doi"] = np.log(M["oi"]) - np.log(M["oi"].shift(7))
    F["ls"] = np.log(m7(M["ls"]))
    F["tk"] = np.log(m7(M["tk"]))
    F = F.replace([np.inf, -np.inf], np.nan)
    return F.shift(1)                                                          # the uniform one-day lag (§3)


def build():
    import evaluate as EV
    P = EV.load_panel("crypto")                                                 # sha-checked against the vol manifest
    out = []
    for sym in P.index.get_level_values("asset").unique():
        g = P.loc[sym]
        F = coin_features(sym, g["rv_m"].astype(float))
        F = F.reindex(g.index)
        F.index = pd.MultiIndex.from_product([[sym], F.index], names=["asset", "date"])
        out.append(F)
    Z = pd.concat(out)
    S = P.join(Z, how="left")
    p = os.path.join(os.path.dirname(SD.CACHE), "panel_sent.parquet")
    S.to_parquet(p)
    m = SD.man()
    m["panel_sent"] = SD.sha(p)
    m["panel_crypto_from_vol"] = EV.DATA.load_manifest()["panels"]["crypto"]
    cov = {c: float(Z[c].notna().mean()) for c in Z.columns}
    m["feature_coverage_all_rows"] = cov
    SD.save(m)
    print(f"panel_sent: {len(S):,} rows; feature coverage: { {k: round(v, 2) for k, v in cov.items()} }")


if __name__ == "__main__":
    {"build": build}[sys.argv[1]]()
