"""hq-1 application (PREREG_headline_quality.md §6-§7): score every unique headline once, freeze, check coverage,
draw the inspection sample.

    CRYPTO_DATA=/home/user/crypto_data CRYPTO_READ_LOCK=reports/research/news_buckets/LOCK.json \
        python -I research/headline_quality/apply.py

Titles only. Writes $CRYPTO_DATA/hq/scores.parquet (refuses to overwrite: frozen at first use), APPLY.json,
APPLY.md and INSPECT.md; exits non-zero after writing if coverage fails.
"""
import hashlib
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hq  # noqa: E402
import sample as SM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "headline_quality")
DATA = os.environ["CRYPTO_DATA"]
EMB = os.path.join(DATA, "emb", "finlang")
OUT = os.path.join(DATA, "hq", "scores.parquet")
MODEL = os.path.join(HERE, "data", "model.pkl")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load_filter():
    fit = json.load(open(os.path.join(REP, "FIT.json")))
    if fit["result"] != "PASS":
        sys.exit("the filter did not pass its contract; not applied")
    if sha(MODEL) != fit["model_sha256"]:
        sys.exit("model.pkl does not match FIT.json")
    return pickle.load(open(MODEL, "rb")), fit


def scores():
    """The frozen scores, checked against APPLY.json (for downstream use)."""
    a = json.load(open(os.path.join(REP, "APPLY.json")))
    if sha(OUT) != a["scores_sha256"]:
        raise RuntimeError("input_defect: hq scores do not match APPLY.json")
    return pd.read_parquet(OUT)


def main():
    if os.path.exists(OUT):
        sys.exit(f"{OUT} exists: scores are frozen at first use")
    f, fit = load_filter()
    titles = pd.read_parquet(os.path.join(EMB, "all_keys.parquet")).set_index("key")["title"]
    parts = []
    for k, X in hq.shards(EMB):
        p = f.score(titles.reindex(k).values, X)
        parts.append(pd.DataFrame({"key": k, "p": p.astype(np.float32)}))
    sc = pd.concat(parts, ignore_index=True)
    sc["informative"] = sc["p"] >= f.t
    if sc["key"].duplicated().any() or not np.isfinite(sc["p"]).all():
        sys.exit("duplicate keys or non-finite scores")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sc.to_parquet(OUT, index=False)

    pop = SM.population()                                  # kept 2020-2024, publication time
    missing = hq.coverage(pop["key"].unique(), sc["key"])
    inf = pop["key"].map(sc.set_index("key")["informative"])
    pop = pop.assign(informative=inf.fillna(False).astype(bool), p=pop["key"].map(sc.set_index("key")["p"]))
    yr = pop["avail"].dt.year
    rec = {"plan": "reports/research/headline_quality/PREREG_headline_quality.md", "threshold": f.t,
           "model_sha256": fit["model_sha256"], "scores_sha256": sha(OUT), "scores_path": "$CRYPTO_DATA/hq/scores.parquet",
           "code_sha256": {x: sha(os.path.join(HERE, x)) for x in ("hq.py", "apply.py", "sample.py")},
           "unique_keys_scored": int(len(sc)), "informative_keys": int(sc["informative"].sum()),
           "kept_2020_2024": int(len(pop)), "kept_unique_keys": int(pop["key"].nunique()),
           "missing_keys": len(missing), "coverage_ok": not missing,
           "by_year": {int(y): {"kept": int((yr == y).sum()), "informative": int(pop["informative"][yr == y].sum())}
                       for y in sorted(yr.unique())},
           "by_archive": {a: {"kept": int((pop["archive"] == a).sum()),
                              "informative": int(pop["informative"][pop["archive"] == a].sum())}
                          for a in sorted(pop["archive"].unique())},
           "by_coin_2020_2021": {c: {"kept": int((pop[f"{c}_t"] & (yr <= 2021)).sum()),
                                     "informative": int((pop[f"{c}_t"] & (yr <= 2021) & pop["informative"]).sum())}
                                 for c in ("btc", "eth")}}
    json.dump(rec, open(os.path.join(REP, "APPLY.json"), "w"), indent=1)
    write_md(rec)
    inspect(pop)
    print("coverage ok" if not missing else f"COVERAGE FAIL: {len(missing)} keys")
    sys.exit(0 if not missing else 1)


def write_md(r):
    L = ["# hq-1 application: every headline scored once", "",
         "Written by `research/headline_quality/apply.py`. Scores are frozen at "
         f"`$CRYPTO_DATA/hq/scores.parquet` (sha256 `{r['scores_sha256'][:16]}…`); threshold t = {r['threshold']}.", "",
         f"Unique titles scored: {r['unique_keys_scored']:,}; informative: {r['informative_keys']:,}. "
         f"Coverage of kept 2020–2024 headlines: **{'complete' if r['coverage_ok'] else 'FAILED'}** "
         f"({r['missing_keys']} missing).", "", "| year | kept | informative | share |", "|---|---|---|---|"]
    for y, v in r["by_year"].items():
        L.append(f"| {y} | {v['kept']:,} | {v['informative']:,} | {v['informative'] / v['kept']:.1%} |")
    L += ["", "| archive | kept | informative | share |", "|---|---|---|---|"]
    for a, v in r["by_archive"].items():
        L.append(f"| {a} | {v['kept']:,} | {v['informative']:,} | {v['informative'] / v['kept']:.1%} |")
    L += ["", "| coin tag, 2020–21 | kept | informative |", "|---|---|---|"]
    for c, v in r["by_coin_2020_2021"].items():
        L.append(f"| {c.upper()} | {v['kept']:,} | {v['informative']:,} |")
    open(os.path.join(REP, "APPLY.md"), "w").write("\n".join(L) + "\n")


def inspect(pop):
    lab = set(pd.read_csv(os.path.join(HERE, "data", "labels.csv"), keep_default_na=False)["key"])
    w = pop[(pop["avail"].dt.year <= 2021) & ~pop["key"].isin(lab)].drop_duplicates("key")
    r = np.random.default_rng(hq.INSPECT_SEED)
    kp, rm = w[w["informative"]], w[~w["informative"]]
    a = kp.iloc[np.sort(r.choice(len(kp), 60, replace=False))]
    b = rm.iloc[np.sort(r.choice(len(rm), 40, replace=False))]
    L = ["# hq-1 inspection sample (§7)", "",
         "Kept 2020–21 headlines outside the labelled sample, `default_rng(20261213)`. Read after the run; the verdict "
         "column is the reader's label (an AI reading). Descriptive only: it changes nothing in the filter.", "",
         "## 60 the filter keeps", "", "| # | p | verdict | title |", "|---|---|---|---|"]
    L += [f"| k{i:02d} | {p:.2f} | | {t.replace('|', '/')} |" for i, (p, t) in enumerate(zip(a["p"], a["title"]))]
    L += ["", "## 40 the filter removes", "", "| # | p | verdict | title |", "|---|---|---|---|"]
    L += [f"| r{i:02d} | {p:.2f} | | {t.replace('|', '/')} |" for i, (p, t) in enumerate(zip(b["p"], b["title"]))]
    open(os.path.join(REP, "INSPECT.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
