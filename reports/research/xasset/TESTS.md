# xa-1 contract tests

Written by `research/xasset/test_xasset.py`. Each test runs on the real code and on source mutations (planted faults) that it must catch.

| test | real code | planted fault | caught |
|---|---|---|---|
| news arrays frozen at first use | pass | informative counts not compared | yes |
|  |  | embedding sums not compared | yes |
|  |  | coin order not checked | yes |
| future invariance (features, universe rows, state, context) | pass | close forward-filled from the future (bfill) | yes |
|  |  | window sums reach one hour ahead | yes |
| universe is point in time | pass | look-back includes the month's first day | yes |
| targets use hours k+1..k+H only | pass | variance window one hour too long | yes |
| purge: training targets end before the forecast | pass | no purge | yes |
|  |  | no gap before the early-stopping span | yes |
| book: turnover, cost and hysteresis | pass | no hysteresis | yes |
|  |  | cost on half the turnover | yes |
| Newey-West, Holm and QLIKE reference values | pass | Holm without the running maximum | yes |
|  |  | Newey-West without the Bartlett weight | yes |

Tests passing: 7 of 7. Mutations caught: 13 of 13.

Result: ALL PASS

History (2026-12-10): the first run caught 8 of 10 mutations. The look-ahead fill was missed because the decision hour had no missing bar, and the universe look-ahead was missed because one extra day barely moves a 30-day median. The tests were strengthened (decision hour inside an exchange outage; a perturbation that flips every zero-return share), not the code under test. The news-array test was added later the same day, with the guard it tests, before the dry run.
