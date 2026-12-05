"""Near-duplicate threshold by reading (PREREG_crypto_news.md §3), development window only.

    python -I research/crypto_news/dev_dedup.py sample 1|2    # writes reports/research/crypto_news/DEDUP_PAIRS{,_R2}.md
    python -I research/crypto_news/dev_dedup.py decide 1|2    # reads DEDUP_JUDGED{,_R2}.json -> DEDUP_CHECK{,_R2}.md

Round 1 (registered rule): similarity = sim_prev24, the largest cosine with any headline available in the previous
24 hours. Round 2 (amendment A1, 2026-12-05, after round 1 failed): similarity = dup_sim, the same over earlier
headlines whose titles carry the same set of numbers; fresh seed.
For each band [0.86, 0.88) ... [0.98, 1.00], 40 seeded pairs (a development headline and its most similar earlier
headline). The reader marks each pair 1 (same event or story) or 0 (different items). theta = the lowest band edge
from which every band upwards has at least 36 of 40 pairs marked 1. Bands are read from the top down; once a band
fails, the bands below it cannot change theta and are not read.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stream as STR  # noqa: E402

REP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "research", "crypto_news")
BANDS = [round(0.86 + 0.02 * i, 2) for i in range(7)]
DEV_START = pd.Timestamp("2020-01-01", tz="UTC")
N = 40
ROUND = {"1": {"sim": "sim_prev24", "idx": "prev_idx", "seed": 20261205, "sfx": ""},
         "2": {"sim": "dup_sim", "idx": "dup_idx", "seed": 20261206, "sfx": "_R2"}}


def sample(r):
    R = ROUND[r]
    st, _ = STR.stream()
    dev = st[st["avail"] >= DEV_START]
    sim = dev[R["sim"]]
    rows, out = [], [f"# Near-duplicate pairs for reading, round {r} (development window 2020-21; no market data)", "",
                     f"Similarity: `{R['sim']}`. Each line: id | similarity | earlier headline || later headline", ""]
    for b in BANDS[::-1]:
        s = dev[(sim >= b) & (sim < b + 0.02)]
        pick = s.sample(min(N, len(s)), random_state=R["seed"])
        out += [f"## band [{b:.2f}, {b + 0.02:.2f}): {len(s):,} development headlines in band", ""]
        for i, (_, row) in enumerate(pick.iterrows()):
            p = st.loc[row[R["idx"]]]
            pid = f"{b:.2f}-{i:02d}"
            rows.append({"id": pid, "band": b, "sim": float(row[R["sim"]]), "earlier": p["title"],
                         "later": row["title"]})
            out.append(f"* {pid} | {row[R['sim']]:.3f} | {p['title']} || {row['title']}")
        out.append("")
    dist = {f"{b:.2f}": int(((sim >= b) & (sim < b + 0.02)).sum()) for b in BANDS}
    share = {f">={b:.2f}": round(float((sim >= b).mean()), 4) for b in BANDS}
    json.dump({"round": r, "similarity": R["sim"], "seed": R["seed"], "pairs": rows, "band_counts": dist,
               "share_at_or_above": share, "dev_headlines": int(len(dev))},
              open(os.path.join(REP, f"DEDUP_PAIRS{R['sfx']}.json"), "w"), indent=1)
    open(os.path.join(REP, f"DEDUP_PAIRS{R['sfx']}.md"), "w").write("\n".join(out) + "\n")
    print(json.dumps({"band_counts": dist, "share": share, "dev": len(dev)}, indent=1))


def decide(r):
    R = ROUND[r]
    P = json.load(open(os.path.join(REP, f"DEDUP_PAIRS{R['sfx']}.json")))
    J = json.load(open(os.path.join(REP, f"DEDUP_JUDGED{R['sfx']}.json")))
    marks = pd.Series(J["marks"])
    per = {}
    for b in BANDS:
        ids = [p["id"] for p in P["pairs"] if p["band"] == b]
        read = [i for i in ids if i in marks.index]
        per[b] = (int(marks.reindex(read).sum()), len(read)) if read else None
    theta = None
    for b in BANDS:
        above = [per[c] for c in BANDS if c >= b]
        if all(x is not None and x[0] >= 36 for x in above):
            theta = b
            break
    L = [f"# Near-duplicate threshold, round {r}: result of the reading (development window 2020-21)", "",
         f"Similarity `{P.get('similarity', R['sim'])}`, seed {P.get('seed', R['seed'])}. Reader: {J['reader']}. Pairs: `DEDUP_PAIRS{R['sfx']}.md`; "
         f"marks: `DEDUP_JUDGED{R['sfx']}.json`. Rule: θ is the lowest band edge from which every band upwards has "
         "≥ 36 of 40 pairs marked as the same event. Bands are read from the top down.", "",
         f"Reading criterion: {J['criterion']}", "",
         "| band | same event | pairs read |", "|---|---:|---:|"]
    L += [f"| [{b:.2f}, {b + 0.02:.2f}) | {per[b][0] if per[b] else '—'} | {per[b][1] if per[b] else 'not read'} |"
          for b in BANDS[::-1]]
    L += ["", f"**θ = {theta}**" if theta is not None else "**No band passes: θ = 1.00 (no near-duplicate removal)**",
          "", f"Share of development headlines at or above each edge: {P['share_at_or_above']}"]
    open(os.path.join(REP, f"DEDUP_CHECK{R['sfx']}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"sample": sample, "decide": decide}[sys.argv[1]](sys.argv[2])
