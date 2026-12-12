"""xa-2 hourly bars against xa-1's frozen copies of the same (symbol, month): where and why they differ.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/hourly_compare.py

For every file whose sha256 differs from xa-1's (hourly_manifest_<last>.json, field xa1_differ), it checks that
* the two frames have the same index and columns, and differ only in the month's first hour;
* the difference is the return across the month boundary: the copy with one valid return fewer in that hour belongs to
  the study that did not build month m-1 (xa-1's build_symbol carries the previous close only from the previous month
  of the same build list).
Before the real check, two failure controls must fail it: a value changed in hour 5 of one file (a temporary copy), and
the explanation tested against swapped build lists. Writes reports/research/xasset2/DEV_HOURLY.md (HOURLY_<last>.md after the lock); exits 1 if a control
passes or the real check fails.
"""
import json
import os
import shutil
import sys
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hourly2 as H2  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")


def compare(keys, dir1, dir2, built1, built2):
    """(rows outside the first hour, unexplained keys, columns that differ, counts by which study lacks m-1)."""
    other, unexplained, cols, lacks = [], [], {}, {"xa-1": 0, "xa-2": 0}
    for k in keys:
        s, mo = k.split("/")
        a = pd.read_parquet(os.path.join(dir1, s, f"{mo}.parquet"))
        b = pd.read_parquet(os.path.join(dir2, s, f"{mo}.parquet"))
        if not a.index.equals(b.index) or list(a.columns) != list(b.columns):
            other.append((k, "index or columns"))
            continue
        diff = ~((a == b) | (a.isna() & b.isna()))
        rows = a.index[diff.any(axis=1).values]
        if len(rows) == 0 or not (rows == a.index[0]).all() or a.index[0].strftime("%Y-%m-%d %H:%M") != mo + "-01 00:00":
            other.append((k, [str(t) for t in rows[:3]]))
            continue
        for c in diff.columns[diff.any(axis=0).values]:
            cols[c] = cols.get(c, 0) + 1
        d = int(b["n_ret"].iloc[0] - a["n_ret"].iloc[0])
        prev = f"{s}/{pd.Period(mo, 'M') - 1}"
        if d == -1 and prev in built1 and prev not in built2:
            lacks["xa-2"] += 1
        elif d == 1 and prev in built2 and prev not in built1:
            lacks["xa-1"] += 1
        else:
            unexplained.append((k, d))
    return other, unexplained, cols, lacks


def main():
    last = H2.W.last_month()
    man = json.load(open(os.path.join(H2.ROOT, "xasset2", f"hourly_manifest_{last}.json")))
    keys = man["xa1_differ"]
    built2 = set(man["files"])
    built1 = set()
    for s in {k.split("/")[0] for k in keys}:
        built1 |= set(json.load(open(os.path.join(H2.XA1_OUT, s, "_manifest.json"))))
    # failure control 1: a changed value in hour 5 of one file must be reported
    k0 = keys[0]
    s0, m0 = k0.split("/")
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, s0))
        b = pd.read_parquet(os.path.join(H2.OUT2, s0, f"{m0}.parquet"))
        b.iloc[5, b.columns.get_loc("rv")] *= 1.5
        b.to_parquet(os.path.join(tmp, s0, f"{m0}.parquet"))
        c1_other, _, _, _ = compare([k0], H2.XA1_OUT, tmp, built1, built2)
    # failure control 2: the explanation tested against swapped build lists must fail
    _, c2_unexp, _, _ = compare(keys, H2.XA1_OUT, H2.OUT2, built2, built1)
    controls = {"hour-5 change reported": len(c1_other) == 1, "swapped build lists unexplained": len(c2_unexp) == len(keys)}
    other, unexplained, cols, lacks = compare(keys, H2.XA1_OUT, H2.OUT2, built1, built2)
    ok = all(controls.values()) and not other and not unexplained
    L = ["# xa-2 hourly bars: build and comparison with xa-1", "",
         f"Written by `research/xasset2/hourly_compare.py` from `hourly_manifest_{last}.json` and xa-1's per-symbol "
         "manifests. No price outcome is computed.", "",
         f"* Build (`hourly2.py`): {man['expected']:,} (symbol, month) files expected; "
         f"{man['expected'] - len(man['bad']):,} written or verified; {len(man['bad'])} bad; {len(man['symbols'])} "
         "symbols.",
         f"* Files that xa-1 also froze: {man['xa1_overlap']:,}. Their sha256 differ in {len(keys)}.",
         f"* Of the {len(keys)}: {len(keys) - len(other)} differ only in the month's first hour; {len(other)} differ "
         f"elsewhere {other[:5]}. Columns that differ (files): {cols}.",
         f"* The first-hour difference is the return across the month boundary. xa-1's `build_symbol` carries the "
         "previous close only from the previous month of the same build list, so a month built without its predecessor "
         "has one valid return fewer in its first hour. The copy with the return missing belongs to the study that did "
         f"not build month m-1: xa-2 in {lacks['xa-2']} files, xa-1 in {lacks['xa-1']}; unexplained {len(unexplained)} "
         f"{unexplained[:5]}.",
         "* Failure controls (each must fail the check): " + "; ".join(
             f"{k}: {'yes' if v else 'NO'}" for k, v in controls.items()) + ".", "",
         "Neither copy is a defect: each is the frozen output of its own build list (CLAUDE.md rule 4). In xa-2 a "
         "month without its predecessor is the first month of a symbol's block of needed months.", "",
         "RESULT " + ("PASS" if ok else "FAIL")]
    os.makedirs(REP, exist_ok=True)
    name = "DEV_HOURLY.md" if last <= "2024-12" else f"HOURLY_{last}.md"   # the pre-lock record is kept as written
    with open(os.path.join(REP, name), "w") as f:
        f.write("\n".join(L) + "\n")
    print(L[-1], controls, {"other": len(other), "unexplained": len(unexplained), "lacks": lacks})
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
