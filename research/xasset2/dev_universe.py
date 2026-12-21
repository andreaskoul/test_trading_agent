"""xa-2 §6.1: the universe check before any model is fitted. Reads universe_<last>.json (rules as amended by A4, A6) and
writes reports/research/xasset2/DEV_UNIVERSE.md: eligible counts per month; every exclusion by rules 1', 3', 4' and 5
with its statistic; whether the peg memory removed a symbol from a top 30; the symbols kept; BTC and ETH in every
decision month; the zero-trade rows dropped by A3.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/dev_universe.py
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import window as W  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))


def main():
    root = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
    last = W.last_month()
    u = json.load(open(os.path.join(root, "xasset2", f"universe_{last}.json")))
    uni, recs = u["universe"], {r["month"]: r for r in u["months"]}
    months = sorted(uni)
    lines = [f"# xa-2 universe check (§6.1), {months[0]} – {months[-1]}", "",
             f"Source: `universe_{last}.json` (rules {json.dumps(u['rules'])}; registry sha256 "
             f"`{u['registry_sha256'][:12]}…`). Written before any model is fitted.", ""]
    # BTC / ETH
    miss = [m for m in months if "BTCUSDT" not in uni[m] or "ETHUSDT" not in uni[m]]
    lines += [f"**Decision months:** {len(months)} (first {months[0]}, last {months[-1]}). "
              f"**BTC and ETH in every decision month:** {'yes' if not miss else 'no: ' + ', '.join(miss)}.", ""]
    # counts per month
    lines += [f"**Rule 1' (typed LEVERAGED):** {len(u['typed_leveraged'])} USDT pairs typed in the registry; never "
              "eligible.", "",
              "## Eligible counts per month", "",
              "| month | rules 1–2 | rules 1–5 | universe | no bar on m−1 | pegged (test) | peg memory | claim | "
              "inverse | leveraged | thin |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for m in sorted(recs):
        r = recs[m]
        if "eligible_1_2" not in r:
            continue
        kinds = Counter(v[1] for v in r["duplicate"].values())
        lines.append(f"| {m} | {r.get('eligible_1_2', 0)} | {r.get('eligible_1_5', 0)} | {len(uni.get(m, []))} | "
                     f"{len(r.get('no_last_day', []))} | {len(r['pegged'])} | {len(r['peg_memory'])} | "
                     f"{kinds['claim']} | {kinds['inverse']} | {kinds['leveraged']} | {len(r['thin'])} |")
    # exclusions
    peg, dup, rst, mem = Counter(), {}, {}, {}
    peg_ratio = {}
    mem_top = []
    for m in sorted(recs):
        r = recs[m]
        for s, v in r["pegged"].items():
            peg[s] += 1
            peg_ratio.setdefault(s, []).append(v)
        for s, (last_fail, ratio, qv) in r["peg_memory"].items():
            mem.setdefault(s, []).append((m, last_fail, ratio))
            q = r.get("median_qv", {})
            if len(q) < 30 or qv > min(q.values()):             # would have ranked in the top 30 by volume
                mem_top.append((m, s, ratio, last_fail))
        for s, (o, kind, stat, c) in r["duplicate"].items():
            dup.setdefault(s, Counter())[(kind, o)] += 1
            dup.setdefault(s + "#stat", []).append(stat)
        for s, d in r["restart"].items():
            rst.setdefault(s, set()).add(d)
    nolast = [(m, s) for m in sorted(recs) for s in recs[m].get("no_last_day", [])]
    lines += ["", "## Rule 2' (A6): symbols meeting rule 2 without a daily bar on the day before m", "",
              ("; ".join(f"{m} {s}" for m, s in nolast) if nolast else "none") + ".",
              "", "These symbols had stopped trading before m. Each is listed in every month in which it meets the "
              "other conditions of rule 2.", ""]
    lines += ["", "## Rule 3 (pegged by the 60-day test): every symbol excluded, months excluded, sd ratio to BTC "
              "(min – max)", "", "| symbol | months | sd / BTC sd |", "|---|---:|---|"]
    for s, n in sorted(peg.items(), key=lambda x: -x[1]):
        lines.append(f"| {s} | {n} | {min(peg_ratio[s]):.3f} – {max(peg_ratio[s]):.3f} |")
    lines += ["", "## Rule 3' (peg memory, A4): every symbol excluded because the test failed within 12 months", "",
              "| symbol | months | sd / BTC sd in those months | last failures |", "|---|---:|---|---|"]
    for s in sorted(mem, key=lambda x: -len(mem[x])):
        v = mem[s]
        lines.append(f"| {s} | {len(v)} | {min(x[2] for x in v):.3f} – {max(x[2] for x in v):.3f} | "
                     f"{', '.join(sorted({x[1] for x in v}))} |")
    lines += ["", "Months in which the memory removed a symbol whose volume would have ranked it in the top 30: "
              + ("; ".join(f"{m} {s} (sd ratio {r:.3f}, last failure {f})" for m, s, r, f in mem_top)
                 if mem_top else "none") + ".",
              "", "## Rule 4' (claim, inverse or leveraged product, A4): every symbol excluded, by kind and comparator "
              "(months), with the range of its statistic", "",
              "The statistic is the log price ratio's range for a claim, the correlation for an inverse product, and "
              "the beta for a leveraged product.", "",
              "| symbol | kind: comparator (months) | statistic (min – max) |", "|---|---|---|"]
    for s in sorted(k for k in dup if not k.endswith("#stat")):
        parts = sorted(dup[s].items(), key=lambda x: -x[1])
        st = dup[s + "#stat"]
        lines.append(f"| {s} | " + "; ".join(f"{k}: {o} ({n})" for (k, o), n in parts[:6]) +
                     (" …" if len(parts) > 6 else "") + f" | {min(st):.4f} – {max(st):.4f} |")
    lines += ["", "## Exclusions by month (rules 3, 3' and 4')", "",
              "| month | pegged (test) | peg memory | claim | inverse | leveraged |", "|---|---|---|---|---|---|"]
    for m in sorted(recs):
        r = recs[m]
        if "eligible_1_2" not in r or not (r["pegged"] or r["peg_memory"] or r["duplicate"]):
            continue
        by = {k: sorted(s[:-4] for s, v in r["duplicate"].items() if v[1] == k) for k in ("claim", "inverse", "leveraged")}
        lines.append(f"| {m} | {', '.join(sorted(s[:-4] for s in r['pegged']))} | "
                     f"{', '.join(sorted(s[:-4] for s in r['peg_memory']))} | {', '.join(by['claim'])} | "
                     f"{', '.join(by['inverse'])} | {', '.join(by['leveraged'])} |")
    lines += ["", "## Rule 5 (history restarts after a gap of 7 days or more)", "", "| symbol | restart days |",
              "|---|---|"]
    for s in sorted(rst):
        lines.append(f"| {s} | {', '.join(sorted(rst[s]))} |")
    # kept
    kept = Counter(s for m in months for s in uni[m])
    lines += ["", f"## Symbols in the universe ({len(kept)} distinct), months in the universe", "",
              ", ".join(f"{s[:-4]} {n}" for s, n in sorted(kept.items(), key=lambda x: (-x[1], x[0]))), "",
              "## A3: zero-trade rows dropped by the reader", ""]
    for d in u.get("dropped_zero_trade_rows", []):
        lines.append(f"* {d['symbol']} {d['month']} open_time {d['open_time']} (quote volume {d['quote_volume']})")
    insp = os.path.join(REPO, "reports", "research", "xasset2", "DEV_UNIVERSE_INSPECTION.md")
    lines += ["", "## Inspection (CLAUDE.md rule 11)", ""]
    lines += ([open(insp).read().strip(), ""] if os.path.exists(insp) else
              ["_To be written after reading the tables above against the symbols' names and the registry (names are "
               "not used by the rules)._", ""])
    out = os.path.join(REPO, "reports", "research", "xasset2", "DEV_UNIVERSE.md")
    open(out, "w").write("\n".join(lines))
    print("written", out, "| decision months", len(months), "| distinct symbols", len(kept), "| BTC/ETH missing",
          miss)


if __name__ == "__main__":
    main()
