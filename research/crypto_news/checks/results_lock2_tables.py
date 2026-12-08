"""Tables for RESULTS_lock2.md, copied from the fields of a READ2_*.json (no number is recomputed, only formatted).

    python3 -I research/crypto_news/checks/results_lock2_tables.py reports/research/crypto_news/READ2_validation.json

Every table names the fields it shows. Rounding: gains to 5 decimals, t to 2, p to 4 (or 2 significant digits below
0.0001), basis points to 2, shares to 1 decimal of a percent.
"""
import json
import sys

R = json.load(open(sys.argv[1]))
FAM = R["families"]
S = R["summary"]
NAME = {"L15": "L = 15 min", "L60": "L = 60 min", "W30": "W = 30 days (A3-loose)", "noCC": "archive without CC",
        "CV": "archive CV subset", "MPvsM": "M+ against M", "MPplus": "M+ + A_k against M+"}


def p4(p):
    return "n/a" if p is None else (f"{p:.4f}" if p >= 1e-4 else f"{p:.1e}")


def g5(x):
    return "n/a" if x is None else f"{x:+.5f}"


def bp(x):
    return "n/a" if x is None else f"{1e4 * x:+.2f}"


def cell(k):
    return k.replace("|", " ")


def failed(c):
    f = [k.split("_")[0] for k, v in c["conditions"].items() if not v]
    return ", ".join(f) if f else "none (passes)"


out = []
out.append("### Rows and gate\n")
out.append(f"Gate: `R[\"gate\"][\"passed\"]` = {R['gate']['passed']}; failures: {R['gate']['failures'] or 'none'}.\n")
out.append("| family | " + " | ".join(R["rows"]) + " |")
out.append("|---|" + "---:|" * len(R["rows"]))
for f, fr in R["family_rows"].items():
    out.append(f"| {f} | " + " | ".join(f"{fr[H]['rows']:,} / {fr[H]['rows_at_t']:,} / {fr[H]['candles']:,}"
                                        for H in R["rows"]) + " |")
out.append("\nFields: `R[\"family_rows\"][family][horizon]`: `rows` / `rows_at_t` / `candles`.\n")
out.append("Kept headlines (`R[\"kept_headlines\"]`): " + "; ".join(
    f"{k} " + ", ".join(f"{y}: {n:,}" for y, n in v.items()) for k, v in R["kept_headlines"].items()) + ".\n")

out.append("### Verdicts by family\n")
out.append(f"{S['n_families']} families, {S['n_tests']} tests; Bonferroni threshold (diagnostic) "
           f"{S['bonferroni_threshold']:.6f} (`R[\"summary\"]`).\n")
out.append("| family | tests | Holm p ≤ 0.05 | all conditions met | raw p ≤ Bonferroni | A6 record: Holm p ≤ 0.05 |")
out.append("|---|---:|---:|---|---|---:|")
for f, s in S["families"].items():
    out.append(f"| {f} ({NAME[f]}) | {s['tests']} | {s['holm_le_0.05']} | "
               f"{', '.join(map(cell, s['all_conditions'])) or 'none'} "
               f"| {', '.join(map(cell, s['raw_p_le_bonferroni'])) or 'none'} | {s['a6_record_holm_le_0.05']} |")
out.append("\nFields: `R[\"summary\"][\"families\"][family]`.\n")

out.append("### Every cell with Holm p ≤ 0.05, and the smallest Holm p of each family\n")
per = list(next(iter(next(iter(FAM.values())).values()))["gain_by_period"])
out.append("| family | cell | hp / benchmark hp | rows | R² gain | CW t | Holm p | " + " | ".join(per) +
           " | sign 5 bp | 10 bp | long | placebo gains (" + ", ".join(R["shifts_weeks"] and map(str, R["shifts_weeks"])) +
           " wk) | conditions failed |")
out.append("|---|---|---|---:|---:|---:|---:|" + "---:|" * len(per) + "---:|---:|---:|---|---|")
for f, cells in FAM.items():
    best = min(cells, key=lambda k: cells[k]["holm_p"])
    for k, c in cells.items():
        if c["holm_p"] > 0.05 and k != best:
            continue
        pl = ", ".join(g5(v) for v in c.get("placebo_gain", {}).values()) or "n/a"
        out.append(f"| {f} | {cell(k)} | {c['hp']} / {c['hp_bench']} | {c['n']:,} | {g5(c['gain'])} | {c['cw_t']:+.2f} | "
                   f"{p4(c['holm_p'])} | " + " | ".join(g5(c["gain_by_period"][q]) for q in per) +
                   f" | {bp(c['sign_5bp'])} | {bp(c['sign_10bp'])} | {100 * c['long_share']:.1f}% | {pl} | {failed(c)} |")
out.append("\nFields: `R[\"families\"][family][cell]`: `hp`, `hp_bench`, `n`, `gain`, `cw_t`, `holm_p`, `gain_by_period`, "
           "`sign_5bp`, `sign_10bp` (shown in bp), `long_share`, `placebo_gain`, `conditions`.\n")

out.append("### Direction of the calls (A9 record; decides nothing)\n")
out.append("| family | cells | slope Holm p ≤ 0.05 | of which hit > expected | largest hit − expected (cell) | "
           "its hit − benchmark | hit − benchmark > 0 with t ≥ 1.96 |")
out.append("|---|---:|---:|---:|---|---:|---:|")
for f, cells in FAM.items():
    d = {k: c["direction"] for k, c in cells.items()}
    sig = [k for k, x in d.items() if x.get("holm_p") is not None and x["holm_p"] <= 0.05]
    pos = [k for k in sig if d[k]["excess"] > 0]
    top = max(d, key=lambda k: d[k]["excess"])
    vb = [k for k, x in d.items() if x.get("vs_bench_t") is not None and x["vs_bench_t"] >= 1.96]
    out.append(f"| {f} | {len(d)} | {len(sig)} | {len(pos)} | {100 * d[top]['excess']:+.2f} pp ({cell(top)}: hit "
               f"{100 * d[top]['hit']:.2f}% vs {100 * d[top]['hit_expected']:.2f}%) | "
               f"{100 * d[top]['hit_minus_bench']:+.2f} pp (t {d[top]['vs_bench_t']:+.2f}) | {len(vb)} |")
out.append("\nFields: `R[\"families\"][family][cell][\"direction\"]`: `holm_p`, `hit`, `hit_expected`, `excess`, "
           "`hit_minus_bench`, `vs_bench_t`.\n")
print("\n".join(out))
