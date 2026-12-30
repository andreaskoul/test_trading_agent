"""Crypto lab L3: positions, turnover, precision and the first-year dry run. NO STRATEGY RETURN IS COMPUTED HERE.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/crypto_lab/l3_book.py     # writes L3_BOOK.json, L3_DRY.md

Rule (reports/research/crypto_lab/PREREG_L3.md, fixed before this ran). Each Monday 00:00 UTC, per coin, each on half of the
capital:
  on   = decision price now / decision price 28 days earlier - 1 > 0            (prices: lab_data.daily)
  vol  = sqrt(365/30 x sum of squared hourly log returns over the last 720 h)   (last traded price at each hour)
  size = on x min(1, 20% / vol); the rest is cash. Traded at the fill price (about 00:01), held to the next Monday.
Entries 2017-09-18 .. 2026-10-19; the last week ends 2026-10-26.
"""
import hashlib
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
REP = HERE.parent.parent / "reports" / "research" / "crypto_lab"
_s = importlib.util.spec_from_file_location("lab_data", HERE / "lab_data.py")
LD = importlib.util.module_from_spec(_s)
sys.modules["lab_data"] = LD
_s.loader.exec_module(LD)
InputDefect = LD.InputDefect

FIRST, LAST_ENTRY = "2017-09-18", "2026-10-19"
LOOKBACK_D, VOL_H, TARGET, CAP, SHARE = 28, 720, 0.20, 1.0, 0.5
HOUR = 3_600_000


def hourly_returns(k, T):
    """Log returns over each of the VOL_H hours before each T (ms): array [len(T), VOL_H], and the share of fresh hours.
    The price at an hour is the close of the last bar that traded and had ended by then."""
    tr = k["volume"] > 0
    end, c = k["open_ms"][tr] + LD.MIN, np.log(k["close"][tr])
    g = np.asarray(T)[:, None] + HOUR * np.arange(-VOL_H, 1)[None, :]
    i = np.searchsorted(end, g, side="right") - 1
    if i.min() < 0:
        raise InputDefect("volatility window starts before the first candle")
    fresh = (g - end[i] < HOUR).mean(1)
    return np.diff(c[i], axis=1), fresh


def positions(candles, first=FIRST, last=LAST_ENTRY):
    """Per Monday: signal, volatility and size for each coin (share of that coin's half), plus the hourly returns used."""
    mon = pd.date_range(first, last, freq="W-MON", tz="UTC")
    T = np.array([int(x.timestamp()) * 1000 for x in mon], dtype="int64")
    out, R = {}, {}
    for s in LD.SYMS:
        d = LD.daily(candles[s], mon[0] - pd.Timedelta(days=LOOKBACK_D), mon[-1])
        now, then = d.reindex(mon), d.reindex(mon - pd.Timedelta(days=LOOKBACK_D))
        if not (now["tradable"].all() and then["tradable"].all()):
            raise InputDefect(f"{s}: a Monday without a usable price")
        r, fresh = hourly_returns(candles[s], T)
        if fresh.min() < 0.9:
            raise InputDefect(f"{s}: under 90% of the volatility window's hours have a fresh price")
        vol = np.sqrt((r ** 2).sum(1) * 365 * 24 / VOL_H)
        on = now["decision"].to_numpy() / then["decision"].to_numpy() - 1 > 0
        full = np.minimum(CAP, TARGET / vol)
        out[s] = pd.DataFrame({"on": on, "vol": vol, "full": full, "size": np.where(on, full, 0.0)}, index=mon)
        R[s] = r
    return out, R


