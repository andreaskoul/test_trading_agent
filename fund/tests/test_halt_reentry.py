"""Contracts for Protocol 12: the risk halt ends by the trend re-entry (fund/halt_rules.py; research/halt/PREREG.md).

    python fund/tests/test_halt_reentry.py

The failure class (2026-11-24): the halt had no exit, so the account stayed flat until resumed by hand. The century
study (research/halt/, read once 2026-11-29) found "never resume" the worst rule (3.4 %/yr against 12.2 %/yr) and
supported the trend re-entry: back in at the first close above the 200-session average after at least 5 flat
sessions. Real fixtures: the HALT record on fund-data (written 2026-11-24 01:11 UTC), the NYSE sessions around it
(11-26 closed), and SPY's adjusted closes in fixtures/core/spy_closes.csv.
"""
import json
import os
import sys
import tempfile
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import core                                                       # noqa: E402
import halt_rules as HR                                           # noqa: E402

HALT = {"at": "2026-11-24T01:11:51", "drawdown": 0.12622972721612913, "week": -0.0836818085886647}
SESSIONS = ["2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-30",
            "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
SPY = pd.read_csv(os.path.join(HERE, "fixtures", "core", "spy_closes.csv"), index_col=0)["SPY"]
UP = {"spy": 740.0, "ma": 731.0, "up": True, "sleeve": 1.3}
DOWN = {"spy": 716.7, "ma": 730.8, "up": False, "sleeve": 0.7}


def test_flatten_session_is_the_first_close_after_the_halt():
    # written 01:11 UTC on 11-24 = 20:11 New York on 11-23, after that close: the account went flat at the 11-24 close
    assert HR.flatten_session(HALT["at"], SESSIONS) == "2026-11-24"
    assert HR.flatten_session("2026-11-24T15:00:00", SESSIONS) == "2026-11-24"      # 10:00 New York: that session
    assert HR.flatten_session("2026-11-24T21:30:00", SESSIONS) == "2026-11-25"      # 16:30 New York: the next


def test_flat_sessions_skip_the_holiday():
    f = HR.flatten_session(HALT["at"], SESSIONS)
    assert HR.flat_sessions(f, SESSIONS, "2026-12-01") == 4          # 11-25, 11-27, 11-30, 12-01 (11-26 closed)
    assert HR.flat_sessions(f, SESSIONS, "2026-12-02") == 5


def test_reentry_needs_five_flat_sessions_and_a_close_above_the_average():
    assert HR.reentry(HALT, SESSIONS, "2026-12-01", UP) is None       # 4 flat sessions
    assert HR.reentry(HALT, SESSIONS, "2026-12-02", DOWN) is None     # below the average
    assert HR.reentry(HALT, SESSIONS, "2026-12-02", None) is None     # no trend: stays halted
    r = HR.reentry(HALT, SESSIONS, "2026-12-02", UP)
    assert r["resume_decided"] == "2026-12-02" and r["flatten_session"] == "2026-11-24" and r["flat_sessions"] == 5
    assert r["halt"] == HALT and r["trend"] == UP and r["rule"] == "protocol 12: trend re-entry"


def test_trend_is_the_cores_own_signal_on_real_closes():
    t = HR.spy_trend(SPY, "2026-11-03")
    S = list(SPY.index)
    ref = core.trend_state(SPY.to_numpy(float), S, S.index("2026-11-03"))
    assert t == ref and t["up"] is True
    assert HR.spy_trend(SPY, "2026-11-04") is None                    # the session's own close is missing
    assert HR.spy_trend(SPY.iloc[:150], "2025-12-31") is None         # fewer than 200 closes


def test_peak_resets_after_a_resume():
    H = [(date(2026, 10, 9), 100_400.0), (date(2026, 11, 20), 87_700.0), (date(2026, 12, 2), 89_900.0),
         (date(2026, 12, 3), 89_950.0), (date(2026, 12, 4), 89_000.0)]
    assert HR.halt_window(H, []) == H
    w = HR.halt_window(H, [{"resume_decided": "2026-12-02"}])
    assert [d for d, _ in w] == [date(2026, 12, 3), date(2026, 12, 4)]
    e = np.array([x for _, x in w])
    assert 1 - e[-1] / e.max() < 0.02                                  # the old 100.4k peak no longer re-trips it


def test_history_is_append_only():
    p = os.path.join(tempfile.mkdtemp(), "halt_history.json")
    assert HR.load_history(p) == []
    HR.append_history(p, {"resume_decided": "2026-12-02"})
    HR.append_history(p, {"resume_decided": "2027-02-01"})
    assert [r["resume_decided"] for r in HR.load_history(p)] == ["2026-12-02", "2027-02-01"]


def test_spy_bars_query_ends_at_the_sessions_close():
    q = HR.spy_bars_query("2026-12-02")
    assert "symbols=SPY" in q and "adjustment=all" in q and "feed=sip" in q
    assert "end=2026-12-02T21:00:00Z" in q and "start=2025-10-08" in q    # 16:00 New York (EST) = 21:00 UTC; 420 days


def test_gated_from_protocol_12():
    assert HR.P12 == pd.Timestamp("2026-11-30")


# ---- the reconcile's wiring (execute.py runs at import, so its functions are taken from the source)
import ast                                                         # noqa: E402

SRC = os.path.join(HERE, "..", "execute.py")


def load_execute(*names):
    tree = ast.parse(open(SRC).read())
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = {"HR": HR, "json": json, "os": os, "pd": pd}
    exec(compile(ast.Module(fns, []), SRC, "exec"), ns)
    return ns


def halt_files(content=HALT):
    d = tempfile.mkdtemp()
    hp, hh = os.path.join(d, "HALT"), os.path.join(d, "halt_history.json")
    open(hp, "w").write(json.dumps(content) + "\n")
    return hp, hh


def closes_up():
    """200 real SPY closes, the last one (dated 12-02) lifted above their mean."""
    c = SPY.iloc[-200:].copy()
    c.index = list(c.index[:-1]) + ["2026-12-02"]
    c.iloc[-1] = c.mean() + 10
    return c


def test_reconcile_resumes_and_records():
    ns = load_execute("halt_resume")
    hp, hh = halt_files()
    rec, notes = ns["halt_resume"](date(2026, 12, 2), hp, hh, lambda a, b: SESSIONS, lambda d: closes_up())
    assert rec and not os.path.exists(hp)
    assert HR.load_history(hh)[0]["resume_decided"] == "2026-12-02"
    assert any(n.startswith("RESUMED") for n in notes)


def test_reconcile_keeps_the_halt_without_a_trend():
    ns = load_execute("halt_resume")
    hp, hh = halt_files()
    rec, notes = ns["halt_resume"](date(2026, 12, 2), hp, hh, lambda a, b: SESSIONS, lambda d: SPY.iloc[:10])
    assert rec is None and os.path.exists(hp) and not os.path.exists(hh)
    assert any("trend" in n for n in notes)                           # loud: the check could not run


def test_reconcile_keeps_the_halt_when_below_or_too_soon():
    ns = load_execute("halt_resume")
    hp, hh = halt_files()
    c = closes_up()
    c.iloc[-1] = c.mean() - 10
    rec, notes = ns["halt_resume"](date(2026, 12, 2), hp, hh, lambda a, b: SESSIONS, lambda d: c)
    assert rec is None and os.path.exists(hp) and notes == []
    rec, _ = ns["halt_resume"](date(2026, 12, 1), hp, hh, lambda a, b: SESSIONS, lambda d: closes_up())
    assert rec is None and os.path.exists(hp)


def test_reconcile_does_nothing_before_protocol_12_or_without_a_halt():
    ns = load_execute("halt_resume")
    hp, hh = halt_files()
    assert ns["halt_resume"](date(2026, 11, 27), hp, hh, lambda a, b: SESSIONS, lambda d: closes_up()) == (None, [])
    os.remove(hp)
    assert ns["halt_resume"](date(2026, 12, 2), hp, hh, lambda a, b: SESSIONS, lambda d: closes_up()) == (None, [])


def test_the_halt_check_reads_the_window_after_the_resume():
    src = open(SRC).read()
    i, j, k = src.index("halt_resume(session"), src.index("HR.halt_window(H"), src.index("dd = 1 - e[-1] / e.max()")
    assert i < j < k                                                  # resume first, then the peak window, then the check


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} halt re-entry contract tests pass")
