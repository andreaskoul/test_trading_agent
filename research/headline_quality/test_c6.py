"""Contract tests for Clarifications C6 and C7 in research/crypto_news/read2.py and read.py (PLAN_H1_reruns.md): in the clean root, the
union-stream families' scored rows are gated against EXPECTED_ROWS_lock2.json, and a family with no expected count
fails. Each check is paired with a fault it must catch. Runs read2.py's own gate in the clean root, and once in the
original root to show the original rule is unchanged there.

    python -I research/headline_quality/test_c6.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CLEAN = "/home/user/crypto_data_hq"

CODE = r"""
import sys, json
sys.path.insert(0, 'research/crypto_news')
import read2 as R2
out = {'hq': bool(R2.RD.NL.HQ)}
cfg = {'years': ()}
def g(fam, scored, at_t=980, expected=None, candles=1000):
    res = {'rows': {}, 'family_rows': {fam: {'1h': {'candles': candles, 'rows_at_t': at_t, 'rows': scored}}},
           'families': {}, 'kept_headlines': {}}
    exp = {fam: {'1h': expected}} if expected is not None else {}
    return R2.gate(res, cfg, {}, exp, {})
out['union'] = tuple(R2.UNION_FAMILIES) == ('L15', 'L60', 'W30')
out['every_family'] = set(R2.FAMILIES) == set(R2.UNION_FAMILIES) | set(R2.SUBSETS) | set(R2.COVERAGE_FLOOR)
out['ok'] = g('L15', 958, expected=967) == []                      # 99.07% of 967; 97.8% of the rows at t
f = g('L15', 957, expected=967)
out['fail'] = len(f) == 1 and 'scored rows < 99% of 967 expected' in f[0]
f = g('W30', 958)
out['missing'] = f == ['W30 1h: no expected row count (EXPECTED_ROWS_lock2.json; H1 C6)'] if out['hq'] else f != []
f = g('L60', 958, at_t=939, expected=967)
out['at_t'] = len(f) == 1 and 'rows at t of 1000 candles' in f[0]
out['orig_rule'] = g('L15', 971, at_t=980) == [] and len(g('L15', 970, at_t=980)) == 1
import os, tempfile
d = tempfile.mkdtemp()
for f, txt in (('A.json', 'a'), ('EXPECTED_ROWS_lock2.json', 'b'), ('EXPECTED_ROWS_hq.json', 'c')):
    open(os.path.join(d, f), 'w').write(txt)
sh = {f: R2.RD.sha256(os.path.join(d, f)) for f in ('A.json', 'EXPECTED_ROWS_lock2.json', 'EXPECTED_ROWS_hq.json')}
def hc(choices, required):
    try:
        R2.RD.h1_choices({'choices': choices}, required, d)
        return 'ok'
    except SystemExit as e:
        return str(e)
L2 = {k: sh[k] for k in ('A.json', 'EXPECTED_ROWS_lock2.json')}
L1 = {k: sh[k] for k in ('A.json', 'EXPECTED_ROWS_hq.json')}
out['c7_lock2_ok'] = hc(L2, 'EXPECTED_ROWS_lock2.json') == 'ok'
out['c7_lock1_ok'] = hc(L1, 'EXPECTED_ROWS_hq.json') == 'ok'
out['c7_lock2_needs_own'] = hc(L1, 'EXPECTED_ROWS_lock2.json') == 'an H1 lock needs EXPECTED_ROWS_lock2.json in its choices'
out['c7_lock1_needs_own'] = hc(L2, 'EXPECTED_ROWS_hq.json') == 'an H1 lock needs EXPECTED_ROWS_hq.json in its choices'
out['c7_sha'] = hc(dict(L2, **{'A.json': '0' * 64}), 'EXPECTED_ROWS_lock2.json') == 'A.json differs from the locked choices'
import inspect
out['c7_defaults'] = (inspect.signature(R2.RD.check_lock).parameters['required'].default == 'EXPECTED_ROWS_hq.json'
                      and 'RD.check_lock("EXPECTED_ROWS_lock2.json")' in inspect.getsource(R2.prepare))
src = inspect.getsource(R2.RD.check_lock)
out['c7_called'] = 'if NL.HQ:' in src and 'h1_choices(L, required)' in src.split('if NL.HQ:', 1)[1].split('\n')[1]
print(json.dumps(out))
"""


def run(root):
    env = {**os.environ, "CRYPTO_DATA": root}
    env.pop("CRYPTO_READ_LOCK", None)
    if root is None:
        env.pop("CRYPTO_DATA")
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", CODE], capture_output=True, text=True, env=env,
                       cwd=REPO)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        return None
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    hq, orig = run(CLEAN), run(None)
    if hq is None or orig is None:
        print("FAIL could not run read2.py's gate")
        sys.exit(1)
    checks = [
        (hq["hq"], "the clean root has HQ.json"),
        (hq["union"], "C6 names exactly the union streams L15, L60, W30"),
        (hq["every_family"], "every read2 family is a union stream, a subset or an M+ family (none is left ungated)"),
        (hq["ok"], "C6: 99% of the expected rows passes, though below 99% of the rows at t"),
        (hq["fail"], "C6: below 99% of the expected rows fails"),
        (hq["missing"], "C6: in H1, a family with no expected count fails"),
        (hq["at_t"], "the 94%-of-candles bar on rows at t stays"),
        (not orig["hq"], "the original root has no HQ.json"),
        (orig["orig_rule"], "original root: no expected count means 99% of the rows at t, as before"),
        (orig["ok"] and orig["fail"], "original root: an expected count is used as before"),
        (hq["c7_lock2_ok"], "C7: a cn-2h lock naming EXPECTED_ROWS_lock2.json passes read2's check"),
        (hq["c7_lock1_ok"], "C7: a cn-1h lock naming EXPECTED_ROWS_hq.json passes read.py's check"),
        (hq["c7_lock2_needs_own"], "C7: read2 refuses a lock without EXPECTED_ROWS_lock2.json"),
        (hq["c7_lock1_needs_own"], "C7: read.py refuses a lock without EXPECTED_ROWS_hq.json"),
        (hq["c7_sha"], "C5/C7: a changed choice file is refused"),
        (hq["c7_called"], "C7: check_lock calls h1_choices with the read's own file when HQ.json is present (source check)"),
        (hq["c7_defaults"], "C7: read.py's check requires EXPECTED_ROWS_hq.json; read2 passes EXPECTED_ROWS_lock2.json"),
    ]
    failed = [nm for ok, nm in checks if not ok]
    for ok, nm in checks:
        print(("PASS " if ok else "FAIL ") + nm)
    print("ALL PASS" if not failed else f"{len(failed)} FAILED")
    sys.exit(1 if failed else 0)
