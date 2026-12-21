"""Contract tests for alpaca_m1.py, with planted faults (CLAUDE.md rule 12).

    python3 -I -W ignore research/multiasset/test_alpaca.py

No network. Answers come from a fake opener. The asset objects are shaped on the documented schema of
GET /v2/assets/{symbol} (docs.alpaca.markets reference, read 2026-12-15): required id, class, exchange, symbol, name,
status, tradable, marginable, shortable, fractionable; borrow_status easy_to_borrow | hard_to_borrow. They are not
real answers: the first real read's answers are to replace them as the fixture.
"""
import io
import json
import sys
import tempfile
import types
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "alpaca_m1.py").read_text()
sys.path.insert(0, str(HERE))
import data_m1  # noqa: E402

ETFS = list(data_m1.ETFS)


def load(src, name):
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / "alpaca_m1.py")
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


def asset(sym, **kw):
    a = {"id": "00000000-0000-0000-0000-000000000000", "class": "us_equity", "exchange": "ARCA", "symbol": sym,
         "name": f"{sym} fund", "status": "active", "tradable": True, "marginable": True, "shortable": True,
         "easy_to_borrow": True, "fractionable": True, "borrow_status": "easy_to_borrow"}
    a.update(kw)
    return {k: v for k, v in a.items() if v is not DROP}


DROP = object()


class Resp:
    def __init__(self, status, body):
        self.status, self.body = status, body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener(special=None, fail_once=()):
    """special: {symbol: (status, bytes) | Exception}. fail_once: symbols whose first call raises a transport error."""
    special, seen = dict(special or {}), set()

    def op(req, timeout=None):
        sym = req.full_url.rsplit("/", 1)[1]
        if sym in fail_once and sym not in seen:
            seen.add(sym)
            raise ConnectionResetError("reset")
        s = special.get(sym)
        if isinstance(s, Exception):
            raise s
        if s is not None:
            st, body = s
            if st != 200:
                raise urllib.error.HTTPError(req.full_url, st, "err", {}, io.BytesIO(body))
            return Resp(st, body)
        return Resp(200, json.dumps(asset(sym)).encode())
    return op


def run(A, op, env=True):
    out = Path(tempfile.mkdtemp(dir=SCRATCH)) / "ALPACA_M1.json"
    A.os.environ["ALPACA_API_KEY"], A.os.environ["ALPACA_SECRET_KEY"] = "test-id", "test-secret"
    code = 0
    try:
        A.check(opener=op, out=out, commit=False)
    except SystemExit as e:
        code = e.code
    rec = json.loads(out.read_text()) if out.exists() else None
    return code, rec, out


def one(sym, body, status=200):
    return {sym: (status, body if isinstance(body, bytes) else json.dumps(body).encode())}


# -------------------------------------------------------------------------------------------------------------- tests
def t_all_both(A):
    code, rec, _ = run(A, opener())
    return code in (0, None) and rec["status"] == "ok" and rec["coverage"] == "14/14" and rec["long_flat"] == [] \
        and all(rec["etfs"][s]["verdict"] == "both" for s in ETFS)


def t_hard_to_borrow(A):
    code, rec, _ = run(A, opener(one("FXF", asset("FXF", borrow_status="hard_to_borrow", easy_to_borrow=False))))
    return code in (0, None) and rec["long_flat"] == ["FXF"] and rec["status"] == "ok"


def t_not_shortable(A):
    code, rec, _ = run(A, opener(one("EWQ", asset("EWQ", shortable=False))))
    return code in (0, None) and rec["long_flat"] == ["EWQ"]


def t_borrow_missing(A):
    code, rec, _ = run(A, opener(one("FXA", asset("FXA", borrow_status=DROP))))
    return code == 1 and rec["defects"] == ["FXA"] and "borrow_status" in rec["etfs"]["FXA"]["why"]


def t_wrong_symbol(A):
    code, rec, _ = run(A, opener(one("EWG", asset("EWU"))))
    return code == 1 and rec["defects"] == ["EWG"]


def t_html(A):
    code, rec, _ = run(A, opener(one("IEF", b"<!doctype html><html>login</html>")))
    return code == 1 and rec["defects"] == ["IEF"] and "HTML" in rec["etfs"]["IEF"]["why"]


