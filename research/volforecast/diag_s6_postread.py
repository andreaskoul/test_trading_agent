"""POST-READ DIAGNOSTIC (descriptive; changes no recorded result). Why did the pooled S6 collapse out of sample for
stocks? Recomputes S6 at H = 22 on the full panel and reports how concentrated its QLIKE excess over S0 is."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as EV  # noqa: E402
import models as M  # noqa: E402


def main():
    P = EV.load_panel("stock")
    H = 22
    s6 = M.s6_pooled(P, H, EV.OOS_END)
    g = P.droplevel("asset") if False else None  # noqa: F841
    K = []
    for a, gg in P.groupby(level="asset", sort=False):
        k = M.kappa(gg.droplevel("asset"), H)
        K.append(pd.Series(k, index=gg.index))
    s6 = s6 * pd.concat(K).reindex(P.index)
    s0 = pd.concat([M.s0_fund(gg.droplevel("asset"), H).set_axis(gg.index) for _, gg in P.groupby(level="asset", sort=False)]).reindex(P.index)
    y = P[f"y{H}_r2"].astype(float)
    d = P.index.get_level_values("date")
    end = pd.to_datetime(P[f"end{H}"])
    win = (d >= pd.Timestamp("2022-01-03")) & (end <= pd.Timestamp(EV.OOS_END)).values
    win &= P["member"].fillna(False).astype(bool).values & ~P["masked"].fillna(False).astype(bool).values
    ok = win & np.isfinite(y.values) & (y.values > 0) & np.isfinite(s6.values) & (s6.values > 0) & np.isfinite(s0.values)
    yy, f6, f0 = y.values[ok], s6.values[ok], s0.values[ok]
    q6, q0 = EV.qlike(yy, f6), EV.qlike(yy, f0)
    ex = q6 - q0
    r = f6 / f0
    print(f"rows {ok.sum():,}; mean QLIKE S6 {q6.mean():.3f} vs S0 {q0.mean():.3f}")
    print("S6/S0 forecast ratio quantiles:", {p: round(float(np.quantile(r, p)), 2) for p in (0.01, 0.1, 0.5, 0.9, 0.99, 0.999)})
    srt = np.sort(ex)[::-1]
    tot = ex.sum()
    for share in (0.001, 0.01, 0.05):
        k = max(1, int(share * len(srt)))
        print(f"top {share:.1%} of rows carry {srt[:k].sum() / tot:.1%} of S6's total QLIKE excess")
    big = r > 3
    print(f"rows with S6 > 3x the fund rule: {big.mean():.2%}; their mean QLIKE S6 {q6[big].mean():.2f} vs S0 {q0[big].mean():.2f}")
    print(f"excluding those rows: S6 {q6[~big].mean():.3f} vs S0 {q0[~big].mean():.3f}")


if __name__ == "__main__":
    main()
