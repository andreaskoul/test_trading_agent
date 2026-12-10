"""xa-2 §6.1: the universe check before any model is fitted. Reads universe_<last>.json and writes
reports/research/xasset2/DEV_UNIVERSE.md (eligible counts per month; every exclusion by rules 3-5 with its statistic;
the symbols kept; BTC and ETH in every decision month; the zero-trade rows dropped by A3).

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
    lines += ["## Eligible counts per month", "",
              "| month | rules 1–2 | rules 1–5 | universe | pegged | duplicate | thin |", "|---|---:|---:|---:|---:|---:|---:|"]
    for m in sorted(recs):
        r = recs[m]
        if "eligible_1_2" not in r:
            continue
        lines.append(f"| {m} | {r.get('eligible_1_2', 0)} | {r.get('eligible_1_5', 0)} | {len(uni.get(m, []))} | "
                     f"{len(r['pegged'])} | {len(r['duplicate'])} | {len(r['thin'])} |")
    # exclusions
    peg, dup, rst = Counter(), {}, {}
    peg_ratio = {}
    for m in sorted(recs):
        r = recs[m]
        for s, v in r["pegged"].items():
            peg[s] += 1
            peg_ratio.setdefault(s, []).append(v)
        for s, (o, c) in r["duplicate"].items():
            dup.setdefault(s, Counter())[(o, round(c, 3))] += 1
        for s, d in r["restart"].items():
            rst.setdefault(s, set()).add(d)
    lines += ["", "## Rule 3 (pegged): every symbol excluded, months excluded, sd ratio to BTC (min – max)", "",
              "| symbol | months | sd / BTC sd |", "|---|---:|---|"]
    for s, n in sorted(peg.items(), key=lambda x: -x[1]):
        lines.append(f"| {s} | {n} | {min(peg_ratio[s]):.3f} – {max(peg_ratio[s]):.3f} |")
    lines += ["", "## Rule 4 (duplicate exposure): every symbol excluded, the higher-volume symbol it duplicates, "
              "correlation (months)", "", "| symbol | duplicates (correlation: months) |", "|---|---|"]
    for s in sorted(dup):
        parts = sorted(dup[s].items(), key=lambda x: -x[1])
        lines.append(f"| {s} | " + "; ".join(f"{o} ({c:+.3f}: {n})" for (o, c), n in parts[:6]) +
                     (" …" if len(parts) > 6 else "") + " |")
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
    lines += ["", "## Inspection (CLAUDE.md rule 11)", "", "_To be written after reading the tables above against the "
              "symbols' names and the registry (names are not used by the rules)._", ""]
    out = os.path.join(REPO, "reports", "research", "xasset2", "DEV_UNIVERSE.md")
    open(out, "w").write("\n".join(lines))
    print("written", out, "| decision months", len(months), "| distinct symbols", len(kept), "| BTC/ETH missing",
          miss)


if __name__ == "__main__":
    main()