def t_inactive(A):
    code, rec, _ = run(A, opener(one("FXC", asset("FXC", status="inactive", tradable=False))))
    return code == 1 and rec["defects"] == ["FXC"]


def t_http_error(A):
    code, rec, _ = run(A, opener(one("IAU", b'{"message":"forbidden"}', status=403)))
    return code == 1 and rec["defects"] == ["IAU"] and rec["coverage"] == "13/14"


def t_saved_before_exit(A):
    """A transport failure that persists: the record is still written (13/14), then the run exits 1."""
    code, rec, _ = run(A, opener({"SPY": ConnectionResetError("down")}))
    return code == 1 and rec is not None and rec["coverage"] == "13/14" and rec["status"] == "defect"


def t_retry_once(A):
    code, rec, _ = run(A, opener(fail_once={"EWJ"}))
    return code in (0, None) and rec["coverage"] == "14/14"


def t_frozen(A):
    _, _, out = run(A, opener())
    try:
        A.check(opener=opener(), out=out, commit=False)
    except SystemExit as e:
        return "frozen" in str(e.code)
    return False


def t_no_key(A):
    for k in ("ALPACA_API_KEY", "ALPACA_SECRET_KEY"):
        A.os.environ.pop(k, None)
    try:
        A.headers(False)
    except SystemExit:
        return "Authorization" in A.headers(True)
    return False


TESTS = {f.__name__: f for f in [t_all_both, t_hard_to_borrow, t_not_shortable, t_borrow_missing, t_wrong_symbol,
                                 t_html, t_inactive, t_http_error, t_saved_before_exit, t_retry_once, t_frozen,
                                 t_no_key]}

FAULTS = [
    ("hard to borrow traded both ways", 'if borrow != "easy_to_borrow":', "if False:", "t_hard_to_borrow"),
    ("not shortable traded both ways", "    if not a[\"shortable\"]:\n        return a, \"long_flat\"",
     "    if False:\n        return a, \"long_flat\"", "t_not_shortable"),
    ("missing borrow status guessed", 'if borrow not in ("easy_to_borrow", "hard_to_borrow"):', "if False:",
     "t_borrow_missing"),
    ("symbol not checked", 'if a["symbol"] != symbol:', "if False:", "t_wrong_symbol"),
    ("HTML accepted", 'if raw.lstrip()[:1] != b"{":', "if False:", "t_html"),
    ("inactive accepted", 'if a["status"] != "active" or not a["tradable"]:', "if False:", "t_inactive"),
    ("defects do not fail the run", 'rec["status"] = "ok" if not rec["defects"] else "defect"',
     'rec["status"] = "ok"', "t_saved_before_exit"),
    ("no retry", "    for _ in range(2):\n", "    for _ in range(1):\n", "t_retry_once"),
    ("frozen record overwritten", "    if out.exists():\n", "    if False:\n", "t_frozen"),
]


def run_tests(A):
    res = {}
    for n, f in TESTS.items():
        try:
            res[n] = bool(f(A))
        except Exception as e:  # noqa: BLE001 - a crash is a failure
            res[n] = False
            res[n + "_error"] = f"{type(e).__name__}: {e}"
    return res


def main():
    global SCRATCH
    SCRATCH = Path(tempfile.mkdtemp())
    bad = 0
    clean = run_tests(load(SRC, "alpaca_clean"))
    for n in TESTS:
        bad += not clean[n]
        print(f"{'ok  ' if clean[n] else 'FAIL'} clean: {n}" + ("" if clean[n] else f"  {clean.get(n + '_error', '')}"))
    for label, old, new, must in FAULTS:
        if SRC.count(old) != 1:
            print(f"FAIL fault '{label}': its line occurs {SRC.count(old)} times")
            bad += 1
            continue
        res = run_tests(load(SRC.replace(old, new), "alpaca_fault"))
        failed = [n for n in TESTS if not res[n]]
        good = must in failed
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} fault '{label}': caught by {failed or 'nothing'}")
    print(f"{len(TESTS)} tests, {len(FAULTS)} planted faults:",
          "all tests pass and every fault is caught" if not bad else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
