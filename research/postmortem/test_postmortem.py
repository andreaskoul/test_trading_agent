"""Contract tests for the trade post-mortem (python research/postmortem/test_postmortem.py).

Real fixtures where the failure was found: the ROL and MRVL increases (2026-10-26, 2026-10-21) quoted by the kill
checker, next to their theses.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from diagnose import recycled, truthy                       # noqa: E402
import adapt                                                  # noqa: E402

ROL_THESIS = "Q3 2026 earnings miss with revenue and EPS below expectations, sales up 6.2%"
ROL_QUOTE = ("missed Wall Street’s revenue expectations in Q3 2026, but sales rose 6.2% year on year to $1.09 "
             "billion. Its non-GAAP profit of $0.34 per share was in")
MRVL_THESIS = "Investor day raises FY28 revenue to $20B and FY31 target to $70-90B, sparking PT hikes"
MRVL_QUOTE = ("stronger-than-expected preliminary revenue guidance from Super Micro Computer offered relief to investors "
              "concerned about the sustainability of spending")


def lot(n=6, verdicts=None, decisions=None, sigma=0.02, e=-0.01):
    p = pd.DataFrame({"id": "c|X", "day": [f"2026-11-{10 + i:02d}" for i in range(n)], "k": range(1, n + 1),
                      "side": 1, "e": e, "notional": 1000.0, "pnl_e": 1000.0 * e, "spy": 0.0,
                      "verdict": verdicts or ["hold"] * n})
    t = {"id": "c|X", "sigma_e": sigma, "W": sigma * np.sqrt(n), "cost": 1.0, "pre_entry_move": 0.0, "pre_k": 1,
         "decisions": decisions or [], "increase_quotes": [], "driving_event": "", "ticker": "X", "security": "X Inc"}
    return t, p


def test_recycled_real_fixtures():
    rep, names = recycled(ROL_QUOTE, ROL_THESIS, "ROL", "Rollins")
    assert rep, "ROL's increase repeated its own thesis (same 6.2% and Q3 2026 numbers)"
    rep, names = recycled(MRVL_QUOTE, MRVL_THESIS, "MRVL", "Marvell Technology")
    assert not names, "MRVL's increase quoted Super Micro's guidance, not Marvell's"


def test_truthy_after_json():
    assert truthy(1.0) and truthy(True) and not truthy(float("nan")) and not truthy(None) and not truthy(0.0)


def test_cap_closes_after_k():
    t, p = lot(6)
    s, _ = adapt.cap_at(3)(t, p, {})
    assert list(s) == [1, 1, 1, 0, 0, 0]
    assert adapt.cap_at(6)(t, p, {}) is None


def test_cap_unless_news_holds_while_news_confirms():
    t, p = lot(6, verdicts=["hold", "hold", "increase", "increase", "hold", "hold"])
    s, _ = adapt.cap_at(3, True)(t, p, {})
    assert list(s) == [1, 1, 1, 1, 1, 0], s


def test_no_increase_scales_added_notional_only_after_the_add():
    dec = [{"day": "2026-11-09", "action": "entry", "from": 0, "to": 100.0},
           {"day": "2026-11-11", "action": "news_increase", "from": 100.0, "to": 150.0}]
    t, p = lot(4, decisions=dec)
    s, cost = adapt.no_increase("all")(t, p, {})
    assert np.allclose(s, [1, 1, 2 / 3, 2 / 3]) and cost < t["cost"]


def test_rule_on_losers_only_is_not_the_test():
    """A rule that cuts exposure when the base loses must be compared with the same cut at random (the null)."""
    D = pd.DataFrame({"cohort": ["a", "b"], "delta": [5.0, 5.0], "base": [-10.0, -10.0], "gross": [-10.0, -10.0],
                      "ex0": [100.0, 100.0], "ex1": [50.0, 50.0]})
    r = adapt.summarise(D, 252)
    assert abs(r["null_usd"] - 10.0) < 1e-9 and abs(r["vs_null_usd"]) < 1e-9


def test_recycled_rule_uses_novelty_labels_when_given():
    dec = [{"day": "2026-11-09", "action": "entry", "from": 0, "to": 100.0},
           {"day": "2026-11-11", "action": "news_increase", "from": 100.0, "to": 150.0}]
    t, p = lot(4, decisions=dec)
    t["increase_quotes"] = [{"day": "2026-11-11", "quotes": ["X Inc wins a new $2B contract"]}]
    assert adapt.no_increase("recycled")(t, p, {"novelty": {"c|X|2026-11-11": "novel"}}) is None
    s, _ = adapt.no_increase("recycled")(t, p, {"novelty": {"c|X|2026-11-11": "recycled"}})
    assert np.allclose(s, [1, 1, 2 / 3, 2 / 3])


def test_code_hash_matches_prereg():
    import frozen
    assert frozen.code_hash() == frozen.REGISTERED
    assert frozen.REGISTERED in open(os.path.join(HERE, "PREREG.md")).read()


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} post-mortem contract tests pass")
