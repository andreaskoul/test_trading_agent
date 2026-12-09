"""Contract tests for hq-1 (CLAUDE.md rule 12). Each check runs on the real labels file and must also reject a
planted fault. Run: python -I research/headline_quality/test_hq.py  (exits non-zero on any failure)."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hq  # noqa: E402

LAB = pd.read_csv(os.path.join(HERE, "data", "labels.csv"), keep_default_na=False)
FAILS = []


def check(name, ok_clean, ok_fault):
    good = ok_clean and not ok_fault
    print(("PASS " if good else "FAIL ") + name + ("" if good else f" (clean={ok_clean}, fault passed={ok_fault})"))
    if not good:
        FAILS.append(name)


def stratified(mask, years):
    years = np.asarray(years)
    for y in np.unique(years):
        share = (years == y).mean() * hq.N_HELD
        if abs(mask[years == y].sum() - share) >= 1:
            return False
    return mask.sum() == hq.N_HELD


def test_labels():
    y = hq.target(LAB["label"])
    check("labels: 800 rows, 228 informative (E or B), only known labels",
          len(LAB) == 800 and int(y.sum()) == 228 and LAB["id"].is_unique,
          int(hq.target(LAB["label"].replace({"B": "D"})).sum()) == 228)
    try:
        hq.target(["E", "Q"])
        raised = False
    except ValueError:
        raised = True
    check("labels: an unknown label is refused", raised, False)


def test_split():
    m = hq.split(LAB["year"])
    m2 = hq.split(LAB["year"])
    bad = np.zeros(len(LAB), bool)
    bad[:200] = True                                   # fault: first 200 rows (sorted by time, so not stratified)
    check("split: 200 held-out, proportional by year, deterministic",
          stratified(m, LAB["year"]) and (m == m2).all(), stratified(bad, LAB["year"]))
    yrs = LAB["year"].values

    def random_within(mask):                            # not the first rows of each year (time order)
        return all(not mask[np.flatnonzero(yrs == y)][:mask[yrs == y].sum()].all() for y in np.unique(yrs))
    prefix = np.zeros(len(LAB), bool)                   # fault: first k rows of each year
    for y in np.unique(yrs):
        idx = np.flatnonzero(yrs == y)
        prefix[idx[:m[idx].sum()]] = True
    check("split: random within year, not the earliest titles", random_within(m), random_within(prefix))


def test_threshold():
    r = np.random.default_rng(0)
    y = (r.random(400) < 0.3).astype(int)
    p = np.clip(0.5 * y + 0.4 * r.random(400), 0, 1)   # separable above 0.4
    t = hq.threshold(p, y)
    k = p >= t
    prev = p >= round(t - 0.01, 2)
    smallest = y[k].mean() >= 0.85 and k.sum() >= 30 and not (prev.sum() >= 30 and y[prev].mean() >= 0.85)
    top = r.random(400) * 0.9                           # fault: only 10 titles score >= 0.95, all positive
    yt = (r.random(400) < 0.3).astype(int)
    hi = np.argsort(-top)[:10]
    top[hi], yt[hi] = 0.96, 1
    yt[top < 0.95] = (r.random((top < 0.95).sum()) < 0.3)
    check("threshold: fewer than 30 positives never qualifies", hq.threshold(top, yt) is None,
          hq.threshold(top, yt, min_pos=1) is None)
    noise = r.random(400)                               # fault: uninformative scores cannot reach precision 0.85
    check("threshold: smallest grid t with precision >= 0.85 and >= 30 positives; None when unreachable",
          t is not None and smallest and hq.threshold(noise, y) is None,
          hq.threshold(noise, (noise > 0.2).astype(int)) is None)


def test_contract():
    lab = LAB["label"].values
    y = hq.target(lab).astype(bool)
    ok, met = hq.contract(y, lab)                       # perfect filter passes
    many_m = y | (lab == "M")                           # fault: keeps every price report
    ok_m, met_m = hq.contract(many_m, lab)
    check("contract: a perfect filter passes; one that keeps price reports fails",
          ok and met["precision"] == 1.0 and met["recall"] == 1.0, ok_m)
    # a filter with precision and recall above the bar but 6% M among kept must still fail on the M share
    keep = y.copy()
    m_idx = np.flatnonzero(lab == "M")
    need = int(np.ceil(0.06 * keep.sum() / 0.94))
    keep[m_idx[:need]] = True
    ok6, met6 = hq.contract(keep, lab)
    check("contract: the price-report share alone fails it (6% M, precision 0.94)",
          met6["precision"] >= 0.80 and met6["recall"] >= 0.5 and met6["m_share_of_kept"] > 0.05, ok6)


def test_coverage():
    exp = list(LAB["key"])
    check("coverage: a missing key is reported", hq.coverage(exp, exp) == [],
          hq.coverage(exp, exp[1:]) == [])


if __name__ == "__main__":
    test_labels()
    test_split()
    test_threshold()
    test_contract()
    test_coverage()
    print(f"{'ALL PASS' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)
