"""Write reports/research/news_buckets/LOCK.json (PREREG_news_buckets.md §0c, §11) from the committed development passes.

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/lock_buckets.py N
Records: the code commit (HEAD, which must be clean for the study's files), the code hash, the plan's sha256, the
sha256 of both frozen model files (the pooled R3 models, which score 2022, must equal DEV_POOLED.json's; the fit-once
models must equal DEV_BUCKETS.json's), the sha256 of both development records, N and the admission level, the read's
end, and the power table of the 24 primary cells (from DEV_POOLED, computed with the same N).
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
    d = f"reports/research/news_buckets{bk.NL.SUFFIX}"                      # H1: news_buckets_hq
    recs = [f"{d}/DEV_POOLED.json", f"{d}/DEV_BUCKETS.json"]
    dirty = RB.git("status", "--porcelain", "--", "research/news_buckets", RB.PLAN, *recs).stdout.strip()
    if dirty:
        raise SystemExit(f"refused: uncommitted changes:\n{dirty}")
    pooled = json.load(open(os.path.join(RB.ROOT, recs[0])))
    once = json.load(open(os.path.join(RB.ROOT, recs[1])))
    ps = RB.sha256(os.path.join(bk.CACHE, "dev_pooled.pkl"))
    fs = RB.sha256(os.path.join(bk.CACHE, "dev_models.pkl"))
    if ps != pooled["models_sha256"] or fs != once["models_sha256"]:
        raise SystemExit("refused: a frozen model file differs from its development record")
    n_dev = 147 if bk.NL.HQ else N        # H1 §5, C2: power at N* = 147; the lock's N is the actual N
    for nm, d in (("pooled", pooled), ("fit-once", once)):
        if d["N"] != n_dev:
            raise SystemExit(f"refused: the {nm} development pass used N = {d['N']}, not {n_dev}")
        if d["gate_failures"]:
            raise SystemExit(f"refused: the {nm} development gate failed: {d['gate_failures']}")
    power = {}
    for c in pooled["cells"]:
        if c["arm"] == "C" and c["alg"] in bk.ALGS:
            for t in "RV":
                power[f"{c['alg']}|{c['H']}|{t}"] = float(c[t]["P"]) if c["K"] else 0.0
    if len(power) != 24:
        raise SystemExit(f"refused: {len(power)} primary power entries, expected 24")
    L = {"study": "news_buckets", "revision": "R3", "plan": RB.PLAN,
         "plan_sha256": RB.sha256(os.path.join(RB.ROOT, RB.PLAN)),
         "code_commit": RB.git("rev-parse", "HEAD").stdout.strip(), "code_hash": RB.code_hash(),
         "pooled_models_sha256": ps, "fit_once_models_sha256": fs,
         "dev_pooled_sha256": RB.sha256(os.path.join(RB.ROOT, recs[0])),
         "dev_buckets_sha256": RB.sha256(os.path.join(RB.ROOT, recs[1])),
         "N": N, "alpha": 0.10 / N, "N_power": n_dev, "holm_m": 24, "start": str(bk.VAL0), "end": "2024-12-31T23:59:59",
         "power": power}
    json.dump(L, open(os.path.join(RB.ROOT, RB.LOCK), "w"), indent=1)
    print(json.dumps({k: v for k, v in L.items() if k != "power"}, indent=1))
    print("power ≥ 0.5:", {k: round(v, 3) for k, v in power.items() if v >= 0.5} or "none")


if __name__ == "__main__":
    main()
