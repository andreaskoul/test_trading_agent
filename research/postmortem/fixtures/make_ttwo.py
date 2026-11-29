"""Build fixtures/ttwo/: a real slice of fund_state/live with the lots 2026-11-11|TTWO and 2026-11-18|TTWO only.

    python3 research/postmortem/fixtures/make_ttwo.py /tmp/fd/fund_state/live

The book's daily rows keep every session from 2026-11-11, with pnl_lots replaced by the two lots' own raw P&L (from
the full ledger), so the ledger's reconcile check holds on the slice exactly as on the full record.
"""
import json
import os
import shutil
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ledger                                                    # noqa: E402

IDS = ("2026-11-11|TTWO", "2026-11-18|TTWO")
START = "2026-11-11"


def main(src):
    out = os.path.join(HERE, "ttwo")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "lifecycle", "news"))
    T, P, S = ledger.build(src)
    S2 = {"events": [e for e in S["events"] if e.get("id") in IDS],
          "reviews": [r for r in S.get("reviews", []) if r.get("id") in IDS],
          "lots": [], "cohorts": [], "updated": S.get("updated")}
    raw = P[P["id"].isin(IDS)].groupby("day")["pnl_raw"].sum()
    S2["rows"] = [dict(r, pnl_lots=float(raw.get(r["date"], 0.0))) for r in S["rows"] if r["date"] >= START]
    json.dump(S2, open(os.path.join(out, "lifecycle", "state.json"), "w"), indent=1)
    R = pd.read_csv(os.path.join(src, "lifecycle", "returns.csv"))
    R[(R["date"] >= START) & R["ticker"].isin(["TTWO", "SPY"])].to_csv(os.path.join(out, "lifecycle", "returns.csv"), index=False)
    E = json.load(open(os.path.join(src, "lifecycle", "entries.json")))
    json.dump({k: v for k, v in E.items() if k.rsplit("|", 1)[0] in IDS},
              open(os.path.join(out, "lifecycle", "entries.json"), "w"), indent=1)
    for d in sorted(set(P.loc[P["id"].isin(IDS), "day"])):
        p = os.path.join(src, "lifecycle", "news", f"{d}.json")
        if os.path.exists(p):
            n = json.load(open(p))
            n["lots"] = {k: v for k, v in (n.get("lots") or {}).items() if k in IDS}
            json.dump(n, open(os.path.join(out, "lifecycle", "news", f"{d}.json"), "w"))
    for a in ("2026-11-11", "2026-11-18"):
        os.makedirs(os.path.join(out, a))
        L = json.load(open(os.path.join(src, a, "lifecycle.json")))
        L["names"] = {"TTWO": L["names"]["TTWO"]}
        json.dump(L, open(os.path.join(out, a, "lifecycle.json"), "w"))
        sc = json.load(open(os.path.join(src, a, "screen.json")))
        sc["rows"] = [r for r in sc["rows"] if r.get("ticker") in ("TTWO", "SPY")]
        json.dump(sc, open(os.path.join(out, a, "screen.json"), "w"))
        B = json.load(open(os.path.join(src, a, "book.json")))
        fund = (B.get("books") or {}).get("fund", {})
        json.dump({"books": {"fund": {k: v for k, v in fund.items() if k == "TTWO"}}},
                  open(os.path.join(out, a, "book.json"), "w"))
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1])
