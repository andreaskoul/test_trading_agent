# xa-2 contract tests (`research/xasset2/test_xasset2.py`)

Each test runs on the real code, then on source mutations (planted faults) that it must catch.

| test | real code | mutations caught |
|---|---|---|
| universe rules (A4: typed leveraged, peg test and memory, claim/inverse/leveraged, reuse gap, coverage) | pass | typed LEVERAGED ignored: caught; peg test off: caught; peg memory off: caught; peg memory crosses a restart: caught; claim test off: caught; claim range 0.10 (a distinct coin read as a claim): caught; claim volume test off: caught; inverse test off: caught; leveraged test off: caught; beta of o on s: caught; correlation alone excludes (the A3 rule): caught; compared with excluded symbols too: caught; reuse gap ignored: caught; coverage 20 of 30: caught |
| universe point in time (bars from m on altered) | pass | 60-day window includes day m: caught; 30-day window includes day m: caught |
| typed registry field (rule 1', CLAUDE.md rule 1) | pass | names instead of the typed field: caught; missing field read as untyped: caught; registry not checked against the manifest: caught |
| daily reader (A3: zero-trade rows dropped; stamp units checked) | pass | zero-trade rows kept: caught; microseconds accepted before 2025: caught; 2025 microseconds read as milliseconds: caught |
| per-coin news block = features.a2 on the coin's headlines | pass | echo from kept headlines only: caught; wrong coin selection: caught; intensities not standardised: caught |
| per-coin news point in time (headlines after t altered) | pass | hourly read one candle late: caught; availability moved 1 h earlier (PREREG §8): caught |
| coin tags (H1 rule) | pass | CryptoCompare topics admitted: caught; vocabulary includes CryptoCompare: caught |
| news coverage (7 days before t's day, by availability) | pass | t's own day counted: caught; publication time instead of availability: caught; 6 days instead of 7: caught |

8 tests; 32 of 32 mutations caught.

ALL PASS
