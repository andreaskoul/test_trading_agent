"""Contract tests for spreads_m1.py on the real frozen files (CLAUDE.md rule 12), with planted faults.

    python3 -I -W ignore research/multiasset/test_spreads.py

Data faults are planted in a scratch copy of data/spreads_20261215 (the manifest is re-hashed where the test is not
about the hash). Golden values are read here from the raw JSON, not with spreads_m1's parser.
"""
import json
import shutil
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "spreads_m1.py").read_text()
DATA = HERE / "data" / "spreads_20261215"


def load(src, name):
    mod = types.ModuleType(name)
    mod.__file__ = str(HERE / "spreads_m1.py")
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


def build(S, plant=None, rehash=True):
    """Runs build() on a scratch copy with plant(copy_dir) applied. Returns (exit code, record)."""
    d = Path(tempfile.mkdtemp(dir=SCRATCH)) / "d"
    shutil.copytree(DATA, d)
    if plant:
        plant(d)
        if rehash:
            man = json.loads((d / "manifest.json").read_text())
            for rel, f in man["files"].items():
                if (d / rel).exists():
                    f["sha256"] = S.sha((d / rel).read_bytes())
            (d / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    out = d.parent / "SPREADS_M1.json"
    code = 0
    try:
        S.build(data=d, out=out)
    except SystemExit as e:
        code = e.code
    return code, json.loads(out.read_text())


def edit_json(t, fn):
    def plant(d):
        p = d / "invesco" / f"{t}.json"
        j = json.loads(p.read_bytes())
        fn(j)
        p.write_text(json.dumps(j))
    return plant


def raw(t):
    return json.loads((DATA / "invesco" / f"{t}.json").read_bytes())


# -------------------------------------------------------------------------------------------------------------- tests
def t_clean(S):
    code, rec = build(S)
    want = {t: max(0.0002, raw(t)["medianBidAskSpread"] / 200 + 0.0001) for t in S.TRUSTS}
    return code in (0, None) and rec["status"] == "ok" and rec["coverage"] == "5/5" and \
        all(abs(rec["trusts"][t]["l_cost"] - want[t]) < 1e-15 for t in S.TRUSTS) and \
        rec["trusts"]["FXA"]["spread_pct"] == raw("FXA")["medianBidAskSpread"]


def t_wrong_fund(S):
    """FXB's answer under FXY's name: the closing price no longer matches Yahoo's FXY close."""
    def plant(d):
        shutil.copy(d / "invesco" / "FXB.json", d / "invesco" / "FXY.json")
    code, rec = build(S, plant)
    return code == 1 and "not this fund" in rec["trusts"]["FXY"].get("defect", "") and \
        rec["trusts"]["FXY"]["l_cost"] == 0.0005


def t_stale(S):
    code, rec = build(S, edit_json("FXC", lambda j: j.update(effectiveDate="2026-11-20")))
    return code == 1 and "effectiveDate" in rec["trusts"]["FXC"].get("defect", "")


def t_range(S):
    code, rec = build(S, edit_json("FXF", lambda j: j.update(medianBidAskSpread=4.0)))
    return code == 1 and "medianBidAskSpread" in rec["trusts"]["FXF"].get("defect", "")


def t_missing_field(S):
    code, rec = build(S, edit_json("FXA", lambda j: j.pop("medianBidAskSpread")))
    return code == 1 and "missing" in rec["trusts"]["FXA"].get("defect", "")


def t_html(S):
    def plant(d):
        (d / "invesco" / "FXB.json").write_text("<!doctype html><html>error</html>")
    code, rec = build(S, plant)
    return code == 1 and "JSON" in rec["trusts"]["FXB"].get("defect", "")


def t_hash(S):
    code, rec = build(S, edit_json("FXY", lambda j: j.update(closingPrice=56.65)), rehash=False)
    return code == 1 and "manifest" in rec["trusts"]["FXY"].get("defect", "")


def t_frozen(S):
    try:
        S.download()
    except SystemExit as e:
        return "frozen" in str(e.code)
    return False


TESTS = {f.__name__: f for f in [t_clean, t_wrong_fund, t_stale, t_range, t_missing_field, t_html, t_hash, t_frozen]}

FAULTS = [
    ("identity check off", "if gap > PRICE_TOL:", "if False:", "t_wrong_fund"),
    ("age check off", "if not 0 <= (read_day - day).days <= MAX_AGE_DAYS:", "if False:", "t_stale"),
    ("range check off", "or not 0 <= s <= 1:", "or False:", "t_range"),
    ("missing field accepted", 'if k not in p or p[k] is None:', "if False:", "t_missing_field"),
    ("manifest hash not checked", 'if sha(b) != man["files"][rel]["sha256"]:', "if False:", "t_hash"),
    ("spread not halved", "spread_pct / 100 / 2 + 0.0001", "spread_pct / 100 + 0.0001", "t_clean"),
    ("percent read as a fraction", "spread_pct / 100 / 2 + 0.0001", "spread_pct / 2 + 0.0001", "t_clean"),
    ("failed trust keeps a measured cost", '"l_cost": UNREAD_COST}', '"l_cost": 0.0002}', "t_wrong_fund"),
    ("frozen folder overwritten", "    if DATA.exists():\n", "    if False:\n", "t_frozen"),
]


def run_tests(S):
    res = {}
    for n, f in TESTS.items():
        try:
            res[n] = bool(f(S))
        except Exception as e:  # noqa: BLE001 - a crash is a failure
            res[n] = False
            res[n + "_error"] = f"{type(e).__name__}: {e}"
    return res


def main():
    global SCRATCH
    SCRATCH = Path(tempfile.mkdtemp())
    bad = 0
    clean = run_tests(load(SRC, "spreads_clean"))
    for n in TESTS:
        bad += not clean[n]
        print(f"{'ok  ' if clean[n] else 'FAIL'} clean: {n}" + ("" if clean[n] else f"  {clean.get(n + '_error', '')}"))
    for label, old, new, must in FAULTS:
        if SRC.count(old) != 1:
            print(f"FAIL fault '{label}': its line occurs {SRC.count(old)} times")
            bad += 1
            continue
        S = load(SRC.replace(old, new), "spreads_fault")
        if label == "frozen folder overwritten":     # never let a mutant write into the real folder
            S.DATA = SCRATCH / "never"
            S.get = S.yahoo_csv = lambda *a: (_ for _ in ()).throw(S.Defect("no network in tests"))
        res = run_tests(S)
        failed = [n for n in TESTS if not res[n]]
        good = must in failed
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} fault '{label}': caught by {failed or 'nothing'}")
    print(f"{len(TESTS)} tests on the real files, {len(FAULTS)} planted faults:",
          "all tests pass and every fault is caught" if not bad else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
