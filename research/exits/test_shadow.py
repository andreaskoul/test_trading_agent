"""Contract tests for research/exits/shadow.py on hand-computed paths (PREREG.md rules TP3, TP3c, HOLD2)."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shadow as X                                                # noqa: E402

DAYS = pd.bdate_range("2026-11-02", periods=40)


def _e(vals_after_21):
    """A residual series: 21 sessions alternating +-0.01 (sample sd 0.01026), then the given values."""
    base = [0.01 if i % 2 else -0.01 for i in range(21)]
    v = base + list(vals_after_21)
    return pd.Series(v + [0.0] * (len(DAYS) - len(v)), index=DAYS)


def _path(e, start, n, notional=1000.0):
    d = e.index[start:start + n]
    return pd.DataFrame({"day": d, "k": range(1, n + 1), "e": e.loc[d].values,
                         "pnl_e": notional * e.loc[d].values, "notional": notional})


SD = float(pd.Series([0.01 if i % 2 else -0.01 for i in range(21)]).std())


def test_tp3_first_3sigma_day_and_forgone_pnl():
    e = _e([0.005, 0.04, -0.02, 0.01])                     # day 22 = +0.04 > 3 x 0.01026
    lot = {"id": "c|AAA", "ticker": "AAA", "side": 1, "W": 0.05, "closed": True}
    cs = {c["rule"]: c for c in X.tp_cases(lot, _path(e, 21, 4), e)}
    tp = cs["TP3"]
    assert tp["day"] == str(DAYS[22].date()) and tp["k"] == 2
    assert abs(tp["sigma21"] - float(np.std(e.values[1:22], ddof=1))) < 1e-12        # sessions 1..21, t - 1 included
    assert abs(tp["delta_usd"] - (-1000 * (-0.02 + 0.01))) < 1e-9          # taking profit avoids -0.02 + 0.01
    assert abs(tp["delta_W"] - tp["delta_usd"] / (1000 * 0.05)) < 1e-12
    assert tp["final"] and tp["sample"] == "in_sample" and "TP3c" in cs


def test_short_side_and_cumulative_trigger():
    # short; no single day passes 3 x 0.01026 = 0.0308; cumulative 0.050 >= 3 x 0.01026 x sqrt(2) = 0.0435 at k=2
    e = _e([-0.025, -0.025, 0.01, 0.005])
    lot = {"id": "c|BBB", "ticker": "BBB", "side": -1, "W": 0.05, "closed": False}
    cs = {c["rule"]: c for c in X.tp_cases(lot, _path(e, 21, 4), e)}
    assert "TP3" not in cs and cs["TP3c"]["k"] == 2
    assert abs(cs["TP3c"]["delta_usd"] - (-1000 * (0.01 + 0.005))) < 1e-9      # pnl_e as recorded (side in pnl)
    assert cs["TP3c"]["final"] is False
    e2 = _e([-0.015, -0.015, -0.015, 0.005])                # 0.015 / 0.030 / 0.045 / 0.040 never reach 3 sigma sqrt(k)
    assert X.tp_cases(lot, _path(e2, 21, 4), e2) == []


def test_no_history_is_a_defect():
    e = _e([0.04])
    lot = {"id": "c|CCC", "ticker": "CCC", "side": 1, "W": 0.05, "closed": True}
    cs = X.tp_cases(lot, _path(e, 10, 3), e)                # held from session 11: fewer than 21 prior sessions
    assert {c["rule"] for c in cs} == {"TP3", "TP3c"} and all(c.get("defect") == "no_sigma21" for c in cs)


def test_null_is_seeded_and_not_the_last_session():
    e = _e([0.005, 0.04, -0.02, 0.01])
    lot = {"id": "c|AAA", "ticker": "AAA", "side": 1, "W": 0.05, "closed": True}
    a, b = X.tp_cases(lot, _path(e, 21, 4), e), X.tp_cases(lot, _path(e, 21, 4), e)
    assert a == b and a[0]["null_day"] != str(DAYS[24].date())


def test_hold2_horizon_stop_target_and_missing():
    e = pd.Series([0.0] * 5 + [-0.01, 0.02, 0.01, 0.0, 0.0], index=DAYS[:10])
    rv = {"id": "c|DDD", "ticker": "DDD", "day": str(DAYS[4].date()), "R": -0.05, "sigma": 0.02,
          "W_new": 0.02 * np.sqrt(3), "n": 2000.0}
    c = X.hold_case(rv, {"side": 1}, e)                     # h = 3: -0.01 + 0.02 + 0.01 = +0.02
    assert c["h"] == 3 and c["end"] == "horizon" and c["sessions"] == 3 and abs(c["delta_usd"] - 40.0) < 1e-9
    c = X.hold_case(rv, {"side": -1}, e)                    # short: +0.01 -0.02 -0.01; stop at -0.05 - 0.069 not hit
    assert c["end"] == "horizon" and abs(c["delta_usd"] + 40.0) < 1e-9
    big = pd.Series([0.0] * 5 + [-0.08, 0.0, 0.0], index=DAYS[:8])
    c = X.hold_case(rv, {"side": 1}, big)                   # -0.08 <= -2 x 0.0346: stop on the first session
    assert c["end"] == "stop" and c["sessions"] == 1
    up = pd.Series([0.0] * 5 + [0.11, 0.0, 0.0], index=DAYS[:8])
    assert X.hold_case(rv, {"side": 1}, up)["end"] == "target"                       # 0.11 >= 3 x 0.0346
    gap = pd.Series([0.0] * 5 + [0.01, np.nan, 0.0], index=DAYS[:8])
    assert X.hold_case(rv, {"side": 1}, gap)["defect"] == "missing_return"
    short = pd.Series([0.0] * 5 + [0.01], index=DAYS[:6])
    c = X.hold_case(rv, {"side": 1}, short)                 # only 1 of 3 sessions recorded yet: provisional
    assert c["final"] is False and c["sessions"] == 1
    assert X.hold_case(rv, None, e)["defect"] == "no_lot"


def test_forward_split_and_counts_only():
    rv = {"id": "c|EEE", "ticker": "EEE", "day": "2026-12-08", "R": -0.01, "sigma": 0.02, "W_new": 0.02, "n": 1.0}
    e = pd.Series([0.0, 0.01], index=pd.to_datetime(["2026-12-08", "2026-12-09"]))
    c = X.hold_case(rv, {"side": 1}, e)
    assert c["sample"] == "forward" and c["cohort"] == "2026-W50"
    s = X.summary([c, {"rule": "HOLD2", "sample": "forward", "defect": "no_lot"}])
    assert s["HOLD2"] == {"cases": 2, "forward": 2, "forward_final": 1, "forward_defects": 1, "in_sample": 0,
                          "defect_types": ["no_lot"]}
    assert not any("delta" in k or "mean" in k for v in s.values() for k in v)   # no outcome statistic before the read


# ---- Amendment 1: TP3n's thesis check, on the real MSFT news records (fixtures/msft, from fund-data)
import json                                                       # noqa: E402
import re                                                         # noqa: E402
import shutil                                                     # noqa: E402
import tempfile                                                   # noqa: E402
import thesis_check as TC                                         # noqa: E402

FIX = os.path.join(HERE, "fixtures", "msft")
LOT = json.load(open(os.path.join(FIX, "lot.json")))


def test_headlines_stop_at_the_trigger_day():
    hl, late = TC.headlines(FIX, LOT["id"], LOT["entry_day"], "2026-11-04")
    assert 0 < len(hl) <= TC.MAX_HEADLINES and late == 0
    assert all(d <= "2026-11-04" for d, _ in hl) and len({h for _, h in hl}) == len(hl)
    later, _ = TC.headlines(FIX, LOT["id"], LOT["entry_day"], "2026-11-05")
    assert any(d == "2026-11-05" for d, _ in later)               # the next day's news enters only after the trigger


def test_news_past_the_trigger_close_is_dropped():
    d = tempfile.mkdtemp()
    shutil.copytree(FIX, os.path.join(d, "f"))
    p = os.path.join(d, "f", "lifecycle", "news", "2026-11-03.json")
    r = json.load(open(p))
    close = json.load(open(os.path.join(d, "f", "lifecycle", "news", "2026-11-04.json")))["close_ts"]
    r["lots"][LOT["id"]]["news_until"] = close + 1
    json.dump(r, open(p, "w"))
    _, late = TC.headlines(os.path.join(d, "f"), LOT["id"], LOT["entry_day"], "2026-11-04")
    assert late == 1


def test_prompt_carries_no_price_or_return():
    hl, _ = TC.headlines(FIX, LOT["id"], LOT["entry_day"], "2026-11-04")
    head = TC.prompt(LOT, hl).split("HEADLINES")[0]
    # every number in the prompt's frame comes from the recorded thesis or the entry date: the template adds none
    src = " ".join([LOT["entry_day"], LOT["driving_event"], *LOT["kill_conditions"]])
    assert set(re.findall(r"\d+(?:\.\d+)?", head)) <= set(re.findall(r"\d+(?:\.\d+)?", src))
    assert "$" not in head and "%" not in head


def test_checker_requires_exact_quotes():
    hl = [("2026-11-03", "microsoft beats estimates as azure grows 40"), ("2026-11-02", "stocks rally")]
    ck = TC.checker(hl, "2026-11-02")
    assert ck({"status": "SPENT", "evidence": []}) is None                              # the default needs no quote
    assert ck({"status": "RUNNING", "evidence": [{"headline": 0, "quote": "Microsoft beats estimates"}]}) is None
    assert ck({"status": "RUNNING", "evidence": [{"headline": 1, "quote": "stocks rally"}]})      # dated the entry day
    assert ck({"status": "RUNNING", "evidence": []})                                    # no quote
    assert ck({"status": "CONTRADICTED", "evidence": []})
    assert ck({"status": "CONTRADICTED", "evidence": [{"headline": 1, "quote": "stocks rally"}]}) is None
    assert ck({"status": "RUNNING", "evidence": [{"headline": 0, "quote": "microsoft crushes"}]})  # not a substring
    assert ck({"status": "RUNNING", "evidence": [{"headline": 5, "quote": "stocks"}]})  # bad index
    assert ck({"status": "PENDING", "evidence": []})                                    # Amendment 1 label, retired


def test_combine_majority_and_contradiction():
    assert TC.combine(["SPENT", "SPENT", "RUNNING"]) == "SPENT"
    assert TC.combine(["RUNNING", "SPENT", "CONTRADICTED"]) == "CONTRADICTED"
    assert TC.combine(["CONTRADICTED", "CONTRADICTED", "RUNNING"]) == "CONTRADICTED"
    assert TC.combine(["SPENT", None, None]) is None and TC.combine(["SPENT", "RUNNING", None]) is None


def _fake(script):
    """An llm stand-in: each call pops the next action; 'fail' is a transport failure, a label answers with a quote of
    the first headline containing 'earnings' (found in the shuffled prompt the call receives)."""
    calls = []

    def llm(system, user, check, temperature):
        assert temperature == 0.0 and "price" not in system.lower().replace("its price", "")
        act = script.pop(0)
        calls.append(act)
        if act == "fail":
            return "error", None, {}, "timeout", {}
        lines = [l for l in user.split("\n") if l.startswith("[")]
        i = next((n for n, l in enumerate(lines) if "earnings" in l), 0)
        q = lines[i].split(": ", 1)[1][:20]
        out = {"status": act, "evidence": [] if act == "SPENT" else [{"headline": i, "quote": q}]}
        err = check(out)
        return ("ok", out, {"provider": "fake"}, None, {}) if err is None else ("rejected", None, {}, err, {})
    return llm, calls


def test_label_no_news_retry_and_shuffle_mapping():
    assert TC.label(LOT, [], "k") == {"label": "NO_NEWS", "headlines": 0}
    hl, _ = TC.headlines(FIX, LOT["id"], LOT["entry_day"], "2026-11-04")
    llm, calls = _fake(["fail", "RUNNING", "RUNNING", "SPENT"])
    r = TC.label(LOT, hl, f"{LOT['id']}|2026-11-04", llm)
    assert calls == ["fail", "RUNNING", "RUNNING", "SPENT"] and r["label"] == "RUNNING"
    assert r["votes"] == ["RUNNING", "RUNNING", "SPENT"] and r["passes"][0]["attempt"] == 1
    for p in r["passes"][:2]:                                   # evidence maps back to the real headline text
        ev = p["evidence"][0]
        assert ev["quote"].lower() in ev["headline"] and (ev["day"], ev["headline"]) in hl and ev["day"] > LOT["entry_day"]
    llm, _ = _fake(["fail", "fail", "fail", "fail", "SPENT", "x"])
    assert TC.label(LOT, hl, "k2", llm)["defect"] == "llm_failed"


def test_tp3n_exits_unless_running():
    c = {"rule": "TP3", "id": "a|X", "ticker": "X", "side": 1, "day": "2026-12-09", "cohort": "2026-W50",
         "sample": "forward", "delta_usd": 12.0, "delta_W": 0.3, "null_usd": 4.0, "final": True}
    assert X.tp3n(c, {"label": "RUNNING"})["delta_usd"] == 0.0
    for lab in ("SPENT", "CONTRADICTED", "NO_NEWS"):
        r = X.tp3n(c, {"label": lab})
        assert r["rule"] == "TP3n" and r["exits"] and r["delta_usd"] == 12.0 and r["null_usd"] == 4.0
    assert X.tp3n(c, None)["defect"] == "unlabelled"
    assert X.tp3n(c, {"label": None, "defect": "llm_failed"})["defect"] == "llm_failed"


def test_z_rows_are_risk_units_with_prior_sigma():
    e = _e([0.02, -0.01])
    lot = {"id": "c|AAA", "side": -1}
    rows = X.z_rows(lot, _path(e, 21, 2), e)
    assert len(rows) == 2 and abs(rows[0]["z"] - (-0.02 / float(np.std(e.values[0:21], ddof=1)))) < 1e-6
    assert X.z_rows(lot, _path(e, 5, 2), e) == []                 # no 21 prior sessions: no row


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
