# Near-duplicate threshold, round 1: result of the reading (development window 2020-21)

Similarity `sim_prev24`, seed 20261205. Reader: Claude (in-session, 2026-12-05), for the owner's review. Pairs: `DEDUP_PAIRS.md`; marks: `DEDUP_JUDGED.json`. Rule: θ is the lowest band edge from which every band upwards has ≥ 36 of 40 pairs marked as the same event. Bands are read from the top down.

Reading criterion: 1 = the two headlines report the same specific news item (announcement, deal, filing, hack, statement, price milestone), including follow-ups of one story told with the same facts; 0 = different items. Recurring columns (dated price analyses, market wraps, news roundups, 'Market Analysis Report (date)', list series such as 'Most Influential 2021: <name>' or 'Top Blockchain University: <name>', price predictions) count as different items unless both report the same specific event.

| band | same event | pairs read |
|---|---:|---:|
| [0.98, 1.00) | 17 | 40 |
| [0.96, 0.98) | 27 | 40 |
| [0.94, 0.96) | 33 | 40 |
| [0.92, 0.94) | 29 | 40 |
| [0.90, 0.92) | 27 | 40 |
| [0.88, 0.90) | 36 | 40 |
| [0.86, 0.88) | 29 | 40 |

**No band passes: θ = 1.00 (no near-duplicate removal)**

Share of development headlines at or above each edge: {'>=0.86': 0.0549, '>=0.88': 0.0418, '>=0.90': 0.0331, '>=0.92': 0.0253, '>=0.94': 0.0197, '>=0.96': 0.0166, '>=0.98': 0.0128}
