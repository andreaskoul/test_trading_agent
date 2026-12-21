"""hq-1 fit (PREREG_headline_quality.md §3-§5): choose on train CV, fix C and t, refit, score the held-out set once.

    CRYPTO_DATA=/home/user/crypto_data python -I research/headline_quality/fit.py

Writes reports/research/headline_quality/FIT.json and FIT.md and research/headline_quality/data/model.pkl, then
exits non-zero if the threshold rule or the held-out contract fails (records first, rule 9). Refuses to run if
FIT.json exists: the held-out set is scored once.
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

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "headline_quality")
EMB = os.path.join(os.environ["CRYPTO_DATA"], "emb", "finlang")
LABELS = os.path.join(HERE, "data", "labels.csv")
MODEL = os.path.join(HERE, "data", "model.pkl")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    out_json = os.path.join(REP, "FIT.json")
    if os.path.exists(out_json):
        sys.exit("FIT.json exists: the held-out set has been scored; a refit needs an amendment and a new held-out set")
    lab = pd.read_csv(LABELS, keep_default_na=False)
    y = hq.target(lab["label"])
    Xe = hq.vectors_for(list(lab["key"]), EMB)
    T = lab["title"].values
    held = hq.split(lab["year"])
    tr = ~held
    chosen, best, table = hq.choose(Xe[tr], T[tr], y[tr])
    p_oof = best[chosen]["p"]
    t = hq.threshold(p_oof, y[tr])
    rec = {"plan": "reports/research/headline_quality/PREREG_headline_quality.md",
           "labels_sha256": sha(LABELS), "code_sha256": {f: sha(os.path.join(HERE, f)) for f in ("hq.py", "fit.py")},
           "n_train": int(tr.sum()), "n_held": int(held.sum()), "train_positives": int(y[tr].sum()),
           "held_positives": int(y[held].sum()), "held_ids": list(lab["id"][held]),
           "cv_logloss": table, "best": {k: {"C": v["C"], "logloss": v["logloss"]} for k, v in best.items()},
           "chosen": chosen, "threshold": t}
    if t is not None:
        k = p_oof >= t
        rec["oof_at_t"] = {"kept": int(k.sum()), "precision": float(y[tr][k].mean()),
                           "recall": float(k[y[tr] == 1].mean())}
    ok = False
    if t is None:
        rec["result"] = "FAIL: no threshold reaches OOF precision 0.85 with 30 positives; held-out not scored"
    else:
        Cemb, Ctf = best["emb"]["C"], best["tfidf"]["C"]
        m_e = hq.emb_model(Cemb).fit(Xe[tr], y[tr]) if chosen in ("emb", "avg") else None
        m_t = hq.tfidf_model(Ctf).fit(list(T[tr]), y[tr]) if chosen in ("tfidf", "avg") else None
        f = hq.Filter(chosen, {"emb": Cemb, "tfidf": Ctf}, t, m_e, m_t)
        with open(MODEL, "wb") as fh:
            pickle.dump(f, fh)
        rec["model_sha256"] = sha(MODEL)
        ph = f.score(T[held], Xe[held])
        keep = ph >= t
        ok, met = hq.contract(keep, lab["label"].values[held])
        rec["held_out"] = met
        rec["held_out_rows"] = [{"id": i, "label": la, "p": round(float(p), 4), "keep": bool(kk), "title": ti}
                                for i, la, p, kk, ti in zip(lab["id"][held], lab["label"][held], ph, keep, T[held])]
        rec["result"] = "PASS" if ok else "FAIL: held-out contract"
    os.makedirs(REP, exist_ok=True)
    json.dump(rec, open(out_json, "w"), indent=1)
    write_md(rec)
    print(rec["result"])
    sys.exit(0 if ok else 1)


def write_md(r):
    L = ["# hq-1 fit: headline-quality filter", "",
         "Written by `research/headline_quality/fit.py` under `PREREG_headline_quality.md`. Labels are an AI reading "
         "(one reader, Claude, titles only); precision and recall are measured against that reader.", "",
         f"**Result: {r['result']}**", "",
         f"Train {r['n_train']} titles ({r['train_positives']} informative); held-out {r['n_held']} "
         f"({r['held_positives']} informative).", "",
         "## Choice on the training set (5-fold OOF log-loss)", "",
         "| model | C | OOF log-loss |", "|---|---|---|"]
    for k, g in r["cv_logloss"].items():
        for C, v in g.items():
            L.append(f"| {k} | {C} | {v:.4f} |")
    for k, v in r["best"].items():
        L.append(f"| **best {k}** | {v['C']} | {v['logloss']:.4f} |")
    L += ["", f"Chosen: **{r['chosen']}**. Threshold t = **{r['threshold']}**."]
    if "oof_at_t" in r:
        o = r["oof_at_t"]
        L.append(f"OOF at t: kept {o['kept']}, precision {o['precision']:.3f}, recall {o['recall']:.3f}.")
    if "held_out" in r:
        h = r["held_out"]
        pc, rc = h["precision_ci90"], h["recall_ci90"]
        L += ["", "## Held-out contract (scored once)", "",
              "| quantity | value | 90% Wilson | bar |", "|---|---|---|---|",
              f"| precision | {h['precision']:.3f} | [{pc[0]:.3f}, {pc[1]:.3f}] | ≥ 0.80 |",
              f"| recall | {h['recall']:.3f} | [{rc[0]:.3f}, {rc[1]:.3f}] | ≥ 0.50 |",
              f"| M share of kept | {h['m_share_of_kept']:.3f} | | ≤ 0.05 |", "",
              f"Kept {h['kept']} of {h['n']}; by label: " +
              ", ".join(f"{k} {v}" for k, v in h["kept_by_label"].items()) + ".", "",
              "### Held-out errors (read)", "", "| id | label | p | kept | title |", "|---|---|---|---|---|"]
        for row in r["held_out_rows"]:
            wrong = row["keep"] != (row["label"] in hq.INFORMATIVE)
            if wrong:
                L.append(f"| {row['id']} | {row['label']} | {row['p']:.2f} | {'yes' if row['keep'] else 'no'} | "
                         f"{row['title'].replace('|', '/')} |")
    open(os.path.join(REP, "FIT.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
