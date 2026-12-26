"""Contract tests on the real screen of 2026-12-16 (typed fields only) and synthetic closes."""
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read as RD                                                 # noqa: E402
import shadow as S                                                # noqa: E402

FX = json.load(open(os.path.join(HERE, "fixtures", "screen_2026-12-16.json")))
X = S.screen_frame(FX, "2026-12-16")


def raises(fn, text):
    try:
        fn()
    except S.Defect as e:
        assert text in str(e), e
        return
    raise AssertionError(f"no defect: {text}")


def test_sleeve_buys_volatile_losers_and_sells_volatile_winners():
    w = pd.Series(S.sleeve(X))
    st = w.drop("SPY")
    cut = X["vol60_ann_pct"].quantile(1 - S.VOL_SHARE)
    assert (X.loc[st.index, "vol60_ann_pct"] >= cut - 1e-9).all()
    assert (X.loc[st[st > 0].index, "ret_1w_pct"] < 0).all() and (X.loc[st[st < 0].index, "ret_1w_pct"] > 0).all()
    assert len(st) == 20 and st.abs().max() <= S.UNIT * S.SCALE + 1e-6


def test_pick_takes_the_most_extreme_within_the_sector_limit():
    z = pd.DataFrame({"ret_1w_pct": [-9.0, -8, -7, -6, -5, -4], "GICS Sector": ["Tech"] * 5 + ["Energy"]}, index=list("fedcba"))
    assert S.pick(z, True) == ["f", "e", "d", "a"]                # three from tech, then the next sector
    v = X.sort_values("vol60_ann_pct").tail(99)
    assert v["ret_1w_pct"].idxmin() in S.sleeve(X) and v["ret_1w_pct"].idxmax() in S.sleeve(X)


def test_caps_and_hedge():
    w = pd.Series(S.sleeve(X))
    st, sec = w.drop("SPY"), X["GICS Sector"]
    assert st.groupby([sec.reindex(st.index), np.sign(st)]).size().max() <= S.SECTOR_MAX
    assert st.groupby(sec.reindex(st.index)).sum().abs().max() <= S.SECTOR_CAP * S.SCALE + 1e-6
    assert abs(st.sum()) <= S.DOLLAR_CAP * st.abs().sum() + 1e-5
    assert abs((st * X["beta_hedge"].reindex(st.index)).sum() + w["SPY"]) < 1e-5


def test_input_contract():
    raises(lambda: S.screen_frame(FX, "2026-12-23"), "dated")
    raises(lambda: S.screen_frame({**FX, "rows": FX["rows"][:299]}, "2026-12-16"), "299 screen rows")
    raises(lambda: S.screen_frame({**FX, "rows": [{k: v for k, v in r.items() if k != "ret_1w_pct"} for r in FX["rows"]]},
                                  "2026-12-16"), "without")
    holes = [{**r, "beta_hedge": None} if i % 20 == 0 else r for i, r in enumerate(FX["rows"])]
    raises(lambda: S.screen_frame({**FX, "rows": holes}, "2026-12-16"), "2%")


def test_flags_oppose_only_against_the_rank():
    top, bot = X["pct"].idxmax(), X["pct"].idxmin()
    f = S.flags(X, [(top, -1), (bot, -1), (bot, 1), ("NOTASTOCK", 1)])
    assert f[top]["opposed"] and not S.flags(X, [(top, 1)])[top]["opposed"]
    assert f[bot]["opposed"]                                      # the later entry of the pair: long the least favoured
    assert f["NOTASTOCK"]["status"] == "input_defect" and "opposed" not in f["NOTASTOCK"]


def prices(days, names, step):
    return pd.DataFrame({n: 100 * (1 + step.get(n, 0)) ** np.arange(len(days)) for n in names}, index=days)


