# xa-2 contract tests (`research/xasset2/test_xasset2.py`)

Each test runs on the real code, then on source mutations (planted faults) that it must catch.

| test | real code | mutations caught |
|---|---|---|
| universe rules (peg, duplicate both signs, reuse gap, coverage) | pass | peg rule off: caught; duplicate threshold off: caught; signed correlation (no abs): caught; reuse gap ignored: caught; coverage 20 of 30: caught |
| universe point in time (bars from m on altered) | pass | 60-day window includes day m: caught; 30-day window includes day m: caught |

2 tests; 7 of 7 mutations caught.

ALL PASS
