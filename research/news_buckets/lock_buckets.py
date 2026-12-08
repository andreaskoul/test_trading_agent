"""Write reports/research/news_buckets/LOCK.json (PREREG_news_buckets.md §11) from the committed development pass.

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/lock_buckets.py N
Records: the code commit (HEAD, which must be clean for the study's files), the code hash, the plan's sha256, the
frozen models' sha256 (must equal DEV_BUCKETS.json's), DEV_BUCKETS.json's sha256, N and the admission level, the
read's end, and the power table of the 24 primary cells (from DEV_BUCKETS, computed with the same N).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bk  # noqa: E402
import read_buckets as RB  # noqa: E402


def main():
    N = int(sys.argv[1])
    dirty = RB.git("status", "--porcelain", "--", "research/news_buckets", RB.PLAN,
                   "reports/research/news_buckets/DEV_BUCKETS.json").stdout.strip()
    if dirty:
        raise SystemExit(f"refused: uncommitted changes:\n{dirty}")
    dev = json.load(open(os.path.join(RB.REP, "DEV_BUCKETS.json")))
    ms = RB.sha256(os.path.join(bk.CACHE, "dev_models.pkl"))
    if ms != dev["models_sha256"]:
        raise SystemExit("refused: the frozen models differ from the development pass's record")
    if dev["N"] != N:
        raise SystemExit(f"refused: the development power table used N = {dev['N']}, not {N}")
    if dev["gate_failures"]:
        raise SystemExit(f"refused: the development gate failed: {dev['gate_failures']}")
    power = {}
    for c in dev["cells"]:
        if c["coin"] == "btc" and c["arm"] == "C" and c["alg"] in bk.ALGS:
            for t in "RV":
                power[f"{c['alg']}|{c['H']}|{t}"] = float(c[t]["P"]) if c["K"] else 0.0
    L = {"study": "news_buckets", "plan": RB.PLAN, "plan_sha256": RB.sha256(os.path.join(RB.ROOT, RB.PLAN)),
         "code_commit": RB.git("rev-parse", "HEAD").stdout.strip(), "code_hash": RB.code_hash(),
         "models_sha256": ms, "dev_buckets_sha256": RB.sha256(os.path.join(RB.REP, "DEV_BUCKETS.json")),
         "N": N, "alpha": 0.10 / N, "holm_m": 24, "start": str(bk.VAL0), "end": "2024-12-31T23:59:59",
         "power": power}
    json.dump(L, open(os.path.join(RB.ROOT, RB.LOCK), "w"), indent=1)
    print(json.dumps({k: v for k, v in L.items() if k != "power"}, indent=1))
    print("power ≥ 0.5:", {k: round(v, 3) for k, v in power.items() if v >= 0.5} or "none")


if __name__ == "__main__":
    main()
