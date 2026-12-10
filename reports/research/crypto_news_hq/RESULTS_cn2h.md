# cn-2h: results of the lock-2 validation read on informative headlines

cn-2's lock-2 design was rerun on the hq-1 informative headlines of the same sets, under amendment H1
(`headline_quality/PLAN_H1_reruns.md`, Clarifications C1–C7). The scored window is 2022-01-01 to 2024-12-31. The read
is measurement only, as cn-2 was, and N stays 95.

* Lock: `LOCK2_hq.json` (code bc354de60691). An earlier lock was refused at its lock check before any data was read
  and is kept as `LOCK2_hq_1_refused.json` (C7).
* Read: `READ2_validation.json` and `.md`. Quality gate passed, with no failures. Scored rows equal the expected
  counts in `EXPECTED_ROWS_lock2.json` in every family (C6 for L15, L60 and W30).
* Content: the kept headlines are the cn-1h set. L30 keeps 13,875 / 17,921 / 33,322 in 2022 / 2023 / 2024, which is
  the cn-1h count exactly. They were inspected in `INSPECT_validation.md`. noCC and CV are subsets of that set.

## Result

**No news cell reaches Holm p ≤ 0.05 in any family: 0 of 116, as in cn-2 (0 of 116).**

Out-of-sample R² gain of each news cell against its benchmark (decision comparison, A8), computed from
`READ2_validation.json` of each read:

| family | cells | cn-2 negative gains | cn-2h negative gains | cn-2 smallest Holm p | cn-2h smallest Holm p | cn-2h largest gain |
|---|---:|---:|---:|---:|---:|---:|
| L15 | 20 | 15 | 18 | 0.749 | 1.000 | +0.00006 |
| L60 | 20 | 16 | 18 | 0.854 | 1.000 | +0.00020 |
| W30 | 8 | 5 | 6 | 0.500 | 0.686 | +0.00010 |
| noCC | 20 | 20 | 19 | 1.000 | 1.000 | +0.00036 |
| CV | 20 | 15 | 18 | 1.000 | 1.000 | +0.00016 |
| MPplus | 28 | 20 | 25 | 0.336 | 0.292 | +0.00128 |
| **all news cells** | **116** | **91** | **104** | | | |

* Keeping only informative headlines did not help. More cells lose to the benchmark than with all headlines (104 of 116
  against 91 of 116).
* The cell with the smallest Holm p, 0.292, is MPplus 4h L30:A2:umap10 trees. Its gain is +0.00128 (Holm p over 28
  cells).
* MPvsM (M+ against M, no headlines) is byte-identical to cn-2: 8 of 8 at Holm p ≤ 0.05, and all conditions met at 4h
  and 1d. This is a check that the market side of the read did not change; it says nothing about news.
* A6 records decide nothing. One news cell, MPplus 1h L30:A3:loose ridge, reaches Holm p 0.037 against the benchmark
  at its own hyper-parameter (cn-2: the same cell, 0.036). Against the decision benchmark its gain is −0.00008.
* The A9 direction tables (records; they decide nothing) show 34 news cells whose calls beat chance at Holm p ≤ 0.05,
  mostly at 15m and 1h. None of them beats the benchmark's own calls: the smallest one-sided p of "hit − benchmark"
  is 0.059 (noCC 4h A3:loose ridge, +0.27 pp). In 28 of the 34 the hit rate is below the benchmark's. The direction
  comes from the market features, not the headlines.

## What this does and does not show

* It shows that on 2022–24, with these representations and models, removing price-report headlines ("BTC drops 5%")
  from the cn-2 streams does not produce a measurable forecast gain over the market benchmarks at 15m, 1h, 4h or 1d.
* It does not test a powered hypothesis: like cn-2, the read was registered as measurement only.
* It does not cover altcoins, and does not touch 2025.
