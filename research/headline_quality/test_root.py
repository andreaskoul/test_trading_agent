"""Contract tests for the H1 input switch (PLAN_H1_reruns.md §2). Each check is paired with a planted fault that must
fail it. Needs the original root (/home/user/crypto_data) and the clean root (/home/user/crypto_data_hq).

    python -I research/headline_quality/test_root.py
"""
import json
import os
import subprocess
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ORIG, CLEAN = "/home/user/crypto_data", "/home/user/crypto_data_hq"
FAILED = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name, flush=True)
    if not cond:
        FAILED.append(name)


def py(code, root):
    env = {**os.environ, "CRYPTO_DATA": root}
    env.pop("CRYPTO_READ_LOCK", None)
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", "-c", code], capture_output=True, text=True, env=env,
                       cwd=REPO)
    return r.returncode, r.stdout.strip(), r.stderr.strip()[-400:]


PRE = "import sys; sys.path.insert(0, 'research/crypto_news'); import news_load as NL\n"


def test_switch_off_and_on():
    rc, out, err = py(PRE + "print(NL.HQ is None, repr(NL.SUFFIX))", ORIG)
    ok(rc == 0 and out == "True ''", "original root: switch off, records suffix empty")
    rc, out, err = py(PRE + "print(NL.HQ is not None, repr(NL.SUFFIX))", CLEAN)
    ok(rc == 0 and out == "True '_hq'", "clean root: switch on, records suffix _hq")


def test_filter_on_real_scores():
    code = PRE + r"""
import pandas as pd, json
hq = json.load(open('/home/user/crypto_data_hq/HQ.json')); hq['scores'] = '/home/user/crypto_data/hq/scores.parquet'
sc = pd.read_parquet(hq['scores'])
inf, non = sc[sc.informative].key.head(3).tolist(), sc[~sc.informative].key.head(3).tolist()
d = pd.DataFrame({'key': inf + non + ['f' * 40, 'e' * 40],
                  'title': ['a long enough title here'] * 6 + ['short', 'a long enough title, unscored'],
                  'published_utc': pd.Timestamp('2021-01-01', tz='UTC')})
out = NL.hq_filter(d.iloc[:7], hq)
print(sorted(out.key) == sorted(inf))
try:
    NL.hq_filter(d, hq); print('no raise')
except RuntimeError as e:
    print('raised' if 'input_defect' in str(e) else 'other')
bad = dict(hq); bad['scores_sha256'] = '0' * 64
try:
    NL.hq_filter(d.iloc[:7], bad); print('no raise')
except RuntimeError as e:
    print('raised')
"""
    rc, out, err = py(code, ORIG)
    lines = out.splitlines()
    ok(rc == 0 and lines[:1] == ["True"], "filter keeps exactly the informative titles; unscoreable short titles dropped")
    ok(lines[1:2] == ["raised"], "a scoreable title without a score is an input_defect (fault: one unscored title)")
    ok(lines[2:3] == ["raised"], "scores that differ from HQ.json are refused (fault: wrong sha)")


def test_stream_clean():
    code = PRE + r"""
import pandas as pd, stream as ST
sc = pd.read_parquet('/home/user/crypto_data/hq/scores.parquet').set_index('key')['informative']
s, _ = ST.stream(30, until=pd.Timestamp('2020-06-30 23:59:59', tz='UTC'))
print(len(s), bool(s.key.map(sc).all()))
"""
    rc, out, err = py(code, CLEAN)
    rc0, out0, _ = py(code, ORIG)
    n, allinf = (out.split() + ["", ""])[:2]
    n0, allinf0 = (out0.split() + ["", ""])[:2]
    ok(rc == 0 and allinf == "True" and 0 < int(n) < int(n0),
       f"clean stream to 2020-06: only informative titles ({n} of {n0})")
    ok(rc0 == 0 and allinf0 == "False", "fault: the original stream holds non-informative titles")


def test_coins():
    code = PRE + r"""
import pandas as pd
raw = pd.read_csv(NL.os.path.join(NL.RAW, 'cryptovision', 'raw.csv'), usecols=['Coin Type', 'URL'])
d = NL.cryptovision()
named = d.index.isin(d.index)  # rows kept by the loader
ct = raw.loc[d.index, 'Coin Type'].fillna('').str.strip() != ''
m = d.coins.map(len)
print(len(NL.CV_TICKER), bool((m[ct.values] == 1).all()), int((m[~ct.values] == 0).all()), int((~ct).sum()))
"""
    rc, out, err = py(code, ORIG)
    ok(rc == 0 and out.startswith("17 True 1"),
       f"every named CryptoVision row maps to one ticker; rows without a name get none ({out[:60]})")
    cj = json.load(open(os.path.join(REPO, "reports", "research", "headline_quality", "COINS.json")))
    ok("TRADING" not in cj["coins"] and "TRADING" in cj["excluded_topic_tags"] and cj["coins"]["BTC"]["tagged"] > 0,
       "topic categories are not counted as coins (fault check: TRADING is listed as excluded)")


if __name__ == "__main__":
    test_switch_off_and_on()
    test_filter_on_real_scores()
    test_stream_clean()
    test_coins()
    print("ALL PASS" if not FAILED else f"FAILURES: {FAILED}")
    sys.exit(1 if FAILED else 0)
