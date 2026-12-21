# xa-2 contract tests (`research/xasset2/test_xasset2.py`)

Each test runs on the real code, then on source mutations (planted faults) that it must catch.

| test | real code | mutations caught |
|---|---|---|
| universe rules (A4, A6: typed leveraged, peg test and memory, claim/inverse/leveraged, reuse gap, coverage, last day) | pass | typed LEVERAGED ignored: caught; peg test off: caught; peg memory off: caught; peg memory crosses a restart: caught; claim test off: caught; claim range 0.10 (a distinct coin read as a claim): caught; claim volume test off: caught; inverse test off: caught; leveraged test off: caught; beta of o on s: caught; correlation alone excludes (the A3 rule): caught; compared with excluded symbols too: caught; reuse gap ignored: caught; coverage 20 of 30: caught; no bar on the day before m admitted (A6 off): caught; last-day bar read on day m (look-ahead): caught |
| universe point in time (bars from m on altered) | pass | 60-day window includes day m: caught; 30-day window includes day m: caught |
| typed registry field (rule 1', CLAUDE.md rule 1) | pass | names instead of the typed field: caught; missing field read as untyped: caught; registry not checked against the manifest: caught |
| daily reader (A3: zero-trade rows dropped; stamp units checked) | pass | zero-trade rows kept: caught; microseconds accepted before 2025: caught; 2025 microseconds read as milliseconds: caught |
| per-coin news block = features.a2 on the coin's headlines | pass | echo from kept headlines only: caught; wrong coin selection: caught; intensities not standardised: caught |
| per-coin news point in time (headlines after t altered) | pass | hourly read one candle late: caught; availability moved 1 h earlier (PREREG §8): caught |
| coin tags (H1 rule) | pass | CryptoCompare topics admitted: caught; vocabulary includes CryptoCompare: caught |
| test-window headlines placed and assigned (§8, A7 item 3) | pass | window ignored: caught; window end excluded: caught; arrival read under its own tau: caught; state window includes tau: caught; assignment not checked: caught; a row with one finite coordinate passes: caught; run gate ignores a single unplaced headline: caught |
| news coverage (7 days before t's day, by availability) | pass | t's own day counted: caught; publication time instead of availability: caught; 6 days instead of 7: caught |
| news inputs per arm (A2 items 2, 5: the noCC arm's own flag) | pass | noCC blocks gated by the union's flag: caught; noCC standardised on the union's flag: caught; blocks not zeroed where the flag is 0: caught; standardised on every fit row: caught |
| N-ret cell (covered periods only) | pass | every period scored: caught; D-PN's own net over every period: caught; h_R difference against D-P's h_L net: caught; h_R difference over every period: caught |
| power inputs (A5 item 4: covered share, n test, N scaling, halved delta) | pass | t's own day counted: caught; N cells not scaled: caught; delta not halved: caught; E1 periods counted as hours: caught |
| grid choice (A5 item 1: mean of nine losses, ties in GRID order) | pass | the 2022 refit's losses only: caught; highest loss chosen: caught; ties to the last: caught |
| cache round trip (weights kept, network rebuilt) | pass | weights not restored: caught |
| purge: training targets end before the forecast (xa-1, carried over) | pass | no purge: caught; no gap before the early-stopping span: caught |
| book: turnover, cost and hysteresis (xa-1, carried over) | pass | no hysteresis: caught; cost on half the turnover: caught |
| Newey-West, Holm and QLIKE reference values (xa-1, carried over) | pass | Holm without the running maximum: caught; Newey-West without the Bartlett weight: caught |
| coverage conditions (A7 item 1: read2's gate, and the development record) | pass | (a) at 0.1% inclusive: caught; (a) ignores rows not expected: caught; (b) at 95% inclusive: caught; (c) at 25 inclusive: caught |
| panel future invariance (features, flags, state, context, sequences; hours after k altered) | pass | closes filled from the future: caught; features read hour k+1: caught; state correlation reads hour k+1: caught; sequence includes hour k+1: caught |
| panel targets use hours k+1..k+H only | pass | variance window one hour too long: caught; return one hour late: caught |

20 tests; 73 of 73 mutations caught.

ALL PASS
