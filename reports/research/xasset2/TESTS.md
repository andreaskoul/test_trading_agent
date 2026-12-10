# xa-2 contract tests (`research/xasset2/test_xasset2.py`)

Each test runs on the real code, then on source mutations (planted faults) that it must catch.

| test | real code | mutations caught |
|---|---|---|
| universe rules (peg, duplicate both signs, reuse gap, coverage) | pass | peg rule off: caught; duplicate threshold off: caught; signed correlation (no abs): caught; reuse gap ignored: caught; coverage 20 of 30: caught |
| universe point in time (bars from m on altered) | pass | 60-day window includes day m: caught; 30-day window includes day m: caught |
| daily reader (A3: zero-trade rows dropped; stamp units checked) | pass | zero-trade rows kept: caught; microseconds accepted before 2025: caught; 2025 microseconds read as milliseconds: caught |
| per-coin news block = features.a2 on the coin's headlines | pass | echo from kept headlines only: caught; wrong coin selection: caught; intensities not standardised: caught |
| per-coin news point in time (headlines after t altered) | pass | hourly read one candle late: caught; availability moved 1 h earlier (PREREG §8): caught |
| coin tags (H1 rule) | pass | CryptoCompare topics admitted: caught; vocabulary includes CryptoCompare: caught |
| news coverage (7 days before t's day, by availability) | pass | t's own day counted: caught; publication time instead of availability: caught; 6 days instead of 7: caught |

7 tests; 20 of 20 mutations caught.

ALL PASS
