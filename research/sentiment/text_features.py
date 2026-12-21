"""Features of PREREG_TEXT.md §3 from the frozen score files, joined (market-wide) to the volatility study's crypto
panel. No statistic of any target is computed here.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/text_features.py build    # -> .cache/sentiment/text/panel_text.parquet (sha in TEXT_MANIFEST)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import text_score as TS  # noqa: E402

SC = ("CB", "FT", "FL")
BASE = {"Q1": ["bear1_CB", "bull1_CB"], "Q2": ["bear1_FT", "bull1_FT"], "Q3": ["bear1_FL", "bull1_FL"],
        "Q4": ["vol1"]}
BASE["Q5"] = [c for k in ("Q1", "Q2", "Q3", "Q4") for c in BASE[k]]
ARCH, LAGS = ("A", "B"), (0, 1)
REF, REF_MIN = 90, 60


def cols(arch, lag, fam):
    return [f"{arch}{lag}_{c}" for c in BASE[fam]]


def ok_col(arch, lag):
    return f"{arch}{lag}_ok"


def daily(S):
    """Per UTC day: mean P(bearish), mean P(bullish) per scorer, and the headline count. Days without a headline are
    absent (missing after reindexing), never zero."""
    g = S.groupby("day")
    D = pd.DataFrame({f"{k}_{s}": g[f"{k}_{s}"].mean() for s in SC for k in ("bear", "bull")})
    D["n"] = g.size().astype(float)
    return D


def abnormal(x):
    """x(d) - mean(x over d-90 .. d-1), at least 60 valid days in the reference; x on a full daily calendar."""
    return x - x.shift(1).rolling(REF, min_periods=REF_MIN).mean()


def features(D, cal):
    D = D.reindex(cal)
    F = pd.DataFrame(index=cal)
    for s in SC:
        F[f"bear1_{s}"] = abnormal(D[f"bear_{s}"])
        F[f"bull1_{s}"] = abnormal(D[f"bull_{s}"])
    F["vol1"] = abnormal(np.log1p(D["n"]))
    return F


def market_block(F, arch, lag):
    """Lag 0: day t's features at origin t (headlines inside day t are known when day t closes). Lag 1: day t-1."""
    G = F.shift(lag).add_prefix(f"{arch}{lag}_")
    G[ok_col(arch, lag)] = np.where(G[cols(arch, lag, "Q5")].notna().all(1), 0.0, np.nan)
    return G


def build():
    import evaluate as EV
    P = EV.load_panel("crypto")                                                 # sha-checked against the vol manifest
    d = P.index.get_level_values("date")
    cal = pd.date_range(min(d.min(), pd.Timestamp("2011-01-01")), d.max(), freq="D")
    blocks = []
    m = TS.man()
    for arch in ARCH:
        rel = f"scores_{arch}.parquet"
        p = os.path.join(TS.TDIR, rel)
        if rel not in m.get("scores", {}) or TS.sha(p) != m["scores"][rel]:
            raise SystemExit(f"{rel}: missing or sha256 differs from TEXT_MANIFEST (rule 4)")
        F = features(daily(pd.read_parquet(p)), cal)
        for lag in LAGS:
            blocks.append(market_block(F, arch, lag))
    M = pd.concat(blocks, axis=1)
    Z = M.reindex(d)
    Z.index = P.index
    S = P.join(Z)
    out = os.path.join(TS.TDIR, "panel_text.parquet")
    S.to_parquet(out)
    m["panel_text"] = TS.sha(out)
    m["panel_crypto_from_vol"] = EV.DATA.load_manifest()["panels"]["crypto"]
    win = (d >= pd.Timestamp("2020-07-01")) & (d <= pd.Timestamp("2024-12-31"))
    m["coverage_2020_07_to_2024_12"] = {f"{a}{l}": float(Z.loc[win, ok_col(a, l)].notna().mean()) for a in ARCH for l in LAGS}
    TS.save(m)
    print(f"panel_text: {len(S):,} rows; text coverage 2020-07..2024-12: {m['coverage_2020_07_to_2024_12']}")


if __name__ == "__main__":
    {"build": build}[sys.argv[1]]()
