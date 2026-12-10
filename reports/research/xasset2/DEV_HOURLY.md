# xa-2 hourly bars: build and comparison with xa-1

Written by `research/xasset2/hourly_compare.py` from `hourly_manifest_2024-12.json` and xa-1's per-symbol manifests. No price outcome is computed.

* Build (`hourly2.py`): 3,184 (symbol, month) files expected; 3,184 written or verified; 0 bad; 182 symbols.
* Files that xa-1 also froze: 2,043. Their sha256 differ in 129.
* Of the 129: 129 differ only in the month's first hour; 0 differ elsewhere []. Columns that differ (files): {'rv': 112, 'rv_down': 48, 'n_ret': 129, 'n_zero': 17}.
* The first-hour difference is the return across the month boundary. xa-1's `build_symbol` carries the previous close only from the previous month of the same build list, so a month built without its predecessor has one valid return fewer in its first hour. The copy with the return missing belongs to the study that did not build month m-1: xa-2 in 110 files, xa-1 in 19; unexplained 0 [].
* Failure controls (each must fail the check): hour-5 change reported: yes; swapped build lists unexplained: yes.

Neither copy is a defect: each is the frozen output of its own build list (CLAUDE.md rule 4). In xa-2 a month without its predecessor is the first month of a symbol's block of needed months.

RESULT PASS
