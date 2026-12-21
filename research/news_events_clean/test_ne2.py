"""Contract tests for ne-2 (PREREG_ne2_clean.md §5). Each check runs on real inputs and on a planted fault, which must
make it fail. Inputs: the ne-1 fixture of kept 2020-Q1 headlines and the frozen hq-1 scores ($CRYPTO_DATA).

    CRYPTO_DATA=... python -I research/news_events_clean/test_ne2.py
"""
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_ne2 as R  # noqa: E402
import news_load as NL  # noqa: E402  (crypto_news, on the path through heads)

FAILED = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name, flush=True)
    if not cond:
        FAILED.append(name)


def raises(f):
    try:
        f()
        return False
    except Exception:
        return True


FIX = pd.read_parquet(os.path.join(R.RES, "news_events", "fixtures", "kept_2020q1.parquet"))
FIX["key"] = FIX["title"].map(NL.key)
SC = R.HQA.scores()


def test_coverage():
    flags = R.flag_keys(FIX["key"], SC)
    ok(len(flags) == len(FIX) and 0 < flags.mean() < 1,
       f"every kept 2020-Q1 headline has an hq-1 flag ({flags.mean():.1%} informative)")
    ok(raises(lambda: R.flag_keys(FIX["key"], SC[SC["key"] != FIX["key"].iloc[7]])),
       "a headline without a score is an input_defect (fault: one score removed)")


def test_sha():
    def tampered():
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "scores.parquet")
            SC.assign(p=SC["p"] * 0.999).to_parquet(p, index=False)
            old, R.HQA.OUT = R.HQA.OUT, p
            try:
                R.HQA.scores()
            finally:
                R.HQA.OUT = old
    ok(not raises(R.HQA.scores), "scores load through the sha check")
    ok(raises(tampered), "altered scores are refused (fault: scores changed after freezing)")


def test_events():
    k = FIX[["pub", "archive", "title", "btc_t", "eth_t"]].copy()
    k["source"] = ""
    k["informative"] = R.flag_keys(FIX["key"], SC)
    R.HD._KEPT = k
    R.HD.events = R.events_flagged
    s, e = pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2020-03-31 23:59:59", tz="UTC")
    base = R._orig_events("btc", 30, s, e)
    R._FLAG.update(informative=True)
    inf = R.HD.events("btc", 30, s, e)
    R._FLAG.clear()
    R._FLAG.update(informative=False)
    rem = R.HD.events("btc", 30, s, e)
    R._FLAG.clear()
    allv = R.HD.events("btc", 30, s, e)
    same = (inf["pub"].tolist() == base.loc[base["informative"], "pub"].tolist()
            and rem["pub"].tolist() == base.loc[~base["informative"], "pub"].tolist())
    ok(same and len(inf) > 0 and len(rem) > 0,
       f"events = ne-1 events split by the flag ({len(inf)} informative, {len(rem)} removed)")
    ok(len(allv) == len(inf) + len(rem) and len(allv) != len(inf), "fault: with no flag the set is not the informative set")
    R._FLAG.update(informative=True, off_hour=True)
    off = R.HD.events("btc", 30, s, e)
    R._FLAG.clear()
    ok((off["m0"].dt.minute != 0).all() and len(off) < len(inf) and (inf["m0"].dt.minute == 0).any(),
       "off_hour drops :00 events only (fault: the full set has :00 events)")
    # isolation is still against every kept headline: an informative event right after a removed one is not an event
    t = base["pub"].values
    allt = np.sort(k["pub"].values)
    ok(R.HD.isolated(t, allt, 30).all() and not R.HD.isolated(np.sort(k.loc[k["btc_t"], "pub"].values), allt, 30).all(),
       "isolation uses every kept headline (fault: unfiltered tagged headlines are not all isolated)")


if __name__ == "__main__":
    test_coverage()
    test_sha()
    test_events()
    print("ALL PASS" if not FAILED else f"FAILURES: {FAILED}")
    sys.exit(1 if FAILED else 0)
