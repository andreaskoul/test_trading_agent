# Near-duplicate threshold, round 2: result of the reading (development window 2020-21)

Similarity `dup_sim`, seed 20261206. Reader: Claude (in-session, 2026-12-05), for the owner's review. Pairs: `DEDUP_PAIRS_R2.md`; marks: `DEDUP_JUDGED_R2.json`. Rule: θ is the lowest band edge from which every band upwards has ≥ 36 of 40 pairs marked as the same event. Bands are read from the top down.

Reading criterion: 1 = the two headlines report the same specific news item (announcement, deal, filing, hack, statement, price milestone), including follow-ups of one story told with the same facts; 0 = different items. Recurring columns (dated price analyses, market wraps, news roundups, 'Market Analysis Report (date)', list series such as 'Most Influential 2021: <name>' or 'Top Blockchain University: <name>', price predictions) count as different items unless both report the same specific event.

| band | same event | pairs read |
|---|---:|---:|
| [0.98, 1.00) | 40 | 40 |
| [0.96, 0.98) | 37 | 40 |
| [0.94, 0.96) | 37 | 40 |
| [0.92, 0.94) | 34 | 40 |
| [0.90, 0.92) | — | not read |
| [0.88, 0.90) | — | not read |
| [0.86, 0.88) | — | not read |

**θ = 0.94**

Share of development headlines at or above each edge: {'>=0.86': 0.0371, '>=0.88': 0.0282, '>=0.90': 0.0222, '>=0.92': 0.0164, '>=0.94': 0.0123, '>=0.96': 0.0098, '>=0.98': 0.0067}
