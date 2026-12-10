"""xa-2 amendment A6, basis: universe symbol-months whose daily bars stop before or during the month (universe only;
no minute data, no target).

    CRYPTO_DATA=/home/user/crypto_data python3 -I research/xasset2/universe_lastday.py <universe json> <report.md>

For every member s of every month m of the given universe file, from the verified daily bars (universe.panel):
* whether s has a daily bar on the day before m (the last day of rule 2's 30-day window);
* the number of days of m on which s has a bar, and its last bar before m.
A member-month is listed if it has no bar on the day before m, or if it misses more than 3 days of m.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import universe as UV  # noqa: E402


def main():
    path, rep = sys.argv[1], sys.argv[2]
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    man = json.load(open(os.path.join(root, "xasset2", "daily_manifest_2024-12.json")))
    C, _ = UV.panel(root, man)
    u = json.load(open(path))["universe"]
    rows, total = [], 0
    for m, ss in sorted(u.items()):
        start = pd.Timestamp(m + "-01", tz="UTC")
        prev = start - pd.Timedelta(days=1)
        mon = C.index[(C.index >= start) & (C.index < start + pd.offsets.MonthBegin(1))]
        for s in ss:
            total += 1
            has_prev = prev in C.index and pd.notna(C.at[prev, s])
            n_in = int(C.loc[mon, s].notna().sum())
            if not has_prev or n_in < len(mon) - 3:
                last = C[s][C.index < start].last_valid_index()
                rows.append((m, s, has_prev, str(last.date()), n_in, len(mon)))
    L = [f"# xa-2 universe members whose daily bars stop before or during their month (A6 basis)", "",
         f"Universe file: `{os.path.basename(path)}`. Written by `research/xasset2/universe_lastday.py` from the verified "
         "daily bars. No minute data or target is read.", "",
         "| month | symbol | bar on the day before m | last bar before m | days of m with a bar |",
         "|---|---|---|---|---|"]
    for m, s, hp, last, n_in, n_mon in rows:
        L.append(f"| {m} | {s} | {'yes' if hp else 'no'} | {last} | {n_in} of {n_mon} |")
    n_no = sum(1 for r in rows if not r[2])
    L += ["", f"Member-months: {total}. Without a bar on the day before m: {n_no}. With a bar on that day but more "
          f"than 3 days of m missing: {len(rows) - n_no}."]
    open(rep, "w").write("\n".join(L) + "\n")
    print("\n".join(L[-1:]))


if __name__ == "__main__":
    main()
