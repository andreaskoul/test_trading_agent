"""Targets and benchmarks of the lock-1 secondary families (PREREG_crypto_news.md A6 §3). Guarded like build.py.

beta(cA, cB) -> OLS slope, with intercept, of A on B 15-minute log returns over the 2,880 candles ending at t (both
    candles complete; at least 2,000 pairs, else missing). Uses only candles that close at or before t.
eth(start, end, grid) -> dict with
    'M_ETH'  the base of §4 from ETH's own candles;
    'M_RES'  the ETH and BTC bases side by side (calendar columns once);
    'y_ETH'  {H: ETH log return, entry to entry};
    'resid'  {H: y_ETH - beta_t * y_BTC};
    'beta'   the hedge ratio at t.
    Every frame is on `grid` (the BTC candle grid of the read); a different grid is an input defect.
log_rv(rv) -> log realised variance, missing where RV <= 0 or missing.
"""
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402

BETA_WINDOW, BETA_MIN = 2880, 2000
CAL = re.compile(r"^(h\d+|wd\d)$")


def beta(cA, cB, window=BETA_WINDOW, min_pairs=BETA_MIN):
    if not cA.index.equals(cB.index):
        raise ValueError("beta: the two candle frames must share one grid")
    ok = cA["complete"] & cB["complete"] & cA["ret15"].notna() & cB["ret15"].notna()
    a, b = cA["ret15"].where(ok), cB["ret15"].where(ok)
    n = a.rolling(window, min_periods=1).count()
    cov = a.rolling(window, min_periods=min_pairs).cov(b)
    var = b.rolling(window, min_periods=min_pairs).var()
    out = cov / var
    return out.where((n >= min_pairs) & (var > 0))


def log_rv(rv):
    return np.log(rv.where(rv > 0))


def eth(start, end, grid):
    end = guard.check(end)
    s = BD.utc(start)
    lo = s - pd.Timedelta(days=BD.WARM)
    cE, cB = MK.candles("ETHUSDT", lo, end), MK.candles("BTCUSDT", lo, end)
    if not cE.index.equals(cB.index):
        raise SystemExit("input_defect: ETH and BTC candle grids differ")
    ME, MB = MK.base(cE), MK.base(cB)
    cal = [c for c in ME.columns if CAL.match(c)]
    if cal != [c for c in MB.columns if CAL.match(c)] or len(cal) != 29:
        raise SystemExit("input_defect: calendar columns differ between the ETH and BTC bases")
    MR = pd.concat([ME.drop(columns=cal).add_prefix("eth_"), MB.drop(columns=cal).add_prefix("btc_"), ME[cal]], axis=1)
    b = beta(cE, cB)
    out = {"M_ETH": ME, "M_RES": MR, "beta": b, "y_ETH": {}, "resid": {}}
    for H in MK.HORIZONS:
        yE, yB = MK.targets(cE, H)[0], MK.targets(cB, H)[0]
        out["y_ETH"][H], out["resid"][H] = yE, yE - b * yB
    keep = cE.index > s
    out = {k: ({H: v.loc[keep] for H, v in x.items()} if isinstance(x, dict) else x.loc[keep]) for k, x in out.items()}
    for k in ("M_ETH", "M_RES", "beta"):
        if not out[k].index.equals(grid):
            raise SystemExit(f"input_defect: {k} is not on the read's candle grid")
    return out
