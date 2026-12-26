import numpy as np
import pandas as pd
import read as R

days = ["2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06"]


def bars(sym, prev, p15, p1530, p16):
    return pd.DataFrame({"sym": sym, "day": days, "p1500": [prev, p15, p15, p15], "p1530": [prev, p1530, p1530, p1530],
                         "p1600": [prev, p16, prev, p16], "dv": 1.0})


P = pd.concat([bars("SPY", 100, 100, 100, 100), bars("LOS", 100, 95, 95, 95.95)])


def test_loser_that_rebounds_is_a_gain_for_an_early_buy():
    s, cover, n = R.panel(P, "2026-10-02")
    x = s[s["day"] == "2026-10-02"].iloc[0]
    assert n == 3 and cover == 1 and abs(x["d"] + 500) < 1e-6 and abs(x["l"] - 100) < 1e-6
    assert abs(R.rule(s)["2026-10-02"] - 100) < 1e-6


def test_order_sign():
    s = R.panel(P, "2026-10-02")[0]
    f = pd.DataFrame({"status": "filled", "symbol": "LOS", "side": ["buy", "sell"], "filled_qty": [10.0, 5.0],
                      "fill": [95.95, 95.95], "exec_day": ["2026-10-02", "2026-10-06"]})
    o, n = R.orders(f, s)
    o = o.set_index("day")
    assert n == 2 and o.loc["2026-10-02", "early"] and abs(o.loc["2026-10-02", "gain"] - 100) < 1e-6
    assert not o.loc["2026-10-06", "early"] and o.loc["2026-10-06", "gain"] < 0


def test_early_close_is_dropped_and_not_used_as_previous_close():
    q = P.copy()
    q.loc[q["day"] == "2026-10-02", ["p1530", "p1600"]] = np.nan
    s, _, n = R.panel(q, "2026-10-02")
    assert n == 1 and set(s["day"]) == {"2026-10-06"}


def test_after_hours_bars_on_an_early_close_are_not_used():
    q = P.replace({"day": {"2026-10-02": "2026-11-27", "2026-10-05": "2026-11-30", "2026-10-06": "2026-12-01"}})
    s, _, n = R.panel(q, "2026-10-02")                             # every bar is present, as in the real download
    assert n == 1 and set(s["day"]) == {"2026-12-01"}


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