def test_mark_uses_thursday_to_thursday_and_waits():
    d = pd.bdate_range("2026-12-28", "2027-01-08").drop(pd.Timestamp("2027-01-01"))
    px = prices(d, ["AAA", "BBB", "SPY"], {"AAA": 0.01})
    w = {"AAA": 0.03, "BBB": -0.03, "SPY": 0.0}
    assert S.mark("2026-12-30", w, {}, px, "2027-01-07") is None          # the exit session is not complete
    m = S.mark("2026-12-30", w, {}, px, "2027-01-09")
    assert (m["entry"], m["exit"]) == ("2026-12-31", "2027-01-07")
    assert abs(m["gross"] - 0.03 * (1.01 ** 4 - 1)) < 1e-12 and abs(m["net"] - m["gross"] + 0.06 * S.COST) < 1e-12
    px.loc["2027-01-07", "BBB"] = np.nan
    raises(lambda: S.mark("2026-12-30", w, {}, px, "2027-01-09"), "no price")
    assert S.mark("2026-12-30", w, {}, px, "2027-01-30")["missing"] == ["BBB"]


def test_run_is_append_only_and_records_gaps_once():
    with tempfile.TemporaryDirectory() as t:
        base, out = os.path.join(t, "live"), os.path.join(t, "out")
        os.makedirs(os.path.join(base, "lifecycle"))
        os.makedirs(os.path.join(base, "2026-12-30"))
        top = X["pct"].idxmax()
        json.dump({"events": [{"id": f"2026-12-30|{top}", "action": "entry", "to": -3000.0, "day": "2026-12-31"}]},
                  open(os.path.join(base, "lifecycle", "state.json"), "w"))
        json.dump({**FX, "asof": "2026-12-30"}, open(os.path.join(base, "2026-12-30", "screen.json"), "w"))
        get = lambda names, a, b: prices(pd.bdate_range("2026-12-28", "2027-01-29"), names, {})     # noqa: E731
        M, bad = S.run(base, out, "2027-01-02", get)
        assert not M and not bad and sorted(os.listdir(out)) == ["b_2026-12-30.json", "marks.json"]
        M, bad = S.run(base, out, "2027-01-09", get)                      # week 2 has no screen yet
        assert list(M) == ["2026-12-30"] and bad == ["2027-01-06: no screen"]
        assert json.load(open(os.path.join(out, "a_2026-12-30.json")))["flags"][top]["opposed"] is True
        first = json.load(open(os.path.join(out, "marks.json")))["2026-12-30"]
        json.dump({**FX, "asof": "2026-12-30", "rows": [r for r in FX["rows"] if r["ticker"] not in list(S.sleeve(X))[:3]]},
                  open(os.path.join(base, "2026-12-30", "screen.json"), "w"))        # a revised input
        M, bad = S.run(base, out, "2027-01-16", get)
        assert any("other content" in b for b in bad) and M["2026-12-30"] == first
        assert "gap" in json.load(open(os.path.join(out, "b_2027-01-06.json")))
        assert not any("2027-01-06" in b for b in S.run(base, out, "2027-01-16", get)[1])


def test_arm_a_measures_the_choice_not_the_smaller_book():
    L = pd.DataFrame({"cohort": "c", "ticker": list("abcd"), "net": [-10.0] * 4, "n0": 1000.0})
    F = {("c", t): t in "ab" for t in "abcd"}
    assert abs(RD.arm_a(F, L)["c"]) < 1e-9                                # equal losers: halving any two is worth the same
    L["net"] = [-20.0, -20.0, 0.0, 0.0]
    assert abs(RD.arm_a(F, L)["c"] - 25.0) < 1e-9                         # -0.5 x 2 x (-200 + 100) bp / 4 lots
    assert RD.arm_a({("c", t): True for t in "abcd"}, L) == {}


def test_read_verdicts():
    z = np.tile([-1.0, 1.0], 26)
    assert RD.interval(z)["verdict"] == "measurement only"
    assert RD.interval(z + 2)["verdict"].startswith("propose") and RD.interval(z - 2)["verdict"] == "stop"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
