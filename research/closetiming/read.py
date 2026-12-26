"""Q1-Q3 of PREREG.md from the frozen prices.  python research/closetiming/read.py FILLS_CSV"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.expanduser("~/.fund-data/cache/closetiming")


# NYSE 13:00 closes in the samples. SPY trades after hours, so its 15:30 bar exists on these days too (correction 1).
EARLY = {"2023-07-03", "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03", "2025-11-28", "2025-12-24",
         "2026-11-27", "2026-12-24"}


def nw(x, lags=5):
    x = np.asarray(x, float)
    n, e = len(x), x - x.mean()
    v = e @ e + 2 * sum((1 - k / (lags + 1)) * (e[k:] @ e[:-k]) for k in range(1, lags + 1))
    se = v ** 0.5 / n
    return {"days": n, "mean_bp": x.mean(), "low": x.mean() - 1.96 * se, "high": x.mean() + 1.96 * se, "t": x.mean() / se}


def panel(p, start):
    """Stock-days with D and L in bp relative to SPY. The previous close is the 16:00 price of the previous full or early
    session; early closes themselves are dropped."""
    p = p.copy()
    p.loc[p["day"].isin(EARLY), ["p1500", "p1530", "p1600"]] = np.nan
    spy = p[p["sym"] == "SPY"].sort_values("day")
    days = list(spy["day"])
    full = set(spy.loc[spy["p1600"].notna() & spy["p1530"].notna(), "day"])
    prevday = {d: q for q, d in zip(days, days[1:]) if q in full}          # after an early close there is no 16:00 price
    p = p.set_index(["sym", "day"]).sort_index()
    x = p.reset_index()
    x["prev"] = p["p1600"].reindex(pd.MultiIndex.from_arrays([x["sym"], x["day"].map(prevday)])).to_numpy()
    want = [d for d in days if d >= start and d in full and d in prevday]
    x = x[x["day"].isin(want)]
    x["D"], x["L"] = x["p1500"] / x["prev"] - 1, x["p1600"] / x["p1530"] - 1
    m = x[x["sym"] == "SPY"].set_index("day")[["D", "L"]]
    s = x[x["sym"] != "SPY"].copy()
    first = s.groupby("sym")["day"].transform("min")                        # expected from the stock's first day on
    cover = float(s[s["day"] > first][["D", "L"]].notna().all(axis=1).mean())
    s = s.dropna(subset=["D", "L"])
    s = s[(s["prev"] >= 5) & (s["D"].abs() <= 0.40)]
    s["d"], s["l"] = (s["D"] - s["day"].map(m["D"])) * 1e4, (s["L"] - s["day"].map(m["L"])) * 1e4
    s["spy_l"] = s["day"].map(m["L"])
    return s, cover, len(want)


def rule(s):
    return (-np.sign(s["d"]) * s["l"]).groupby(s["day"]).mean()


def orders(fills, s):
    """Net filled stock orders by stock and day, at the actual average fill, joined to that day's prices."""
    f = fills[(fills["status"] == "filled") & (fills["symbol"] != "SPY")].copy()
    f["q"] = np.where(f["side"] == "buy", 1, -1) * f["filled_qty"]
    f["v"] = f["q"] * f["fill"]
    g = f.groupby(["symbol", "exec_day"])[["q", "v"]].sum()
    g = g[g["q"].abs() > 1e-9].assign(px=lambda z: z["v"] / z["q"], side=lambda z: np.sign(z["q"])).reset_index()
    o = g.merge(s, left_on=["symbol", "exec_day"], right_on=["sym", "day"])
    o = o[(o["px"] / o["p1600"] - 1).abs() < 0.02]                          # a fill far from the close is not this trade
    o["gain"] = o["side"] * (o["px"] / o["p1530"] - 1 - o["spy_l"]) * 1e4
    o["early"] = o["side"] * o["d"] < 0
    return o, len(g)


def main(path):
    out = os.path.join(HERE, "RESULT_corrected.json")
    if os.path.exists(out):
        sys.exit("already read")
    R = {}
    s2, c2, n2 = panel(pd.read_parquet(f"{C}/own.parquet"), "2023-01-03")
    s3, c3, n3 = panel(pd.read_parquet(f"{C}/spx.parquet"), "2026-10-01")
    print("coverage", c2, n2, c3, n3)
    if min(c2, c3) < 0.95:
        sys.exit("below 95% coverage: no read")
    a = s2[s2["day"] <= "2026-10-30"]
    r = rule(a)
    R["Q2"] = {**nw(r), "names": int(a["sym"].nunique()), "by_year": {y: nw(v) for y, v in r.groupby(r.index.str[:4])}}
    f3 = s3[s3["day"] >= "2026-11-02"]
    big = set(s3[s3["day"] < "2026-11-01"].groupby("sym")["dv"].mean().nlargest(80).index)
    R["Q3"] = {"all": nw(rule(f3)), "largest80": nw(rule(f3[f3["sym"].isin(big)])), "rest": nw(rule(f3[~f3["sym"].isin(big)]))}
    o, total = orders(pd.read_csv(path), pd.concat([s2[s2["day"] >= "2026-10-01"]]))
    e = o[o["early"]]
    R["Q1"] = {**nw(e.groupby("day")["gain"].mean()), "orders": total, "matched": len(o), "early": len(e),
               "mean_per_order": e["gain"].mean(), "waiting_orders_if_sent_early": nw(o[~o["early"]].groupby("day")["gain"].mean()),
               "largest80_share": float(o["sym"].isin(big).mean())}
    R["coverage"] = {"own": c2, "spx": c3}
    json.dump(R, open(out, "w"), indent=1, default=float)
    print(json.dumps(R, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