def summary(pos, R, one_way_bp, stress_bp):
    """Turnover, cost, average position and expected volatility. Weights are shares of total capital (SHARE per coin)."""
    a, b = LD.SYMS
    w = np.stack([pos[s]["size"].to_numpy() * SHARE for s in (a, b)], 1)
    f = np.stack([pos[s]["full"].to_numpy() * SHARE for s in (a, b)], 1)
    n = len(w)
    years = n * 7 / 365
    room = w.sum(0) / f.sum(0)                                   # per coin: average L3 position / average always-long one
    diff = w - f * room
    cov = np.stack([(R[x] * R[y]).sum(1) * 365 * 24 / VOL_H for x, y in ((a, a), (b, b), (a, b))], 1)

    def vol(x):
        v = x[:, 0] ** 2 * cov[:, 0] + x[:, 1] ** 2 * cov[:, 1] + 2 * x[:, 0] * x[:, 1] * cov[:, 2]
        return float(np.sqrt(v.mean()))

    def turn(x):
        return float(np.abs(np.diff(np.r_[np.zeros((1, 2)), x, np.zeros((1, 2))], axis=0)).sum() / years)

    out = {"weeks": n, "years": round(years, 3), "correlation": round(float((cov[:, 2] / np.sqrt(cov[:, 0] * cov[:, 1])).mean()), 3),
           "coins": {s: {"weeks_on": int(pos[s]["on"].sum()), "average_vol": round(float(pos[s]["vol"].mean()), 3),
                         "average_size": round(float(pos[s]["size"].mean()), 4), "weeks_at_cap": int((pos[s]["size"] >= CAP).sum()),
                         "switches": int(np.abs(np.diff(np.r_[0, pos[s]["on"].astype(int)])).sum()),
                         "room_factor": round(float(room[i]), 4)} for i, s in enumerate((a, b))}}
    for name, x in (("L3", w), ("always_long_same_room", f * room)):
        t = turn(x)
        out[name] = {"average_invested": round(float(x.sum(1).mean()), 4), "traded_per_year": round(t, 3),
                     "cost_live_pct_year": round(t * one_way_bp / 100, 3), "cost_stress_pct_year": round(t * stress_bp / 100, 3),
                     "expected_vol": round(vol(x), 4)}
    out["timing_difference_vol"] = round(vol(diff), 4)
    return out


def power(vol, years, ratios):
    """Chance that the 95% interval's lower bound is above 0 (propose) and its upper bound below 0 (stop), by true
    annual return / volatility after costs, if the noise is as large as the expected volatility says."""
    se = vol / np.sqrt(years)
    z = stats.norm.ppf(0.975)
    return {"standard_error_pct": round(100 * se, 3), "half_width_pct": round(100 * z * se, 3), "table": [
        {"ratio": q, "annual_pct": round(100 * q * vol, 2), "propose": round(float(stats.norm.cdf(q * np.sqrt(years) - z)), 3),
         "stop": round(float(stats.norm.cdf(-q * np.sqrt(years) - z)), 3)} for q in ratios]}


def main():
    costs = json.load(open(REP / "L3_COSTS.json"))
    if not costs["passed"]:
        sys.exit("cost measurement did not pass")
    live, stress = costs["h_L_round_trip_bp"] / 2, costs["h_R_round_trip_bp"] / 2
    with ProcessPoolExecutor(4) as pool:
        candles = {s: LD.load(s, pool=pool) for s in LD.SYMS}
    pos, R = positions(candles)
    res = {"one_way_cost_bp": {"live": live, "stress": stress}, **summary(pos, R, live, stress)}
    y, ratios = res["years"], (-0.5, 0.0, 0.25, 0.5, 0.75, 1.0, 1.25)
    res["precision_excess_over_cash"] = power(res["L3"]["expected_vol"], y, ratios)
    res["precision_timing"] = power(res["timing_difference_vol"], y, ratios)
    res["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (REP / "L3_BOOK.json").write_text(json.dumps(res, indent=1) + "\n")

    L = ["# L3 dry run: first year, positions and costs only", "", "Written by `research/crypto_lab/l3_book.py`. No return is shown "
         "or was computed. Sizes are shares of each coin's half of the capital; traded and cost are shares of the whole capital,",
         f"before price drift within the week; cost at {live:.2f} bp one way.", "",
         "| Monday | BTC on | BTC vol | BTC size | ETH on | ETH vol | ETH size | traded | cost (bp) |", "|---|---|---|---|---|---|---|---|---|"]
    prev = np.zeros(2)
    for i, m in enumerate(pos["BTCUSDT"].index[:52]):
        p = [pos[s].iloc[i] for s in LD.SYMS]
        w = np.array([x["size"] * SHARE for x in p])
        tr = np.abs(w - prev).sum()
        prev = w
        L.append(f"| {m.date()} | " + " | ".join(f"{'yes' if x['on'] else 'no'} | {x['vol']:.0%} | {x['size']:.1%}" for x in p)
                 + f" | {tr:.1%} | {tr * live:.1f} |")
    (REP / "L3_DRY.md").write_text("\n".join(L) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
