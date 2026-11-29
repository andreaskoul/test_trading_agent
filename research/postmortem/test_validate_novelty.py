"""Contract test for the one-time novelty validation (python3 research/postmortem/test_validate_novelty.py)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_novelty as V                                     # noqa: E402


def items(found, false_alarms):
    """18 non-novel hand labels of which `found` are detected; 10 novel of which `false_alarms` are flagged."""
    bad = [{"key": f"b{i}", "hand": "recycled", "llm": "recycled" if i < found else "novel"} for i in range(18)]
    nov = [{"key": f"n{i}", "hand": "novel", "llm": "recycled" if i < false_alarms else "novel"} for i in range(10)]
    return bad + nov


def test_validation_criteria():
    s = V.score(items(15, 2))
    assert s["recall"] == [15, 18] and s["false_alarms"] == [2, 10] and s["passed"] is True
    assert V.score(items(14, 2))["passed"] is False
    assert V.score(items(15, 3))["passed"] is False


def test_unlabelled_counts_as_not_found_and_no_alarm():
    it = items(18, 0)
    it[0]["llm"] = None                       # no majority on a recycled one: not found
    it[-1]["llm"] = None                      # no majority on a novel one: not a false alarm
    s = V.score(it)
    assert s["recall"] == [17, 18] and s["false_alarms"] == [0, 10]


if __name__ == "__main__":
    test_validation_criteria()
    test_unlabelled_counts_as_not_found_and_no_alarm()
    print("2 validation contract tests pass")
