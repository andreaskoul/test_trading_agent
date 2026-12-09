"""Build the H1 clean data root (PLAN_H1_reruns.md §2).

    CRYPTO_DATA=/home/user/crypto_data python -I research/headline_quality/make_root.py /home/user/crypto_data_hq

Links the original root's inputs (raw archives, embeddings, Binance data and manifests, frozen models, hq-1 scores,
store staging) into a new root with empty cache directories, and writes HQ.json: the scores' path and sha256, the
threshold, and the expected informative counts (union: APPLY.json's kept informative per year, §3; the cn-2 subsets:
unique informative titles per year of availability at L = 30, computed as dev_lock2.title_counts computes them).
Refuses to touch an existing root.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import news_load as NL  # noqa: E402  (the original root: no HQ.json there)
import stream as STR  # noqa: E402

LINKS = ("raw", "emb", "binance", "binance_manifest.json", "binance_alts_manifest.json", "models", "hq", "put")
CACHES = ("feat", "news_buckets")
SUBSETS = {"noCC": ("cryptovision", "cryptopanic", "katelabs"), "CV": ("cryptovision",)}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def subset_titles(hq):
    d = NL.hq_filter(NL.load_all(), hq)
    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)].copy()
    d["avail"] = STR.availability(d, 30)
    out = {}
    for name, arch in SUBSETS.items():
        s = d[d["archive"].isin(arch)].sort_values(["avail", "archive", "key"]).drop_duplicates("key", keep="first")
        y = s["avail"].dt.year
        out[name] = {str(k): int(v) for k, v in y[(y >= 2019) & (y <= 2026)].value_counts().sort_index().items()}
    return out


def main(dst):
    if NL.HQ:
        sys.exit("run from the original root (CRYPTO_DATA without HQ.json)")
    if os.path.exists(dst):
        sys.exit(f"{dst} exists")
    apply_ = json.load(open(os.path.join(REPO, "reports", "research", "headline_quality", "APPLY.json")))
    fit = json.load(open(os.path.join(REPO, "reports", "research", "headline_quality", "FIT.json")))
    scores = os.path.join(NL.ROOT, "hq", "scores.parquet")
    if sha(scores) != apply_["scores_sha256"]:
        sys.exit("input_defect: scores differ from APPLY.json")
    hq = {"plan": "reports/research/headline_quality/PLAN_H1_reruns.md", "scores": "hq/scores.parquet",
          "scores_sha256": apply_["scores_sha256"], "model_sha256": fit["model_sha256"], "threshold": fit["threshold"],
          "unique_titles": {str(y): v["informative"] for y, v in apply_["by_year"].items() if int(y) >= 2021},
          "source_root": NL.ROOT}
    hq["subset_titles"] = subset_titles({**hq, "scores": scores})
    os.makedirs(dst)
    for n in LINKS:
        src = os.path.join(NL.ROOT, n)
        if not os.path.exists(src):
            sys.exit(f"input missing: {src}")
        os.symlink(src, os.path.join(dst, n))
    for n in CACHES:
        os.makedirs(os.path.join(dst, n))
    json.dump(hq, open(os.path.join(dst, "HQ.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in hq.items()}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
