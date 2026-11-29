"""Contract tests for the novelty classifier of news increases (python3 research/postmortem/test_novelty.py).
No network: guarded_llm is replaced by a stub. Real fixture: the ROL increase of 2026-10-26."""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import novelty                                                    # noqa: E402
from test_postmortem import ROL_QUOTE, ROL_THESIS                 # noqa: E402


def stub(answers, calls):
    """guarded_llm stand-in: each call pops one answer; a string is a transport error."""
    def f(system, user, check, temperature=0.0, **k):
        calls.append(user)
        a = answers.pop(0)
        if isinstance(a, str):
            return "error", None, {}, a, {"attempts": [{"kind": "transport", "error": a}], "repaired": False}
        return "ok", a, {"provider": "Stub"}, None, {"attempts": [], "repaired": False}
    return f


def ans(label, ev="sales rose 6.2% year on year"):
    return {"label": label, "evidence": ev}


def test_classify_rejects_ungrounded_evidence():
    chk = novelty.check_for(ROL_QUOTE)
    assert chk(ans("recycled", "Rollins raised its full-year guidance")) is not None
    assert chk(ans("recycled")) is None
    assert chk({"label": "maybe", "evidence": "sales rose 6.2% year on year"}) is not None


def test_majority_of_three():
    calls = []
    novelty.guarded_llm = stub([ans("recycled"), ans("recycled"), ans("novel")], calls)
    r = novelty.classify("Rollins", ROL_THESIS, "2026-10-22", ROL_QUOTE)
    assert r["status"] == "ok" and r["label"] == "recycled" and r["votes"] == ["recycled", "recycled", "novel"]
    calls = []
    novelty.guarded_llm = stub([ans("recycled"), ans("novel"), "timeout", "timeout"], calls)
    r = novelty.classify("Rollins", ROL_THESIS, "2026-10-22", ROL_QUOTE)
    assert r["status"] == "no_majority" and r["label"] is None and len(calls) == 4     # the failed pass re-run once


def test_input_defect_no_call():
    calls = []
    novelty.guarded_llm = stub([], calls)
    r = novelty.classify("Rollins", ROL_THESIS, "2026-10-22", "too short")
    assert r["status"] == "input_defect" and not calls


def test_gate_fails_on_bad_share():
    d = tempfile.mkdtemp()
    q = [ROL_QUOTE, ROL_QUOTE, ROL_QUOTE, "short", "tiny"]
    trades = [{"id": f"2026-10-21|R{i}", "ticker": f"R{i}", "security": "Rollins", "driving_event": ROL_THESIS,
               "first_reported": "2026-10-22",
               "decisions": [{"day": "2026-10-26", "action": "news_increase", "from": 1.0, "to": 2.0}],
               "increase_quotes": [{"day": "2026-10-26", "quotes": [q[i]]}]} for i in range(5)]
    tp = os.path.join(d, "trades.json")
    json.dump(trades, open(tp, "w"))
    novelty.guarded_llm = stub([ans("recycled")] * 9, [])
    code = novelty.main(["--trades", tp, "--out", d])
    assert code == 1
    labels = json.load(open(os.path.join(d, "novelty.json")))
    assert len(labels) == 3 and set(labels.values()) == {"recycled"}                 # saved before failing
    assert sum(1 for _ in open(os.path.join(d, "novelty_log.jsonl"))) == 5


def test_prompt_has_no_prices():
    u = novelty.build_user("Rollins", ROL_THESIS, "2026-10-22", ROL_QUOTE)
    for amt in re.findall(r"\$[\d.,]+", u):
        assert amt in ROL_QUOTE or amt in ROL_THESIS, amt
    assert "price" not in u.lower()


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            n += 1
    print(f"{n} novelty contract tests pass")
