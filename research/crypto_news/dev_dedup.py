"""Near-duplicate threshold by reading (PREREG_crypto_news.md §3), development window only.

    python -I research/crypto_news/dev_dedup.py sample     # writes reports/research/crypto_news/DEDUP_PAIRS.md
    python -I research/crypto_news/dev_dedup.py decide     # reads DEDUP_JUDGED.json -> DEDUP_CHECK.md

For each band [0.86, 0.88) ... [0.98, 1.00], 40 seeded pairs (a development headline and its most similar
headline available in the previous 24 hours). The reader marks each pair 1 (same event or story) or 0 (different
events). theta = the lowest band edge from which every band upwards has at least 36 of 40 pairs marked 1.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stream as STR  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "crypto_news")
BANDS = [round(0.86 + 0.02 * i, 2) for i in range(7)]
DEV_START = pd.Timestamp("2020-01-01", tz="UTC")
N = 40
SEED = 20261205


def sample():
    st, _ = STR.stream()
    dev = st[st["avail"] >= DEV_START]
    rows, out = [], ["# Near-duplicate pairs for reading (development window 2020-21; no market data)", "",
                     "Each line: id | similarity | earlier headline || later headline", ""]
    for b in BANDS:
        s = dev[(dev["sim_prev24"] >= b) & (dev["sim_prev24"] < b + 0.02)]
        pick = s.sample(min(N, len(s)), random_state=SEED)
        out += [f"## band [{b:.2f}, {b + 0.02:.2f}): {len(s):,} development headlines in band", ""]
        for i, (_, r) in enumerate(pick.iterrows()):
            p = st.loc[r["prev_idx"]]
            pid = f"{b:.2f}-{i:02d}"
            rows.append({"id": pid, "band": b, "sim": float(r["sim_prev24"]), "earlier": p["title"],
                         "later": r["title"]})
            out.append(f"* {pid} | {r['sim_prev24']:.3f} | {p['title']} || {r['title']}")
        out.append("")
    dist = {f"{b:.2f}": int(((dev["sim_prev24"] >= b) & (dev["sim_prev24"] < b + 0.02)).sum()) for b in BANDS}
    share = {f">={b:.2f}": round(float((dev["sim_prev24"] >= b).mean()), 4) for b in BANDS}
    json.dump({"pairs": rows, "band_counts": dist, "share_at_or_above": share, "dev_headlines": int(len(dev))},
              open(os.path.join(REP, "DEDUP_PAIRS.json"), "w"), indent=1)
    open(os.path.join(REP, "DEDUP_PAIRS.md"), "w").write("\n".join(out) + "\n")
    print(json.dumps({"band_counts": dist, "share": share, "dev": len(dev)}, indent=1))


def decide():
    P = json.load(open(os.path.join(REP, "DEDUP_PAIRS.json")))
    J = json.load(open(os.path.join(REP, "DEDUP_JUDGED.json")))
    marks = pd.Series(J["marks"])
    per = {}
    for b in BANDS:
        ids = [p["id"] for p in P["pairs"] if p["band"] == b]
        per[b] = int(marks.reindex(ids).fillna(0).sum()), len(ids)
    theta = None
    for b in BANDS:
        if all(per[c][0] >= 36 for c in BANDS if c >= b):
            theta = b
            break
    L = ["# Near-duplicate threshold: result of the reading (development window 2020-21)", "",
         f"Reader: {J['reader']}. Pairs: `DEDUP_PAIRS.md`; marks: `DEDUP_JUDGED.json`. Rule: θ is the lowest band "
         "edge from which every band upwards has ≥ 36 of 40 pairs marked as the same event.", "",
         "| band | same event | pairs |", "|---|---:|---:|"]
    L += [f"| [{b:.2f}, {b + 0.02:.2f}) | {per[b][0]} | {per[b][1]} |" for b in BANDS]
    L += ["", f"**θ = {theta}**" if theta is not None else "**No band passes: θ = 1.00 (no near-duplicate removal)**",
          "", f"Share of development headlines at or above each edge: {P['share_at_or_above']}"]
    open(os.path.join(REP, "DEDUP_CHECK.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"sample": sample, "decide": decide}[sys.argv[1]]()
